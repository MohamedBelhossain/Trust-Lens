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
    ShopScanSerializer,
    URLAnalysisSerializer,
)
from backend.app.services.analysis_service import ModelsUnavailable, persist_analysis_report
from backend.app.services.shop_scanner import ScanError, scan_shop_page
from person1_image_intelligence.src.image_hashing import perceptual_hash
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


class ShopScanView(APIView):
    """Fetch a public shop page, extract evidence, and save its review report."""

    def post(self, request):
        serializer = ShopScanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            scanned = scan_shop_page(serializer.validated_data["url"])
            listing = scanned["listing_data"]
            image_analysis = None
            fingerprint = scanned["evidence"].get("image_fingerprint")
            if fingerprint:
                previous = AnalysisReport.objects.filter(performed_by=request.user).exclude(report_data={}).order_by("-created_at")[:500]
                candidates = []
                for old in previous:
                    old_evidence = (old.report_data or {}).get("source_evidence") or {}
                    old_fingerprint = old_evidence.get("image_fingerprint")
                    if isinstance(old_fingerprint, str) and len(old_fingerprint) == 16 and old_evidence.get("domain") != scanned["evidence"].get("domain"):
                        candidates.append((old, old_fingerprint))
                matches = [(old, 1 - (int(fingerprint, 16) ^ int(old_fingerprint, 16)).bit_count() / 64) for old, old_fingerprint in candidates]
                best = max(matches, key=lambda pair: pair[1], default=(None, 0.0))
                image_analysis = {
                    "image_similarity_score": round(best[1], 4) if best[0] else None,
                    "image_reuse_detected": bool(best[1] >= 0.90) if best[0] else None,
                    "number_of_similar_images": sum(score >= 0.90 for _, score in matches) if best[0] else None,
                    "similarity_threshold_result": bool(best[1] >= 0.90) if best[0] else None,
                    "source": "TRUSTLENS perceptual hash compared with saved checks from other shop domains",
                }
                scanned["evidence"]["image_match_count"] = image_analysis["number_of_similar_images"]
                scanned["evidence"]["images_compared_count"] = len(candidates)
                scanned["evidence"]["image_match_scope"] = "Saved checks from other shop domains"
                if best[0]:
                    scanned["evidence"]["not_observed"] = [item for item in scanned["evidence"]["not_observed"] if item != "image reuse comparison"]
            report_data = generate_risk_report(listing, image_analysis or {}, {})
        except ScanError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except ModelsUnavailable as exc:
            return _service_error(exc)
        except (RuntimeError, ValueError) as exc:
            return Response({"error": str(exc)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        report_data["source_evidence"] = scanned["evidence"]
        report = persist_analysis_report(
            user=request.user, listing_data=listing, seller_data={}, image_analysis=image_analysis, report_data=report_data
        )
        return Response(AnalysisReportDetailSerializer(report).data, status=status.HTTP_201_CREATED)


class ImageShopScanView(APIView):
    """Assess a submitted shop/listing image using the scam model and known image reuse."""

    max_file_bytes = 10 * 1024 * 1024

    def post(self, request):
        image = request.FILES.get("image")
        if image is None:
            return Response({"image": ["Upload a shop or product screenshot to check."]}, status=status.HTTP_400_BAD_REQUEST)
        if image.size > self.max_file_bytes:
            return Response({"error": "Choose an image smaller than 10 MB."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        try:
            image_hash = perceptual_hash(image)
            fingerprint = f"{int.from_bytes(image_hash.astype('uint8').flatten().tobytes(), 'big'):016x}"
            known = []
            suspicious_reports = AnalysisReport.objects.filter(fraud_prediction="Suspicious").only("report_data").order_by("-created_at")[:2000]
            for old in suspicious_reports:
                old_hash = ((old.report_data or {}).get("source_evidence") or {}).get("image_fingerprint")
                if isinstance(old_hash, str) and len(old_hash) == 16:
                    score = 1 - (int(fingerprint, 16) ^ int(old_hash, 16)).bit_count() / 64
                    known.append(score)
            image_analysis = {
                "image_similarity_score": round(max(known), 4) if known else None,
                "image_reuse_detected": any(score >= 0.90 for score in known) if known else None,
                "number_of_similar_images": sum(score >= 0.90 for score in known) if known else None,
                "similarity_threshold_result": any(score >= 0.90 for score in known) if known else None,
                "source": "Perceptual image hash compared with previously flagged TRUSTLENS images",
            }
            listing = {
                "product_id": f"image-review-{request.user.pk}-{fingerprint}",
                "listing_id": f"image-review-{request.user.pk}-{fingerprint}",
                "title": "Image-based scam review",
                "category": "User-submitted image",
            }
            best_match = max(known, default=0.0)
            flagged_match = best_match >= 0.90
            report_data = {
                "product_id": listing["product_id"],
                "fraud_prediction": "Suspicious" if flagged_match else "Not enough evidence",
                "classification_probability": None,
                "probability_calibrated": None,
                "classification_probability_note": "Image-only comparison; no fraud probability is available.",
                "price_anomaly": {"is_anomaly": None, "anomaly_score": None, "reason": "No listing price was supplied."},
                "seller_risk": {"risk_level": "UNKNOWN", "risk_score": None, "risk_indicators": [], "observed_facts": {}},
                "url_risk": {"level": "UNKNOWN", "score": None, "indicators": []},
                "image_analysis": image_analysis,
                "risk_assessment": {
                    "score": 85 if flagged_match else None,
                    "level": "HIGH" if flagged_match else "UNKNOWN",
                    "methodology": "known flagged-image match" if flagged_match else "image-only check; no known flagged-image match",
                    "weights": {"image": 1.0} if flagged_match else {},
                    "active_signals": ["image"] if flagged_match else [],
                    "score_note": "High-priority review signal from a visual match, not proof of fraud." if flagged_match else "A new image without a known match cannot establish whether a shop is safe.",
                },
                "explanations": [
                    "This image closely matches an image attached to a previously flagged TRUSTLENS report. Verify the shop and image source before proceeding."
                    if flagged_match else
                    "No image match was found in previously flagged reports. TRUSTLENS cannot determine shop legitimacy from an unrecognized image alone."
                ],
                "model_explanations": [],
            }
        except (RuntimeError, ValueError) as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        report_data["source_evidence"] = {
            "mode": "image",
            "image_fingerprint": fingerprint,
            "known_flagged_images_compared": len(known),
            "known_flagged_image_matches": image_analysis["number_of_similar_images"],
            "limitations": [
                "A visual match is a warning signal, not proof of a scam.",
                "A new image with no known match cannot be verified as safe from pixels alone.",
                "Upload a screenshot showing the shop URL for a stronger combined review.",
            ],
        }
        report = persist_analysis_report(
            user=request.user, listing_data=listing, seller_data={}, image_analysis=image_analysis, report_data=report_data
        )
        return Response(AnalysisReportDetailSerializer(report).data, status=status.HTTP_201_CREATED)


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
    path("scan/", ShopScanView.as_view(), name="analysis-scan"),
    path("scan-image/", ImageShopScanView.as_view(), name="analysis-scan-image"),
    path("history/", AnalysisHistoryView.as_view(), name="analysis-history"),
    path("<int:pk>/", AnalysisDetailView.as_view(), name="analysis-detail"),
]
