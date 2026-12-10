"""Speech to text with faster-whisper, offline."""

import io
from pathlib import Path
from threading import Lock
from typing import Any

from archon.core.contracts.errors import InvalidAudio, SpeechUnavailable

SAMPLE_RATE = 16_000
MAX_SECONDS = 90


class WhisperTranscriber:
    def __init__(self, model_dir: Path, *, compute_type: str, threads: int) -> None:
        self.model_dir = model_dir
        self.compute_type = compute_type
        self.threads = threads
        self._model: Any = None
        self._lock = Lock()

    def _load(self) -> Any:
        if self._model is None:
            if not (self.model_dir / "model.bin").is_file():
                raise SpeechUnavailable(
                    "the speech model is not downloaded; run scripts/download_voice_models.py"
                )
            from faster_whisper import WhisperModel

            self._model = WhisperModel(
                str(self.model_dir),
                device="cpu",
                compute_type=self.compute_type,
                cpu_threads=self.threads,
                local_files_only=True,
            )
        return self._model

    def transcribe(self, audio: bytes) -> str:
        with self._lock:
            model = self._load()
            from faster_whisper.audio import decode_audio

            try:
                samples = decode_audio(io.BytesIO(audio), sampling_rate=SAMPLE_RATE)
            except Exception as exc:  # the decoder raises many unrelated types
                raise InvalidAudio("the recording could not be read") from exc
            if len(samples) > MAX_SECONDS * SAMPLE_RATE:
                raise InvalidAudio("the recording is too long")
            if not len(samples):
                return ""
            # The voice filter drops silence, which Whisper would otherwise "hear" words in.
            segments, _ = model.transcribe(samples, language="en", beam_size=5, vad_filter=True)
            return " ".join(s.text.strip() for s in segments).strip()
