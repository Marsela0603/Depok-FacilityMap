from django.contrib import admin
from .models import CoffeeShop


@admin.register(CoffeeShop)
class CoffeeShopAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "district",
        "rating",
        "review_count",
        "online_order",
    )
    list_filter = (
        "district",
        "online_order",
        "price_range",
    )
    search_fields = ("name", "franchise", "district")