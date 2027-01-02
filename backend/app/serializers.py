"""Request and response validation for the TRUSTLENS API."""

import re
import secrets
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import AnalysisReport, Product, RiskIndicator

User = get_user_model()


class ShopSignalsSerializer(serializers.Serializer):
    """Optional observed website attributes used by the shop classifier."""

    shop_domain_length = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    shop_tld_length = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    shop_www_present = serializers.BooleanField(required=False, allow_null=True)
    shop_url_digit_count = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    shop_url_letter_count = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    shop_url_dot_count = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    shop_url_hyphen_count = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    shop_card_payment = serializers.BooleanField(required=False, allow_null=True)
    shop_refund_payment = serializers.BooleanField(required=False, allow_null=True)
    shop_cash_on_delivery = serializers.BooleanField(required=False, allow_null=True)
    shop_crypto_payment = serializers.BooleanField(required=False, allow_null=True)
    shop_contact_email_type = serializers.IntegerField(required=False, allow_null=True, min_value=0, max_value=3)
    shop_has_logo = serializers.BooleanField(required=False, allow_null=True)
    shop_ssl_issuer = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=200)
    shop_ssl_organization = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=200)
    shop_ssl_org_id = serializers.IntegerField(required=False, allow_null=True, min_value=1, max_value=11)
    shop_domain_age_signal = serializers.IntegerField(required=False, allow_null=True, min_value=0, max_value=2)
    shop_has_trustpilot = serializers.BooleanField(required=False, allow_null=True)
    shop_trustpilot_score = serializers.FloatField(required=False, allow_null=True, min_value=0, max_value=5)
    shop_has_sitejabber = serializers.BooleanField(required=False, allow_null=True)
    shop_in_tranco = serializers.BooleanField(required=False, allow_null=True)
    shop_tranco_rank = serializers.IntegerField(required=False, allow_null=True, min_value=1)


class UserSerializer(serializers.ModelSerializer):
    email_verified = serializers.SerializerMethodField()
    name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "name", "is_staff", "email_verified", "date_joined")
        read_only_fields = ("id", "username", "is_staff", "email_verified", "date_joined", "name")

    def get_email_verified(self, obj) -> bool:
        profile = getattr(obj, "profile", None)
        return bool(profile and profile.email_verified)

    def get_name(self, obj) -> str:
        return obj.get_full_name() or obj.get_username()


class ProfileUpdateSerializer(serializers.Serializer):
    """Profile edits: name always, email only through the verification flow."""

    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(required=False)

    def validate_email(self, value: str) -> str:
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exclude(pk=self.context["user"].pk).exists():
            raise serializers.ValidationError("That email address is already in use.")
        return value


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(trim_whitespace=False)
    new_password = serializers.CharField(trim_whitespace=False)

    def validate(self, attrs):
        user = self.context["user"]
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({"current_password": "Your current password is not correct."})
        validate_password(attrs["new_password"], user)
        return attrs


class AdminUserSerializer(serializers.ModelSerializer):
    email_verified = serializers.SerializerMethodField()
    report_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "is_active", "is_staff", "date_joined", "last_login", "email_verified", "report_count")
        read_only_fields = ("id", "username", "date_joined", "last_login", "email_verified", "report_count")

    def get_email_verified(self, obj) -> bool:
        profile = getattr(obj, "profile", None)
        return bool(profile and profile.email_verified)


class RegistrationSerializer(serializers.ModelSerializer):
    """An account is a username, an email address and a password given twice."""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False, required=True)
    username = serializers.CharField(required=True, max_length=30, min_length=3)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password", "password_confirm")
        read_only_fields = ("id",)

    def validate_username(self, value: str) -> str:
        value = (value or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9._-]{3,30}", value):
            raise serializers.ValidationError(
                "Use 3 to 30 characters: letters, numbers, dots, dashes or underscores."
            )
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("That username is already taken.")
        return value

    def validate_email(self, value: str) -> str:
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account already uses this email address.")
        return value

    def validate_password(self, value: str) -> str:
        validate_password(value, self.instance)
        return value

    def validate(self, attrs):
        password = attrs.get("password") or ""
        confirm = attrs.get("password_confirm") or ""
        if password != confirm:
            raise serializers.ValidationError({"password_confirm": ["The two passwords do not match."]})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm", None)
        validated_data["username"] = validated_data["username"].strip()
        return User.objects.create_user(**validated_data)


