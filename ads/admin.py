from django.contrib import admin

from .models import Ad, Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Ad)
class AdAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "author",
        "category",
        "price",
        "city",
        "district_or_street",
        "phone",
        "status",
        "is_active",
        "created_at",
    )
    list_filter = ("status", "is_active", "category", "city")
    list_select_related = ("author", "category")
    search_fields = (
        "title",
        "description",
        "city",
        "district_or_street",
        "author__username",
        "phone",
        "email",
    )
    readonly_fields = ("created_at", "updated_at")
