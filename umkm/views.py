from django.contrib import messages
from django.contrib.auth.decorators import (
    login_required,
    user_passes_test,
)
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import CoffeeShop
from .forms import CoffeeShopForm


# =========================================
# VALIDASI ADMIN
# =========================================

def is_admin(user):
    return user.is_authenticated and (
        user.is_staff or user.is_superuser
    )


# =========================================
# HALAMAN COFFEE SHOP
# =========================================

@login_required
def coffee_shop(request):

    shops = CoffeeShop.objects.all().order_by("name")

    shop_data = []

    for shop in shops:

        data = {
            "id": shop.pk,
            "name": shop.name,
            "district": shop.district,
            "franchise": shop.franchise,

            "rating": (
                float(shop.rating)
                if shop.rating is not None
                else None
            ),

            "review_count": shop.review_count,
            "price_range": shop.price_range,
            "road_type": shop.road_type,
            "online_order": shop.online_order,

            "lat": (
                shop.location.y
                if shop.location
                else None
            ),

            "lon": (
                shop.location.x
                if shop.location
                else None
            ),
        }

        # URL EDIT DAN HAPUS KHUSUS ADMIN
        if is_admin(request.user):

            data["edit_url"] = reverse(
                "umkm:coffeeshop_update",
                args=[shop.pk]
            )

            data["delete_url"] = reverse(
                "umkm:coffeeshop_delete",
                args=[shop.pk]
            )

        shop_data.append(data)

    return render(
        request,
        "umkm/coffee_shop.html",
        {
            "shops": shops,
            "shop_data": shop_data,
        }
    )


# =========================================
# TAMBAH COFFEE SHOP
# =========================================

@login_required
@user_passes_test(is_admin)
def coffeeshop_create(request):

    if request.method == "POST":

        form = CoffeeShopForm(request.POST)

        if form.is_valid():

            coffee_shop = form.save()

            messages.success(
                request,
                f"{coffee_shop.name} berhasil ditambahkan."
            )

            return redirect("umkm:coffee_shop")

    else:

        form = CoffeeShopForm()

    return render(
        request,
        "umkm/coffeeshop_form.html",
        {
            "form": form,
            "page_title": "Tambah Coffee Shop",
            "is_edit": False,
        }
    )


# =========================================
# EDIT COFFEE SHOP
# =========================================

@login_required
@user_passes_test(is_admin)
def coffeeshop_update(request, pk):

    coffee_shop = get_object_or_404(
        CoffeeShop,
        pk=pk
    )

    if request.method == "POST":

        form = CoffeeShopForm(
            request.POST,
            instance=coffee_shop
        )

        if form.is_valid():

            coffee_shop = form.save()

            messages.success(
                request,
                f"{coffee_shop.name} berhasil diperbarui."
            )

            return redirect("umkm:coffee_shop")

    else:

        form = CoffeeShopForm(
            instance=coffee_shop
        )

    return render(
        request,
        "umkm/coffeeshop_form.html",
        {
            "form": form,
            "coffee_shop": coffee_shop,
            "page_title": "Edit Coffee Shop",
            "is_edit": True,
        }
    )


# =========================================
# HAPUS COFFEE SHOP
# =========================================

@login_required
@user_passes_test(is_admin)
@require_POST
def coffeeshop_delete(request, pk):

    coffee_shop = get_object_or_404(
        CoffeeShop,
        pk=pk
    )

    name = coffee_shop.name

    coffee_shop.delete()

    messages.success(
        request,
        f"{name} berhasil dihapus."
    )

    return redirect("umkm:coffee_shop")