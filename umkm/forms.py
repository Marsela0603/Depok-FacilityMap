from django import forms
from django.contrib.gis.geos import Point

from .models import CoffeeShop


class CoffeeShopForm(forms.ModelForm):
    latitude = forms.FloatField(
        label="Latitude",
        required=False,
        min_value=-90,
        max_value=90,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "step": "any",
            "placeholder": "Contoh: -6.4025",
        })
    )

    longitude = forms.FloatField(
        label="Longitude",
        required=False,
        min_value=-180,
        max_value=180,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "step": "any",
            "placeholder": "Contoh: 106.7942",
        })
    )

    class Meta:
        model = CoffeeShop

        fields = [
            "name",
            "franchise",
            "district",
            "rating",
            "review_count",
            "price_range",
            "road_type",
            "online_order",
        ]

        labels = {
            "name": "Nama Coffee Shop",
            "franchise": "Franchise",
            "district": "Kecamatan",
            "rating": "Rating",
            "review_count": "Jumlah Ulasan",
            "price_range": "Rentang Harga",
            "road_type": "Jenis Jalan",
            "online_order": "Pemesanan Online",
        }

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Masukkan nama coffee shop",
            }),
            "franchise": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Masukkan nama franchise",
            }),
            "district": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Masukkan kecamatan",
            }),
            "rating": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.1",
                "min": "0",
                "max": "5",
            }),
            "review_count": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
            }),
            "price_range": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Masukkan rentang harga",
            }),
            "road_type": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Masukkan jenis jalan",
            }),
            "online_order": forms.CheckboxInput(attrs={
                "class": "form-check-input",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.location:
            self.fields["latitude"].initial = (
                self.instance.location.y
            )
            self.fields["longitude"].initial = (
                self.instance.location.x
            )

    def clean_rating(self):
        rating = self.cleaned_data.get("rating")

        if rating is not None and not 0 <= rating <= 5:
            raise forms.ValidationError(
                "Rating harus antara 0 sampai 5."
            )

        return rating

    def clean(self):
        cleaned_data = super().clean()

        lat = cleaned_data.get("latitude")
        lon = cleaned_data.get("longitude")

        if (lat is None) != (lon is None):
            raise forms.ValidationError(
                "Latitude dan longitude harus diisi bersamaan."
            )

        return cleaned_data

    def save(self, commit=True):
        coffee_shop = super().save(commit=False)

        lat = self.cleaned_data.get("latitude")
        lon = self.cleaned_data.get("longitude")

        if lat is not None and lon is not None:
            coffee_shop.location = Point(
                lon, lat, srid=4326
            )
        else:
            coffee_shop.location = None

        if commit:
            coffee_shop.save()

        return coffee_shop