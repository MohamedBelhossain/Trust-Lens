from django.contrib import admin

from .models import AnalysisReport, Product, ProductListing, RiskIndicator, Seller


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("external_id", "title", "category", "updated_at")
    search_fields = ("external_id", "title", "category")


@admin.register(Seller)
class SellerAdmin(admin.ModelAdmin):
    list_display = ("external_id", "account_age_days", "previous_reports", "listing_count", "updated_at")
    search_fields = ("external_id",)


@admin.register(ProductListing)
class ProductListingAdmin(admin.ModelAdmin):
    list_display = ("external_id", "product", "seller", "price", "created_at")
    search_fields = ("external_id", "product__title", "seller__external_id")
    list_select_related = ("product", "seller")


@admin.register(AnalysisReport)
class AnalysisReportAdmin(admin.ModelAdmin):
    list_display = ("id", "listing", "performed_by", "unified_level", "unified_score", "created_at")
    list_filter = ("unified_level", "fraud_prediction", "created_at")
    list_select_related = ("listing", "performed_by")
    readonly_fields = ("created_at",)


@admin.register(RiskIndicator)
class RiskIndicatorAdmin(admin.ModelAdmin):
    list_display = ("source", "code", "severity", "report", "created_at")
    list_filter = ("source", "severity")
