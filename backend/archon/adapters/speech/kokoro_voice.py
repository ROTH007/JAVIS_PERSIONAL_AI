"""Text to speech with Kokoro, offline."""

import io
import wave
from pathlib import Path
from threading import Lock
from typing import Any

import numpy as np

from archon.core.contracts.errors import SpeechUnavailable

MODEL_FILE = "kokoro-v1.0.onnx"
VOICES_FILE = "voices-v1.0.bin"
TRAILING_PAUSE_S = 0.25  # a breath between sentences played one after another


class KokoroSpeech:
    def __init__(self, model_dir: Path, *, voice: str, speed: float) -> None:
        self.model_dir = model_dir
        self.voice = voice
        self.speed = speed
        # Voice ids start with their accent: "b" British, "a" American.
        self.language = "en-gb" if voice.startswith("b") else "en-us"
        self._model: Any = None
        self._lock = Lock()

    def _load(self) -> Any:
        if self._model is None:
            model, voices = self.model_dir / MODEL_FILE, self.model_dir / VOICES_FILE
            if not (model.is_file() and voices.is_file()):
                raise SpeechUnavailable(
                    "the voice is not downloaded; run scripts/download_voice_models.py"
                )
            try:
                from kokoro_onnx import Kokoro

                loaded = Kokoro(str(model), str(voices))
            except Exception as exc:  # a damaged file or runtime fails in many ways
                raise SpeechUnavailable(f"Kokoro could not start ({type(exc).__name__})") from exc
            if self.voice not in loaded.get_voices():
                raise SpeechUnavailable(f"Kokoro has no voice '{self.voice}'")
            self._model = loaded
        return self._model

    def synthesize(self, text: str) -> bytes:
        with self._lock:
            samples, rate = self._load().create(
                text, voice=self.voice, speed=self.speed, lang=self.language
            )
        pause = np.zeros(int(rate * TRAILING_PAUSE_S), dtype=np.float32)
        pcm = (np.clip(np.concatenate([samples, pause]), -1.0, 1.0) * 32767).astype("<i2")
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(rate)
            out.writeframes(pcm.tobytes())
        return buffer.getvalue()
