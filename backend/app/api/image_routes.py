"""Authenticated image comparison endpoint for the Person 1 analyzer."""

from django.urls import path
from rest_framework import parsers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.app.services.image_service import analyze_image


class ImageAnalysisView(APIView):
    parser_classes = (parsers.MultiPartParser, parsers.FormParser)
    max_file_bytes = 10 * 1024 * 1024
    max_references = 20

    def post(self, request):
        image = request.FILES.get("image")
        if image is None:
            return Response({"image": ["Upload a query image using the image field."]}, status=status.HTTP_400_BAD_REQUEST)
        references = request.FILES.getlist("references")
        if len(references) > self.max_references:
            return Response({"references": [f"Upload at most {self.max_references} reference images."]}, status=status.HTTP_400_BAD_REQUEST)
        if any(file.size > self.max_file_bytes for file in [image, *references]):
            return Response({"error": "Each image must be 10 MB or smaller."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        try:
            threshold = float(request.data.get("threshold", 0.90))
            if not 0 <= threshold <= 1:
                raise ValueError
        except (TypeError, ValueError):
            return Response({"threshold": ["Threshold must be a number between 0 and 1."]}, status=status.HTTP_400_BAD_REQUEST)
        try:
            result = analyze_image(image, references, threshold=threshold)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_200_OK)


urlpatterns = [
    path("analyze/", ImageAnalysisView.as_view(), name="image-analysis"),
]
