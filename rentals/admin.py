from django.contrib import admin

from .models import RentalRequest, Review, Transaction


@admin.register(RentalRequest)
class RentalRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ad",
        "renter",
        "start_date",
        "end_date",
        "delivery_type",
        "status",
        "created_at",
    )
    list_filter = ("status", "delivery_type")
    list_select_related = ("ad", "renter")
    search_fields = ("ad__title", "renter__username", "renter_phone")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "rental_request",
        "amount",
        "rental_days",
        "status",
        "created_at",
    )
    list_filter = ("status",)
    list_select_related = (
        "rental_request",
        "rental_request__ad",
        "rental_request__renter",
    )
    readonly_fields = ("created_at",)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ad",
        "author",
        "rating",
        "created_at",
        "deal_status",
        "status",
    )
    list_filter = ("rating", "deal_status", "status")
    list_select_related = ("ad", "author")
    search_fields = ("ad__title", "author__username", "review_title", "review_text")
    readonly_fields = ("created_at",)
