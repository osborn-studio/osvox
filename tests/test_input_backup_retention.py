import pytest

from engine.input_backup import BackupConflict, BackupInput, BackupStore, Target


def request(text='synthetic text', target='team'):
    return BackupInput(eventId='retention-fixture', targetId=target, text=text)


def target(name='team'):
    return Target(name, 1, 'synthetic-org', 'oc_fixture', frozenset({'synthetic-actor'}))


@pytest.mark.parametrize('state', ['pending', 'delivered', 'blocked', 'unknown', 'rejected'])
def test_receipt_and_identity_survive_restart_and_age(tmp_path, state):
    path = tmp_path / 'synthetic.sqlite'
    store = BackupStore(path)
    store.accept('synthetic-org', 'synthetic-actor', request(), target(), now=1)
    if state != 'pending':
        job = store.claim(now=1)
        store.finish(job['id'], state, message_id='om_fixture' if state == 'delivered' else None, now=1)
    expected = store.status('synthetic-org', 'synthetic-actor', request().eventId)
    store.close()
    restored = BackupStore(path)
    try:
        assert restored.replay('synthetic-org', 'synthetic-actor', request()) == expected
        assert restored.accept('synthetic-org', 'synthetic-actor', request(), target(), now=10**9) == expected
        assert restored.count() == 1
        assert restored.db.execute('SELECT COUNT(*) FROM backup_outbox').fetchone()[0] == 1
        assert restored.replay('other-org', 'synthetic-actor', request()) is None
        assert restored.replay('synthetic-org', 'other-actor', request()) is None
        with pytest.raises(BackupConflict):
            restored.replay('synthetic-org', 'synthetic-actor', request(text='changed'))
        with pytest.raises(BackupConflict):
            restored.replay('synthetic-org', 'synthetic-actor', request(target='other-team'))
    finally:
        restored.close()


def test_sending_recovers_to_unknown_but_expired_worker_window_does_not_repost(tmp_path):
    path = tmp_path / 'synthetic.sqlite'
    store = BackupStore(path)
    store.accept('synthetic-org', 'synthetic-actor', request(), target(), now=1)
    store.claim(now=1)
    assert store.status('synthetic-org', 'synthetic-actor', request().eventId)['status'] == 'sending'
    store.close()
    restored = BackupStore(path)
    try:
        restored.recover()
        assert restored.status('synthetic-org', 'synthetic-actor', request().eventId)['status'] == 'unknown'
        assert restored.claim(now=3001) is None
        assert restored.replay('synthetic-org', 'synthetic-actor', request())['status'] == 'unknown'
        assert restored.count() == 1
        restored.accept('synthetic-org', 'synthetic-actor',
                        BackupInput(eventId='fresh-control', targetId='team', text='control'), target(), now=3001)
        assert restored.claim(now=3001)['first_attempt'] == 3001
    finally:
        restored.close()


def test_blocked_never_automatically_requeues(tmp_path):
    store = BackupStore(tmp_path / 'synthetic.sqlite')
    try:
        store.accept('synthetic-org', 'synthetic-actor', request(), target(), now=1)
        job = store.claim(now=1)
        store.finish(job['id'], 'blocked', now=1)
        assert store.claim(now=62) is None
        assert store.status('synthetic-org', 'synthetic-actor', request().eventId)['status'] == 'blocked'
    finally:
        store.close()
