import io
import wave
from pathlib import Path
from types import SimpleNamespace

import kokoro_onnx
import numpy as np
import piper_tts
import pytest
from flask import Flask
from flask.testing import FlaskClient

from archon.adapters.speech.fallback import FallbackSpeech
from archon.adapters.speech.kokoro_voice import KokoroSpeech
from archon.adapters.speech.piper_voice import PiperSpeech
from archon.adapters.speech.whisper import WhisperTranscriber
from archon.api.deps import EXTENSION_KEY
from archon.core.contracts.errors import InvalidAudio, SpeechUnavailable
from archon.modules.intent.service import IntentService
from archon.modules.voice import MAX_SPOKEN_CHARS, PART_CHARS, speakable, speech_parts


class StubSpeech:
    def __init__(self) -> None:
        self.said: list[str] = []
        self.heard: list[bytes] = []

    def synthesize(self, text: str) -> bytes:
        self.said.append(text)
        return b"RIFFfake"

    def transcribe(self, audio: bytes) -> str:
        self.heard.append(audio)
        if audio == b"junk":
            raise InvalidAudio("the recording could not be read")
        return "Check my laptop."


@pytest.fixture
def speech(app: Flask) -> StubSpeech:
    stub = StubSpeech()
    app.extensions[EXTENSION_KEY].tts = stub
    app.extensions[EXTENSION_KEY].stt = stub
    return stub


def _upload(client: FlaskClient, data: bytes) -> object:
    return client.post(
        "/api/v1/voice/transcribe",
        data={"audio": (io.BytesIO(data), "clip.webm")},
        content_type="multipart/form-data",
    )


def test_speak_returns_audio_of_the_cleaned_text(client: FlaskClient, speech: StubSpeech) -> None:
    response = client.post("/api/v1/voice/speak", json={"text": "**Hello** there"})
    assert response.status_code == 200
    assert response.mimetype == "audio/wav" and response.data == b"RIFFfake"
    assert speech.said == ["Hello there."]


@pytest.mark.parametrize("body", [{}, {"text": ""}, {"text": 5}])
def test_speak_rejects_bad_bodies(
    client: FlaskClient, speech: StubSpeech, body: dict[str, object]
) -> None:
    assert client.post("/api/v1/voice/speak", json=body).status_code == 400


def test_nothing_to_say_gives_no_audio(client: FlaskClient, speech: StubSpeech) -> None:
    assert client.post("/api/v1/voice/speak", json={"text": "**"}).status_code == 204
    assert speech.said == []


def test_spoken_request_reaches_the_health_check(client: FlaskClient, speech: StubSpeech) -> None:
    response = _upload(client, b"audio-bytes")
    assert response.get_json() == {"text": "Check my laptop."}  # type: ignore[attr-defined]
    assert speech.heard == [b"audio-bytes"]
    assert IntentService().classify("Check my laptop.") == "health_check"


def test_transcribe_errors(client: FlaskClient, speech: StubSpeech) -> None:
    assert client.post("/api/v1/voice/transcribe").status_code == 400
    assert _upload(client, b"").status_code == 400  # type: ignore[attr-defined]
    assert _upload(client, b"junk").status_code == 400  # type: ignore[attr-defined]


def test_missing_models_are_a_clear_503(client: FlaskClient, app: Flask, tmp_path: Path) -> None:
    app.extensions[EXTENSION_KEY].tts = PiperSpeech(tmp_path / "none.onnx")
    app.extensions[EXTENSION_KEY].stt = WhisperTranscriber(tmp_path, compute_type="int8", threads=1)
    for response in (
        client.post("/api/v1/voice/speak", json={"text": "hi"}),
        _upload(client, b"x"),
    ):
        assert response.status_code == 503  # type: ignore[attr-defined]
        assert "download_voice_models" in response.get_json()["error"]  # type: ignore[attr-defined]
    with pytest.raises(SpeechUnavailable):
        PiperSpeech(tmp_path / "none.onnx").synthesize("hi")


