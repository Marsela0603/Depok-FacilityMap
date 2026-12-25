from django.contrib.gis.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        db_table = "categories"
        verbose_name = "Kategori"
        verbose_name_plural = "Kategori"

    def __str__(self):
        return self.name


class District(models.Model):
    name = models.CharField(max_length=100, unique=True)

    # Batas wilayah kecamatan
    boundary = models.MultiPolygonField(srid=4326, blank=True, null=True)

    class Meta:
        db_table = "districts"
        verbose_name = "Kecamatan"
        verbose_name_plural = "Kecamatan"

    def __str__(self):
        return self.name


class Facility(models.Model):
    name = models.CharField(max_length=200)

    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="facilities"
    )

    facility_type = models.CharField(max_length=100)

    address = models.TextField(blank=True, null=True)

    district = models.ForeignKey(
        District,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="facilities",
    )

    # Titik koordinat fasilitas
    location = models.PointField(srid=4326, geography=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "facilities"
        verbose_name = "Fasilitas"
        verbose_name_plural = "Fasilitas"

    def __str__(self):
        return self.name