def _derived_username(email: str) -> str:
    """A stable, readable handle derived from the address, never shown as a field."""
    base = re.sub(r"[^a-z0-9._-]+", "", email.split("@")[0].lower())[:24] or "member"
    candidate = base
    while User.objects.filter(username__iexact=candidate).exists():
        candidate = f"{base}{secrets.randbelow(9000) + 1000}"
    return candidate


class ListingFieldsSerializer(serializers.Serializer):
    product_id = serializers.CharField(max_length=200, required=False, allow_blank=True)
    listing_id = serializers.CharField(max_length=200, required=False, allow_blank=True)
    title = serializers.CharField(max_length=300, required=False, allow_blank=True)
    category = serializers.CharField(max_length=120, required=False, allow_blank=True)
    price = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True, min_value=Decimal("0"))
    currency = serializers.RegexField(regex=r"^[A-Za-z]{3}$", required=False, allow_null=True)
    average_market_price = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True, min_value=Decimal("0"))
    seller_id = serializers.CharField(max_length=200, required=False, allow_blank=True)
    seller_account_age = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    seller_listing_count = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    seller_previous_reports = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    seller_suspicious_listings = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    seller_listing_frequency = serializers.FloatField(required=False, allow_null=True, min_value=0)
    inconsistent_seller_information = serializers.BooleanField(required=False, allow_null=True)
    url_domain_age = serializers.FloatField(required=False, allow_null=True, min_value=0)
    image_similarity_score = serializers.FloatField(required=False, allow_null=True, min_value=0, max_value=1)
    image_reuse_detected = serializers.BooleanField(required=False, allow_null=True)
    number_of_similar_images = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    similarity_threshold_result = serializers.BooleanField(required=False, allow_null=True)
    url = serializers.CharField(max_length=2048, required=False, allow_blank=True)
    shop_signals = ShopSignalsSerializer(required=False)

    def validate(self, attrs):
        signals = attrs.pop("shop_signals", {})
        if attrs.get("currency"):
            attrs["currency"] = attrs["currency"].upper()
        return {**attrs, **signals}


