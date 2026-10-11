"""CONNECT-only public egress proxy; UNIX socket accessible only to owned guest relay."""

import ipaddress
import os
import select
import socket
import socketserver
import sys
import time


def resolve_public(host, port):
    if port != 443 or len(host) > 253 or any(c in host for c in "/\\\r\n\t @"):
        raise ValueError("Denied destination")
    addresses = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
    allowed = []
    for _, _, _, _, address in addresses:
        ip = ipaddress.ip_address(address[0])
        if not ip.is_global:
            raise ValueError("Denied non-public resolution")
        if address not in allowed:
            allowed.append(address)
    if not allowed:
        raise ValueError("No public address")
    return allowed


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(15)
        upstream = None
        try:
            line = self.rfile.readline(8193)
            if len(line) > 8192:
                raise ValueError("Too long")
            method, target, protocol = line.decode("ascii").strip().split()
            if method != "CONNECT" or protocol not in ("HTTP/1.0", "HTTP/1.1"):
                raise ValueError("CONNECT required")
            host, port = target.rsplit(":", 1)
            headers = 0
            while True:
                line = self.rfile.readline(8193)
                headers += len(line)
                if not line or headers > 32768:
                    raise ValueError("Malformed headers")
                if line in (b"\r\n", b"\n"):
                    break
            # Resolve once, vet every answer, connect to numeric public IP only.
            addresses = resolve_public(host, int(port))
            for address in addresses:
                try:
                    upstream = socket.create_connection(address, timeout=15)
                    break
                except OSError:
                    continue
            if upstream is None:
                raise ValueError("Destination unavailable")
            self.connection.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
            self.connection.settimeout(30)
            upstream.settimeout(30)
            deadline = time.monotonic() + 900
            while time.monotonic() < deadline:
                ready, _, _ = select.select([self.connection, upstream], [], [], 30)
                if not ready:
                    continue
                for source in ready:
                    data = source.recv(65536)
                    if not data:
                        return
                    (upstream if source is self.connection else self.connection).sendall(data)
        except (ValueError, OSError, UnicodeError):
            try:
                self.connection.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
            except OSError:
                pass
        finally:
            if upstream is not None:
                upstream.close()


class Server(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True


if __name__ == "__main__":
    path = sys.argv[1]
    if os.path.lexists(path):
        raise SystemExit("Socket already exists; preserve and inspect")
    os.umask(0o077)
    with Server(path, Handler) as server:
        server.serve_forever()
