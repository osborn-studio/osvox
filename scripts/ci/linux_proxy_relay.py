import select
import socket
import sys
import time

with open("/home/osborn/osvox-ci/logs/relay-start.log", "a") as log:
    log.write("RELAY_STARTED\n")
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
try:
    s.connect(sys.argv[1])
except Exception as error:
    with open("/home/osborn/osvox-ci/logs/relay-start.log", "a") as log:
        log.write(type(error).__name__ + "\n")
    raise
upstream_open = True
deadline = time.monotonic() + 900
while time.monotonic() < deadline:
    readers = [sys.stdin.buffer]
    if upstream_open:
        readers.append(s)
    ready, _, _ = select.select(readers, [], [], 30)
    if not ready and not upstream_open:
        break
    for source in ready:
        data = s.recv(65536) if source is s else sys.stdin.buffer.read1(65536)
        if not data:
            if source is s:
                upstream_open = False
                continue
            s.close()
            raise SystemExit(0)
        if source is s:
            sys.stdout.buffer.write(data)
            sys.stdout.buffer.flush()
        elif upstream_open:
            s.sendall(data)
s.close()
