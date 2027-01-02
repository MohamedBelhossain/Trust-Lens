"""Server-side verification of Cloudflare Turnstile tokens.

The browser solves the challenge and posts the resulting token; only this
module decides whether that token is valid. Nothing in the client is trusted.
"""

from __future__ import annotations

import json
import logging
from urllib import error, parse, request

from django.conf import settings

VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
TIMEOUT_SECONDS = 8
logger = logging.getLogger(__name__)


class TurnstileUnavailable(RuntimeError):
    """Raised when the server cannot reach Cloudflare or has no secret configured."""


def turnstile_configured() -> bool:
    return bool(getattr(settings, "TURNSTILE_ENABLED", True) and getattr(settings, "TURNSTILE_SECRET_KEY", ""))


def verify_token(token: str, remote_ip: str | None = None) -> dict:
    """Return {"success": bool, "error_codes": [...], "hostname": str|None}."""
    if not getattr(settings, "TURNSTILE_ENABLED", True):
        return {"success": True, "error_codes": [], "hostname": None, "skipped": True}
    secret = getattr(settings, "TURNSTILE_SECRET_KEY", "")
    if not secret:
        raise TurnstileUnavailable("TURNSTILE_SECRET_KEY is not configured on the server.")
    if not token:
        return {"success": False, "error_codes": ["missing-input-response"], "hostname": None}
    fields = {"secret": secret, "response": token}
    if remote_ip:
        fields["remoteip"] = remote_ip
    body = parse.urlencode(fields).encode("utf-8")
    http_request = request.Request(
        VERIFY_URL, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    try:
        with request.urlopen(http_request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (error.URLError, TimeoutError, ValueError) as exc:
        raise TurnstileUnavailable("Cloudflare Turnstile could not be reached.") from exc
    codes = payload.get("error-codes") or []
    if not payload.get("success"):
        logger.info("Turnstile rejected a token: %s", codes)
    return {"success": bool(payload.get("success")), "error_codes": codes, "hostname": payload.get("hostname")}
