from contextlib import closing
import hashlib
import io
import json
import sqlite3
import tarfile

import pytest
from fastapi.testclient import TestClient

from engine.backup_recovery import stage_backup, recover_offline
from engine.backup_runtime import create_runtime_app, RuntimeSettings
from engine.feishu_login import FeishuLoginSettings
from engine.feishu_conversation_store import ConversationStore, SendInput
from engine.input_backup import BackupInput
from tests.test_backup_runtime import settings, secret
from tests.test_feishu_login import ready, Provider


def candidate(tmp_path, mutate=None, private=False):
    tmp_path.chmod(0o700)
    source = tmp_path / 'source'
    source.mkdir(mode=0o700)
    app = create_runtime_app(settings(source, feishu_login=FeishuLoginSettings(
        public_base_url='http://127.0.0.1:8766', tenant_orgs={'team': 'default-org'},
        backup_target_ids=['archive'])), read_secret=secret)
    content = {}
    with TestClient(app):
        ctx, svc = app.state.context, app.state.feishu_login
        svc.provider = Provider()
        attempt = ready(svc)
        session = svc.redeem(attempt['requestId'], attempt['pollSecret'], attempt['completion'])
        ctx.backup_store.accept('default-org', 'bootstrap-admin',
            BackupInput(eventId='uncertain', targetId='archive', text='SYNTHETIC PRIVATE TEXT'),
            ctx.targets[0], now=1)
        conversations = ConversationStore(source / 'conversation-outbox.sqlite')
        identity = dict(app_id='cli_test', tenant='team', org_id='default-org',
                        user_id='bootstrap-admin', open_id='ou_test', name='Synthetic')
        conversations.accept(identity, 'fc_test', 'oc_test',
                             SendInput(eventId='c1', text='SYNTHETIC PRIVATE TEXT'))
        stores = {'identity/org.db': ctx.auth_service.org_store._db,
                  'feishu-login.sqlite': svc.db, 'input-backup.sqlite': ctx.backup_store.db,
                  'conversation-outbox.sqlite': conversations.db}
        for name, db in stores.items():
            target = tmp_path / ('copy-' + name.replace('/', '-'))
            with closing(sqlite3.connect(target)) as dest:
                db.backup(dest)
            if mutate:
                with closing(sqlite3.connect(target)) as dest:
                    with dest:
                        mutate(name, dest)
            if private and name == 'input-backup.sqlite':
                from engine.context_private import PrivateContextJournal
                PrivateContextJournal(target)
            content[name] = target.read_bytes()
        assert svc.authenticate(session['token']) is not None
        conversations.close()
    content['runtime.json'] = json.dumps({'enabled': True, 'conversations_enabled': True,
        'bootstrap_secret_ref': 'original-bootstrap', 'data_dir': str(source)}).encode()
    manifest = dict(schemaVersion=2, databases=len(stores), files={
        k: dict(size=len(v), sha256=hashlib.sha256(v).hexdigest()) for k, v in content.items()})
    archive = tmp_path / 'backup.tar'
    with tarfile.open(archive, 'w') as bundle:
        for name, data in {**content, 'manifest.json': json.dumps(manifest).encode()}.items():
            info = tarfile.TarInfo('snapshot/' + name)
            info.size = len(data)
            bundle.addfile(info, io.BytesIO(data))
    archive.chmod(0o600)
    root = tmp_path / 'candidate'
    stage_backup(archive=archive, destination=root,
                 expected_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                 expected_databases={'snapshot/' + n for n in stores})
    return root, content


def test_complete_offline_recovery_preserves_original_and_survives_reopen(tmp_path):
    root, content = candidate(tmp_path)
    result = recover_offline(root, cutoff=123)
    assert result['state'] == 'VERIFIED'
    assert result['delivery_allowed'] is result['ingress_allowed'] is False
    assert result['verification']['active_api_credentials'] == 0
    assert result['verification']['active_sessions'] == 0
    assert result['verification']['active_devices'] == 0
    assert result['verification']['dispatchable_backup'] == 0
    assert result['verification']['unfinished_conversations'] == 0
    config = RuntimeSettings.model_validate_json((root / 'working/runtime.json').read_text())
    assert not config.enabled and not config.conversations_enabled and not config.private_context_enabled
    assert config.bootstrap_secret_ref is None and config.feishu_login is None
    assert recover_offline(root, cutoff=123)['verification'] == result['verification']
    for name, data in content.items():
        assert (root / 'snapshot' / name).read_bytes() == data
    assert 'SYNTHETIC PRIVATE TEXT' not in (root / 'recovery.json').read_text()
    with pytest.raises(ValueError, match='cutoff'):
        recover_offline(root, cutoff=124)


def test_partial_fence_is_resumable_and_not_verified(tmp_path, monkeypatch):
    import engine.backup_recovery as recovery
    root, _ = candidate(tmp_path)
    real = recovery._fence_database
    calls = []

    def fail(name, db, stamp):
        calls.append(name)
        if len(calls) == 2:
            raise RuntimeError('simulated power loss')
        return real(name, db, stamp)

    monkeypatch.setattr(recovery, '_fence_database', fail)
    with pytest.raises(RuntimeError):
        recover_offline(root, cutoff=123)
    assert json.loads((root / 'recovery.json').read_text())['state'] == 'FENCING'
    monkeypatch.setattr(recovery, '_fence_database', real)
    assert recover_offline(root, cutoff=123)['state'] == 'VERIFIED'


