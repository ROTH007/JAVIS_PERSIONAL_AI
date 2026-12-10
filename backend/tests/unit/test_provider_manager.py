from __future__ import annotations

import pytest

from archon.adapters.llm.fake_provider import FakeProvider
from archon.core.contracts.errors import ProviderTimeout, ProviderUnavailable
from archon.core.contracts.llm import Message
from archon.core.events import EventBus
from archon.core.pipeline import ArchonPipeline
from archon.modules.ai_providers import ProviderManager, RouteStep

MSGS = [Message(role="user", content="hello")]
ROUTES = {"chat": [RouteStep("local", "main"), RouteStep("cloud", "fast")]}


def _manager(local: FakeProvider, cloud: FakeProvider, cloud_enabled: bool) -> ProviderManager:
    return ProviderManager({"local": local, "cloud": cloud}, ROUTES, cloud_enabled=cloud_enabled)


def test_first_choice_succeeds() -> None:
    local = FakeProvider("local", replies=["from local"])
    cloud = FakeProvider("cloud", kind="cloud")
    result = _manager(local, cloud, True).chat("chat", MSGS)
    assert result.text == "from local" and result.model == "main"
    assert cloud.calls == []


def test_falls_back_when_first_is_unavailable() -> None:
    local = FakeProvider("local", fail_with=ProviderUnavailable("down"))
    cloud = FakeProvider("cloud", kind="cloud", replies=["from cloud"])
    result = _manager(local, cloud, True).chat("chat", MSGS)
    assert result.provider == "cloud" and result.model == "fast"


def test_falls_back_on_timeout() -> None:
    local = FakeProvider("local", fail_with=ProviderTimeout("slow"))
    cloud = FakeProvider("cloud", kind="cloud", replies=["ok"])
    assert _manager(local, cloud, True).chat("chat", MSGS).provider == "cloud"


def test_cloud_skipped_when_disabled() -> None:
    local = FakeProvider("local", fail_with=ProviderUnavailable("down"))
    cloud = FakeProvider("cloud", kind="cloud")
    with pytest.raises(ProviderUnavailable, match="all providers failed"):
        _manager(local, cloud, False).chat("chat", MSGS)
    assert cloud.calls == []


def test_all_fail_raises() -> None:
    local = FakeProvider("local", fail_with=ProviderUnavailable("down"))
    cloud = FakeProvider("cloud", kind="cloud", fail_with=ProviderUnavailable("also down"))
    with pytest.raises(ProviderUnavailable, match="also down"):
        _manager(local, cloud, True).chat("chat", MSGS)


def test_cloud_flag_can_be_dynamic() -> None:
    state = {"on": False}
    local = FakeProvider("local", fail_with=ProviderUnavailable("down"))
    cloud = FakeProvider("cloud", kind="cloud", replies=["ok"])
    mgr = ProviderManager(
        {"local": local, "cloud": cloud}, ROUTES, cloud_enabled=lambda: state["on"]
    )
    with pytest.raises(ProviderUnavailable):
        mgr.chat("chat", MSGS)
    state["on"] = True
    assert mgr.chat("chat", MSGS).provider == "cloud"


def test_unknown_task_type_and_unregistered_provider() -> None:
    mgr = ProviderManager({"local": FakeProvider("local")}, {"chat": [RouteStep("local", "m")]})
    with pytest.raises(KeyError):
        mgr.chat("nope", MSGS)
    with pytest.raises(ValueError, match="unregistered provider"):
        ProviderManager({}, {"chat": [RouteStep("ghost", "m")]})


def test_stream_falls_back_before_first_token() -> None:
    local = FakeProvider("local", fail_with=ProviderUnavailable("down"))
    cloud = FakeProvider("cloud", kind="cloud", replies=["a b"])
    assert "".join(_manager(local, cloud, True).stream("chat", MSGS)) == "a b"


def test_stream_all_fail_raises() -> None:
    local = FakeProvider("local", fail_with=ProviderUnavailable("down"))
    cloud = FakeProvider("cloud", kind="cloud")
    with pytest.raises(ProviderUnavailable):
        list(_manager(local, cloud, False).stream("chat", MSGS))


def test_health_and_check() -> None:
    mgr = _manager(FakeProvider("local"), FakeProvider("cloud", kind="cloud"), False)
    assert {h.provider for h in mgr.health()} == {"local", "cloud"}
    assert mgr.check("local").available
    with pytest.raises(KeyError):
        mgr.check("ghost")


def test_pipeline_runs_all_stages_and_publishes_event() -> None:
    mgr = ProviderManager(
        {"local": FakeProvider("local", replies=["hi sir"])}, {"chat": [RouteStep("local", "m")]}
    )
    bus, seen = EventBus(), []
    bus.subscribe("TaskCompleted", seen.append)
    pipeline = ArchonPipeline(mgr, bus)
    run = pipeline.start("hello")
    assert pipeline.complete(run).text == "hi sir"
    assert run.trace == ["intent", "context", "plan", "control", "execute", "verify", "memory"]
    assert seen == [{"task_id": run.task_id}]
    assert pipeline.get(run.task_id) is run
