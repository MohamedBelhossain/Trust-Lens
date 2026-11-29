"""Fraud-classification endpoint."""

from django.urls import path
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.app.serializers import FraudPredictionSerializer
from backend.app.services.analysis_service import ModelsUnavailable
from backend.app.services.ml_services import classify_listing


class FraudClassificationView(APIView):
    def post(self, request):
        serializer = FraudPredictionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            prediction = classify_listing(serializer.validated_data)
        except ModelsUnavailable as exc:
            return Response({"error": str(exc), "code": "models_unavailable"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except (RuntimeError, ValueError) as exc:
            return Response({"error": str(exc)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        return Response(prediction, status=status.HTTP_200_OK)


urlpatterns = [path("fraud/", FraudClassificationView.as_view(), name="analysis-fraud")]
