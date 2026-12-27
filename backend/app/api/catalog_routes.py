"""Public product catalogue and image-to-product retrieval endpoints."""
from django.db.models import Q
from django.urls import path
from rest_framework import generics, parsers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.app.models import Product
from backend.app.serializers import CatalogProductSerializer
from backend.app.services.visual_search import VisualModelUnavailable, cosine_similarity, extract_feature_vector

MAX_QUERY_IMAGE_BYTES = 10 * 1024 * 1024


def _catalog_queryset(query="", category=""):
    rows = Product.objects.filter(is_active=True, image__gt="", image_embedding__isnull=False)
    if category:
        rows = rows.filter(category__iexact=category)
    if query:
        rows = rows.filter(Q(title__icontains=query) | Q(brand__icontains=query) | Q(category__icontains=query) | Q(description__icontains=query))
    return rows


class CatalogProductListView(generics.ListAPIView):
    serializer_class = CatalogProductSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        return _catalog_queryset(self.request.query_params.get("q", "").strip(), self.request.query_params.get("category", "").strip()).order_by("category", "title")


class CatalogProductDetailView(generics.RetrieveAPIView):
    serializer_class = CatalogProductSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        return Product.objects.filter(is_active=True)


class CatalogCategoriesView(APIView):
    permission_classes = (AllowAny,)

    def get(self, request):
        categories = Product.objects.filter(is_active=True, image__gt="", image_embedding__isnull=False).exclude(category="").order_by("category").values_list("category", flat=True).distinct()
        return Response(list(categories))


class CatalogImageSearchView(APIView):
    permission_classes = (AllowAny,)
    parser_classes = (parsers.MultiPartParser, parsers.FormParser)

    def post(self, request):
        image = request.FILES.get("image")
        if image is None:
            return Response({"image": ["Choose a product photo to search the catalogue."]}, status=status.HTTP_400_BAD_REQUEST)
        if image.size > MAX_QUERY_IMAGE_BYTES:
            return Response({"error": "Choose an image smaller than 10 MB."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        query = str(request.data.get("q", "")).strip()[:120]
        category = str(request.data.get("category", "")).strip()[:255]
        try:
            feature = extract_feature_vector(image)
            products = list(_catalog_queryset(query, category).only("id", "external_id", "title", "brand", "category", "description", "price", "currency", "price_is_demo", "image", "image_embedding"))
        except VisualModelUnavailable as exc:
            return Response({"error": str(exc), "code": "visual_model_unavailable"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        ranked = []
        for product in products:
            try:
                score = cosine_similarity(feature, product.image_embedding)
            except (TypeError, ValueError):
                continue
            product.similarity = round(score, 4)
            ranked.append(product)
        ranked.sort(key=lambda product: product.similarity, reverse=True)
        minimum = 0.28
        matched = [product for product in ranked if product.similarity >= minimum][:48]
        serializer = CatalogProductSerializer(matched, many=True, context={"request": request})
        return Response({
            "query": query,
            "category": category,
            "count": len(matched),
            "catalog_count": len(products),
            "minimum_similarity": minimum,
            "results": serializer.data,
            "message": "No visually similar catalogue products were found. Try another photo or remove the text/category filter." if not matched else "",
        })


urlpatterns = [
    path("products/", CatalogProductListView.as_view(), name="catalog-products"),
    path("products/<int:pk>/", CatalogProductDetailView.as_view(), name="catalog-product-detail"),
    path("categories/", CatalogCategoriesView.as_view(), name="catalog-categories"),
    path("search/", CatalogImageSearchView.as_view(), name="catalog-image-search"),
]
