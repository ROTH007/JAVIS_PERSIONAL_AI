"""Application factory."""

from flask import Flask

from archon.api import register_api
from archon.api.deps import EXTENSION_KEY
from archon.container import build_services
from archon.core.contracts.system import SystemProbe
from archon.core.contracts.weather import WeatherSource
from archon.logging import configure_logging
from archon.settings import Settings, load_settings


def create_app(
    settings: Settings | None = None,
    probe: SystemProbe | None = None,
    weather: WeatherSource | None = None,
) -> Flask:
    services = build_services(settings or load_settings(), probe, weather)
    configure_logging(services.secrets.values)
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
    app.extensions[EXTENSION_KEY] = services
    register_api(app)
    return app
