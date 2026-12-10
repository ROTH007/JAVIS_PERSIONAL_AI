"""Application factory."""

from flask import Flask

from archon.api import register_api
from archon.api.deps import EXTENSION_KEY
from archon.container import build_services
from archon.logging import configure_logging
from archon.settings import Settings, load_settings


def create_app(settings: Settings | None = None) -> Flask:
    services = build_services(settings or load_settings())
    configure_logging(services.secrets.values)
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
    app.extensions[EXTENSION_KEY] = services
    register_api(app)
    return app
