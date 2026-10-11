import importlib.util
from pathlib import Path
import socket
import threading
import tempfile

import pytest

spec = importlib.util.spec_from_file_location(
    "proxy", Path(__file__).parents[2] / "scripts/ci/linux_public_proxy.py"
)
proxy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proxy)


@pytest.mark.parametrize(
    "host", ["127.0.0.1", "192.168.10.20", "100.86.85.49", "169.254.169.254", "10.0.2.2"]
)
def test_numeric_nonpublic_destinations_denied(host):
    with pytest.raises(ValueError):
        proxy.resolve_public(host, 443)


def test_mixed_public_private_dns_denied(monkeypatch):
    monkeypatch.setattr(
        proxy.socket,
        "getaddrinfo",
        lambda *args: [(2, 1, 6, "", ("1.1.1.1", 443)), (2, 1, 6, "", ("192.168.10.20", 443))],
    )
    with pytest.raises(ValueError):
        proxy.resolve_public("rebind.example", 443)


def test_public_resolution_connects_numeric_answer(monkeypatch):
    monkeypatch.setattr(
        proxy.socket, "getaddrinfo", lambda *args: [(2, 1, 6, "", ("1.1.1.1", 443))]
    )
    assert proxy.resolve_public("public.example", 443) == [("1.1.1.1", 443)]


@pytest.mark.parametrize("host,port", [("1.1.1.1", 22), ("bad/path", 443), ("user@host", 443)])
def test_ports_and_malformed_names_denied(host, port):
    with pytest.raises(ValueError):
        proxy.resolve_public(host, port)


def test_actual_unix_proxy_rejects_private_connect():
    with tempfile.TemporaryDirectory(prefix="oxp-", dir="/tmp") as directory:
        exercise_proxy(str(Path(directory) / "proxy.sock"))


def exercise_proxy(path):
    with proxy.Server(path, proxy.Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(3)
                client.connect(path)
                client.sendall(b"CONNECT 127.0.0.1:443 HTTP/1.1\r\n\r\n")
                assert client.recv(1024).startswith(b"HTTP/1.1 403 Forbidden")
        finally:
            server.shutdown()
            thread.join(timeout=3)
