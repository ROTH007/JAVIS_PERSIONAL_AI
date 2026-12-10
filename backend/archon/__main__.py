"""`python -m archon`: run the development server on the loopback interface."""

from archon.app import create_app
from archon.settings import load_settings


def main() -> None:
    settings = load_settings()
    create_app(settings).run(host=settings.env.flask_run_host, port=settings.env.flask_run_port)


if __name__ == "__main__":
    main()
