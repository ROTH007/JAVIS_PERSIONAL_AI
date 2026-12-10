from datetime import datetime, timedelta, timezone

import httpx
import pytest

from archon.adapters.db.memory_conversations import InMemoryConversationRepository
from archon.adapters.llm.fake_provider import FakeProvider
from archon.adapters.weather.open_meteo import OpenMeteoWeather
from archon.core.contracts.errors import WeatherUnavailable
from archon.core.contracts.llm import ToolProposal
from archon.core.contracts.weather import CurrentWeather, Location
from archon.core.events import EventBus
from archon.core.pipeline import ArchonPipeline
from archon.modules.ai_providers.manager import ProviderManager
from archon.modules.intent.service import IntentService
from archon.settings import load_settings

NOW = datetime(2026, 12, 31, 23, 5, tzinfo=timezone(timedelta(hours=7)))
READING = CurrentWeather(
    location="Testville",
    observed_at="2026-12-31T23:00",
    temperature_c=27.4,
    feels_like_c=31.2,
    humidity_percent=78,
    precipitation_mm=0.4,
    wind_kmh=9.6,
    code=61,
)


class StubWeather:
    def __init__(self, error: bool = False) -> None:
        self.calls = 0
        self.error = error

    def current(self) -> CurrentWeather:
        self.calls += 1
        if self.error:
            raise WeatherUnavailable("ConnectError")
        return READING


def _pipeline(provider: FakeProvider, weather: StubWeather | None = None) -> ArchonPipeline:
    config = load_settings(env_file=None).providers.with_fake_override()
    manager = ProviderManager({"fake": provider}, config.routing, config)
    return ArchonPipeline(
        manager,
        EventBus(),
        InMemoryConversationRepository(),
        weather=weather,
        clock=lambda: NOW,
    )


@pytest.fixture(autouse=True)
def _fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARCHON_PROVIDER_OVERRIDE", "fake")


@pytest.mark.parametrize(
    "text",
    [
        "What time is it?",
        "what's the time",
        "Tell me the time.",
        "What's today's date?",
        "what is the date today",
        "What day is it tomorrow?",
        "what day was yesterday",
        "current time please",
    ],
)
def test_time_questions(text: str) -> None:
    assert IntentService().classify(text) == "time"


@pytest.mark.parametrize(
    "text",
    [
        "What's the weather?",
        "How is the weather today",
        "weather",
        "check the weather",
        "What's the weather like outside?",
        "Is it raining?",
        "Will it rain tomorrow?",
        "Do I need an umbrella?",
        "How hot is it?",
        "weather in Paris",
    ],
)
def test_weather_questions(text: str) -> None:
    assert IntentService().classify(text) == "weather"


@pytest.mark.parametrize(
    "text",
    [
        "What is the time complexity of binary search?",
        "What time does the shop open?",
        "Write a poem about the weather",
        "How do I build a weather app in Python?",
        "What date of birth format should I use?",
        "How hot is it safe for a CPU to run?",
        "Tell me about climate change",
    ],
)
def test_other_questions_trigger_neither(text: str) -> None:
    assert IntentService().classify(text) == "chat"


def test_health_check_still_wins() -> None:
    assert IntentService().classify("Check my laptop.") == "health_check"


def test_time_question_gives_the_model_the_clock() -> None:
    provider = FakeProvider()
    _pipeline(provider).run("what time is it?")
    system = provider.calls[0][1][0].content
    assert "23:05" in system and "UTC+07:00" in system
    assert "Thursday 31 December 2026" in system
    assert "Tomorrow is Friday 1 January 2027" in system
    assert "(55 minutes)" in system
    assert len(provider.calls) == 1


