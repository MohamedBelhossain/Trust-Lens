"""Root URL configuration."""

from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("backend.app.api.auth_routes")),
    path("api/admin/", include("backend.app.api.admin_routes")),
    path("api/analysis/", include("backend.app.api.analysis_routes")),
    path("api/catalog/", include("backend.app.api.catalog_routes")),
    path("api/image/", include("backend.app.api.image_routes")),
    path("api/", include("backend.app.api.health_routes")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
