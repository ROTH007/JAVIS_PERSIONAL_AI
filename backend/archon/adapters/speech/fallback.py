"""Speak with a second voice when the first cannot run."""

import logging

from archon.core.contracts.errors import SpeechUnavailable
from archon.core.contracts.speech import TextToSpeech

log = logging.getLogger(__name__)


class FallbackSpeech:
    def __init__(self, primary: TextToSpeech, backup: TextToSpeech) -> None:
        self.primary = primary
        self.backup = backup

    def synthesize(self, text: str) -> bytes:
        try:
            return self.primary.synthesize(text)
        except SpeechUnavailable as exc:
            log.warning("main voice unavailable, using the backup: %s", exc)
            try:
                return self.backup.synthesize(text)
            except SpeechUnavailable:
                raise exc from None  # report what is wrong with the voice that was asked for
