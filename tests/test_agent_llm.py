"""All gateway traffic is synthetic and confined to a local HTTP server."""

import asyncio
import hashlib
import json
import re
import socket
import subprocess
import sys
import textwrap
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from search import project_path
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, LLMError, Provider, TaskRecord
from search.agent.llm import (
    _REQUEST_CAPACITY,
    FakeProvider,
    OpenAICompatibleProvider,
    ReplayProvider,
    cost_rub,
    get_provider,
)

SECRET = "synthetic-api-key-never-persist"
SCHEMA = TASK_RECORD_JSON_SCHEMA
REQUEST = {"system": "Parse the shopping request", "user": "офис для школы", "schema": SCHEMA}


def task_data():
    data = TaskRecord(query=REQUEST["user"], intent="task", search_queries=["офис"]).to_dict()
    for key in ("query", "source", "confidence"):
        del data[key]
    return data


def envelope(data=None):
    return {
        "choices": [
            {
                "message": {"content": json.dumps(task_data() if data is None else data)},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 123, "completion_tokens": 45},
    }


@pytest.fixture
def gateway():
    state = {"requests": [], "headers": [], "mode": "valid"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            state["requests"].append((self.path, self.headers["Authorization"], payload))
            state["headers"].append(sorted((k.lower(), v) for k, v in self.headers.items()))
            mode = state["mode"]
            time.sleep(state.get("response_delay", 0))
            if mode == "delay":
                time.sleep(5)
            if mode == "fallback" and payload["response_format"]["type"] == "json_schema":
                status, body = 400, {"error": "response_format json_schema unsupported"}
            elif mode == "500":
                status, body = 500, {"error": SECRET}
            elif mode == "400":
                status, body = 400, {"error": "invalid model " + SECRET}
            else:
                status, body = 200, state.get("body", envelope())
                if mode == "invalid":
                    body = envelope({"intent": SECRET})
                elif mode == "echo":
                    data = task_data()
                    data["family"] = SECRET
                    body = envelope(data)
                elif mode == "truncated":
                    body["choices"][0]["finish_reason"] = "length"
                elif mode == "usage":
                    body["usage"]["prompt_tokens"] = -1
            encoded = (SECRET if mode == "text" else json.dumps(body)).encode()
            try:
                self.send_response(status)
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)
            except (BrokenPipeError, ConnectionResetError):
                pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
    thread.start()
    state["url"] = f"http://127.0.0.1:{server.server_port}/v1"
    yield state
    server.shutdown()
    server.server_close()
    thread.join()


def live(gateway, **kwargs):
    return OpenAICompatibleProvider(gateway["url"], "synthetic-model", SECRET, **kwargs)


@pytest.fixture
def deadline_gateway():
    """Controllable chunked gateway; stop and join every handler on teardown."""
    stop = threading.Event()
    state = {
        "requests": [], "lock": threading.Condition(), "stop": stop,
        "resume": threading.Event(),
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            spec = json.loads(payload["messages"][1]["content"])
            disconnected = threading.Event()
            with state["lock"]:
                state["requests"].append(disconnected)
                state["lock"].notify_all()
            try:
                if stop.wait(spec.get("delay", 0)):
                    return
                if spec.get("hold"):
                    state["resume"].wait(spec.get("hold_timeout", 3))
                if "header_cadence" in spec:
                    self.wfile.write(b"HTTP/1.0 200 OK\r\n")
                    until = time.monotonic() + 3
                    while time.monotonic() < until and not stop.is_set():
                        self.wfile.write(b"X-Heartbeat: synthetic\r\n")
                        self.wfile.flush()
                        stop.wait(spec["header_cadence"])
                self.send_response(200)
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                if "cadence" in spec:
                    until = time.monotonic() + spec.get("stream_duration", 3)
                    while time.monotonic() < until and not stop.is_set():
                        self.wfile.write(b"1\r\n \r\n")
                        self.wfile.flush()
                        stop.wait(spec["cadence"])
                encoded = json.dumps(envelope()).encode()
                self.wfile.write(
                    f"{len(encoded):x}\r\n".encode() + encoded + b"\r\n0\r\n\r\n"
                )
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                disconnected.set()

    class Server(ThreadingHTTPServer):
        # Admit the test's simultaneous local connections without listen-backlog delays.
        request_queue_size = 64
        daemon_threads = False

    server = Server(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
    thread.start()
    state["url"] = f"http://127.0.0.1:{server.server_port}/v1"
    try:
        yield state
    finally:
        stop.set()
        state["resume"].set()
        server.shutdown()
        server.server_close()
        thread.join()


def deadline_call(provider, spec, timeout, inside_async):
    request = {**REQUEST, "user": json.dumps(spec)}

    async def caller():
        return provider.complete_json(**request, timeout_s=timeout)

    return asyncio.run(caller()) if inside_async else provider.complete_json(
        **request, timeout_s=timeout
    )


@pytest.mark.parametrize("inside_async", [False, True])
@pytest.mark.parametrize("spec", [{"cadence": 0.02}, {"cadence": 0.07}, {"header_cadence": 0.04}])
def test_dripping_body_releases_connection_at_absolute_deadline(
    warmed_deadline_gateway, spec, inside_async
):
    # Exercise streaming cancellation after first-client imports/setup, as in
    # the full-budget probe; a cold start can exhaust 300 ms before connecting.
    deadline_gateway = warmed_deadline_gateway
    provider = live(deadline_gateway)
    baseline = set(threading.enumerate())
    started = time.monotonic()
    with pytest.raises(LLMError, match="timed out") as caught:
        deadline_call(provider, spec, 0.3, inside_async)
    assert time.monotonic() - started < 0.5
    assert SECRET not in "".join(traceback.format_exception(caught.value))
    (disconnected,) = deadline_gateway["requests"]
    # Observe peer closure well before the 3-second body ends.
    assert disconnected.wait(0.4)
    workers = [
        t for t in set(threading.enumerate()) - baseline if t.name == "search-llm-request"
    ]
    for worker in workers:
        worker.join(timeout=0.3)
        assert not worker.is_alive()
    started = time.monotonic()
    result = deadline_call(provider, {"delay": 0.02}, 0.3, inside_async)
    assert result.data == task_data() and time.monotonic() - started < 0.3


@pytest.mark.parametrize("inside_async", [False, True])
@pytest.mark.parametrize("count,delay,timeout", [(8, 0.6, 1), (12, 0.15, 0.8)])
def test_healthy_concurrent_completions(deadline_gateway, count, delay, timeout, inside_async):
    start = threading.Barrier(count)

    def call(_):
        provider = live(deadline_gateway)
        start.wait(timeout=3)
        began = time.monotonic()
        result = deadline_call(provider, {"delay": delay}, timeout, inside_async)
        assert time.monotonic() - began < timeout
        assert result.data == task_data()
        assert (result.prompt_tokens, result.completion_tokens) == (123, 45)

    with ThreadPoolExecutor(max_workers=count) as pool:
        list(pool.map(call, range(count)))
    assert len(deadline_gateway["requests"]) == count


@pytest.mark.parametrize("inside_async", [False, True])
def test_http_capacity_overload_is_bounded_and_recovers(deadline_gateway, inside_async):
    # Fill the documented process budget with connected work, not a fake semaphore.
    provider = live(deadline_gateway)
    with ThreadPoolExecutor(max_workers=_REQUEST_CAPACITY) as pool:
        pending = [
            pool.submit(deadline_call, provider, {"hold": True}, 3, inside_async)
            for _ in range(_REQUEST_CAPACITY)
        ]
        try:
            with deadline_gateway["lock"]:
                assert deadline_gateway["lock"].wait_for(
                    lambda: len(deadline_gateway["requests"]) == _REQUEST_CAPACITY, timeout=2
                )
            active = {t for t in threading.enumerate() if t.name == "search-llm-request"}
            assert len(active) == _REQUEST_CAPACITY and all(t.daemon for t in active)
            for _ in range(3):
                started = time.monotonic()
                with pytest.raises(LLMError, match="timed out") as caught:
                    deadline_call(provider, {"query": SECRET + REQUEST["user"]}, 0.08, inside_async)
                assert time.monotonic() - started < 0.3
                rendered = "".join(traceback.format_exception(caught.value))
                assert SECRET not in rendered and REQUEST["user"] not in rendered
                current = {t for t in threading.enumerate() if t.name == "search-llm-request"}
                assert current == active
                assert len(deadline_gateway["requests"]) == _REQUEST_CAPACITY
        finally:
            deadline_gateway["resume"].set()
        assert all(future.result().data == task_data() for future in pending)
    assert deadline_call(provider, {}, 0.3, inside_async).data == task_data()


@pytest.fixture
def warmed_deadline_gateway(deadline_gateway):
    # Exclude first-client imports and connection setup from the cancellation probe.
    assert deadline_call(live(deadline_gateway, timeout_s=10), {}, 10, False).data == task_data()
    with deadline_gateway["lock"]:
        deadline_gateway["requests"].clear()
    return deadline_gateway


@pytest.mark.parametrize("inside_async", [False, True])
def test_overdue_streams_release_the_whole_http_budget(warmed_deadline_gateway, inside_async):
    """Loaded-run validation (2026-11-27): 20/20 runs passed, 108 tests each.

    Method: keep 12 Python subprocesses executing ``while True: pass`` alive
    throughout a 20-iteration loop of ``uv run --offline --no-sync pytest -q
    -n 0 tests/test_agent_llm.py tests/test_check_parallelism.py``; terminate
    and join the load processes in finally. Both async modes ran each time.
    No retries, skips or live provider traffic were used.

    Use a warm gateway and a 3 s deadline (10x the former connection allowance).
    Streams run for 30 s unless cancelled, so timeout and peer closure remain
    mandatory. A held second wave proves all 16 slots can be occupied again.
    """
    gateway = warmed_deadline_gateway
    start = threading.Barrier(_REQUEST_CAPACITY)

    def call(_):
        start.wait(timeout=30)
        with pytest.raises(LLMError, match="timed out"):
            deadline_call(
                live(gateway), {"cadence": 0.025, "stream_duration": 30}, 3, inside_async
            )

    with ThreadPoolExecutor(max_workers=_REQUEST_CAPACITY) as pool:
        list(pool.map(call, range(_REQUEST_CAPACITY)))
    assert len(gateway["requests"]) == _REQUEST_CAPACITY
    for disconnected in gateway["requests"]:
        assert disconnected.wait(10), "overdue stream was not closed"

    # Keep every new connection open until the entire budget has been reused.
    with ThreadPoolExecutor(max_workers=_REQUEST_CAPACITY) as pool:
        pending = [
            pool.submit(
                deadline_call, live(gateway, timeout_s=30),
                {"hold": True, "hold_timeout": 30}, 30, inside_async,
            )
            for _ in range(_REQUEST_CAPACITY)
        ]
        try:
            with gateway["lock"]:
                assert gateway["lock"].wait_for(
                    lambda: len(gateway["requests"]) == 2 * _REQUEST_CAPACITY, timeout=20
                ), "the whole HTTP budget was not released"
        finally:
            gateway["resume"].set()
        assert all(future.result().data == task_data() for future in pending)


def test_record_and_offline_replay(gateway, tmp_path):
    provider = live(gateway)
    assert isinstance(provider, Provider)
    recording = ReplayProvider(tmp_path, provider, record=True)
    result = recording.complete_json(**REQUEST, timeout_s=1)
    assert result.data == task_data()
    assert (result.prompt_tokens, result.completion_tokens) == (123, 45)
    assert result.model == "synthetic-model" and not result.cached
    assert 0 < result.latency_ms < 1500
    path, authorization, payload = gateway["requests"][0]
    assert path == "/v1/chat/completions" and authorization == "Bearer " + SECRET
    assert [m["role"] for m in payload["messages"]] == ["system", "user"]
    assert payload["messages"][1]["content"] == REQUEST["user"]
    assert payload["response_format"]["json_schema"]["schema"] == SCHEMA
    files = list(tmp_path.glob("*.json"))
    assert len(files) == 1
    canonical = json.dumps(REQUEST, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    assert files[0].stem == hashlib.sha256(canonical.encode()).hexdigest()
    assert SECRET not in files[0].read_text()
    assert json.loads(files[0].read_text())["request"] == REQUEST
    gateway["requests"].clear()
    cached = ReplayProvider(tmp_path).complete_json(**REQUEST, timeout_s=1)
    assert cached.cached and cached.data == result.data
    assert cached.prompt_tokens == result.prompt_tokens
    assert gateway["requests"] == []
    assert cost_rub(result, 2, 4) == pytest.approx(0.426)
    assert cost_rub(cached, 2, 4) == 0


@pytest.mark.parametrize(
    "mode", ["500", "400", "delay", "text", "invalid", "echo", "truncated", "usage"]
)
def test_errors_are_bounded_and_secret_free(gateway, tmp_path, mode):
    gateway["mode"] = mode
    provider = ReplayProvider(tmp_path, live(gateway), record=True)
    started = time.monotonic()
    with pytest.raises(LLMError) as caught:
        provider.complete_json(**REQUEST, timeout_s=0.5)
    assert time.monotonic() - started < 1.0
    assert SECRET not in str(caught.value)
    assert not list(tmp_path.iterdir())


def test_format_fallback(gateway):
    gateway["mode"] = "fallback"
    assert live(gateway).complete_json(**REQUEST, timeout_s=1).data == task_data()
    assert len(gateway["requests"]) == 2
    payload = gateway["requests"][1][2]
    assert payload["response_format"] == {"type": "json_object"}
    assert (
        json.dumps(SCHEMA, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        in (payload["messages"][0]["content"])
    )


def test_synchronous_protocol_inside_async_loop(gateway):
    async def caller():
        return live(gateway).complete_json(**REQUEST, timeout_s=1)

    assert asyncio.run(caller()).data == task_data()


def test_fake_and_arbitrary_contract_schema(tmp_path):
    fake = FakeProvider({REQUEST["user"]: task_data()})
    assert isinstance(fake, Provider)
    result = fake.complete_json(**REQUEST, timeout_s=1)
    result.data["search_queries"].clear()
    assert fake.complete_json(**REQUEST, timeout_s=1).data["search_queries"] == ["офис"]
    callback = FakeProvider(lambda **kwargs: {"answer": kwargs["user"]})
    schema = {
        "type": "object",
        "properties": {"answer": {"type": "string"}},
        "required": ["answer"],
        "additionalProperties": False,
    }
    assert callback.complete_json(system="", user="мдаемон", schema=schema).data == {
        "answer": "мдаемон"
    }
    with pytest.raises(LLMError):
        FakeProvider({}).complete_json(**REQUEST)
    with pytest.raises(LLMError):
        FakeProvider({REQUEST["user"]: {}}).complete_json(**REQUEST)
    with pytest.raises(LLMError):
        ReplayProvider(tmp_path).complete_json(**REQUEST)


def test_replay_key_changes_and_corruption(tmp_path):
    provider = ReplayProvider(tmp_path, FakeProvider({REQUEST["user"]: task_data()}), True)
    provider.complete_json(**REQUEST)
    # Canonicalization ignores insertion order, but every request field affects identity.
    reordered = dict(reversed(list(SCHEMA.items())))
    assert ReplayProvider(tmp_path).complete_json(**{**REQUEST, "schema": reordered}).cached
    for field, value in (("system", "another"), ("user", "школа"), ("schema", {})):
        with pytest.raises(LLMError):
            ReplayProvider(tmp_path).complete_json(**{**REQUEST, field: value})
    path = next(tmp_path.glob("*.json"))
    stored = json.loads(path.read_text())
    stored["response"]["data"]["intent"] = "invalid"
    path.write_text(json.dumps(stored))
    with pytest.raises(LLMError):
        ReplayProvider(tmp_path).complete_json(**REQUEST)
    path.write_text("not json")
    with pytest.raises(LLMError):
        ReplayProvider(tmp_path).complete_json(**REQUEST)


def test_request_secret_is_never_recorded(gateway, tmp_path):
    provider = ReplayProvider(tmp_path, live(gateway), True)
    with pytest.raises(LLMError):
        provider.complete_json(**{**REQUEST, "user": SECRET})
    assert list(tmp_path.iterdir()) == []


def test_factory_is_opt_in_and_offline(monkeypatch, tmp_path):
    def forbidden(*args, **kwargs):
        raise AssertionError("factory must not construct an HTTP client")

    monkeypatch.setattr("httpx.AsyncClient", forbidden)
    monkeypatch.setattr("httpx.Client", forbidden)
    assert get_provider({}) is None
    assert get_provider({"SEARCH_LLM_PROVIDER": "none", "SEARCH_LLM_TIMEOUT_S": "oops"}) is None
    env = {
        "SEARCH_LLM_PROVIDER": "openai",
        "SEARCH_LLM_URL": "http://localhost/v1/",
        "SEARCH_LLM_MODEL": "synthetic-model",
        "SEARCH_LLM_API_KEY": SECRET,
        "SEARCH_LLM_TIMEOUT_S": "0.5",
        "SEARCH_LLM_PRICE_IN_RUB_PER_1K": "2",
        "SEARCH_LLM_PRICE_OUT_RUB_PER_1K": "4",
    }
    provider = get_provider(env)
    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.timeout_s == 0.5 and provider.price_in_rub_per_1k == 2
    wrapped = get_provider({**env, "SEARCH_LLM_REPLAY_DIR": str(tmp_path)})
    assert isinstance(wrapped, ReplayProvider) and not wrapped.record
    assert isinstance(wrapped.inner, OpenAICompatibleProvider)
    recording = get_provider({**env, "SEARCH_LLM_RECORD": "1"})
    assert isinstance(recording, ReplayProvider) and recording.record
    offline = get_provider(
        {"SEARCH_LLM_PROVIDER": "replay", "SEARCH_LLM_REPLAY_DIR": str(tmp_path)}
    )
    assert isinstance(offline, ReplayProvider) and offline.inner is None
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "setting,value",
    [
        ("SEARCH_LLM_PROVIDER", "other"),
        ("SEARCH_LLM_TIMEOUT_S", "nan"),
        ("SEARCH_LLM_TIMEOUT_S", "0"),
        ("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "-1"),
        ("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", SECRET),
        ("SEARCH_LLM_MODEL", ""),
    ],
)
def test_configuration_errors_do_not_leak(setting, value):
    env = {
        "SEARCH_LLM_PROVIDER": "openai",
        "SEARCH_LLM_URL": "http://localhost/v1",
        "SEARCH_LLM_MODEL": "synthetic",
        "SEARCH_LLM_API_KEY": SECRET,
        setting: value,
    }
    with pytest.raises(LLMError) as caught:
        get_provider(env)
    assert SECRET not in str(caught.value)


@pytest.mark.parametrize("inside_async", [False, True])
def test_stalled_dns_obeys_public_deadline(monkeypatch, inside_async):
    workers = []

    def stalled(*args, **kwargs):
        workers.append(threading.current_thread())
        time.sleep(3)
        raise OSError(SECRET + REQUEST["user"])

    monkeypatch.setattr(socket, "getaddrinfo", stalled)
    provider = OpenAICompatibleProvider("http://synthetic.invalid/v1", "synthetic", SECRET)

    async def caller():
        return provider.complete_json(**REQUEST, timeout_s=0.5)

    started = time.monotonic()
    try:
        with pytest.raises(LLMError) as caught:
            if inside_async:
                asyncio.run(caller())
            else:
                provider.complete_json(**REQUEST, timeout_s=0.5)
        assert time.monotonic() - started < 1
        rendered = "".join(traceback.format_exception(caught.value))
        assert SECRET not in rendered and REQUEST["user"] not in rendered
    finally:
        for worker in workers:
            worker.join(timeout=4)


def test_repeated_dns_timeouts_have_bounded_workers_and_recover(monkeypatch, gateway, tmp_path):
    original = socket.getaddrinfo
    release = threading.Event()
    workers = set()
    lock = threading.Lock()

    def stalled(*args, **kwargs):
        with lock:
            workers.add(threading.current_thread())
        release.wait(3)
        raise OSError(SECRET + REQUEST["user"])

    monkeypatch.setattr(socket, "getaddrinfo", stalled)
    baseline = set(threading.enumerate())
    try:
        for _ in range(12):
            # Capacity must be shared across instances, including replay wrappers.
            inner = OpenAICompatibleProvider("http://synthetic.invalid/v1", "synthetic", SECRET)
            provider = ReplayProvider(tmp_path, inner, record=True)
            started = time.monotonic()
            with pytest.raises(LLMError) as caught:
                provider.complete_json(**REQUEST, timeout_s=0.05)
            assert time.monotonic() - started < 1
            rendered = "".join(traceback.format_exception(caught.value))
            assert SECRET not in rendered and REQUEST["user"] not in rendered
        assert 1 <= len(workers) <= 4
        assert all(worker.daemon for worker in workers)
        assert len(set(threading.enumerate()) - baseline) <= 4
        assert list(tmp_path.iterdir()) == []
    finally:
        release.set()
        for worker in list(workers):
            worker.join(timeout=1)
    monkeypatch.setattr(socket, "getaddrinfo", original)
    assert live(gateway).complete_json(**REQUEST, timeout_s=1).data == task_data()


def test_stalled_dns_does_not_delay_process_exit():
    code = textwrap.dedent('''
        import socket
        import time
        from search.agent.contracts import LLMError
        from search.agent.llm import OpenAICompatibleProvider

        def stalled(*args, **kwargs):
            time.sleep(3)
            raise OSError("synthetic resolver failure")

        socket.getaddrinfo = stalled
        provider = OpenAICompatibleProvider("http://synthetic.invalid/v1", "test", "test-key")
        started = time.monotonic()
        try:
            provider.complete_json(system="", user="", schema={}, timeout_s=0.5)
        except LLMError:
            assert time.monotonic() - started < 1
        else:
            raise AssertionError("expected a timeout")
        print("bounded timeout and exit")
    ''')
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=2, check=True
    )
    assert result.stdout.strip() == "bounded timeout and exit"
    assert result.stderr == ""


@pytest.mark.parametrize("configured,caller", [(3, 0.5), (0.5, 2)])
def test_format_negotiation_shares_the_deadline(gateway, configured, caller):
    gateway.update(mode="fallback", response_delay=0.3)
    started = time.monotonic()
    with pytest.raises(LLMError, match="timed out"):
        live(gateway, timeout_s=configured).complete_json(**REQUEST, timeout_s=caller)
    assert time.monotonic() - started < 0.9
    assert len(gateway["requests"]) == 2


@pytest.mark.parametrize("usage", ["absent", None, {"total_tokens": 17}, {"completion_tokens": 9}])
@pytest.mark.parametrize("fence", [None, "json", ""])
def test_optional_usage_and_single_fence(gateway, usage, fence):
    body = envelope()
    if usage == "absent":
        del body["usage"]
    else:
        body["usage"] = usage
    if fence is not None:
        content = body["choices"][0]["message"]["content"]
        body["choices"][0]["message"]["content"] = f" \n```{fence}\r\n{content}\r\n```\t"
    gateway["body"] = body
    result = live(gateway).complete_json(**REQUEST, timeout_s=1)
    assert result.data == task_data()
    assert result.prompt_tokens == 0
    assert result.completion_tokens == (9 if usage == {"completion_tokens": 9} else 0)


@pytest.mark.parametrize(
    "content",
    [
        "Here is the object: {data}",
        "{data}\n{data}",
        "```json\n{data}\n```\nExplanation",
        "Intro\n```json\n{data}\n```",
        "```json\n{data}\n```\n```json\n{data}\n```",
        "```json\n{data}\n{data}\n```",
        "```python\n{data}\n```",
        "```json\n{data}",
        "```json\n[]\n```",
        "```json\n{{\"intent\": \"unknown\"}}\n```",
    ],
)
def test_fence_does_not_relax_json_or_schema(gateway, content):
    body = envelope()
    body["usage"] = None
    body["choices"][0]["message"]["content"] = content.format(data=json.dumps(task_data()))
    gateway["body"] = body
    with pytest.raises(LLMError):
        live(gateway).complete_json(**REQUEST, timeout_s=1)


@pytest.mark.parametrize(
    "usage", [[], "invalid", 0, {"prompt_tokens": None}, {"completion_tokens": True}]
)
def test_invalid_usage_stays_invalid(gateway, usage):
    body = envelope()
    body["usage"] = usage
    gateway["body"] = body
    with pytest.raises(LLMError):
        live(gateway).complete_json(**REQUEST, timeout_s=1)


@pytest.mark.parametrize("setting", ["", " \t\n", "none", " NONE ", "\tNoNe\n"])
def test_disabled_provider_normalization_is_offline(monkeypatch, setting):
    def forbidden(*args, **kwargs):
        raise AssertionError("disabled provider must stay offline")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr("httpx.Client", forbidden)
    assert get_provider({"SEARCH_LLM_PROVIDER": setting, "SEARCH_LLM_TIMEOUT_S": SECRET}) is None


def test_unknown_provider_is_safe():
    with pytest.raises(LLMError) as caught:
        get_provider({"SEARCH_LLM_PROVIDER": " " + SECRET + " "})
    assert SECRET not in str(caught.value)


def test_concurrent_recording_is_atomic_and_replayable(gateway, tmp_path):
    body = envelope()
    body["usage"] = None
    content = body["choices"][0]["message"]["content"]
    body["choices"][0]["message"]["content"] = f"```json\n{content}\n```"
    gateway["body"] = body
    provider = ReplayProvider(tmp_path, live(gateway), record=True)
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda _: provider.complete_json(**REQUEST), range(8)))
    assert all(result.data == task_data() for result in results)
    assert len(list(tmp_path.iterdir())) == 1
    replay = ReplayProvider(tmp_path).complete_json(**REQUEST)
    assert replay.cached and replay.data == task_data()
    assert replay.prompt_tokens == replay.completion_tokens == 0


FOLDER = "b1gsyntheticfolder01"
ALTERNATE_PROJECT = "proj_alt-2.test"


def openai_env(gateway, **settings):
    return {
        "SEARCH_LLM_PROVIDER": "openai",
        "SEARCH_LLM_URL": gateway["url"],
        "SEARCH_LLM_MODEL": "synthetic-model",
        "SEARCH_LLM_API_KEY": SECRET,
        **settings,
    }


def project_headers(gateway):
    return [[v for k, v in headers if k == "openai-project"] for headers in gateway["headers"]]


@pytest.mark.parametrize("project", [FOLDER, ALTERNATE_PROJECT])
@pytest.mark.parametrize("mode", ["valid", "fallback"])
def test_configured_project_header_reaches_gateway(gateway, project, mode):
    gateway["mode"] = mode
    provider = get_provider(openai_env(gateway, SEARCH_LLM_PROJECT=project))
    assert isinstance(provider, OpenAICompatibleProvider) and provider.project == project
    result = provider.complete_json(**REQUEST, timeout_s=1)
    assert result.data == task_data() and not result.cached
    # Format negotiation keeps the same authorization and exactly one project header.
    assert len(gateway["requests"]) == (2 if mode == "fallback" else 1)
    assert project_headers(gateway) == [[project]] * len(gateway["requests"])
    assert all(auth == "Bearer " + SECRET for _, auth, _ in gateway["requests"])


def test_omitted_project_preserves_existing_request(gateway):
    live(gateway).complete_json(**REQUEST, timeout_s=1)
    for env in (openai_env(gateway), openai_env(gateway, SEARCH_LLM_PROJECT="")):
        provider = get_provider(env)
        assert provider.project is None
        provider.complete_json(**REQUEST, timeout_s=1)
    get_provider(openai_env(gateway, SEARCH_LLM_PROJECT=FOLDER)).complete_json(
        **REQUEST, timeout_s=1
    )
    baseline, unset, empty, configured = gateway["headers"]
    assert unset == baseline and empty == baseline
    assert all(name != "openai-project" for name, _ in baseline)
    assert sorted(baseline + [("openai-project", FOLDER)]) == configured
    payloads = [payload for _, _, payload in gateway["requests"]]
    assert all(payload == payloads[0] for payload in payloads)


@pytest.mark.parametrize(
    "project",
    [
        " ",
        " " + FOLDER,
        FOLDER + "\n",
        "b1g folder",
        FOLDER + "\r\nX-Injected: 1",
        FOLDER + "\x00",
        "папка-каталог",
        "-" + FOLDER,
        "a" * 129,
        "folder,second",
        "folder:second",
        SECRET,
        "folder-" + SECRET,
        SECRET + "\r\nX-Injected: 1",
    ],
)
def test_malformed_project_is_rejected_before_any_request(monkeypatch, gateway, project):
    def forbidden(*args, **kwargs):
        raise AssertionError("malformed project must fail before networking")

    monkeypatch.setattr("httpx.Client", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    attempts = [
        lambda: OpenAICompatibleProvider(gateway["url"], "synthetic", SECRET, project=project),
        lambda: get_provider(openai_env(gateway, SEARCH_LLM_PROJECT=project)),
        lambda: get_provider(
            openai_env(gateway, SEARCH_LLM_PROJECT=project, SEARCH_LLM_RECORD="1")
        ),
    ]
    for attempt in attempts:
        with pytest.raises(LLMError, match="Invalid LLM project") as caught:
            attempt()
        rendered = "".join(traceback.format_exception(caught.value))
        assert SECRET not in rendered and "X-Injected" not in rendered
        if len(project.strip()) > 3:
            assert project.strip() not in rendered
    assert gateway["requests"] == []


@pytest.mark.parametrize("project", ["", None, 17, [FOLDER]])
def test_explicit_constructor_project_must_be_an_identifier(project):
    if project is None:
        assert OpenAICompatibleProvider("http://localhost/v1", "m", SECRET).project is None
        return
    with pytest.raises(LLMError, match="Invalid LLM project"):
        OpenAICompatibleProvider("http://localhost/v1", "m", SECRET, project=project)


def test_project_is_not_recorded_and_replay_only_stays_offline(monkeypatch, gateway, tmp_path):
    recording = get_provider(
        openai_env(
            gateway,
            SEARCH_LLM_PROJECT=FOLDER,
            SEARCH_LLM_REPLAY_DIR=str(tmp_path),
            SEARCH_LLM_RECORD="1",
        )
    )
    assert isinstance(recording, ReplayProvider) and recording.inner.project == FOLDER
    recorded = recording.complete_json(**REQUEST, timeout_s=1)
    assert project_headers(gateway) == [[FOLDER]]
    (path,) = tmp_path.iterdir()
    assert FOLDER not in path.read_text() and SECRET not in path.read_text()

    # Projects, like credentials, do not participate in the replay key.
    alternate = get_provider(
        openai_env(
            gateway, SEARCH_LLM_PROJECT=ALTERNATE_PROJECT, SEARCH_LLM_REPLAY_DIR=str(tmp_path)
        )
    )
    hit = alternate.complete_json(**REQUEST, timeout_s=1)
    assert hit.cached and hit.data == recorded.data
    assert len(gateway["requests"]) == 1

    def forbidden(*args, **kwargs):
        raise AssertionError("replay-only mode must not network")

    monkeypatch.setattr("httpx.Client", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    for project in (FOLDER, ALTERNATE_PROJECT, FOLDER + "\r\nX-Injected: 1"):
        assert get_provider({"SEARCH_LLM_PROVIDER": "none", "SEARCH_LLM_PROJECT": project}) is None
        offline = get_provider(
            {
                "SEARCH_LLM_PROVIDER": "replay",
                "SEARCH_LLM_REPLAY_DIR": str(tmp_path),
                "SEARCH_LLM_PROJECT": project,
            }
        )
        assert isinstance(offline, ReplayProvider) and offline.inner is None
        replayed = offline.complete_json(**REQUEST)
        assert replayed.cached and replayed.data == recorded.data
        with pytest.raises(LLMError, match="No recorded"):
            offline.complete_json(**{**REQUEST, "user": "другой запрос"})
    assert len(gateway["requests"]) == 1
    assert list(tmp_path.iterdir()) == [path]


DOC = project_path("docs/agent-llm.md").read_text(encoding="utf-8")


def doc_exports(section):
    body = DOC.split(f"\n## {section}\n", 1)[1].split("\n## ", 1)[0]
    blocks = re.findall(r"```bash\n(.*?)```", body, re.S)
    return [
        dict(re.fullmatch(r"export (\w+)=(.*)", line).groups() for line in block.splitlines())
        for block in blocks
    ]


def test_documented_settings_match_the_implementation():
    source = project_path("src/search/agent/llm.py").read_text(encoding="utf-8")
    documented = set(re.findall(r"SEARCH_LLM_[A-Z0-9_]+", DOC))
    assert documented == set(re.findall(r"SEARCH_LLM_[A-Z0-9_]+", source))
    assert "SEARCH_LLM_PROJECT" in documented
    # Example credentials and identifiers are placeholders, never values.
    for section in ("YandexGPT", "GigaChat through an OpenAI-compatible gateway"):
        for exports in doc_exports(section):
            for name, value in exports.items():
                if re.search("(KEY|CREDENTIALS|PROJECT)$", name):
                    assert re.fullmatch(r"'<[a-z-]+>'", value), name


def test_documented_yandex_example_uses_current_model_and_project(gateway):
    (exports,) = doc_exports("YandexGPT")
    assert exports["SEARCH_LLM_URL"] == "https://ai.api.cloud.yandex.net/v1"
    assert exports["SEARCH_LLM_MODEL"] == "'gpt://<folder-id>/yandexgpt-5.1'"
    assert exports["SEARCH_LLM_PROJECT"] == "'<folder-id>'"
    assert "yandexgpt-5-lite" not in "".join(exports.values())
    yandex = DOC.split("\n## YandexGPT\n", 1)[1].split("\n## ", 1)[0]
    assert "decommissioned\non 2026-11-15" in yandex
    assert "verified on 2026-11-27" in yandex and "No authenticated call was made" in yandex
    for page in (
        "concepts/generation/models.html",
        "release-notes/deprecations",
        "operations/generation/completions-structured.html",
        "api-ref/authentication",
    ):
        assert f"(https://aistudio.yandex.ru/docs/ru/ai-studio/{page})" in yandex or (
            f"(https://aistudio.yandex.ru/ru/docs/ai-studio/{page})" in yandex
        )

    # The documented example, with synthetic values, works against a local gateway.
    env = {name: value.strip("'") for name, value in exports.items()}
    env = {name: value.replace("<folder-id>", FOLDER) for name, value in env.items()}
    env.update(SEARCH_LLM_API_KEY=SECRET, SEARCH_LLM_URL=gateway["url"])
    del env["SEARCH_LLM_REPLAY_DIR"], env["SEARCH_LLM_RECORD"]
    provider = get_provider(env)
    assert provider.complete_json(**REQUEST, timeout_s=1).data == task_data()
    ((_, authorization, payload),) = gateway["requests"]
    assert authorization == "Bearer " + SECRET
    assert payload["model"] == f"gpt://{FOLDER}/yandexgpt-5.1"
    assert project_headers(gateway) == [[FOLDER]]
