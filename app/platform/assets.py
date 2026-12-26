"""Put a fingerprint in the address of each static file, so a deployment never leaves people on old scripts or styles.

The exported game is left out. It checks its own large files with an ETag, and a new address would download them again.
"""
import hashlib
import os

seen = {}


def version(app, filename):
    if not filename or filename.startswith("games/"):
        return None
    path = os.path.join(app.static_folder, *filename.split("/"))
    try:
        changed = os.stat(path).st_mtime_ns
    except (OSError, ValueError):
        return None
    if seen.get(path, (None,))[0] != changed:
        with open(path, "rb") as file:
            seen[path] = changed, hashlib.file_digest(file, "sha256").hexdigest()[:12]
    return seen[path][1]


def register(app):
    @app.url_defaults
    def fingerprint(endpoint, values):
        if endpoint == "static" and "v" not in values and (mark := version(app, values.get("filename"))):
            values["v"] = mark
