"""One place for every call to a free web API. If a call fails (no internet, slow, blocked) it returns None and
the caller falls back to local data, so no page ever breaks because an API is down."""
import json
import urllib.parse
import urllib.request
from flask import current_app, has_app_context


def _cfg(name, default):
    return current_app.config.get(name, default) if has_app_context() else default


def enabled():
    return bool(_cfg("EXTERNAL_APIS_ENABLED", True))


def get_json(url, params=None, timeout=None):
    """GET a JSON document. Returns None on any problem."""
    if not enabled():
        return None
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={
        "User-Agent": _cfg("EXTERNAL_API_USER_AGENT", "ReclaimAI/1.0"), "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout or _cfg("EXTERNAL_API_TIMEOUT", 3)) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception:
        return None
