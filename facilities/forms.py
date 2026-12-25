from django import forms
from django.contrib.gis.geos import Point

from .models import Facility, District


class FacilityForm(forms.ModelForm):

    latitude = forms.FloatField(
        label="Latitude",
        min_value=-90,
        max_value=90,
        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "step": "any",
                "placeholder": "Contoh: -6.4025",
            }
        ),
    )

    longitude = forms.FloatField(
        label="Longitude",
        min_value=-180,
        max_value=180,
        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "step": "any",
                "placeholder": "Contoh: 106.7942",
            }
        ),
    )

    class Meta:
        model = Facility

        fields = [
            "name",
            "category",
            "facility_type",
            "address",
            "district",
        ]

        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Masukkan nama fasilitas",
                }
            ),
            "category": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),
            "facility_type": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Contoh: Puskesmas",
                }
            ),
            "address": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Masukkan alamat fasilitas",
                }
            ),
            "district": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Kecamatan ditentukan otomatis berdasarkan koordinat
        self.fields["district"].disabled = True
        self.fields["district"].required = False

        self.fields["district"].empty_label = "Otomatis berdasarkan koordinat"

        # Tampilkan koordinat lama saat edit fasilitas
        if self.instance.pk and self.instance.location:
            self.fields["latitude"].initial = self.instance.location.y

            self.fields["longitude"].initial = self.instance.location.x

    def clean(self):
        cleaned_data = super().clean()

        latitude = cleaned_data.get("latitude")
        longitude = cleaned_data.get("longitude")

        if latitude is None or longitude is None:
            return cleaned_data

        # Membuat titik GIS: longitude terlebih dahulu
        point = Point(longitude, latitude, srid=4326)

        # Cari kecamatan yang mencakup titik fasilitas
        district = (
            District.objects.filter(boundary__covers=point).order_by("id").first()
        )

        # Tolak jika titik berada di luar seluruh kecamatan
        if district is None:
            self.add_error(
                None,
                "Lokasi fasilitas berada di luar batas "
                "Kota Depok atau tidak tercakup dalam "
                "data batas kecamatan. Silakan pilih "
                "titik lokasi yang sesuai.",
            )

            return cleaned_data

        # Isi kecamatan secara otomatis
        cleaned_data["district"] = district

        return cleaned_data

    def save(self, commit=True):
        facility = super().save(commit=False)

        latitude = self.cleaned_data["latitude"]
        longitude = self.cleaned_data["longitude"]

        facility.location = Point(longitude, latitude, srid=4326)

        facility.district = self.cleaned_data["district"]

        if commit:
            facility.save()
            self.save_m2m()

        return facility
