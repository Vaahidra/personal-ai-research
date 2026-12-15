import json
from contextlib import asynccontextmanager

import anthropic
import httpx
import pytest

from app.core.config import get_settings
from app.main import create_app
from app.services import llm


class FakeStream:
    def __init__(
        self, chunks: list[str], stop_reason: str = "end_turn", error: Exception | None = None
    ):
        self._chunks = chunks
        self._stop_reason = stop_reason
        self._error = error

    @property
    def text_stream(self):
        async def gen():
            for c in self._chunks:
                yield c
            if self._error:
                raise self._error

        return gen()

    async def get_final_message(self):
        return type("Msg", (), {"stop_reason": self._stop_reason})()


class FakeClient:
    def __init__(self, stream: FakeStream, enter_error: Exception | None = None):
        self.calls: list[dict] = []
        self._stream = stream
        self._enter_error = enter_error
        self.beta = type("Beta", (), {"messages": self})()
        self.closed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info) -> None:
        self.closed = True

    @asynccontextmanager
    async def stream(self, **kwargs):
        self.calls.append(kwargs)
        if self._enter_error:
            raise self._enter_error
        yield self._stream


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-fake")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _install(monkeypatch: pytest.MonkeyPatch, fake: FakeClient) -> None:
    monkeypatch.setattr(llm, "get_client", lambda: fake)


