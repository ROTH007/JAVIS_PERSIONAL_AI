"""Text to speech with Piper."""

import io
import wave
from pathlib import Path
from threading import Lock
from typing import Any

from archon.core.contracts.errors import SpeechUnavailable


class PiperSpeech:
    def __init__(self, model_path: Path, speaker: str | None = None) -> None:
        self.model_path = model_path
        self.speaker = speaker
        self._voice: Any = None
        self._options: Any = None
        self._lock = Lock()

    def _load(self) -> Any:
        if self._voice is None:
            if not self.model_path.is_file():
                raise SpeechUnavailable(
                    "the voice is not downloaded; run scripts/download_voice_models.py"
                )
            from piper_tts import PiperVoice, SynthesisConfig

            voice = PiperVoice.load(self.model_path)
            if self.speaker is not None:
                speakers = voice.config.speaker_id_map
                if self.speaker not in speakers:
                    known = ", ".join(speakers) or "none"
                    raise SpeechUnavailable(
                        f"this voice has no speaker '{self.speaker}' (it has: {known})"
                    )
                self._options = SynthesisConfig(speaker_id=speakers[self.speaker])
            self._voice = voice
        return self._voice

    def synthesize(self, text: str) -> bytes:
        buffer = io.BytesIO()
        with self._lock:
            voice = self._load()
            with wave.open(buffer, "wb") as out:
                voice.synthesize_wav(text, out, syn_config=self._options)
        return buffer.getvalue()
