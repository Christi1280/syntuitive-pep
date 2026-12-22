"""Production entry point. Use dev.py for local mail and fixtures."""
import os
import json
import logging
from time import perf_counter
from flask import request, g
from datetime import timedelta
from urllib.parse import urlsplit

from app import create_app

for key in ("FLASK_SECRET_KEY", "DATABASE_URL", "PUBLIC_URL", "SMTP_HOST",
            "SMTP_USER", "SMTP_PASSWORD", "MAIL_FROM"):
    if not os.getenv(key):
        raise RuntimeError(f"Missing {key}")
origin = urlsplit(os.environ["PUBLIC_URL"])
if (len(os.environ["FLASK_SECRET_KEY"]) < 32 or
        not os.environ["DATABASE_URL"].startswith("postgresql+psycopg://") or
        origin.scheme != "https" or not origin.hostname or origin.username or
        origin.path not in ("", "/") or origin.query or origin.fragment):
    raise RuntimeError("Configure a strong secret, PostgreSQL and an HTTPS origin")

app = create_app(dict(
    SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax", PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
    TRUSTED_HOSTS=[origin.hostname], SQLALCHEMY_ENGINE_OPTIONS=dict(
        pool_pre_ping=True, hide_parameters=True),
))

# Keep request paths, ticket values, payloads and database parameters out of logs.
app.logger.handlers.clear()
app.logger.propagate = False
app.logger.addHandler(logging.StreamHandler())
app.logger.setLevel(logging.INFO)


@app.before_request
def start_clock():
    g.started = perf_counter()


@app.after_request
def log_request(response):
    app.logger.info(json.dumps(dict(endpoint=request.endpoint, status=response.status_code,
        method=request.method, elapsed_ms=round((perf_counter()-g.started)*1000) if "started" in g else None)))
    return response


@app.errorhandler(Exception)
def safe_error(error):
    from werkzeug.exceptions import HTTPException
    if isinstance(error, HTTPException):
        return error
    app.logger.error(json.dumps(dict(endpoint=request.endpoint, error=type(error).__name__)))
    from app.platform.models import Audit, db
    from sqlalchemy.exc import SQLAlchemyError
    try:
        db.session.rollback()
        db.session.add(Audit(action=f"Server error {request.endpoint} {type(error).__name__}"))
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
    return "We could not complete your request. Please try again.", 500
