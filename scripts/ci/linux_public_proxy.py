"""CONNECT-only public egress proxy; UNIX socket accessible only to owned guest relay."""

import ipaddress
import os
import select
import socket
import socketserver
import sys
import time

# Bounded connect retry. The host's route to public endpoints such as github.com
# times out intermittently, so one unreachable answer must not fail the whole
# request. Worst case on the failure path only: CONNECT_ATTEMPTS * CONNECT_TIMEOUT
# plus the backoff.
CONNECT_ATTEMPTS = 3
CONNECT_TIMEOUT = 15
RETRY_BACKOFF = (2.0, 5.0)

_sleep = time.sleep


class Denied(ValueError):
    """A refusal whose reason has already been recorded exactly once."""


def deny(reason, **fields):
    """Record the exact refusal reason, then fail the request.

    Every refusal used to answer an identical 403 with no record, so a policy
    denial was indistinguishable from an unreachable destination. Only the
    destination and the reason are recorded: never request bodies or credentials.
    """
    detail = " ".join(f"{key}={value}" for key, value in sorted(fields.items()))
    print(f"proxy-deny reason={reason} {detail}".rstrip(), file=sys.stderr, flush=True)
    raise Denied(reason)


def resolve_public(host, port):
    if port != 443 or len(host) > 253 or any(c in host for c in "/\\\r\n\t @"):
        deny("DeniedDestination", host=host, port=port)
    allowed = []
    for _, _, _, _, address in socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM):
        if not ipaddress.ip_address(address[0]).is_global:
            # Fail closed on a mixed answer: one name must not resolve to both
            # public and non-public addresses within a single attempt.
            deny("DeniedNonPublicResolution", host=host, address=address[0])
        if address not in allowed:
            allowed.append(address)
    if not allowed:
        deny("NoPublicAddress", host=host)
    return allowed


def connect_upstream(host, port):
    """Resolve, vet and connect, retrying a bounded number of times.

    Each attempt resolves once, vets every answer and connects only to a vetted
    numeric address, so the anti-rebinding guarantee holds per attempt. Only an
    unreachable destination is retried; a policy refusal is never retried.
    """
    last_error = "none"
    attempt = 0
    while attempt < CONNECT_ATTEMPTS:
        attempt += 1
        for address in resolve_public(host, port):
            try:
                upstream = socket.create_connection(address, timeout=CONNECT_TIMEOUT)
            except OSError as error:
                last_error = type(error).__name__
                continue
            print(
                f"proxy-connect host={host} attempt={attempt} address={address[0]}",
                file=sys.stderr,
                flush=True,
            )
            return upstream
        if attempt < CONNECT_ATTEMPTS:
            _sleep(RETRY_BACKOFF[attempt - 1])
    deny("DestinationUnavailable", host=host, attempts=attempt, last=last_error)


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(15)
        upstream = None
        try:
            line = self.rfile.readline(8193)
            if len(line) > 8192:
                deny("RequestTooLong")
            method, target, protocol = line.decode("ascii").strip().split()
            if method != "CONNECT" or protocol not in ("HTTP/1.0", "HTTP/1.1"):
                deny("ConnectRequired", method=method[:16])
            host, port = target.rsplit(":", 1)
            headers = 0
            while True:
                line = self.rfile.readline(8193)
                headers += len(line)
                if not line or headers > 32768:
                    deny("MalformedHeaders", host=host)
                if line in (b"\r\n", b"\n"):
                    break
            # Resolve once per attempt, vet every answer, connect to numeric public IP only.
            upstream = connect_upstream(host, int(port))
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
        except Denied:
            self.refuse()
        except (ValueError, OSError, UnicodeError) as error:
            # A malformed or unexpected failure still refuses, but leaves a reason.
            print(
                f"proxy-deny reason=RequestFailed detail={type(error).__name__}"
                f" message={str(error)[:120]}",
                file=sys.stderr,
                flush=True,
            )
            self.refuse()
        finally:
            if upstream is not None:
                upstream.close()

    def refuse(self):
        try:
            self.connection.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
        except OSError:
            pass


class Server(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True


if __name__ == "__main__":
    path = sys.argv[1]
    if os.path.lexists(path):
        raise SystemExit("Socket already exists; preserve and inspect")
    os.umask(0o077)
    with Server(path, Handler) as server:
        server.serve_forever()
