import hashlib
from http.server import ThreadingHTTPServer
import importlib.util
import json
from pathlib import Path
import threading
from types import SimpleNamespace
import urllib.error
import urllib.request
from unittest.mock import Mock

import pytest

spec = importlib.util.spec_from_file_location('pull_pinned_macos_image',
    Path(__file__).parents[2] / 'scripts/ci/pull_pinned_macos_image.py')
pull = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pull)


def test_manifest_pin_cannot_be_replaced():
    with pytest.raises(ValueError, match='manifest'):
        pull.descriptors(b'{"config":{},"layers":[]}')


@pytest.mark.parametrize('digest,size', [('sha256:../escape',1),('sha256:'+'a'*64,True),
                                      ('sha256:'+'a'*64,0),('sha256:'+'a'*64,2**32)])
def test_malformed_descriptors_cannot_escape_cache(monkeypatch, digest, size):
    raw = json.dumps({'config':{'digest':digest,'size':size},'layers':[]}).encode()
    monkeypatch.setattr(pull,'MANIFEST_SHA256',hashlib.sha256(raw).hexdigest())
    with pytest.raises(ValueError):
        pull.descriptors(raw)


def test_verified_cache_is_reused_without_download(monkeypatch, tmp_path):
    monkeypatch.setattr(pull,'CACHE',tmp_path)
    body = b'known public image bytes'
    digest = hashlib.sha256(body).hexdigest()
    (tmp_path/digest).write_bytes(body)
    network = Mock()
    monkeypatch.setattr(pull.subprocess,'run',network)
    assert pull.download(('sha256:'+digest,len(body)),Mock()) == tmp_path/digest
    network.assert_not_called()


def test_corrupt_completed_blob_is_not_published(monkeypatch, tmp_path):
    monkeypatch.setattr(pull,'CACHE',tmp_path)
    digest = hashlib.sha256(b'right').hexdigest()
    tokens = Mock()
    tokens.get.return_value = 'anonymous-test-token'
    def curl(*args, **kwargs):
        (tmp_path/(digest+'.partial')).write_bytes(b'wrong')
        assert 'anonymous-test-token' not in str(args)
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(pull.subprocess,'run',curl)
    with pytest.raises(ValueError, match='hash mismatch'):
        pull.download(('sha256:'+digest,5),tokens)
    assert not (tmp_path/digest).exists()


def test_loopback_registry_only_serves_bound_blobs_and_valid_ranges(monkeypatch, tmp_path):
    monkeypatch.setattr(pull,'CACHE',tmp_path)
    body = b'public-image'
    digest = 'sha256:'+hashlib.sha256(body).hexdigest()
    (tmp_path/digest.removeprefix('sha256:')).write_bytes(body)
    server = ThreadingHTTPServer(('127.0.0.1',0),pull.handler(b'bound manifest',{digest:len(body)}))
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    root = f'http://127.0.0.1:{server.server_address[1]}'
    try:
        request = urllib.request.Request(root+'/v2/ci/osvox/blobs/'+digest,
                                         headers={'Range':'bytes=7-'})
        with urllib.request.urlopen(request) as response:
            assert response.status == 206
            assert response.read() == body[7:]
        for suffix in ('../private','sha256:'+'b'*64):
            with pytest.raises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(root+'/v2/ci/osvox/blobs/'+suffix)
            assert error.value.code == 404
        request = urllib.request.Request(root+'/v2/ci/osvox/blobs/'+digest,
                                         headers={'Range':'bytes=999-'})
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request)
        assert error.value.code == 416
    finally:
        server.shutdown()
        server.server_close()


def test_timeout_rotates_cdn_and_preserves_partial_until_hash_verified(monkeypatch, tmp_path):
    monkeypatch.setattr(pull, 'CACHE', tmp_path)
    monkeypatch.setattr(pull.time, 'sleep', lambda _: None)
    body = b'known-download'
    digest = hashlib.sha256(body).hexdigest()
    partial = tmp_path / (digest + '.partial')
    partial.write_bytes(body[:3])
    addresses = []
    tokens = Mock()
    tokens.get.return_value = 'anonymous-test-token'

    def curl(args, **kwargs):
        addresses.append(args[args.index('--resolve') + 1])
        assert '--continue-at' in args
        if len(addresses) == 1:
            assert partial.read_bytes() == body[:3]
            partial.write_bytes(body[:6])
            return SimpleNamespace(returncode=28)
        assert partial.read_bytes() == body[:6]
        partial.write_bytes(body)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(pull.subprocess, 'run', curl)
    final = pull.download(('sha256:' + digest, len(body)), tokens)
    assert addresses[0] != addresses[1]
    assert final.read_bytes() == body and not partial.exists()