@pytest.mark.parametrize(
    ("written", "said"),
    [
        ("# Title\n- one\n- two", "Title. one. two."),
        ("See [the docs](http://x.y) now", "See the docs now."),
        ("Run:\n```\nrm -rf\n```\nDone.", "Run: Code is on screen. Done."),
        ("It is 33°C, wind 5 km/h 🙂", "It is 33 degrees, wind 5 kilometres per hour."),
    ],
)
def test_speakable(written: str, said: str) -> None:
    assert speakable(written) == said


def test_long_replies_are_cut_at_a_sentence() -> None:
    spoken = speakable("This is a sentence. " * 300)
    assert len(spoken) < MAX_SPOKEN_CHARS + 40
    assert spoken.endswith("sentence. The rest is on screen.")


@pytest.mark.parametrize(("speaker", "expected"), [("obadiah", 2), (None, None)])
def test_piper_uses_the_configured_speaker(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, speaker: str | None, expected: int | None
) -> None:
    used: list[int | None] = []

    class Voice:
        config = SimpleNamespace(speaker_id_map={"prudence": 0, "obadiah": 2})

        def synthesize_wav(self, text: str, out: wave.Wave_write, syn_config: object) -> None:
            used.append(getattr(syn_config, "speaker_id", None))
            out.setparams((1, 2, 22050, 0, "NONE", ""))

    monkeypatch.setattr(piper_tts.PiperVoice, "load", lambda _path: Voice())
    model = tmp_path / "voice.onnx"
    model.touch()
    PiperSpeech(model, speaker).synthesize("hi")
    assert used == [expected]
    with pytest.raises(SpeechUnavailable, match="no speaker 'nobody'"):
        PiperSpeech(model, "nobody").synthesize("hi")


def test_reply_is_cut_into_parts_that_start_quickly(client: FlaskClient) -> None:
    text = "Certainly. " + "This is another sentence of the reply. " * 12
    parts = client.post("/api/v1/voice/parts", json={"text": text}).get_json()["parts"]
    assert parts[0] == "Certainly."
    assert len(parts) > 2 and all(len(p) <= PART_CHARS for p in parts)
    assert " ".join(parts) == speakable(text)


def test_very_long_sentences_are_split_and_nothing_is_lost() -> None:
    text = "word, " * 100 + "x" * 500
    parts = speech_parts(text)
    assert all(len(p) <= PART_CHARS for p in parts)
    assert "".join(parts).replace(" ", "") == speakable(text).replace(" ", "")
    assert speech_parts("**") == []


class FakeKokoro:
    def __init__(self, model: str, voices: str) -> None:
        self.calls: list[tuple[str, str, float, str]] = []

    def get_voices(self) -> list[str]:
        return ["bm_daniel"]

    def create(self, text: str, *, voice: str, speed: float, lang: str) -> tuple[np.ndarray, int]:
        self.calls.append((text, voice, speed, lang))
        return np.array([0.0, 0.5, 2.0], dtype=np.float32), 24000


def test_kokoro_makes_a_wav_in_the_british_voice(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(kokoro_onnx, "Kokoro", FakeKokoro)
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        (tmp_path / name).touch()
    speech = KokoroSpeech(tmp_path, voice="bm_daniel", speed=0.95)
    with wave.open(io.BytesIO(speech.synthesize("hi"))) as audio:
        assert (audio.getframerate(), audio.getnframes()) == (
            24000,
            3 + 6000,
        )  # with the closing pause
    assert speech._model.calls == [("hi", "bm_daniel", 0.95, "en-gb")]
    with pytest.raises(SpeechUnavailable, match="no voice 'bm_nobody'"):
        KokoroSpeech(tmp_path, voice="bm_nobody", speed=1.0).synthesize("hi")


def test_backup_voice_speaks_when_kokoro_is_missing(tmp_path: Path) -> None:
    backup = StubSpeech()
    missing = KokoroSpeech(tmp_path, voice="bm_daniel", speed=1.0)
    assert FallbackSpeech(missing, backup).synthesize("hi") == b"RIFFfake"
    assert backup.said == ["hi"]
    with pytest.raises(SpeechUnavailable, match="not downloaded"):
        FallbackSpeech(missing, PiperSpeech(tmp_path / "none.onnx")).synthesize("hi")
