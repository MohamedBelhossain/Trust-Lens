"""Account, verification, profile, administration, and image-reuse tests."""

import tempfile
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from backend.app.models import Product, UserProfile

User = get_user_model()


def textured_png_bytes(seed: int, size=(160, 160)) -> bytes:
    """A photo-like image: flat colours alone are too alike for a crop test."""
    import random

    from PIL import ImageDraw

    rnd = random.Random(seed)
    image = Image.new("RGB", size, (240, 240, 235))
    draw = ImageDraw.Draw(image)
    for _ in range(14):
        x = rnd.randint(0, size[0] - 20)
        y = rnd.randint(0, size[1] - 20)
        draw.ellipse([x, y, x + rnd.randint(25, 70), y + rnd.randint(25, 70)],
                     fill=(rnd.randint(0, 255), rnd.randint(0, 255), rnd.randint(0, 255)))
    draw.rectangle([10, 10, size[0] - 10, size[1] - 10], outline=(20, 20, 20), width=3)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def png_bytes(colour=(200, 40, 40), size=(96, 96), seed=0) -> bytes:
    image = Image.new("RGB", size, colour)
    for offset in range(0, size[0], 12):
        for row in range(0, size[1], 12):
            image.putpixel(((offset + seed) % size[0], (row + seed) % size[1]), (10, 10, 10))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class AccountFlowTests(APITestCase):
    def setUp(self):
        mail.outbox.clear()

    def register(self, username="new-user", email="new@example.test"):
        return self.client.post(
            reverse("auth-register"),
            {"username": username, "email": email, "password": "A-Strong-Password-48!", "password_confirm": "A-Strong-Password-48!"},
            format="json",
        )

    def activation_token(self, message):
        return message.body.split("/verify/")[1].split()[0]

    def test_registration_creates_unverified_account_and_sends_link(self):
        response = self.register()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertFalse(response.data["email_verified"])
        self.assertNotIn("token", response.data)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/verify/", mail.outbox[0].body)
        profile = UserProfile.objects.get(user__username="new-user")
        self.assertFalse(profile.email_verified)

    def test_login_is_refused_until_the_email_is_confirmed(self):
        self.register()
        blocked = self.client.post(
            reverse("auth-login"), {"username": "new-user", "password": "A-Strong-Password-48!", "password_confirm": "A-Strong-Password-48!"}, format="json"
        )
        self.assertEqual(blocked.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(blocked.data["code"], "email_not_verified")

        token = self.activation_token(mail.outbox[0])
        self.assertEqual(self.client.get(reverse("auth-verify", kwargs={"token": token})).status_code, 200)

        allowed = self.client.post(
            reverse("auth-login"), {"username": "new-user", "password": "A-Strong-Password-48!", "password_confirm": "A-Strong-Password-48!"}, format="json"
        )
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)
        self.assertTrue(allowed.data["token"])

    def test_invalid_activation_token_is_rejected(self):
        response = self.client.get(reverse("auth-verify", kwargs={"token": "not-a-real-token"}))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["verified"])

    @override_settings(TURNSTILE_ENABLED=True, TURNSTILE_SECRET_KEY="test-secret")
    @patch("backend.app.api.auth_routes.verify_token")
    def test_registration_requires_a_successful_human_verification(self, verify):
        verify.return_value = {"success": False, "error_codes": ["invalid-input-response"], "hostname": None}
        failed = self.client.post(
            reverse("auth-register"),
            {"username": "bot", "email": "bot@example.test", "password": "A-Strong-Password-48!", "password_confirm": "A-Strong-Password-48!", "turnstile_token": "x"},
            format="json",
        )
        self.assertEqual(failed.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(failed.data["code"], "turnstile_failed")
        self.assertFalse(User.objects.filter(username="bot").exists())

        verify.return_value = {"success": True, "error_codes": [], "hostname": "localhost"}
        ok = self.client.post(
            reverse("auth-register"),
            {"username": "human", "email": "human@example.test", "password": "A-Strong-Password-48!", "password_confirm": "A-Strong-Password-48!", "turnstile_token": "good"},
            format="json",
        )
        self.assertEqual(ok.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(mail.outbox), 1)

    @override_settings(TURNSTILE_ENABLED=True, TURNSTILE_SECRET_KEY="")
    def test_registration_fails_closed_when_verification_is_unconfigured(self):
        response = self.client.post(
            reverse("auth-register"),
            {"username": "nokey", "email": "nokey@example.test", "password": "A-Strong-Password-48!", "password_confirm": "A-Strong-Password-48!", "turnstile_token": "x"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.data["code"], "turnstile_unavailable")
        self.assertFalse(User.objects.filter(username="nokey").exists())


class ProfileTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="analyst", password="SafePassword123!", email="analyst@example.test")
        UserProfile.objects.create(user=self.user, email_verified=True)
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        mail.outbox.clear()

    def test_profile_reads_and_updates_the_name(self):
        response = self.client.patch(reverse("auth-profile"), {"first_name": "Amina", "last_name": "Raji"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"]["name"], "Amina Raji")
        self.assertTrue(response.data["user"]["email_verified"])

    def test_changing_the_email_requires_a_new_confirmation(self):
        response = self.client.patch(reverse("auth-profile"), {"email": "other@example.test"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["email_changed"])
        self.assertFalse(response.data["user"]["email_verified"])
        self.assertEqual(len(mail.outbox), 1)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "other@example.test")

    def test_email_cannot_be_taken_by_another_account(self):
        User.objects.create_user(username="other", password="SafePassword123!", email="taken@example.test")
        response = self.client.patch(reverse("auth-profile"), {"email": "taken@example.test"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_change_needs_the_current_password(self):
        wrong = self.client.post(
            reverse("auth-password"),
            {"current_password": "not-it", "new_password": "Another-Strong-49!"},
            format="json",
        )
        self.assertEqual(wrong.status_code, status.HTTP_400_BAD_REQUEST)

        right = self.client.post(
            reverse("auth-password"),
            {"current_password": "SafePassword123!", "new_password": "Another-Strong-49!"},
            format="json",
        )
        self.assertEqual(right.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Another-Strong-49!"))
        self.assertTrue(right.data["token"])


class AdminPanelTests(APITestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(username="analyst", password="SafePassword123!")
        UserProfile.objects.create(user=self.analyst, email_verified=True)
        self.admin = User.objects.create_user(username="chief", password="SafePassword123!", is_staff=True)
        UserProfile.objects.create(user=self.admin, email_verified=True)

    def authenticate(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_admin_endpoints_reject_regular_accounts(self):
        self.authenticate(self.analyst)
        for name in ("admin-summary", "admin-users", "admin-reports", "admin-products"):
            self.assertEqual(self.client.get(reverse(name)).status_code, status.HTTP_403_FORBIDDEN, name)

    def test_admin_can_list_users_and_reports(self):
        self.authenticate(self.admin)
        users = self.client.get(reverse("admin-users"))
        self.assertEqual(users.status_code, status.HTTP_200_OK)
        self.assertEqual(users.data["count"], 2)
        self.assertEqual(self.client.get(reverse("admin-reports")).status_code, status.HTTP_200_OK)

    def test_admin_can_create_edit_and_delete_a_product(self):
        self.authenticate(self.admin)
        created = self.client.post(
            reverse("admin-products"),
            {"title": "Demo headphones", "category": "Electronics", "price": "59.90", "currency": "USD"},
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        product_id = created.data["id"]

        edited = self.client.patch(reverse("admin-product-detail", kwargs={"pk": product_id}), {"title": "Renamed"}, format="json")
        self.assertEqual(edited.status_code, status.HTTP_200_OK)
        self.assertEqual(edited.data["title"], "Renamed")

        deleted = self.client.delete(reverse("admin-product-detail", kwargs={"pk": product_id}))
        self.assertEqual(deleted.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Product.objects.filter(pk=product_id).exists())

    def test_admin_cannot_deactivate_their_own_account(self):
        self.authenticate(self.admin)
        response = self.client.patch(reverse("admin-user-detail", kwargs={"pk": self.admin.pk}), {"is_active": False}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ImageReuseTests(APITestCase):
    """The visible promise: an image already in the catalogue is found again."""

    def setUp(self):
        self.media = tempfile.TemporaryDirectory()
        self.addCleanup(self.media.cleanup)
        self.override = override_settings(MEDIA_ROOT=self.media.name)
        self.override.enable()
        self.addCleanup(self.override.disable)

        self.user = User.objects.create_user(username="analyst", password="SafePassword123!")
        UserProfile.objects.create(user=self.user, email_verified=True)
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

        shared = png_bytes((210, 60, 90), seed=3)
        self.product = Product.objects.create(external_id="cat-1", title="Red scarf", category="Mode", price="19.90")
        self.product.image.save("red-scarf.png", SimpleUploadedFile("red-scarf.png", shared), save=True)
        self.shared_image = shared

        other = Product.objects.create(external_id="cat-2", title="Blue kettle", category="Maison", price="34.00")
        other.image.save("blue-kettle.png", SimpleUploadedFile("blue-kettle.png", png_bytes((20, 40, 220), seed=7)), save=True)

        patterned = Product.objects.create(external_id="cat-3", title="Patterned lamp", category="Maison", price="42.00")
        patterned.image.save("patterned-lamp.png", SimpleUploadedFile("patterned-lamp.png", textured_png_bytes(1)), save=True)
        self.patterned_image = textured_png_bytes(1)

    def upload(self, payload):
        return self.client.post(
            reverse("analysis-scan-image"),
            {"image": SimpleUploadedFile("query.png", payload, content_type="image/png")},
            format="multipart",
        )

    def test_products_store_a_64_bit_hash_and_an_embedding(self):
        product = Product.objects.get(external_id="cat-1")
        self.assertEqual(len(product.image_hash), 16)
        self.assertIsNotNone(product.image_embedding)

    def test_products_store_local_tile_hashes(self):
        product = Product.objects.get(external_id="cat-1")
        self.assertEqual(len(product.tile_hashes), 9)
        self.assertTrue(all(len(value) == 16 for value in product.tile_hashes))

    def test_a_cropped_copy_still_ranks_the_catalogue_image_first(self):
        image = Image.open(BytesIO(self.patterned_image))
        cropped = image.crop((0, 0, int(image.width * 0.8), int(image.height * 0.8)))
        buffer = BytesIO()
        cropped.save(buffer, format="PNG")
        response = self.upload(buffer.getvalue())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        matches = [row for row in response.data["report_data"]["image_reuse"]["matches"] if row["kind"] == "catalog"]
        self.assertTrue(matches)
        self.assertEqual(matches[0]["title"], "Patterned lamp")

    def test_a_photo_pasted_onto_another_background_still_finds_its_product(self):
        from person1_image_intelligence.src.image_transforms import composite_background

        product = Product.objects.get(external_id="cat-3")
        background = Product.objects.get(external_id="cat-1")
        with Image.open(product.image.path) as source, Image.open(background.image.path) as canvas:
            composited = composite_background(source.convert("RGB"), canvas.convert("RGB"))
        buffer = BytesIO()
        composited.save(buffer, format="PNG")
        response = self.upload(buffer.getvalue())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        matches = [row for row in response.data["report_data"]["image_reuse"]["matches"] if row["kind"] == "catalog"]
        self.assertTrue(matches)
        self.assertEqual(matches[0]["title"], "Patterned lamp")

    def test_uploading_a_catalogue_image_reports_the_reuse(self):
        response = self.upload(self.shared_image)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        reuse = response.data["report_data"]["image_reuse"]
        self.assertGreaterEqual(reuse["same_image_count"], 1)
        self.assertIn("This image also appears in", reuse["sentence"])
        titles = [match["title"] for match in reuse["matches"]]
        self.assertIn("Red scarf", titles)
        self.assertEqual(response.data["risk_level"], "HIGH")

    def test_an_unknown_image_is_not_reported_as_a_match(self):
        # A photograph-like image, not a flat colour: a flat colour scores high against
        # any catalogue of flat colours, which says nothing about real photographs.
        response = self.upload(textured_png_bytes(99))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        reuse = response.data["report_data"]["image_reuse"]
        self.assertEqual(reuse["same_image_count"], 0)
        self.assertNotIn("Red scarf", [match["title"] for match in reuse["matches"]])

    def test_oversized_uploads_are_rejected(self):
        big = SimpleUploadedFile("big.png", b"0" * (11 * 1024 * 1024), content_type="image/png")
        response = self.client.post(reverse("analysis-scan-image"), {"image": big}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)


class PriceExpectationTests(APITestCase):
    """The trained expected-price model is loaded and answers in a usable shape."""

    def test_estimator_returns_an_expected_price_and_a_band(self):
        from person2_fraud_intelligence.src.price_model import PriceEstimator

        model = PriceEstimator.load("person2_fraud_intelligence/models/price_estimator_v1.joblib")
        result = model.estimate("white hanging heart t-light holder", price=1.0, currency="USD")
        self.assertTrue(result["available"])
        low, high = result["expected_range"]
        self.assertLessEqual(low, result["expected_price"])
        self.assertLessEqual(result["expected_price"], high)
        self.assertTrue(result["below_expectation"])
        self.assertLess(result["relative_deviation"], -0.5)

    def test_an_unfamiliar_description_gets_a_wider_band_and_a_pulled_expectation(self):
        from person2_fraud_intelligence.src.price_model import PriceEstimator

        model = PriceEstimator.load("person2_fraud_intelligence/models/price_estimator_v1.joblib")
        familiar = model.estimate("white hanging heart t-light holder", price=1.0)
        unfamiliar = model.estimate("zorbulon quantum flux calibrator", price=1.0)
        familiar_width = familiar["expected_range"][1] - familiar["expected_range"][0]
        unfamiliar_width = unfamiliar["expected_range"][1] - unfamiliar["expected_range"][0]
        self.assertGreater(unfamiliar["novelty"]["unseen_word_fraction"], familiar["novelty"]["unseen_word_fraction"])
        self.assertGreater(unfamiliar_width, familiar_width)
        self.assertLess(unfamiliar["novelty"]["weight_on_model"], familiar["novelty"]["weight_on_model"])

    def test_price_endpoint_includes_the_model_expectation(self):
        from unittest.mock import patch

        class FakeDetector:
            def analyze(self, listing):
                return {"anomaly_score": 0.9, "is_anomaly": True, "reason": "test detector"}

        user = User.objects.create_user(username="pricer", password="SafePassword123!")
        UserProfile.objects.create(user=user, email_verified=True)
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        with patch("backend.app.services.ml_services.get_price_detector", return_value=FakeDetector()):
            response = self.client.post(
                reverse("analysis-price"),
                {"price": "1.00", "currency": "USD", "title": "white hanging heart t-light holder"},
                format="json",
            )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expectation = response.data["price_expectation"]
        self.assertTrue(expectation["available"])
        self.assertGreater(expectation["expected_price"], 0)
        self.assertTrue(expectation["below_expectation"])


class UsernameRegistrationTests(APITestCase):
    """A username is chosen at sign-up, unique, and sign-in also accepts the email."""

    def setUp(self):
        mail.outbox.clear()

    def register(self, **overrides):
        payload = {
            "username": "personal",
            "email": "personal@example.test",
            "password": "A-Strong-Password-48!",
            "password_confirm": "A-Strong-Password-48!",
        }
        payload.update(overrides)
        return self.client.post(reverse("auth-register"), payload, format="json")

    def test_username_is_required(self):
        response = self.register(username="")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    def test_username_must_be_unique(self):
        self.assertEqual(self.register().status_code, status.HTTP_201_CREATED)
        duplicate = self.register(username="PERSONAL", email="second@example.test")
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("already taken", str(duplicate.data["username"][0]).lower())

    def test_the_two_passwords_must_match(self):
        response = self.register(password_confirm="A-Different-Password-49!")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("do not match", str(response.data).lower())

    def test_login_accepts_the_email_after_activation(self):
        created = self.register()
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertFalse(created.data["email_verified"])

        token = mail.outbox[0].body.split("/verify/")[1].split()[0]
        self.assertEqual(self.client.get(reverse("auth-verify", kwargs={"token": token})).status_code, 200)

        login = self.client.post(
            reverse("auth-login"),
            {"username": "personal@example.test", "password": "A-Strong-Password-48!"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.assertTrue(login.data["token"])
        self.assertEqual(login.data["user"]["username"], "personal")

    def test_the_same_email_cannot_register_twice(self):
        self.assertEqual(self.register().status_code, 201)
        second = self.register(username="another")
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", second.data)


class UrlClassifierTests(APITestCase):
    """The merged URL model is installed, scored, and attached to the URL endpoint."""

    def test_model_reports_cross_validated_metrics(self):
        from person2_fraud_intelligence.src.url_classifier import UrlRiskClassifier

        model = UrlRiskClassifier.load("person2_fraud_intelligence/models/url_risk_classifier_v1.joblib")
        self.assertGreaterEqual(model.metrics["rows"], 4000)
        self.assertGreater(model.metrics["roc_auc"]["mean"], 0.85)
        self.assertEqual(len(model.metrics["folds"]), 5)

    def test_url_endpoint_includes_the_model_probability(self):
        user = User.objects.create_user(username="urler", password="SafePassword123!")
        UserProfile.objects.create(user=user, email_verified=True)
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.post(
            reverse("analysis-url"), {"url": "http://198.51.100.9/login/verify-account-now"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["url_model"]["available"])
        self.assertGreater(response.data["url_model"]["scam_probability"], 0.5)


class ImageRobustnessTests(APITestCase):
    """Bad input is refused with a readable message, never a server error."""

    def setUp(self):
        self.media = tempfile.TemporaryDirectory()
        self.addCleanup(self.media.cleanup)
        self.override = override_settings(MEDIA_ROOT=self.media.name)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.user = User.objects.create_user(username="robust", password="SafePassword123!")
        UserProfile.objects.create(user=self.user, email_verified=True)
        token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def upload(self, payload, name="query.png", content_type="image/png"):
        return self.client.post(
            reverse("analysis-scan-image"),
            {"image": SimpleUploadedFile(name, payload, content_type=content_type)},
            format="multipart",
        )

    def test_a_file_that_is_not_an_image_is_refused(self):
        response = self.upload(b"this is not a picture", name="notes.png")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)

    def test_a_truncated_png_is_refused(self):
        whole = png_bytes((10, 120, 200), seed=5)
        response = self.upload(whole[: len(whole) // 3])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_an_empty_catalogue_reports_no_match_instead_of_failing(self):
        response = self.upload(png_bytes((120, 20, 200), seed=9))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        reuse = response.data["report_data"]["image_reuse"]
        self.assertEqual(reuse["same_image_count"], 0)
        self.assertEqual(reuse["products_compared"], 0)
        self.assertIn("not found", reuse["sentence"])
        self.assertEqual(response.data["risk_level"], "UNKNOWN")

    def test_a_second_search_reflects_a_new_product_without_restart(self):
        first = self.upload(png_bytes((15, 15, 15), seed=13))
        self.assertEqual(first.data["report_data"]["image_reuse"]["same_image_count"], 0)
        product = Product.objects.create(external_id="late-1", title="Late arrival", category="Maison", price="9.90")
        product.image.save("late.png", SimpleUploadedFile("late.png", png_bytes((15, 15, 15), seed=13)), save=True)
        second = self.upload(png_bytes((15, 15, 15), seed=13))
        self.assertGreaterEqual(second.data["report_data"]["image_reuse"]["same_image_count"], 1)


class ShopScanUrlModelTests(APITestCase):
    """The address model is part of a shop-link review, not only the URL endpoint."""

    def test_score_url_returns_a_probability_for_a_shop_address(self):
        from backend.app.services.ml_services import score_url

        result = score_url("http://secure-shop-verify-login.example-account.top/checkout")
        self.assertTrue(result["available"])
        self.assertGreaterEqual(result["scam_probability"], 0.0)
        self.assertLessEqual(result["scam_probability"], 1.0)
        self.assertIn(result["level"], {"LOW", "MEDIUM", "HIGH"})

    def test_score_url_says_so_when_the_address_is_unusable(self):
        from backend.app.services.ml_services import score_url

        result = score_url("javascript:alert(1)")
        self.assertFalse(result["available"])


class AuthThrottleTests(APITestCase):
    """Guessing at sign-in or mass-registering is slowed down per address."""

    def setUp(self):
        from django.core.cache import cache

        cache.clear()

    @override_settings(REST_FRAMEWORK={
        "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.TokenAuthentication"],
        "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
        "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
        "DEFAULT_THROTTLE_RATES": {"login": "3/min"},
    })
    def test_repeated_failed_logins_are_throttled(self):
        from django.core.cache import cache

        cache.clear()
        payload = {"username": "nobody", "password": "wrong-password"}
        codes = [self.client.post(reverse("auth-login"), payload, format="json").status_code for _ in range(5)]
        self.assertIn(status.HTTP_429_TOO_MANY_REQUESTS, codes)
        self.assertEqual(codes[0], status.HTTP_401_UNAUTHORIZED)


class ApiErrorShapeTests(APITestCase):
    """An API caller always receives JSON, even when something breaks."""

    def test_an_unexpected_failure_on_an_api_path_returns_json(self):
        from django.test import RequestFactory

        from backend.app.middleware import ApiJsonErrorMiddleware

        def boom(request):
            raise RuntimeError("something broke")

        request = RequestFactory().get("/api/analysis/scan-image/")
        response = ApiJsonErrorMiddleware(boom)(request)
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response["Content-Type"], "application/json")
        import json

        self.assertEqual(json.loads(response.content)["code"], "server_error")

    def test_a_failure_outside_the_api_is_not_swallowed(self):
        from django.test import RequestFactory

        from backend.app.middleware import ApiJsonErrorMiddleware

        def boom(request):
            raise RuntimeError("page broke")

        request = RequestFactory().get("/admin/")
        with self.assertRaises(RuntimeError):
            ApiJsonErrorMiddleware(boom)(request)


class ImageTransformTests(APITestCase):
    """The benchmark transforms must stay deterministic and keep their shape rules."""

    def setUp(self):
        from person1_image_intelligence.src.image_transforms import composite_background

        self.image = Image.open(BytesIO(textured_png_bytes(5, size=(200, 160)))).convert("RGB")
        self.background = Image.open(BytesIO(textured_png_bytes(6, size=(200, 160)))).convert("RGB")
        self.composite_background = composite_background

    def test_resize_and_recompress_halves_the_image(self):
        from person1_image_intelligence.src.image_transforms import resize_jpeg

        out = resize_jpeg(self.image)
        self.assertEqual(out.size, (100, 80))

    def test_crops_keep_the_expected_fraction(self):
        from person1_image_intelligence.src.image_transforms import centre_crop, corner_crop

        self.assertEqual(corner_crop(self.image).size, (160, 128))
        self.assertEqual(centre_crop(self.image).size, (140, 112))

    def test_rotate_expands_the_canvas_and_mirror_keeps_the_size(self):
        from person1_image_intelligence.src.image_transforms import mirror, rotate

        rotated = rotate(self.image)
        self.assertGreater(rotated.width, self.image.width)
        self.assertEqual(mirror(self.image).size, self.image.size)

    def test_grayscale_keeps_three_channels(self):
        from person1_image_intelligence.src.image_transforms import grayscale

        out = grayscale(self.image)
        self.assertEqual(out.mode, "RGB")
        pixel = out.getpixel((10, 10))
        self.assertEqual(pixel[0], pixel[1])

    def test_composite_keeps_the_canvas_size(self):
        out = self.composite_background(self.image, self.background)
        self.assertEqual(out.size, self.image.size)
