"""Validated shape of config/voice.yaml."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class KokoroConfig(_Strict):
    voice: str = Field(pattern=r"^[ab][fm]_[a-z]+$")  # English voices only
    speed: float = Field(default=1.0, ge=0.5, le=2.0)


class PiperConfig(_Strict):
    # Becomes a file name, so no path characters.
    voice: str = Field(pattern=r"^[A-Za-z]{2}_[A-Z]{2}-[A-Za-z0-9_]+-[a-z_]+$")
    # Which speaker, for voices that hold several. None means the first.
    speaker: str | None = None


class TtsConfig(_Strict):
    engine: Literal["kokoro", "piper"] = "kokoro"
    preload: bool = True  # load the voice at startup, so the first reply does not wait
    kokoro: KokoroConfig
    piper: PiperConfig


class SttConfig(_Strict):
    model: Literal["tiny.en", "base.en", "small.en", "medium.en"]
    compute_type: Literal["int8", "int8_float32", "float32"] = "int8"
    threads: int = Field(default=4, ge=1, le=64)


class VoiceConfig(_Strict):
    tts: TtsConfig
    stt: SttConfig