@pytest.mark.parametrize("streaming", [False, True])
def test_model_can_call_the_clock_tool(streaming: bool) -> None:
    call = ToolProposal(tool="get_current_time", params={})
    provider = FakeProvider(replies=["", "It is nearly midnight."], tool_proposals=[call])
    pipeline = _pipeline(provider)
    if streaming:
        ctx = pipeline.start("how long until the new year?")
        assert "".join(pipeline.stream(ctx)) == "It is nearly midnight."
    else:
        ctx = pipeline.run("how long until the new year?")
    assert ctx.result is not None and ctx.result.text == "It is nearly midnight."
    assert len(provider.calls) == 2
    assert "23:05" in provider.calls[-1][1][0].content
    assert ctx.proposals == []


@pytest.mark.parametrize("streaming", [False, True])
def test_weather_is_answered_without_a_model(streaming: bool) -> None:
    provider, weather = FakeProvider(), StubWeather()
    pipeline = _pipeline(provider, weather)
    if streaming:
        ctx = pipeline.start("will it rain tomorrow?")
        text = "".join(pipeline.stream(ctx))
    else:
        ctx = pipeline.run("will it rain tomorrow?")
        assert ctx.result is not None
        text = ctx.result.text
    assert "In Testville right now: light rain, 27°C (feels like 31°C)" in text
    assert "not a forecast" in text
    assert provider.calls == [] and weather.calls == 1


def test_weather_is_only_fetched_when_asked() -> None:
    weather = StubWeather()
    pipeline = _pipeline(FakeProvider(), weather)
    pipeline.run("hello there")
    pipeline.run("what time is it?")
    assert weather.calls == 0


def test_weather_failures_are_said_plainly() -> None:
    down = _pipeline(FakeProvider(), StubWeather(error=True)).run("what's the weather?")
    unset = _pipeline(FakeProvider()).run("what's the weather?")
    assert down.result is not None and "couldn't reach" in down.result.text
    assert unset.result is not None and "isn't set up" in unset.result.text


def test_open_meteo_sends_only_coordinates_and_fields() -> None:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        current = {
            "time": "2026-12-31T23:00",
            "temperature_2m": 27.4,
            "apparent_temperature": 31.2,
            "relative_humidity_2m": 78,
            "precipitation": 0.0,
            "wind_speed_10m": 9.6,
            "weather_code": 2,
        }
        return httpx.Response(200, json={"current": current})

    place = Location(name="Testville", latitude=1.5, longitude=2.5)
    reading = OpenMeteoWeather(place, transport=httpx.MockTransport(handle)).current()
    assert reading.temperature_c == 27.4 and reading.location == "Testville"
    assert seen[0].method == "GET"
    assert set(seen[0].url.params) == {"latitude", "longitude", "current", "timezone"}
    assert "Testville" not in str(seen[0].url)


@pytest.mark.parametrize("response", [httpx.Response(500), httpx.Response(200, json={})])
def test_open_meteo_errors_are_translated(response: httpx.Response) -> None:
    place = Location(name="Testville", latitude=1.5, longitude=2.5)
    source = OpenMeteoWeather(place, transport=httpx.MockTransport(lambda _r: response))
    with pytest.raises(WeatherUnavailable):
        source.current()


def test_weather_location_needs_all_three_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEATHER_CITY", "Testville")
    monkeypatch.setenv("WEATHER_LATITUDE", "")
    assert load_settings(env_file=None).weather_location() is None
    monkeypatch.setenv("WEATHER_LATITUDE", "1.5")
    monkeypatch.setenv("WEATHER_LONGITUDE", "2.5")
    location = load_settings(env_file=None).weather_location()
    assert location is not None and location.name == "Testville"


@pytest.mark.parametrize(
    ("text", "offered"),
    [("good evening", False), ("explain what RAM is", False), ("how long until Friday?", True)],
)
def test_clock_tool_is_only_offered_when_time_comes_up(
    monkeypatch: pytest.MonkeyPatch, text: str, offered: bool
) -> None:
    provider = FakeProvider()
    seen: list[object] = []
    chat = provider.chat

    def spy(messages, *, model, tools=None, **rest):  # type: ignore[no-untyped-def]
        seen.append(tools)
        return chat(messages, model=model, tools=tools, **rest)

    monkeypatch.setattr(provider, "chat", spy)
    _pipeline(provider).run(text)
    assert bool(seen[0]) is offered
