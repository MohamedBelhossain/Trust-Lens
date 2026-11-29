"""Shared image-result schema utilities for Person 1 integration."""

from rest_framework import serializers


class Person1ImageResultSerializer(serializers.Serializer):
    """Validate the result contract emitted by Person 1's image module."""

    image_similarity_score = serializers.FloatField(required=False, allow_null=True, min_value=0, max_value=1)
    image_reuse_detected = serializers.BooleanField(required=False, allow_null=True)
    number_of_similar_images = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    similarity_threshold_result = serializers.BooleanField(required=False, allow_null=True)
