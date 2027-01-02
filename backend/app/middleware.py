"""Turn an unexpected failure on an API path into a readable JSON answer."""

from __future__ import annotations

import logging

from django.http import JsonResponse

logger = logging.getLogger(__name__)


class ApiJsonErrorMiddleware:
    """Never hand an HTML error page to an API client.

    An unhandled exception keeps its traceback in the server log; the caller gets
    a stable shape it can display, instead of a page of HTML it cannot parse.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            return self.get_response(request)
        except Exception:  # noqa: BLE001 - deliberately broad: this is the last guard
            if not request.path.startswith("/api/"):
                raise
            logger.exception("Unhandled error on %s %s", request.method, request.path)
            return JsonResponse(
                {"error": "The server could not complete this request.", "code": "server_error"},
                status=500,
            )
