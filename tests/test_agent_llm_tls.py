"""Exercise cancellation through real local TLS; certificates exist only in tmp_path."""

import json
import ssl
import subprocess
import threading
import time
import traceback
from concurrent.futures import Future, ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import Mock

import httpx
import pytest

from search.agent import llm
from search.agent.contracts import LLMError

SECRET = "synthetic-tls-secret"
REQUEST = {"system": "Return JSON", "user": "synthetic shopping query", "schema": {}}


@pytest.fixture
def tls_gateway(tmp_path, monkeypatch):
    cert, key = tmp_path / "cert.pem", tmp_path / "key.pem"
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
            "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
            "-keyout", str(key), "-out", str(cert),
        ],
        check=True, capture_output=True, timeout=10,
    )
    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_context.load_cert_chain(cert, key)
    client_context = ssl.create_default_context(cafile=str(cert))
    class TrustedClient(httpx.Client):
        def __init__(self, **kwargs):
            super().__init__(verify=client_context, **kwargs)

    monkeypatch.setattr(llm.httpx, "Client", TrustedClient)
    headers_sent, disconnected, stop = (threading.Event() for _ in range(3))
    workers, tls_sockets = [], []
    original_trace = llm._RequestIO.trace

    def trace(io, event, info):
        original_trace(io, event, info)
        if event == "connection.start_tls.complete":
            tls_sockets.append(io.sock)
            workers.append(threading.current_thread())

    monkeypatch.setattr(llm._RequestIO, "trace", trace)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            body = json.dumps({"choices": [{"message": {"content": '{"ok": true}'}}]}).encode()
            self.send_response(200)
            length = len(body) if "/healthy/" in self.path else 99999
            self.send_header("Content-Length", str(length))
            self.end_headers()
            self.wfile.flush()
            if "/healthy/" in self.path:
                self.wfile.write(body)
                return
            headers_sent.set()
            try:
                if "/drip/" in self.path:
                    # Keep each read within its socket timeout: only the absolute
                    # caller deadline and TLS socket shutdown can release this worker.
                    while not stop.wait(0.03):
                        self.wfile.write(b" ")
                        self.wfile.flush()
                else:
                    self.connection.settimeout(0.05)
                    while not stop.is_set():
                        try:
                            if not self.connection.recv(1):
                                disconnected.set()
                                return
                        except TimeoutError:
                            continue
            except OSError:
                disconnected.set()

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = False
    server.socket = server_context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
    thread.start()

    def provider(endpoint):
        return llm.OpenAICompatibleProvider(
            f"https://127.0.0.1:{server.server_port}/{endpoint}", "synthetic", SECRET
        )

    try:
        yield provider, headers_sent, disconnected, workers, tls_sockets
    finally:
        stop.set()
        server.shutdown()
        server.server_close()
        thread.join(timeout=1)
        assert not thread.is_alive()
        for worker in workers:
            worker.join(timeout=1)
            assert not worker.is_alive()


@pytest.mark.parametrize("endpoint", ["stall", "drip"])
def test_https_deadline_releases_worker_while_healthy_call_completes(tls_gateway, endpoint):
    provider, headers_sent, disconnected, workers, tls_sockets = tls_gateway
    with ThreadPoolExecutor(max_workers=1) as pool:
        started = time.monotonic()
        pending = pool.submit(provider(endpoint).complete_json, **REQUEST, timeout_s=1)
        assert headers_sent.wait(0.8)
        result = provider("healthy").complete_json(**REQUEST, timeout_s=1)
        assert result.data == {"ok": True}
        assert not pending.done()  # The healthy request actually overlaps the stalled one.
        with pytest.raises(LLMError, match="^LLM request timed out$") as caught:
            pending.result(timeout=2)
        assert time.monotonic() - started < 2
        assert SECRET not in "".join(traceback.format_exception(caught.value))
        assert disconnected.wait(0.4)
        assert len(tls_sockets) == 2
        assert all(isinstance(sock, ssl.SSLSocket) for sock in tls_sockets)
        for worker in workers:
            worker.join(timeout=0.3)
            assert not worker.is_alive()
        assert all(sock.fileno() == -1 for sock in tls_sockets)


def test_keyboard_interrupt_cancels_inflight_tls_request(tls_gateway, monkeypatch):
    provider, headers_sent, disconnected, workers, _ = tls_gateway

    class InterruptedFuture(Future):
        def result(self, timeout=None):
            assert headers_sent.wait(1)
            raise KeyboardInterrupt

    monkeypatch.setattr(llm, "Future", InterruptedFuture)
    started = time.monotonic()
    with pytest.raises(KeyboardInterrupt):
        provider("stall").complete_json(**REQUEST, timeout_s=3)
    assert disconnected.wait(0.4)
    assert len(workers) == 1
    workers[0].join(timeout=0.3)
    assert not workers[0].is_alive()
    assert time.monotonic() - started < 2  # Before the unexpired three-second deadline.


def test_cancel_after_finish_never_touches_closed_socket():
    assert llm._CONNECT_SLOTS.acquire(timeout=1)
    io = llm._RequestIO(time.monotonic() + 1)
    sock = Mock()
    io.sock = sock
    io.finish()
    sock.fileno.return_value = -1
    io.cancel()
    sock.shutdown.assert_not_called()
    sock.fileno.assert_not_called()


def test_cancel_ignores_socket_already_closed_by_transport():
    assert llm._CONNECT_SLOTS.acquire(timeout=1)
    io = llm._RequestIO(time.monotonic() + 1)
    sock = Mock()
    sock.fileno.return_value = -1
    io.sock = sock
    try:
        io.cancel()
        sock.shutdown.assert_not_called()
    finally:
        io.finish()


def test_socket_is_detached_before_client_closes(tls_gateway, monkeypatch):
    provider, _, _, _, _ = tls_gateway
    original_trace = llm._RequestIO.trace
    original_exit = httpx.Client.__exit__
    connections = []

    def trace(io, event, info):
        original_trace(io, event, info)
        if event == "connection.start_tls.complete":
            connections.append(io)

    def exit_client(client, *args):
        assert len(connections) == 1
        io = connections[0]
        assert io.sock is None
        io.cancel()  # Simulate cancellation racing with pool teardown.
        return original_exit(client, *args)

    monkeypatch.setattr(llm._RequestIO, "trace", trace)
    monkeypatch.setattr(httpx.Client, "__exit__", exit_client)
    assert provider("healthy").complete_json(**REQUEST, timeout_s=1).data == {"ok": True}
