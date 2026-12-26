"""Production entry point. Use dev.py for local mail and fixtures."""
import os
import json
import logging
from pathlib import Path
from time import perf_counter
from traceback import extract_tb
from flask import request, g
from datetime import timedelta
from urllib.parse import urlsplit

from werkzeug.sansio.utils import host_is_trusted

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

# Render checks /health under any verified domain, which includes www, or under the address it gave the service.
probe_hosts = [name for name in ("www." + origin.hostname, os.getenv("RENDER_EXTERNAL_HOSTNAME")) if name]


def accept_health_checks(site):
    """Answer /health under those names as if the public host had been asked. TRUSTED_HOSTS still refuses everything else."""
    def guard(environ, start_response):
        if (environ.get("PATH_INFO") == "/health" and environ.get("REQUEST_METHOD") in ("GET", "HEAD") and
                host_is_trusted(environ.get("HTTP_HOST"), probe_hosts)):
            environ = {**environ, "HTTP_HOST": origin.hostname}
        return site(environ, start_response)
    return guard


app.wsgi_app = accept_health_checks(app.wsgi_app)

if not app.config["ERASURE_LEDGER"]:
    logging.getLogger(__name__).warning("ERASURE_LEDGER is not set. A restored backup could bring erased accounts back.")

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
    response.headers["Strict-Transport-Security"] = "max-age=31536000"
    app.logger.info(json.dumps(dict(endpoint=request.endpoint, status=response.status_code,
        method=request.method, elapsed_ms=round((perf_counter()-g.started)*1000) if "started" in g else None)))
    return response


def log_fault(exc_info):
    """Say where the code failed. Messages and values can hold student data, so leave them out."""
    kind, _, trace = exc_info
    ours = [f for f in extract_tb(trace) if "site-packages" not in f.filename]
    app.logger.error(json.dumps(dict(endpoint=request.endpoint, error=kind.__name__,
        at=[f"{Path(f.filename).name}:{f.lineno} {f.name}" for f in ours[-6:]])))


# app.platform.errors shows the error page and records the fault for administrators.
app.log_exception = log_fault
