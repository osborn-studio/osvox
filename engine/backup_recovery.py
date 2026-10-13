"""Private backup staging and offline recovery. Never starts a runtime or transport."""
from __future__ import annotations

from contextlib import closing
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sqlite3
import tarfile
import tempfile

MAX_BYTES = 512 * 1024 * 1024


def _private(path: Path, *, directory=False):
    info = path.lstat()
    if (info.st_uid != os.getuid() or info.st_mode & 0o077
            or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
            or path.absolute() != path.resolve()):
        raise ValueError('recovery path must be owned, private and without symlinks')


def _sync_directory(path: Path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write(path: Path, data: bytes):
    _copy(path, io.BytesIO(data))


def _copy(path: Path, source):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as output:
        while chunk := source.read(1024 * 1024):
            output.write(chunk)
        output.flush()
        os.fsync(output.fileno())
    _sync_directory(path.parent)


def _marker(root: Path, value: dict):
    fd, name = tempfile.mkstemp(prefix='recovery-', suffix='.pending', dir=root)
    with os.fdopen(fd, 'wb') as output:
        output.write(json.dumps(value, sort_keys=True).encode())
        output.flush()
        os.fsync(output.fileno())
    os.replace(name, root / 'recovery.json')
    _sync_directory(root)


def _verify(archive, root, inventory):
    spec = importlib.util.spec_from_file_location(
        'backup_restore_verifier', Path(__file__).parents[1] / 'deploy/feishu-team/verify-restore.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.verify(archive, root, inventory)


def stage_backup(*, archive: Path, destination: Path, expected_sha256: str,
                 expected_databases: set[str]) -> dict:
    if not re.fullmatch('[0-9a-f]{64}', expected_sha256) or not expected_databases:
        raise ValueError('independent SHA256 and database inventory required')
    destination = destination.absolute()
    _private(destination.parent, directory=True)
    if destination.exists() or destination.is_symlink():
        raise ValueError('destination must be new')
    # Pin source to one descriptor. Never reopen the caller-controlled archive.
    fd = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES
                or info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise ValueError('invalid archive')
        destination.mkdir(mode=0o700)
        _sync_directory(destination.parent)
        marker = dict(schemaVersion=1, state='INCOMPLETE', archive_sha256=expected_sha256,
                      databases=sorted(expected_databases), ingress_allowed=False,
                      delivery_allowed=False, live_cutover_allowed=False)
        _marker(destination, marker)
        spool = destination / 'archive.tar'
        out_fd = os.open(spool, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        digest = hashlib.sha256()
        total = 0
        with os.fdopen(out_fd, 'wb') as output:
            while chunk := source.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_BYTES:
                    raise ValueError('archive size limit')
                digest.update(chunk)
                output.write(chunk)
            output.flush()
            os.fsync(output.fileno())
        if digest.hexdigest() != expected_sha256:
            raise ValueError('independent archive hash mismatch')
    _verify(spool, destination, expected_databases)
    with tarfile.open(spool, 'r:') as bundle:
        for member in bundle:
            path = PurePosixPath(member.name)
            target = destination.joinpath(*path.parts)
            # The pinned spool was verified; still never use extractall.
            if member.isdir():
                parent = destination
                for part in path.parts:
                    parent = parent / part
                    parent.mkdir(mode=0o700, exist_ok=True)
                continue
            parent = destination
            for part in path.parts[:-1]:
                parent = parent / part
                parent.mkdir(mode=0o700, exist_ok=True)
            with closing(bundle.extractfile(member)) as source:
                _copy(target, source)
    for path in sorted(destination.rglob('*'), reverse=True):
        if path.is_dir():
            _sync_directory(path)
    marker['state'] = 'STAGED'
    _marker(destination, marker)
    return marker


# Unknown stores/tables require an explicit schema review, never a silent skip.
TABLES = {
    'identity/org.db': {'organization', 'user', 'team', 'team_member', 'agent_identity',
                        'api_credential', 'work_event', 'access_audit', 'project', 'project_member'},
    'feishu-login.sqlite': {'feishu_identity', 'login_session', 'login_device',
                            'login_session_identity', 'login_device_access'},
    'input-backup.sqlite': {'backup_records', 'backup_outbox', 'private_context_v1',
        'private_context_revisions_v1', 'private_context_budget_v1',
        'private_context_actor_budget_v1', 'private_context_mutations_v1'},
    'conversation-outbox.sqlite': {'submissions', 'dm_bindings'},
    'conversation-mappings.sqlite': {'conversation_ids', 'conversation_scopes'},
    'identity-audit.sqlite': {'admin_audit_event'},
}
REQUIRED_COLUMNS = {
    'identity/org.db': {'api_credential': {'id', 'revoked_at'}},
    'feishu-login.sqlite': {'feishu_identity': {'user_id'},
        'login_session': {'user_id', 'revoked'}, 'login_device': {'user_id', 'revoked'}},
    'input-backup.sqlite': {'backup_records': {'id'}, 'backup_outbox': {'id', 'status'}},
    'conversation-outbox.sqlite': {'submissions': {'status', 'reason', 'final', 'ambiguous'}},
    'conversation-mappings.sqlite': {'conversation_ids': {'id'}, 'conversation_scopes': {'id'}},
    'identity-audit.sqlite': {'admin_audit_event': {'id', 'action', 'metadata'}},
}


def _check_schema(name, db):
    objects = db.execute("SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
    tables = {n for kind, n, _ in objects if kind == 'table'}
    if not tables <= TABLES[name]:
        raise ValueError('unsupported recovery table')
    for kind, n, sql in objects:
        if kind == 'view' or (kind == 'table' and 'VIRTUAL TABLE' in sql.upper()):
            raise ValueError('unsupported recovery schema')
        if kind == 'trigger':
            # Only the four canonical private append-only guards are allowed.
            allowed = set()
            for action in ('UPDATE', 'DELETE'):
                for label, table, error in (
                    ('revision', 'revisions', 'PRIVATE_REVISION_IMMUTABLE'),
                    ('mutation', 'mutations', 'PRIVATE_MUTATION_IMMUTABLE')):
                    allowed.add(f"CREATE TRIGGER private_{label}_no_{action.lower()}_v1 "
                        f"BEFORE {action} ON private_context_{table}_v1 BEGIN "
                        f"SELECT RAISE(ABORT,'{error}'); END")
            if name != 'input-backup.sqlite' or sql not in allowed:
                raise ValueError('unsupported recovery trigger')
    for table, columns in REQUIRED_COLUMNS[name].items():
        actual = {r[1] for r in db.execute(f'PRAGMA table_info("{table}")')}
        if not columns <= actual:
            raise ValueError('unsupported recovery columns')
    if name == 'identity/org.db' and db.execute('PRAGMA user_version').fetchone()[0] != 2:
        raise ValueError('unsupported identity schema version')
    if name == 'input-backup.sqlite' and db.execute(
        "SELECT count(*) FROM backup_outbox WHERE status IS NULL OR status NOT IN ('pending','sending','unknown','delivered','rejected','blocked')").fetchone()[0]:
        raise ValueError('unsupported backup status')
    if name == 'conversation-outbox.sqlite' and db.execute(
        'SELECT count(*) FROM submissions WHERE final IS NULL OR final NOT IN (0,1) OR ambiguous IS NULL OR ambiguous NOT IN (0,1)').fetchone()[0]:
        raise ValueError('unsupported conversation state')


def _database(path, *, readonly):
    db = sqlite3.connect(path.as_uri() + ('?mode=ro' if readonly else '?mode=rw'), uri=True)
    db.execute('PRAGMA trusted_schema=OFF')
    if not readonly:
        db.execute('PRAGMA synchronous=FULL')
    return db


def _fence_database(name, db, stamp):
    with db:
        if name == 'identity/org.db':
            db.execute('UPDATE api_credential SET revoked_at=? WHERE revoked_at IS NULL', (stamp,))
        elif name == 'feishu-login.sqlite':
            db.execute('UPDATE login_session SET revoked=1')
            db.execute('UPDATE login_device SET revoked=1')
        elif name == 'input-backup.sqlite':
            db.execute("UPDATE backup_outbox SET status='blocked' WHERE status IN ('pending','sending','unknown')")
        elif name == 'conversation-outbox.sqlite':
            db.execute("UPDATE submissions SET status='unknown', reason='RESTORE_RECONCILIATION_REQUIRED', final=1, ambiguous=1 WHERE final=0")


def recover_offline(root: Path, *, cutoff: float) -> dict:
    """Fence only a staged working copy; resume committed multi-store steps safely.

    A VERIFIED receipt proves storage/authorization quarantine, not a firewall or
    live cutover. No keyring, HTTP client, auth bootstrap or worker is constructed.
    """
    from contextlib import ExitStack
    from datetime import datetime, timezone
    import fcntl
    import math

    if type(cutoff) not in (float, int) or not math.isfinite(cutoff) or cutoff < 0:
        raise ValueError('invalid recovery cutoff')
    try:
        stamp = datetime.fromtimestamp(cutoff, timezone.utc).isoformat()
    except (OverflowError, OSError, ValueError):
        raise ValueError('invalid recovery cutoff') from None
    root = root.absolute()
    _private(root, directory=True)
    with ExitStack() as guards:
        def lock(path):
            fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
            handle = guards.enter_context(os.fdopen(fd, 'a'))
            _private(path)
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                raise ValueError('recovery or worker already running') from None
        lock(root / '.recovery.lock')
        _private(root / 'recovery.json')
        receipt = json.loads((root / 'recovery.json').read_text())
        if type(receipt.get('schemaVersion')) is not int or receipt.get('schemaVersion') != 1 or receipt.get('state') not in ('STAGED', 'FENCING', 'VERIFIED'):
            raise ValueError('incomplete recovery candidate; use a new destination')
        if 'cutoff' in receipt and receipt['cutoff'] != cutoff:
            raise ValueError('recovery cutoff cannot change')
        if receipt['state'] == 'VERIFIED':
            receipt['state'] = 'FENCING'
            receipt.pop('verification', None)
            _marker(root, receipt)
        inventory = receipt['databases']
        names = {str(PurePosixPath(n).relative_to('snapshot')) for n in inventory}
        if not names <= TABLES.keys() or not {'identity/org.db', 'feishu-login.sqlite', 'input-backup.sqlite'} <= names:
            raise ValueError('unsupported or incomplete recovery inventory')
        _private(root / 'archive.tar')
        with (root / 'archive.tar').open('rb') as source:
            if hashlib.file_digest(source, 'sha256').hexdigest() != receipt['archive_sha256']:
                raise ValueError('staged archive changed')
        _verify(root / 'archive.tar', root, set(inventory))
        with tarfile.open(root / 'archive.tar', 'r:') as bundle:
            manifest_bytes = bundle.extractfile('snapshot/manifest.json').read()
            manifest = json.loads(manifest_bytes)
        if (root / 'snapshot/manifest.json').read_bytes() != manifest_bytes:
            raise ValueError('snapshot manifest changed')
        expected = set(manifest['files']) | {'manifest.json'}
        for path in (root / 'snapshot').rglob('*'):
            _private(path, directory=path.is_dir())
        actual = {str(p.relative_to(root / 'snapshot')) for p in (root / 'snapshot').rglob('*') if p.is_file()}
        if actual != expected:
            raise ValueError('snapshot inventory changed')
        for name, entry in manifest['files'].items():
            with (root / 'snapshot' / name).open('rb') as source:
                if hashlib.file_digest(source, 'sha256').hexdigest() != entry['sha256']:
                    raise ValueError('snapshot content changed')
        work = root / 'working'
        offline_config = dict(data_dir=str(work), app_id='cli_offline',
            app_secret_ref='OFFLINE_DISABLED', bootstrap_secret_ref=None, enabled=False,
            conversations_enabled=False, private_context_enabled=False,
            targets=[], projects=[], feishu_login=None)
        if receipt['state'] == 'STAGED':
            # Copying is never retried over a partial root. Only FENCING is resumable.
            work.mkdir(mode=0o700)
            for name in sorted(names):
                parent = work
                for part in PurePosixPath(name).parts[:-1]:
                    parent = parent / part
                    parent.mkdir(mode=0o700, exist_ok=True)
                with (root / 'snapshot' / name).open('rb') as source:
                    _copy(work / name, source)
            _write(work / 'runtime.json', json.dumps(offline_config).encode())
            _sync_directory(work)
        receipt.update(state='FENCING', cutoff=cutoff)
        _marker(root, receipt)
        _private(work, directory=True)
        for path in work.rglob('*'):
            _private(path, directory=path.is_dir())
        allowed_files = names | {'runtime.json', 'input-backup.sqlite.worker.lock',
                                  'conversation-outbox.sqlite.lock'}
        allowed_files |= {name + suffix for name in names for suffix in ('-wal', '-shm', '-journal')}
        if any(str(p.relative_to(work)) not in allowed_files
               for p in work.rglob('*') if p.is_file()):
            raise ValueError('unsupported working inventory')
        if json.loads((work / 'runtime.json').read_text()) != offline_config:
            raise ValueError('offline runtime configuration changed')
        lock(work / 'input-backup.sqlite.worker.lock')
        if 'conversation-outbox.sqlite' in names:
            lock(work / 'conversation-outbox.sqlite.lock')
        # All schemas preflight before any credential or queue write.
        for name in sorted(names):
            _private(work / name)
            with closing(_database(work / name, readonly=True)) as db:
                _check_schema(name, db)
                if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                    raise ValueError('working database integrity failed')
        for name in sorted(names):
            with closing(_database(work / name, readonly=False)) as db:
                _fence_database(name, db, stamp)
            _sync_directory((work / name).parent)
        checks = {}
        queries = {
            'identity/org.db': [('active_api_credentials', 'SELECT count(*) FROM api_credential WHERE revoked_at IS NULL')],
            'feishu-login.sqlite': [('active_sessions', 'SELECT count(*) FROM login_session WHERE revoked IS NULL OR revoked!=1'),
                                    ('active_devices', 'SELECT count(*) FROM login_device WHERE revoked IS NULL OR revoked!=1')],
            'input-backup.sqlite': [('dispatchable_backup', "SELECT count(*) FROM backup_outbox WHERE status IN ('pending','sending','unknown')")],
            'conversation-outbox.sqlite': [('unfinished_conversations', 'SELECT count(*) FROM submissions WHERE final IS NULL OR final!=1')],
        }
        # Close and reopen every DB. A transaction-local assertion is insufficient.
        for name in sorted(names):
            with closing(_database(work / name, readonly=True)) as db:
                _check_schema(name, db)
                if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                    raise ValueError('fenced database integrity failed')
                for key, query in queries.get(name, []):
                    checks[key] = db.execute(query).fetchone()[0]
        if any(checks.values()):
            raise ValueError('offline recovery verification failed')
        receipt.update(state='VERIFIED', verification=checks,
                       ingress_allowed=False, delivery_allowed=False, live_cutover_allowed=False)
        _marker(root, receipt)
        return receipt
