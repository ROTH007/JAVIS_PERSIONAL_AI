import pytest

from archon.adapters.db.memory_conversations import InMemoryConversationRepository
from archon.adapters.llm.fake_provider import FakeProvider
from archon.core.contracts.errors import (
    ProviderError,
    ProviderTimeout,
    ProviderUnavailable,
    RateLimited,
)
from archon.core.contracts.llm import Message, ToolProposal
from archon.core.events import EventBus
from archon.core.pipeline import MAX_REMEMBERED_TASKS, STAGES, ArchonPipeline
from archon.modules.ai_providers.config import ProvidersConfig
from archon.modules.ai_providers.manager import ProviderManager

HI = [Message(role="user", content="hi")]


def _config(cloud_enabled: bool = False) -> ProvidersConfig:
    return ProvidersConfig.model_validate(
        {
            "cloud_enabled": cloud_enabled,
            "default_provider": "first",
            "providers": {
                "first": {"kind": "local"},
                "second": {"kind": "local"},
                "remote": {"kind": "cloud"},
            },
            "models": {n: {"main": f"{n}-model"} for n in ("first", "second", "remote")},
            "embeddings": {"provider": "first", "model_role": "main", "dimensions": 4},
            "routing": {
                "chat": [["first", "main"], ["second", "main"]],
                "reasoning": [["remote", "main"], ["second", "main"]],
            },
        }
    )


def _manager(
    cloud_enabled: bool = False, has_key: bool = True, **errors: ProviderError
) -> tuple[ProviderManager, dict[str, FakeProvider]]:
    fakes = {n: FakeProvider(n, error=errors.get(n)) for n in ("first", "second", "remote")}
    config = _config(cloud_enabled)
    manager = ProviderManager(dict(fakes), config.routing, config, has_api_key=lambda _n: has_key)
    return manager, fakes


def test_first_choice_succeeds() -> None:
    manager, fakes = _manager()
    result = manager.chat("chat", HI)
    assert (result.provider, result.model) == ("first", "first-model")
    assert not fakes["second"].calls


@pytest.mark.parametrize("error", [ProviderUnavailable("down"), ProviderTimeout("slow")])
def test_fallback_succeeds(error: ProviderError) -> None:
    manager, fakes = _manager(first=error)
    assert manager.chat("chat", HI).provider == "second"
    assert len(fakes["first"].calls) == 1


def test_other_errors_do_not_fall_back() -> None:
    manager, fakes = _manager(first=RateLimited("slow down"))
    with pytest.raises(RateLimited):
        manager.chat("chat", HI)
    assert not fakes["second"].calls


def test_cloud_is_skipped_when_disabled() -> None:
    manager, fakes = _manager(cloud_enabled=False)
    assert manager.chat("reasoning", HI).provider == "second"
    assert not fakes["remote"].calls
    assert manager.check("remote").detail == "cloud is disabled"


def test_cloud_is_skipped_without_a_key() -> None:
    manager, fakes = _manager(cloud_enabled=True, has_key=False)
    assert manager.chat("reasoning", HI).provider == "second"
    assert not fakes["remote"].calls


def test_cloud_is_used_when_enabled_with_a_key() -> None:
    manager, _ = _manager(cloud_enabled=True)
    assert manager.chat("reasoning", HI).provider == "remote"


@pytest.mark.parametrize("task", ["chat", "no-such-task"])
def test_exhausted_route_raises(task: str) -> None:
    manager, _ = _manager(first=ProviderUnavailable("x"), second=ProviderTimeout("y"))
    with pytest.raises(ProviderUnavailable):
        manager.chat(task, HI)


def test_health_covers_every_provider_and_survives_stubs() -> None:
    manager, fakes = _manager()
    assert [h.provider for h in manager.health()] == ["first", "second", "remote"]

    def not_ready() -> None:
        raise NotImplementedError

    def broken() -> None:
        raise RuntimeError("boom")

    fakes["first"].health = not_ready  # type: ignore[assignment, method-assign]
    fakes["second"].health = broken  # type: ignore[assignment, method-assign]
    assert manager.check("first").detail == "not implemented yet"
    assert manager.check("second").detail == "RuntimeError"
    assert manager.check("missing").detail == "not configured"


def test_pipeline_records_proposals_without_executing_them() -> None:
    config = _config()
    proposal = ToolProposal(tool="delete_everything", params={})
    manager = ProviderManager(
        {"first": FakeProvider("first", tool_proposals=[proposal])}, config.routing, config
    )
    pipeline = ArchonPipeline(manager, EventBus(), InMemoryConversationRepository())
    ctx = pipeline.run("hi")
    assert ctx.stages_run == list(STAGES)
    assert [p.tool for p in ctx.proposals] == ["delete_everything"]
    assert pipeline.get(ctx.task_id) is ctx
    for _ in range(MAX_REMEMBERED_TASKS):
        pipeline.run("again")
    assert pipeline.get(ctx.task_id) is None


def test_stream_falls_back_before_the_first_token() -> None:
    manager, _ = _manager(first=ProviderUnavailable("down"))
    reply = manager.stream("chat", HI)
    assert (reply.provider, reply.model) == ("second", "second-model")
    assert "hi" in "".join(reply.tokens)


def test_stream_raises_when_the_route_is_exhausted() -> None:
    manager, _ = _manager(first=ProviderUnavailable("x"), second=ProviderTimeout("y"))
    with pytest.raises(ProviderUnavailable):
        manager.stream("chat", HI)


def test_local_only_never_uses_the_cloud() -> None:
    manager, fakes = _manager(cloud_enabled=True)
    assert manager.chat("reasoning", HI, local_only=True).provider == "second"
    assert manager.stream("reasoning", HI, local_only=True).provider == "second"
    assert not fakes["remote"].calls
