"""URL conf for the hosted deployment: project routes, media, static files, SPA.

The Vite build puts hashed bundles under ``assets/`` and the files from
``public/`` (product screenshots, fonts, favicon) at the build root, so the
catch-all first serves any real file from ``frontend/dist`` and only then falls
back to ``index.html`` for client-side routes.
"""

import mimetypes
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from django.urls import re_path
from django.views.static import serve

from backend.config.urls import urlpatterns as project_urlpatterns

BASE = Path(settings.BASE_DIR)
DIST = (BASE / "frontend" / "dist").resolve()
INDEX = DIST / "index.html"

EXTRA_TYPES = {
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".svg": "image/svg+xml",
    ".webp": "image/webp",
    ".avif": "image/avif",
    ".json": "application/json",
}


def spa(request, *args, **kwargs):
    if not INDEX.exists():
        raise Http404("frontend build missing")
    return FileResponse(open(INDEX, "rb"), content_type="text/html")


def dist_file(request, path=""):
    """Serve a real file from the build directory, otherwise the SPA shell."""
    if path:
        candidate = (DIST / path).resolve()
        if str(candidate).startswith(str(DIST)) and candidate.is_file():
            content_type = EXTRA_TYPES.get(candidate.suffix.lower()) or mimetypes.guess_type(candidate.name)[0]
            return FileResponse(open(candidate, "rb"), content_type=content_type or "application/octet-stream")
    return spa(request)


urlpatterns = list(project_urlpatterns) + [
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    re_path(r"^(?!api/|admin/|media/|static/)(?P<path>.*)$", dist_file),
]
