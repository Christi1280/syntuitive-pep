import os
from pathlib import Path
import tomllib

from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from app import create_app
from app.platform.models import db


def development_url():
    value = os.environ.get("DATABASE_URL")
    if value is None:
        path = Path(__file__).resolve().parent / "instance" / "development.toml"
        try:
            with path.open("rb") as config:
                value = tomllib.load(config).get("DATABASE_URL")
        except (OSError, ValueError):
            raise SystemExit("Missing or unreadable instance/development.toml. "
                             "Configure DATABASE_URL as shown in docs/PLATFORM.md.") from None
    try:
        url = make_url(value)
        if (url.drivername != "postgresql+psycopg" or not url.host
                or not url.database or (url.port is not None and not 1 <= url.port <= 65535)):
            raise ValueError
    except (SQLAlchemyError, TypeError, ValueError):
        raise SystemExit("Invalid development DATABASE_URL. Expected "
                         "postgresql+psycopg://user@host:port/database. "
                         "Check the shell override and instance/development.toml.") from None
    return value


try:
    app = create_app({
        "SQLALCHEMY_DATABASE_URI": development_url(),
        "SQLALCHEMY_ENGINE_OPTIONS": {"connect_args": {"connect_timeout": 5}},
    }, local=True)
    # CLI migrations also import dev, so a new database may have no tables yet.
    with app.app_context(), db.engine.connect() as connection:
        connection.exec_driver_sql("SELECT 1")
except (SQLAlchemyError, OSError, ValueError) as error:
    raise SystemExit("Cannot start development app. Check PostgreSQL, DATABASE_URL "
                     "and pgpass.conf, or see docs/PLATFORM.md. "
                     f"({type(error).__name__})") from None
