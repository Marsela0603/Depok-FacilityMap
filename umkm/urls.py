from django.urls import path
from . import views

app_name = "umkm"

urlpatterns = [

    path(
        "",
        views.coffee_shop,
        name="coffee_shop"
    ),

    path(
        "coffeeshop/tambah/",
        views.coffeeshop_create,
        name="coffeeshop_create"
    ),

    path(
        "coffeeshop/<int:pk>/edit/",
        views.coffeeshop_update,
        name="coffeeshop_update"
    ),

    path(
        "coffeeshop/<int:pk>/hapus/",
        views.coffeeshop_delete,
        name="coffeeshop_delete"
    ),

]