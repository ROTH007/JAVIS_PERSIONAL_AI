"""`python -m archon`: run the development server on the loopback interface."""

import logging
from threading import Thread

from archon.api.deps import EXTENSION_KEY
from archon.app import create_app
from archon.core.contracts.errors import SpeechUnavailable
from archon.core.contracts.speech import TextToSpeech
from archon.settings import load_settings

log = logging.getLogger(__name__)


def warm_up(tts: TextToSpeech) -> None:
    """Say something nobody hears, so the voice is loaded before it is needed."""
    try:
        tts.synthesize("Ready.")
    except SpeechUnavailable as exc:
        log.warning("voice not loaded: %s", exc)


def main() -> None:
    settings = load_settings()
    app = create_app(settings)
    if settings.voice.tts.preload:
        Thread(target=warm_up, args=(app.extensions[EXTENSION_KEY].tts,), daemon=True).start()
    app.run(host=settings.env.flask_run_host, port=settings.env.flask_run_port)


if __name__ == "__main__":
    main()