@pytest.mark.parametrize('kind', ['trigger', 'missing', 'unknown_table', 'bad_status'])
def test_unsupported_schema_fails_before_identity_mutation(tmp_path, kind):
    def mutate(name, db):
        if name != 'input-backup.sqlite':
            return
        if kind == 'trigger':
            db.execute("CREATE TRIGGER resurrect AFTER UPDATE ON backup_outbox BEGIN UPDATE backup_outbox SET status='pending'; END")
        elif kind == 'missing':
            db.execute('DROP TABLE backup_outbox')
        elif kind == 'unknown_table':
            db.execute('CREATE TABLE new_session_store(token text)')
        else:
            db.execute("UPDATE backup_outbox SET status='new_unknown_status'")
    root, _ = candidate(tmp_path, mutate)
    with pytest.raises(ValueError):
        recover_offline(root, cutoff=123)
    with sqlite3.connect(root / 'working/identity/org.db') as db:
        assert db.execute('SELECT count(*) FROM api_credential WHERE revoked_at IS NULL').fetchone()[0] > 0
    assert json.loads((root / 'recovery.json').read_text())['state'] != 'VERIFIED'


def test_staged_copy_tampering_is_detected(tmp_path):
    root, _ = candidate(tmp_path)
    (root / 'snapshot/runtime.json').write_text('{}')
    with pytest.raises(ValueError, match='snapshot'):
        recover_offline(root, cutoff=123)
    assert not (root / 'working').exists()


@pytest.mark.parametrize('kind', ['config', 'extra_store', 'worker'])
def test_reopened_candidate_cannot_bypass_offline_guards(tmp_path, kind):
    import fcntl
    root, _ = candidate(tmp_path)
    recover_offline(root, cutoff=123)
    lock = None
    if kind == 'config':
        path = root / 'working/runtime.json'
        config = json.loads(path.read_text())
        config['enabled'] = True
        path.write_text(json.dumps(config))
    elif kind == 'extra_store':
        path = root / 'working/new-auth.sqlite'
        path.write_bytes(b'extra')
        path.chmod(0o600)
    else:
        lock = (root / 'working/input-backup.sqlite.worker.lock').open('a')
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        with pytest.raises(ValueError):
            recover_offline(root, cutoff=123)
    finally:
        if lock:
            lock.close()


def test_no_network_and_no_queue_replay(tmp_path, monkeypatch):
    import socket
    from engine.input_backup import BackupStore
    from engine.input_backup_worker import BackupWorker
    root, _ = candidate(tmp_path)
    monkeypatch.setattr(socket, 'socket', lambda *a, **kw: pytest.fail('no recovery network'))
    recover_offline(root, cutoff=123)
    backup = BackupStore(root / 'working/input-backup.sqlite')
    conversations = ConversationStore(root / 'working/conversation-outbox.sqlite')
    class Transport:
        def send(self, job):
            pytest.fail('no restored replay')
    try:
        with BackupWorker(backup, Transport(), authorize=lambda _: True) as worker:
            worker.run_once()
        assert backup.db.execute('SELECT status FROM backup_outbox').fetchone()[0] == 'blocked'
        assert tuple(conversations.db.execute('SELECT final,ambiguous,reason FROM submissions').fetchone()) == (1, 1, 'RESTORE_RECONCILIATION_REQUIRED')
    finally:
        conversations.close()
        backup.close()


def test_canonical_private_journal_is_preserved(tmp_path):
    root, content = candidate(tmp_path, private=True)
    assert recover_offline(root, cutoff=123)['state'] == 'VERIFIED'
    assert (root / 'snapshot/input-backup.sqlite').read_bytes() == content['input-backup.sqlite']


def test_process_death_after_identity_commit_resumes(tmp_path):
    import subprocess
    import sys
    root, _ = candidate(tmp_path)
    program = """
import os, sys
from pathlib import Path
import engine.backup_recovery as r
real = r._fence_database
def kill(name, db, stamp):
    real(name, db, stamp)
    if name == 'identity/org.db':
        os._exit(73)
r._fence_database = kill
r.recover_offline(Path(sys.argv[1]), cutoff=123)
"""
    stopped = subprocess.run([sys.executable, '-c', program, str(root)], check=False)
    assert stopped.returncode == 73
    assert json.loads((root / 'recovery.json').read_text())['state'] == 'FENCING'
    with closing(sqlite3.connect(root / 'working/identity/org.db')) as db:
        assert db.execute('SELECT count(*) FROM api_credential WHERE revoked_at IS NULL').fetchone()[0] == 0
    assert recover_offline(root, cutoff=123)['state'] == 'VERIFIED'


def test_cli_stage_fence_and_safe_failure_output(tmp_path):
    from pathlib import Path
    import subprocess
    import sys
    root, _ = candidate(tmp_path)
    receipt = json.loads((root / 'recovery.json').read_text())
    cli = Path(__file__).parents[1] / 'scripts/restore_backup_offline.py'
    command = [sys.executable, str(cli)]
    other = tmp_path / 'cli-candidate'
    args = ['stage', '--tar', str(root / 'archive.tar'), '--destination', str(other),
            '--sha256', receipt['archive_sha256']]
    for name in receipt['databases']:
        args += ['--expected-database', name]
    staged = subprocess.run(command + args, capture_output=True, text=True, check=True)
    assert json.loads(staged.stdout)['state'] == 'STAGED'
    fenced = subprocess.run(command + ['fence', '--candidate', str(other), '--cutoff', '123'],
                            capture_output=True, text=True, check=True)
    assert json.loads(fenced.stdout)['state'] == 'VERIFIED'
    failed = subprocess.run(command + ['fence', '--candidate', str(other), '--cutoff', 'nan'],
                            capture_output=True, text=True)
    assert failed.returncode != 0 and failed.stdout == ''
    assert 'Traceback' not in failed.stderr and 'SYNTHETIC PRIVATE TEXT' not in failed.stderr
