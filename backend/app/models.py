"""PostgreSQL-backed listing and analysis history models."""

import uuid

from django.conf import settings
from django.db import models


def _external_id() -> str:
    return str(uuid.uuid4())


class Product(models.Model):
    external_id = models.CharField(max_length=200, unique=True, default=_external_id)
    title = models.CharField(max_length=300, blank=True)
    category = models.CharField(max_length=120, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.title or self.external_id


class Seller(models.Model):
    external_id = models.CharField(max_length=200, unique=True, default=_external_id)
    account_age_days = models.PositiveIntegerField(null=True, blank=True)
    listing_count = models.PositiveIntegerField(null=True, blank=True)
    previous_reports = models.PositiveIntegerField(null=True, blank=True)
    suspicious_listings = models.PositiveIntegerField(null=True, blank=True)
    listing_frequency = models.FloatField(null=True, blank=True)
    inconsistent_information = models.BooleanField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.external_id


class ProductListing(models.Model):
    external_id = models.CharField(max_length=200, unique=True, default=_external_id)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="listings")
    seller = models.ForeignKey(Seller, on_delete=models.SET_NULL, related_name="listings", null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, related_name="listings", null=True)
    price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    average_market_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    url = models.URLField(max_length=2048, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=("seller", "created_at")), models.Index(fields=("product", "created_at"))]

    def __str__(self) -> str:
        return self.external_id


class AnalysisReport(models.Model):
    class RiskLevel(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        UNKNOWN = "UNKNOWN", "Unknown"

    listing = models.ForeignKey(ProductListing, on_delete=models.PROTECT, related_name="reports")
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="analysis_reports")
    fraud_prediction = models.CharField(max_length=32, blank=True)
    classification_probability = models.FloatField(null=True, blank=True)
    probability_calibrated = models.BooleanField(null=True, blank=True)
    unified_score = models.PositiveSmallIntegerField(null=True, blank=True)
    unified_level = models.CharField(max_length=12, choices=RiskLevel.choices, default=RiskLevel.UNKNOWN)
    price_anomaly = models.JSONField(default=dict, blank=True)
    seller_risk = models.JSONField(default=dict, blank=True)
    url_risk = models.JSONField(default=dict, blank=True)
    image_analysis = models.JSONField(null=True, blank=True)
    explanations = models.JSONField(default=list, blank=True)
    model_explanations = models.JSONField(default=list, blank=True)
    report_data = models.JSONField(default=dict, blank=True)
    input_snapshot = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("performed_by", "-created_at")), models.Index(fields=("unified_level", "created_at"))]

    def __str__(self) -> str:
        return f"Analysis {self.pk}: {self.unified_level}"


class RiskIndicator(models.Model):
    class Source(models.TextChoices):
        CLASSIFICATION = "classification", "Classification"
        PRICE = "price", "Price"
        SELLER = "seller", "Seller"
        URL = "url", "URL"
        IMAGE = "image", "Image"

    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"

    report = models.ForeignKey(AnalysisReport, on_delete=models.CASCADE, related_name="indicators")
    source = models.CharField(max_length=24, choices=Source.choices)
    code = models.SlugField(max_length=80)
    description = models.CharField(max_length=500)
    severity = models.CharField(max_length=8, choices=Severity.choices, default=Severity.LOW)
    observed_value = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("source", "-severity", "id")
        indexes = [models.Index(fields=("source", "severity"))]

    def __str__(self) -> str:
        return f"{self.source}: {self.code}"
