"""Django REST endpoint and persistence tests."""

from io import BytesIO
from unittest.mock import patch

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from backend.app.models import AnalysisReport, Product, ProductListing, RiskIndicator, Seller
from backend.app.services.analysis_service import ModelsUnavailable


class TrustlensAPITests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="analyst", password="SafePassword123!")
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

    def test_authentication_is_required_for_analysis(self):
        self.client.credentials()
        response = self.client.post(reverse("analysis-seller"), {"seller": {"seller_account_age": 900}}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_registration_then_activation_then_token_login(self):
        from django.core import mail

        from backend.app.services.email_verification import read_token

        self.client.credentials()
        registration = self.client.post(reverse("auth-register"), {
            "username": "new-analyst",
            "email": "analyst@example.test",
            "password": "A-Strong-Password-48!", "password_confirm": "A-Strong-Password-48!",
        }, format="json")
        self.assertEqual(registration.status_code, status.HTTP_201_CREATED)
        self.assertFalse(registration.data["email_verified"])
        self.assertEqual(len(mail.outbox), 1)

        blocked = self.client.post(reverse("auth-login"), {
            "username": "new-analyst", "password": "A-Strong-Password-48!", "password_confirm": "A-Strong-Password-48!",
        }, format="json")
        self.assertEqual(blocked.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(blocked.data["code"], "email_not_verified")

        link = mail.outbox[0].body.split("/verify/")[1].split()[0]
        verified = self.client.get(reverse("auth-verify", kwargs={"token": link}))
        self.assertEqual(verified.status_code, status.HTTP_200_OK)
        self.assertTrue(verified.data["verified"])

        login = self.client.post(reverse("auth-login"), {
            "username": "new-analyst", "password": "A-Strong-Password-48!", "password_confirm": "A-Strong-Password-48!",
        }, format="json")
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.assertEqual(login.data["user"]["username"], "new-analyst")
        self.assertTrue(login.data["user"]["email_verified"])

    def test_seller_and_url_analysis(self):
        seller = self.client.post(reverse("analysis-seller"), {
            "seller": {"seller_id": "S1", "seller_account_age": 15, "seller_previous_reports": 4},
        }, format="json")
        self.assertEqual(seller.status_code, status.HTTP_200_OK)
        self.assertEqual(seller.data["risk_level"], "MEDIUM")
        self.assertIn("observed_facts", seller.data)

        url = self.client.post(reverse("analysis-url"), {
            "url": "http://user@192.0.2.1/verify", "domain_age_days": 3,
        }, format="json")
        self.assertEqual(url.status_code, status.HTTP_200_OK)
        self.assertEqual(url.data["level"], "HIGH")

        invalid = self.client.post(reverse("analysis-url"), {"url": "javascript:alert(1)"}, format="json")
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_price_is_rejected_before_model_call(self):
        response = self.client.post(reverse("analysis-price"), {"price": -10}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("backend.app.api.analysis_routes.analyze_price", side_effect=ModelsUnavailable("price model missing"))
    def test_price_endpoint_reports_missing_artifact(self, _mock_price):
        response = self.client.post(reverse("analysis-price"), {"price": 100, "category": "phones"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.data["code"], "models_unavailable")

    @patch("backend.app.api.fraud_routes.classify_listing", side_effect=ModelsUnavailable("models missing"))
    def test_model_dependent_endpoint_returns_503_when_models_are_missing(self, _mock_classify):
        response = self.client.post(reverse("analysis-fraud"), {"price": 100}, format="json")
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.data["code"], "models_unavailable")

    @patch("backend.app.api.analysis_routes.generate_risk_report")
    def test_complete_analysis_persists_history_and_indicators(self, mock_analyze):
        mock_analyze.return_value = {
            "product_id": "P1",
            "fraud_prediction": "Suspicious",
            "classification_probability": 0.91,
            "probability_calibrated": True,
            "classification_threshold": 0.5,
            "price_anomaly": {"product_id": "P1", "anomaly_score": 0.92, "is_anomaly": True, "reason": "unusual"},
            "seller_risk": {"seller_id": "S1", "risk_level": "HIGH", "risk_score": 80,
                            "risk_indicators": ["Multiple reports"], "observed_facts": {"seller_previous_reports": 5}},
            "url_risk": {"level": "MEDIUM", "score": 30, "indicators": ["URL has a suspicious pattern"]},
            "image_analysis": {"image_similarity_score": 0.94, "image_reuse_detected": True,
                               "number_of_similar_images": 2, "similarity_threshold_result": True},
            "risk_assessment": {"score": 88, "level": "HIGH"},
            "explanations": ["Multiple reports"],
            "model_explanations": [],
        }
        response = self.client.post(reverse("analysis-complete"), {
            "product": {"product_id": "P1", "title": "Demo phone", "category": "phones", "price": "120.00",
                        "average_market_price": "500.00", "url": "https://shop.example/product",
                        "shop_signals": {"shop_card_payment": True, "shop_domain_age_signal": 1,
                                         "shop_trustpilot_score": 2.5}},
            "seller": {"seller_id": "S1", "seller_previous_reports": 5, "seller_account_age": 20},
            "image_analysis": {"image_similarity_score": 0.94, "image_reuse_detected": True,
                               "number_of_similar_images": 2, "similarity_threshold_result": True},
        }, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Product.objects.count(), 1)
        self.assertEqual(Seller.objects.count(), 1)
        self.assertEqual(ProductListing.objects.count(), 1)
        self.assertEqual(AnalysisReport.objects.count(), 1)
        self.assertGreaterEqual(RiskIndicator.objects.count(), 4)
        report_id = response.data["id"]
        self.assertEqual(response.data["risk_level"], "HIGH")
        self.assertEqual(response.data["report_data"]["image_analysis"]["image_reuse_detected"], True)
        listing_argument = mock_analyze.call_args.args[0]
        self.assertTrue(listing_argument["shop_card_payment"])
        self.assertEqual(listing_argument["shop_domain_age_signal"], 1)

        history = self.client.get(reverse("analysis-history"))
        self.assertEqual(history.status_code, status.HTTP_200_OK)
        self.assertEqual(len(history.data["results"]), 1)
        detail = self.client.get(reverse("analysis-detail", args=[report_id]))
        self.assertEqual(detail.status_code, status.HTTP_200_OK)

    def test_image_scam_scan_creates_unknown_report_without_reference_match(self):
        buffer = BytesIO()
        Image.new("RGB", (48, 48), color=(40, 130, 90)).save(buffer, format="PNG")
        upload = SimpleUploadedFile("shop.png", buffer.getvalue(), content_type="image/png")
        response = self.client.post(reverse("analysis-scan-image"), {"image": upload}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["fraud_prediction"], "Not enough evidence")
        self.assertEqual(response.data["report_data"]["source_evidence"]["mode"], "image")
        self.assertEqual(AnalysisReport.objects.count(), 1)

    def test_image_scam_scan_rejects_non_image_upload(self):
        upload = SimpleUploadedFile("shop.txt", b"not an image", content_type="text/plain")
        response = self.client.post(reverse("analysis-scan-image"), {"image": upload}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_history_and_detail_are_scoped_to_current_user(self):
        self.assertEqual(self.client.get(reverse("analysis-history")).data["count"], 0)
        self.assertEqual(self.client.get(reverse("analysis-detail", args=[999])).status_code, status.HTTP_404_NOT_FOUND)

    def test_health_is_public(self):
        self.client.credentials()
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["database"], "ok")
