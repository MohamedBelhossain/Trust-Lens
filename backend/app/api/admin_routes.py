"""In-app administration: users, reports, and catalogue products.

Every endpoint here requires a staff account. The Django admin site remains
available, but the product is usable without it.
"""

from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.urls import path
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.app.models import AnalysisReport, Product
from backend.app.serializers import AdminUserSerializer, CatalogProductSerializer

User = get_user_model()


def _page(queryset, request, serializer_class, **context):
    try:
        size = min(max(int(request.query_params.get("page_size", 20)), 1), 100)
    except (TypeError, ValueError):
        size = 20
    try:
        page = max(int(request.query_params.get("page", 1)), 1)
    except (TypeError, ValueError):
        page = 1
    total = queryset.count()
    start = (page - 1) * size
    rows = serializer_class(queryset[start:start + size], many=True, context=context).data
    return Response({"count": total, "page": page, "page_size": size, "results": rows})


class AdminSummaryView(APIView):
    permission_classes = (IsAdminUser,)

    def get(self, request):
        return Response({
            "users": User.objects.count(),
            "verified_users": User.objects.filter(profile__email_verified=True).count(),
            "reports": AnalysisReport.objects.count(),
            "high_risk_reports": AnalysisReport.objects.filter(unified_level="HIGH").count(),
            "products": Product.objects.count(),
            "active_products": Product.objects.filter(is_active=True).count(),
        })


class AdminUserListView(APIView):
    permission_classes = (IsAdminUser,)

    def get(self, request):
        query = request.query_params.get("q", "").strip()
        rows = User.objects.annotate(report_count=Count("analysis_reports")).order_by("-date_joined")
        if query:
            rows = rows.filter(Q(username__icontains=query) | Q(email__icontains=query))
        return _page(rows, request, AdminUserSerializer)


class AdminUserDetailView(APIView):
    permission_classes = (IsAdminUser,)

    def patch(self, request, pk):
        user = User.objects.filter(pk=pk).first()
        if user is None:
            return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        if user == request.user:
            return Response({"error": "You cannot change your own account from the admin panel."}, status=status.HTTP_400_BAD_REQUEST)
        fields = []
        for field in ("is_active", "is_staff"):
            if field in request.data:
                setattr(user, field, bool(request.data[field]))
                fields.append(field)
        if fields:
            user.save(update_fields=fields)
        return Response(AdminUserSerializer(user).data)


class AdminReportListView(APIView):
    permission_classes = (IsAdminUser,)

    def get(self, request):
        query = request.query_params.get("q", "").strip()
        rows = AnalysisReport.objects.select_related("performed_by", "listing__product").order_by("-created_at")
        if query:
            rows = rows.filter(
                Q(performed_by__username__icontains=query)
                | Q(listing__product__title__icontains=query)
                | Q(unified_level__iexact=query)
            )
        data = _page(rows, request, _AdminReportSerializer)
        return data


class AdminProductListView(APIView):
    permission_classes = (IsAdminUser,)

    def get(self, request):
        query = request.query_params.get("q", "").strip()
        rows = Product.objects.order_by("-updated_at")
        if query:
            rows = rows.filter(Q(title__icontains=query) | Q(category__icontains=query) | Q(external_id__icontains=query))
        return _page(rows, request, CatalogProductSerializer, request=request)

    def post(self, request):
        serializer = _AdminProductWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.save()
        return Response(CatalogProductSerializer(product, context={"request": request}).data, status=status.HTTP_201_CREATED)


class AdminProductDetailView(APIView):
    permission_classes = (IsAdminUser,)

    def patch(self, request, pk):
        product = Product.objects.filter(pk=pk).first()
        if product is None:
            return Response({"error": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = _AdminProductWriteSerializer(product, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(CatalogProductSerializer(product, context={"request": request}).data)

    def delete(self, request, pk):
        product = Product.objects.filter(pk=pk).first()
        if product is None:
            return Response({"error": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        product.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


def _admin_report_serializer():
    from rest_framework import serializers

    class AdminReportSerializer(serializers.ModelSerializer):
        username = serializers.CharField(source="performed_by.username", read_only=True)
        product_title = serializers.CharField(source="listing.product.title", read_only=True)

        class Meta:
            model = AnalysisReport
            fields = ("id", "username", "product_title", "unified_level", "unified_score", "fraud_prediction", "classification_probability", "created_at")

    return AdminReportSerializer


_AdminReportSerializer = _admin_report_serializer()


def _admin_product_write_serializer():
    from rest_framework import serializers

    class AdminProductWriteSerializer(serializers.ModelSerializer):
        class Meta:
            model = Product
            fields = ("external_id", "title", "category", "brand", "description", "price", "currency", "price_is_demo", "is_active")
            extra_kwargs = {"external_id": {"required": False}}

    return AdminProductWriteSerializer


_AdminProductWriteSerializer = _admin_product_write_serializer()

urlpatterns = [
    path("summary/", AdminSummaryView.as_view(), name="admin-summary"),
    path("users/", AdminUserListView.as_view(), name="admin-users"),
    path("users/<int:pk>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("reports/", AdminReportListView.as_view(), name="admin-reports"),
    path("products/", AdminProductListView.as_view(), name="admin-products"),
    path("products/<int:pk>/", AdminProductDetailView.as_view(), name="admin-product-detail"),
]
