"""The real client against a mocked HTTP transport: no model server needed."""

import json
from collections.abc import Callable

import httpx
import pytest

from archon.adapters.embeddings.ollama_embedder import OllamaEmbedder
from archon.adapters.llm.ollama_provider import OllamaProvider
from archon.core.contracts.errors import (
    ContextTooLong,
    InvalidOutput,
    ProviderError,
    ProviderTimeout,
    ProviderUnavailable,
    RateLimited,
)
from archon.core.contracts.llm import Message

HI = [Message(role="user", content="hi")]
Handler = Callable[[httpx.Request], httpx.Response]


def _provider(handler: Handler, **kw: object) -> OllamaProvider:
    return OllamaProvider(
        base_url="http://127.0.0.1:11434",
        timeout_s=5,
        transport=httpx.MockTransport(handler),
        **kw,  # type: ignore[arg-type]
    )


def _reply(content: str = "hello", **message: object) -> dict[str, object]:
    return {
        "model": "m",
        "done": True,
        "done_reason": "stop",
        "prompt_eval_count": 3,
        "eval_count": 2,
        "message": {"role": "assistant", "content": content, **message},
    }


def test_chat_maps_the_response_and_sends_options() -> None:
    sent: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        call = {"function": {"name": "open_app", "arguments": {"name": "notes"}}}
        return httpx.Response(200, json=_reply(tool_calls=[call]))

    result = _provider(handler, num_ctx=4096, keep_alive="5m").chat(HI, model="m")
    assert (result.text, result.provider, result.finish_reason) == ("hello", "ollama", "stop")
    assert (result.usage.tokens_in, result.usage.tokens_out) == (3, 2)
    assert [(p.tool, p.params) for p in result.tool_proposals] == [("open_app", {"name": "notes"})]
    assert sent[0]["think"] is False
    assert sent[0]["options"] == {"num_ctx": 4096}
    assert sent[0]["keep_alive"] == "5m"


def test_structured_output() -> None:
    good = _provider(lambda _r: httpx.Response(200, json=_reply('{"a": 1}')))
    assert good.chat(HI, model="m", schema={"type": "object"}).structured_output == {"a": 1}
    for bad in ("not json", "[1]"):
        provider = _provider(lambda _r, c=bad: httpx.Response(200, json=_reply(c)))
        with pytest.raises(InvalidOutput):
            provider.chat(HI, model="m", schema={"type": "object"})


def test_stream_yields_content_chunks() -> None:
    chunks = [_reply("Hel"), _reply(""), _reply("lo")]
    body = "\n".join(json.dumps(c) for c in chunks)
    provider = _provider(lambda _r: httpx.Response(200, content=body))
    assert list(provider.stream(HI, model="m")) == ["Hel", "lo"]


@pytest.mark.parametrize(
    ("status", "message", "expected"),
    [
        (404, "model 'm' not found", ProviderUnavailable),
        (500, "model requires more system memory", ProviderUnavailable),
        (429, "slow down", RateLimited),
        (400, "input length exceeds the context length", ContextTooLong),
        (400, "bad request", ProviderError),
    ],
)
def test_http_errors_are_translated(
    status: int, message: str, expected: type[ProviderError]
) -> None:
    provider = _provider(lambda _r: httpx.Response(status, json={"error": message}))
    with pytest.raises(expected):
        provider.chat(HI, model="m")
    with pytest.raises(expected):
        next(provider.stream(HI, model="m"))


@pytest.mark.parametrize(
    ("raised", "expected"),
    [(httpx.ConnectError, ProviderUnavailable), (httpx.ReadTimeout, ProviderTimeout)],
)
def test_transport_errors_are_translated(
    raised: type[httpx.TransportError], expected: type[ProviderError]
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise raised("boom", request=request)

    with pytest.raises(expected):
        _provider(handler).chat(HI, model="m")
    health = _provider(handler).health()
    assert not health.available and health.detail


def test_health_reports_missing_models() -> None:
    listing = {"models": [{"model": "a:1b"}, {"model": "b:latest"}]}
    handler = lambda _r: httpx.Response(200, json=listing)  # noqa: E731
    assert _provider(handler, required_models=["a:1b", "b"]).health().available
    health = _provider(handler, required_models=["a:1b", "c:4b"]).health()
    assert (health.available, health.detail) == (False, "missing models: c:4b")
    assert _provider(handler).list_models() == ["a:1b", "b:latest"]


def test_embedder_checks_dimensions() -> None:
    embedder = OllamaEmbedder(
        model_id="e",
        dimensions=2,
        base_url="http://127.0.0.1:11434",
        transport=httpx.MockTransport(
            lambda _r: httpx.Response(200, json={"embeddings": [[0.1, 0.2]]})
        ),
    )
    assert embedder.embed([]) == []
    assert embedder.embed(["x"]) == [[0.1, 0.2]]
    with pytest.raises(InvalidOutput):
        embedder.embed(["x", "y"])
