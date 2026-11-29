"""Price, seller, URL, complete-analysis, and history endpoints."""

from django.urls import include, path
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.app.models import AnalysisReport
from backend.app.serializers import (
    AnalysisHistorySerializer,
    AnalysisReportDetailSerializer,
    CompleteAnalysisSerializer,
    PriceAnalysisSerializer,
    SellerAnalysisSerializer,
    URLAnalysisSerializer,
)
from backend.app.services.analysis_service import ModelsUnavailable, persist_analysis_report
from backend.app.services.ml_services import analyze_price, analyze_seller, analyze_url, generate_risk_report


def _service_error(exc: ModelsUnavailable) -> Response:
    return Response({"error": str(exc), "code": "models_unavailable"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class PriceAnalysisView(APIView):
    def post(self, request):
        serializer = PriceAnalysisSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = analyze_price(serializer.validated_data)
        except ModelsUnavailable as exc:
            return _service_error(exc)
        except (RuntimeError, ValueError) as exc:
            return Response({"error": str(exc)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        return Response(result, status=status.HTTP_200_OK)


class SellerAnalysisView(APIView):
    def post(self, request):
        serializer = SellerAnalysisSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(analyze_seller(serializer.validated_data["seller"]), status=status.HTTP_200_OK)


class URLAnalysisView(APIView):
    def post(self, request):
        serializer = URLAnalysisSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        result = analyze_url(values["url"], domain_age_days=values.get("domain_age_days"))
        return Response(result, status=status.HTTP_200_OK)


class CompleteAnalysisView(APIView):
    def post(self, request):
        serializer = CompleteAnalysisSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        try:
            report_data = generate_risk_report(
                values["listing_data"], values["image_analysis"], values["seller_data"]
            )
        except ModelsUnavailable as exc:
            return _service_error(exc)
        except (RuntimeError, ValueError) as exc:
            return Response({"error": str(exc)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        report = persist_analysis_report(
            user=request.user,
            listing_data=values["listing_data"],
            seller_data=values["seller_data"],
            image_analysis=values["image_analysis"],
            report_data=report_data,
        )
        return Response(AnalysisReportDetailSerializer(report).data, status=status.HTTP_201_CREATED)


class AnalysisHistoryView(generics.ListAPIView):
    serializer_class = AnalysisHistorySerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return AnalysisReport.objects.filter(performed_by=self.request.user).select_related(
            "listing", "listing__product", "listing__seller"
        )


class AnalysisDetailView(generics.RetrieveAPIView):
    serializer_class = AnalysisReportDetailSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return AnalysisReport.objects.filter(performed_by=self.request.user).select_related(
            "listing", "listing__product", "listing__seller"
        ).prefetch_related("indicators")


urlpatterns = [
    path("", include("backend.app.api.fraud_routes")),
    path("price/", PriceAnalysisView.as_view(), name="analysis-price"),
    path("seller/", SellerAnalysisView.as_view(), name="analysis-seller"),
    path("url/", URLAnalysisView.as_view(), name="analysis-url"),
    path("complete/", CompleteAnalysisView.as_view(), name="analysis-complete"),
    path("history/", AnalysisHistoryView.as_view(), name="analysis-history"),
    path("<int:pk>/", AnalysisDetailView.as_view(), name="analysis-detail"),
]
