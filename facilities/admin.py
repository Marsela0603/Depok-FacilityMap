from django.contrib import admin
from .models import Category, District, Facility


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "description")
    search_fields = ("name",)
    ordering = ("name",)
    list_per_page = 20


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)
    ordering = ("name",)
    list_per_page = 20


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "category",
        "facility_type",
        "district",
    )

    list_filter = ("category", "district", "facility_type")
    search_fields = ("name", "address")
    ordering = ("name",)
    list_per_page = 25

    readonly_fields = ("created_at", "updated_at")

    fieldsets = (
        (
            "Informasi Fasilitas",
            {
                "fields": (
                    "name",
                    "category",
                    "facility_type",
                    "address",
                )
            },
        ),
        (
            "Lokasi Fasilitas",
            {
                "fields": (
                    "district",
                    "location",
                )
            },
        ),
        (
            "Informasi Waktu",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )
