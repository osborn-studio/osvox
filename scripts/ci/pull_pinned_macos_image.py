"""Resume digest-verified OCI blobs with curl, then let official Tart assemble them.

Only public, pinned macOS image bytes are served on loopback. No GitHub account
credentials, host directory shares, CI routing changes or runner registrations.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import subprocess
import threading
import time
import urllib.request

ROOT = Path('/Volumes/AIMATE_WORK/CI/osvox')
MANIFEST_SHA256 = '87f3aa5ce21b5c876268f233bdfecf38b4c2a8116fe9bbb718e714cbae187377'
NAMESPACE = 'cirruslabs/macos-tahoe-base'
CACHE = ROOT / 'verified-oci-blobs'
CDN_IPS = ['185.199.108.154','185.199.109.154','185.199.110.154','185.199.111.154']


def file_digest(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def descriptors(raw):
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError('Pinned manifest mismatch')
    manifest = json.loads(raw)
    result = {}
    for item in [manifest['config'], *manifest['layers']]:
        digest = item['digest']
        if not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
            raise ValueError('Invalid blob digest')
        size = item['size']
        if type(size) is not int or not 0 < size <= 2 * 1024**3:
            raise ValueError('Invalid blob length')
        if digest in result and result[digest] != size:
            raise ValueError('Conflicting blob length')
        result[digest] = size
    return result


class PublicToken:
    def __init__(self):
        self.lock = threading.Lock()
        self.value = None
        self.created = 0

    def get(self):
        with self.lock:
            if self.value is None or time.monotonic() - self.created > 120:
                # Anonymous registry token only; no host gh/Keychain/SSH authentication.
                with urllib.request.urlopen('https://ghcr.io/token?scope=repository:'+NAMESPACE+':pull', timeout=20) as response:
                    self.value = json.load(response)['token']
                if (not isinstance(self.value, str) or len(self.value) > 16384
                        or any(c in self.value for c in '\r\n"\\')):
                    raise ValueError('Invalid anonymous token encoding')
                self.created = time.monotonic()
            return self.value


def download(item, tokens):
    digest, size = item
    name = digest.removeprefix('sha256:')
    final = CACHE / name
    partial = CACHE / (name + '.partial')
    if final.is_symlink() or partial.is_symlink():
        raise ValueError('Refusing symlink in dedicated blob cache')
    if final.exists():
        if final.stat().st_size == size and file_digest(final) == name:
            return final
        raise ValueError('Previously verified blob has changed')
    for attempt in range(12):
        token = tokens.get()
        ip = CDN_IPS[(int(name[:8],16) + attempt) % len(CDN_IPS)]
        config = ('url="https://ghcr.io/v2/'+NAMESPACE+'/blobs/'+digest+'"\n'
                  'header="Authorization: Bearer '+token+'"\n')
        result = subprocess.run([
            '/usr/bin/curl','--http1.1','-4','--location','--fail','--silent','--show-error',
            '--connect-timeout','20','--max-time','180','--continue-at','-',
            '--resolve','pkg-containers.githubusercontent.com:443:'+ip,
            '--output',str(partial),'--config','-'],input=config,text=True,
            capture_output=True,timeout=190)
        # Do not log curl stderr: redirect URLs contain anonymous signed parameters.
        if partial.exists():
            partial.chmod(0o600)
            if partial.stat().st_size > size:
                raise ValueError('Blob length exceeded manifest')
            if partial.stat().st_size == size:
                if file_digest(partial) != name:
                    raise ValueError('Downloaded blob hash mismatch')
                partial.replace(final)
                print('VERIFIED_BLOB '+name+' '+str(size),flush=True)
                return final
        print('RESUMING_BLOB '+name+' curl_exit='+str(result.returncode),flush=True)
        time.sleep(min(2 ** attempt, 20))
    raise RuntimeError('Bounded retries exhausted for pinned blob '+name)


def handler(raw, blobs):
    class Registry(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            prefix = '/v2/ci/osvox/'
            if self.path == '/v2/':
                self.send_response(200)
                self.send_header('Content-Length','0')
                self.end_headers()
                return
            if self.path == prefix+'manifests/sha256:'+MANIFEST_SHA256:
                self.send_response(200)
                self.send_header('Content-Type','application/vnd.oci.image.manifest.v1+json')
                self.send_header('Content-Length',str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            digest = self.path.removeprefix(prefix+'blobs/')
            if not self.path.startswith(prefix+'blobs/') or digest not in blobs:
                self.send_error(404)
                return
            path = CACHE / digest.removeprefix('sha256:')
            size = blobs[digest]
            start = 0
            header = self.headers.get('Range')
            if header:
                match = re.fullmatch(r'bytes=(\d+)-',header)
                if not match or int(match[1]) >= size:
                    self.send_error(416)
                    return
                start = int(match[1])
            self.send_response(206 if header else 200)
            self.send_header('Content-Length',str(size-start))
            if header:
                self.send_header('Content-Range',f'bytes {start}-{size-1}/{size}')
            self.end_headers()
            with path.open('rb') as stream:
                stream.seek(start)
                for block in iter(lambda: stream.read(1024*1024),b''):
                    self.wfile.write(block)
    return Registry


def main():
    import fcntl
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=24,choices=range(1,33))
    parser.add_argument('--qualify-after-pull',action='store_true')
    args = parser.parse_args()
    CACHE.mkdir(mode=0o700,exist_ok=True)
    with (ROOT / 'controller/image-pull.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        raw = (ROOT / 'controller/base-image-manifest.json').read_bytes()
        blobs = descriptors(raw)
        print('PINNED_BLOBS '+str(len(blobs))+' TOTAL_BYTES '+str(sum(blobs.values())),flush=True)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(lambda item: download(item,tokens),blobs.items()))
        server = ThreadingHTTPServer(('127.0.0.1',18080),handler(raw,blobs))
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            env = {'PATH':'/usr/bin:/bin','TART_HOME':str(ROOT/'tart'),'TART_NO_AUTO_PRUNE':'1'}
            subprocess.run([str(ROOT/'tools/tart.app/Contents/MacOS/tart'),'clone',
                            '127.0.0.1:18080/ci/osvox@sha256:'+MANIFEST_SHA256,
                            'osvox-base-tahoe-87f3aa5','--insecure','--concurrency','4'],
                           env=env,check=True,timeout=1800)
        finally:
            server.shutdown()
            server.server_close()
        print('PINNED_TART_BASE_ASSEMBLED',flush=True)
        if args.qualify_after_pull:
            subprocess.run(['/usr/bin/python3',str(Path(__file__).with_name('macos_vm_probe.py')),
                            '--base','osvox-base-tahoe-87f3aa5'],check=True,timeout=1800)


tokens = PublicToken()
if __name__ == '__main__':
    main()