class PriceAnalysisSerializer(ListingFieldsSerializer):
    price = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0"))

    def validate_price(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value


class FraudPredictionSerializer(ListingFieldsSerializer):
    price = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0"))

    def validate_price(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value


class SellerInputSerializer(serializers.Serializer):
    seller_id = serializers.CharField(max_length=200, required=False, allow_blank=True)
    seller_account_age = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    seller_listing_count = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    seller_previous_reports = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    seller_suspicious_listings = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    seller_listing_frequency = serializers.FloatField(required=False, allow_null=True, min_value=0)
    inconsistent_seller_information = serializers.BooleanField(required=False, allow_null=True)


class SellerAnalysisSerializer(serializers.Serializer):
    seller = SellerInputSerializer()


class URLAnalysisSerializer(serializers.Serializer):
    url = serializers.CharField(max_length=2048)
    domain_age_days = serializers.FloatField(required=False, allow_null=True, min_value=0)

    def validate_url(self, value: str) -> str:
        return _validate_http_url(value)


class ShopScanSerializer(serializers.Serializer):
    url = serializers.CharField(max_length=2048)

    def validate_url(self, value):
        return _validate_http_url(value)


class ProductInputSerializer(serializers.Serializer):
    product_id = serializers.CharField(max_length=200, required=False, allow_blank=True)
    listing_id = serializers.CharField(max_length=200, required=False, allow_blank=True)
    title = serializers.CharField(max_length=300, required=False, allow_blank=True)
    category = serializers.CharField(max_length=120, required=False, allow_blank=True)
    price = serializers.DecimalField(max_digits=14, decimal_places=2, required=True, min_value=Decimal("0"))
    currency = serializers.RegexField(regex=r"^[A-Za-z]{3}$", required=False, allow_null=True)
    average_market_price = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True, min_value=Decimal("0"))
    url = serializers.CharField(max_length=2048, required=False, allow_blank=True)
    url_domain_age = serializers.FloatField(required=False, allow_null=True, min_value=0)
    shop_signals = ShopSignalsSerializer(required=False)

    def validate_price(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value

    def validate(self, attrs):
        signals = attrs.pop("shop_signals", {})
        if attrs.get("currency"):
            attrs["currency"] = attrs["currency"].upper()
        return {**attrs, **signals}


class ImageAnalysisSerializer(serializers.Serializer):
    image_similarity_score = serializers.FloatField(required=False, allow_null=True, min_value=0, max_value=1)
    image_reuse_detected = serializers.BooleanField(required=False, allow_null=True)
    number_of_similar_images = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    similarity_threshold_result = serializers.BooleanField(required=False, allow_null=True)


class CompleteAnalysisSerializer(serializers.Serializer):
    product = ProductInputSerializer()
    seller = SellerInputSerializer(required=False)
    url = serializers.CharField(max_length=2048, required=False, allow_blank=True)
    image_analysis = ImageAnalysisSerializer(required=False, allow_null=True)

    def validate(self, attrs):
        product = dict(attrs["product"])
        seller = dict(attrs.get("seller") or {})
        url = attrs.get("url") or product.get("url", "")
        if url:
            product["url"] = url
        product["url"] = _validate_http_url(product.get("url", "")) if product.get("url") else ""
        listing_data = {**product, **seller}
        return {
            "listing_data": listing_data,
            "seller_data": seller,
            "image_analysis": dict(attrs.get("image_analysis") or {}),
        }


class AnalysisHistorySerializer(serializers.ModelSerializer):
    product_id = serializers.CharField(source="listing.product.external_id", read_only=True)
    product_title = serializers.CharField(source="listing.product.title", read_only=True)
    seller_id = serializers.CharField(source="listing.seller.external_id", read_only=True, allow_null=True)
    risk_score = serializers.IntegerField(source="unified_score", read_only=True, allow_null=True)
    risk_level = serializers.CharField(source="unified_level", read_only=True)

    class Meta:
        model = AnalysisReport
        fields = ("id", "product_id", "product_title", "seller_id", "fraud_prediction", "classification_probability", "risk_score", "risk_level", "created_at")


class RiskIndicatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = RiskIndicator
        fields = ("source", "code", "description", "severity", "observed_value")


class AnalysisReportDetailSerializer(serializers.ModelSerializer):
    product_id = serializers.CharField(source="listing.product.external_id", read_only=True)
    product_title = serializers.CharField(source="listing.product.title", read_only=True)
    seller_id = serializers.CharField(source="listing.seller.external_id", read_only=True, allow_null=True)
    risk_score = serializers.IntegerField(source="unified_score", read_only=True, allow_null=True)
    risk_level = serializers.CharField(source="unified_level", read_only=True)
    indicators = RiskIndicatorSerializer(many=True, read_only=True)

    class Meta:
        model = AnalysisReport
        fields = ("id", "product_id", "product_title", "seller_id", "fraud_prediction", "classification_probability", "probability_calibrated", "risk_score", "risk_level", "report_data", "input_snapshot", "indicators", "created_at")


def _validate_http_url(value: str) -> str:
    from urllib.parse import urlsplit

    parsed = urlsplit(value)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        raise serializers.ValidationError({"url": "Enter a valid HTTP or HTTPS URL."})
    try:
        _ = parsed.port
    except ValueError as exc:
        raise serializers.ValidationError({"url": "URL contains an invalid port."}) from exc
    return value


class CatalogProductSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    similarity = serializers.FloatField(read_only=True, required=False)

    class Meta:
        model = Product
        fields = ("id", "external_id", "title", "brand", "category", "description", "price", "currency", "price_is_demo", "image_url", "similarity")

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get("request")
        url = obj.image.url
        return request.build_absolute_uri(url) if request else url
