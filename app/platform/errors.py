"""Readable pages for HTTP errors. Status codes, headers and API responses stay as they were."""
from flask import render_template, request
from flask_login import current_user
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import BadHost, BadRequest, HTTPException, SecurityError

from .models import Audit, db

PAGES = {
    400: ("Something in that form needs another look", "Go back, check what you entered and try again."),
    401: ("Log in to continue", "This page needs an account."),
    403: ("This page isn’t open to your account", "If you think it should be, ask your teacher or school administrator."),
    404: ("This path doesn’t lead anywhere", "The page may have moved, or the link may be incomplete."),
    405: ("This page can’t be opened that way", "Go back and use the button or link on the page."),
    409: ("Something changed while you were working", "Go back and refresh the page to see the latest version, then try again."),
    410: ("This link has expired", "Private links last a short time and work once. Ask for a new one."),
    413: ("That was too much to send at once", "Go back and shorten what you entered."),
    429: ("Take a short break", "There were too many tries in a row. Wait a few minutes, then try again."),
    500: ("Something went wrong on our side", "Your saved work is safe. Try again in a moment."),
    503: ("We’re full at the moment", "Wait a minute, then try again."),
}


def wants_page():
    """Background saves only read the status, so leave their responses alone."""
    return not request.is_json and "X-Editor" not in request.headers and request.accept_mimetypes.accept_html


def page(code, message=None):
    heading, advice = PAGES.get(code, PAGES[500 if code >= 500 else 400])
    # After a server fault the account lookup itself may be what failed.
    signed_in = code < 500 and current_user.is_authenticated
    return render_template("error.html", code=code, heading=heading, message=message or advice, signed_in=signed_in)


def log_failure(place=None):
    """Give platform administrators a record of the fault, without any request details."""
    try:
        db.session.rollback()
        db.session.add(Audit(action=f"Server error in {place or request.endpoint or 'an unknown page'}"))
        db.session.commit()
    except Exception:
        db.session.rollback()


def register(app):
    @app.errorhandler(HTTPException)
    def http_error(error):
        if isinstance(error, (BadHost, SecurityError)):
            # No address was matched, so a page could not build its links. Do not repeat the host either.
            return BadRequest()
        if error.code == 500:
            log_failure()
        if error.response is not None or not error.code or error.code < 400 or not wants_page():
            return error
        message = None
        if isinstance(error, CSRFError):
            message = "This page was open for too long. Go back, refresh it and try again."
        elif error.code < 500 and error.description != type(error).description:
            message = error.description
        response = error.get_response()
        response.data = page(error.code, message)
        response.content_type = "text/html; charset=utf-8"
        return response
