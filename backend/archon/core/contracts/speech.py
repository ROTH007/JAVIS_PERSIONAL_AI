"""Speech in and out. Both run on this machine; audio is never stored or sent elsewhere."""

from typing import Protocol


class SpeechToText(Protocol):
    def transcribe(self, audio: bytes) -> str:
        """Text of a recording (any common container), or "" if nothing was said.

        Raise InvalidAudio for unreadable input, SpeechUnavailable if the model is missing.
        """
        ...


class TextToSpeech(Protocol):
    def synthesize(self, text: str) -> bytes:
        """A WAV file speaking `text`. Raise SpeechUnavailable if the voice is missing."""
        ...
