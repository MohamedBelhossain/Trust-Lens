"""Unauthenticated service health endpoint."""

from django.db import connection
from django.urls import path
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthView(APIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                database = "ok"
        except Exception:
            database = "unavailable"
        return Response({"status": "ok" if database == "ok" else "degraded", "database": database})


urlpatterns = [path("health/", HealthView.as_view(), name="health")]
