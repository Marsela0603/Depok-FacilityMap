from django.contrib.gis.db import models


class CoffeeShop(models.Model):
    name = models.CharField(max_length=255)
    franchise = models.CharField(
        max_length=255, blank=True
    )
    district = models.CharField(max_length=100)

    location = models.PointField(
        srid=4326,
        null=True,
        blank=True,
    )

    rating = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        null=True,
        blank=True,
    )
    review_count = models.PositiveIntegerField(
        null=True, blank=True
    )
    price_range = models.CharField(
        max_length=150, blank=True
    )
    road_type = models.CharField(
        max_length=255, blank=True
    )
    online_order = models.BooleanField(default=False)

    # Nomor baris Excel untuk mencegah import berulang
    source_row = models.PositiveIntegerField(
        unique=True, null=True, blank=True
    )

    def __str__(self):
        return self.name