def _parse(text: str) -> list[tuple[str, dict]]:
    out = []
    for block in text.strip().split("\n\n"):
        event, data = block.split("\n")
        out.append((event.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return out


BODY = {"messages": [{"role": "user", "content": "Bonjour"}]}


async def test_chat_streams_deltas_then_done(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeClient(FakeStream(["Bon", "jour"]))
    _install(monkeypatch, fake)
    response = await client.post("/api/chat", json=BODY)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert _parse(response.text) == [
        ("delta", {"text": "Bon"}),
        ("delta", {"text": "jour"}),
        ("done", {}),
    ]
    assert fake.closed
    call = fake.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["output_config"] == {"effort": "medium"}
    assert "thinking" not in call and "temperature" not in call
    assert call["messages"] == [{"role": "user", "content": "Bonjour"}]


async def test_chat_without_key_returns_503(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    get_settings.cache_clear()
    response = await client.post("/api/chat", json=BODY)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "http_503"


@pytest.mark.parametrize(
    "body",
    [
        {"messages": []},
        {"messages": [{"role": "system", "content": "x"}]},
        {"messages": [{"role": "user", "content": ""}]},
        {},
    ],
)
async def test_chat_validation_422(client: httpx.AsyncClient, body: dict) -> None:
    response = await client.post("/api/chat", json=body)
    assert response.status_code == 422


def _status_error(cls: type[anthropic.APIStatusError], status: int) -> anthropic.APIStatusError:
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls(
        "secret-detail sk-ant-leak", response=httpx.Response(status, request=request), body=None
    )


async def test_chat_api_error_is_translated(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    err = _status_error(anthropic.RateLimitError, 429)
    _install(monkeypatch, FakeClient(FakeStream(["a"], error=err)))
    response = await client.post("/api/chat", json=BODY)
    assert response.status_code == 200
    events = _parse(response.text)
    assert events[0] == ("delta", {"text": "a"})
    assert events[-1][0] == "error"
    assert events[-1][1]["code"] == "llm_rate_limited"
    assert "sk-ant" not in response.text and "secret-detail" not in response.text


async def test_chat_auth_error_on_open(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    err = _status_error(anthropic.AuthenticationError, 401)
    _install(monkeypatch, FakeClient(FakeStream([]), enter_error=err))
    events = _parse((await client.post("/api/chat", json=BODY)).text)
    assert events == [
        ("error", {"code": "llm_auth_error", "message": "Clé API Anthropic invalide ou refusée."})
    ]


async def test_chat_refusal(client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, FakeClient(FakeStream([], stop_reason="refusal")))
    events = _parse((await client.post("/api/chat", json=BODY)).text)
    assert events[-1][0] == "error"
    assert events[-1][1]["code"] == "llm_refusal"


async def test_chat_refusal_after_partial_text_keeps_deltas(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install(monkeypatch, FakeClient(FakeStream(["Je ne"], stop_reason="refusal")))
    events = _parse((await client.post("/api/chat", json=BODY)).text)
    assert [e[0] for e in events] == ["delta", "error"]
    assert events[-1][1]["code"] == "llm_refusal"


async def test_chat_unexpected_error_is_masked(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    err = RuntimeError("secret-internal sk-ant-leak")
    _install(monkeypatch, FakeClient(FakeStream(["a"], error=err)))
    response = await client.post("/api/chat", json=BODY)
    events = _parse(response.text)
    assert events[-1][1]["code"] == "internal_error"
    assert "secret-internal" not in response.text and "sk-ant" not in response.text


async def test_chat_generic_status_error(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    err = _status_error(anthropic.InternalServerError, 500)
    _install(monkeypatch, FakeClient(FakeStream([]), enter_error=err))
    events = _parse((await client.post("/api/chat", json=BODY)).text)
    assert [e[1]["code"] for e in events] == ["llm_api_error"]


async def test_chat_connection_error(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    err = anthropic.APIConnectionError(request=request)
    _install(monkeypatch, FakeClient(FakeStream(["a"], error=err)))
    events = _parse((await client.post("/api/chat", json=BODY)).text)
    assert events[-1][1]["code"] == "llm_unreachable"


async def test_chat_forwards_full_history_and_preserves_unicode(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeClient(FakeStream(["é\nà"]))
    _install(monkeypatch, fake)
    history = [
        {"role": "user", "content": "Salut"},
        {"role": "assistant", "content": "Bonjour"},
        {"role": "user", "content": "Et ensuite ?"},
    ]
    response = await client.post("/api/chat", json={"messages": history})
    assert fake.calls[0]["messages"] == history
    # Les sauts de ligne du texte restent dans le JSON (échappés), jamais bruts dans le flux.
    assert _parse(response.text)[0] == ("delta", {"text": "é\nà"})


@pytest.mark.parametrize(
    "body",
    [
        {"messages": [{"role": "user", "content": "x" * 20_001}]},
        {"messages": [{"role": "user", "content": "x"}] * 51},
        {
            "messages": [{"role": "user", "content": "x" * 15_000}] * 4
            + [{"role": "user", "content": "y"}]
        },
    ],
)
async def test_chat_limits_422(client: httpx.AsyncClient, body: dict) -> None:
    assert (await client.post("/api/chat", json=body)).status_code == 422


@pytest.mark.parametrize(
    "messages",
    [
        [{"role": "assistant", "content": "a"}, {"role": "user", "content": "b"}],
        [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}],
        [{"role": "assistant", "content": "a"}],
    ],
)
async def test_chat_requires_first_and_last_user_422(
    client: httpx.AsyncClient, messages: list[dict]
) -> None:
    response = await client.post("/api/chat", json={"messages": messages})
    assert response.status_code == 422


async def test_chat_total_chars_limit(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install(monkeypatch, FakeClient(FakeStream(["ok"])))
    at_limit = {"messages": [{"role": "user", "content": "x" * 15_000}] * 4}
    assert (await client.post("/api/chat", json=at_limit)).status_code == 200
    over = {"messages": [*at_limit["messages"], {"role": "user", "content": "y"}]}
    assert (await client.post("/api/chat", json=over)).status_code == 422


async def test_chat_not_configured_on_get_client_is_sse_error(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom():
        raise llm.LLMNotConfiguredError

    monkeypatch.setattr(llm, "get_client", boom)
    response = await client.post("/api/chat", json=BODY)
    assert response.status_code == 200
    events = _parse(response.text)
    assert [e[0] for e in events] == ["error"]
    assert events[0][1]["code"] == "llm_not_configured"


async def test_chat_returns_429_when_concurrency_is_full(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CHAT_MAX_CONCURRENCY", "1")
    get_settings.cache_clear()
    app = create_app()
    fake = FakeClient(FakeStream(["ok"]))
    _install(monkeypatch, fake)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as c:
        await app.state.chat_semaphore.acquire()  # un stream occupe déjà la seule place
        full = await c.post("/api/chat", json=BODY)
        assert full.status_code == 429
        assert full.json()["error"]["code"] == "http_429"
        assert fake.calls == []
        app.state.chat_semaphore.release()
        # La place est rendue à la fin du stream : deux requêtes de suite passent.
        assert (await c.post("/api/chat", json=BODY)).status_code == 200
        assert (await c.post("/api/chat", json=BODY)).status_code == 200


async def test_untrusted_host_is_rejected(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/health", headers={"Host": "evil.example"})
    assert response.status_code == 400


async def test_allowed_hosts_are_configurable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALLOWED_HOSTS", "mon-hote.local")
    get_settings.cache_clear()
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://mon-hote.local") as c:
        assert (await c.get("/api/health")).status_code == 200
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as c:
        assert (await c.get("/api/health")).status_code == 400


@pytest.mark.parametrize(("env", "status"), [("development", 200), ("production", 404)])
async def test_docs_disabled_in_production(
    monkeypatch: pytest.MonkeyPatch, env: str, status: int
) -> None:
    monkeypatch.setenv("APP_ENV", env)
    get_settings.cache_clear()
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as c:
        for path in ("/api/docs", "/api/openapi.json"):
            assert (await c.get(path)).status_code == status
        assert (await c.get("/api/redoc")).status_code == 404
