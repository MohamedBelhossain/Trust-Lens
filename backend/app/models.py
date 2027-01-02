"""PostgreSQL-backed listing and analysis history models."""

import uuid

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models


def _external_id() -> str:
    return str(uuid.uuid4())


class Product(models.Model):
    external_id = models.CharField(max_length=200, unique=True, default=_external_id)
    title = models.CharField(max_length=300, blank=True)
    category = models.CharField(max_length=255, blank=True, db_index=True)
    brand = models.CharField(max_length=180, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    price_is_demo = models.BooleanField(default=False)
    image = models.ImageField(upload_to="catalog/products/", blank=True, validators=[FileExtensionValidator(("jpg", "jpeg", "png", "webp"))])
    image_embedding = models.JSONField(null=True, blank=True, editable=False)
    image_hash = models.CharField(max_length=32, blank=True, default="", editable=False)
    embedding_model = models.CharField(max_length=32, blank=True, default="", editable=False)
    tile_hashes = models.JSONField(null=True, blank=True, editable=False)
    image_embedding_centre = models.JSONField(null=True, blank=True, editable=False)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def _centre_embedding(self):
        """Embedding of the middle 70% of the photo.

        A listing that pastes a product photo onto its own background puts the
        product in the middle; the centre crop keeps the product and drops most of
        the foreign frame, which the whole-frame embedding cannot ignore.
        """
        from io import BytesIO

        from PIL import Image

        from .services.visual_search import extract_feature_vector
        from person1_image_intelligence.src.image_transforms import centre_crop

        with Image.open(self.image.path) as source:
            cropped = centre_crop(source.convert("RGB"), 0.7)
        buffer = BytesIO()
        cropped.save(buffer, format="PNG")
        buffer.seek(0)
        return extract_feature_vector(buffer)

    def save(self, *args, **kwargs) -> None:
        """Keep the stored visual signature in step with the image.

        The embedding (visual similarity) and the perceptual hash (near-identical
        copies) are computed once, when the product image is added or replaced,
        so a search never re-reads the catalogue images.
        """
        image_changed = bool(self.image)
        if self.pk and image_changed:
            previous_name = type(self).objects.filter(pk=self.pk).values_list("image", flat=True).first()
            image_changed = previous_name != self.image.name
        if image_changed:
            from .services.visual_search import extract_feature_vector
            from person1_image_intelligence.src.image_hashing import hash_to_hex, perceptual_hash
            from person1_image_intelligence.src.tile_hashing import tile_hashes

            from .services.visual_search import embedding_model_name

            self.image_embedding = extract_feature_vector(self.image.path)
            self.embedding_model = embedding_model_name()
            self.image_embedding_centre = self._centre_embedding()
            bits = perceptual_hash(self.image.path)
            self.image_hash = hash_to_hex(bits)
        if self.image and self.image_embedding and not self.image_embedding_centre:
            # Rows saved before the centre-weighted embedding existed.
            self.image_embedding_centre = self._centre_embedding()
        if self.image and self.image_embedding and not self.embedding_model:
            # Rows created before the model name was stored would otherwise be skipped
            # by the catalogue query, which reads as "no match" instead of an error.
            from .services.visual_search import embedding_model_name

            self.embedding_model = embedding_model_name()
        if self.image and not self.tile_hashes:
            # Local tiles survive a crop that defeats the whole-image hash. Computed
            # for rows that predate the field, so an existing catalogue self-heals.
            from person1_image_intelligence.src.tile_hashing import tile_hashes

            self.tile_hashes = tile_hashes(self.image.path)
        elif not self.image:
            self.image_embedding = None
            self.image_hash = ""
            self.embedding_model = ""
            self.tile_hashes = None
            self.image_embedding_centre = None
        super().save(*args, **kwargs)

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


class UserProfile(models.Model):
    """Account state that Django's built-in user model does not carry."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    email_verified = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.user.get_username()} ({'verified' if self.email_verified else 'unverified'})"
