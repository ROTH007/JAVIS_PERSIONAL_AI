"""Flask application factory."""

from __future__ import annotations

from flask import Flask

from archon.api import register_blueprints
from archon.container import Container, build_container
from archon.logging import configure_logging
from archon.settings import Settings


def create_app(settings: Settings | None = None, container: Container | None = None) -> Flask:
    container = container or build_container(settings)
    configure_logging(extra_secrets=container.settings.secret_values())

    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False
    app.extensions["archon"] = container
    register_blueprints(app)
    return app
