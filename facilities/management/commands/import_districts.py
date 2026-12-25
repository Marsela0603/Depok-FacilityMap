import json

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.contrib.gis.geos import GEOSGeometry

from facilities.models import District


class Command(BaseCommand):
    help = "Import batas administrasi kecamatan Kota Depok dari GeoJSON"

    def handle(self, *args, **options):

        file_path = (
            Path(settings.BASE_DIR)
            / "data"
            / "batas_kecamatan_depok_multipolygon.geojson"
        )

        if not file_path.exists():
            raise CommandError(f"File GeoJSON tidak ditemukan: {file_path}")

        with open(file_path, "r", encoding="utf-8") as file:
            geojson_data = json.load(file)

        features = geojson_data.get("features", [])

        if not features:
            raise CommandError("Tidak ada fitur dalam GeoJSON.")

        imported = 0
        not_found = []

        for feature in features:
            properties = feature.get("properties", {})
            geometry = feature.get("geometry")

            district_name = properties.get("nama_kec_s")

            if not district_name or not geometry:
                self.stdout.write(
                    self.style.WARNING(
                        "Fitur dilewati karena nama atau geometri kosong."
                    )
                )
                continue

            try:
                district = District.objects.get(name__iexact=district_name)
            except District.DoesNotExist:
                not_found.append(district_name)
                continue

            geom = GEOSGeometry(json.dumps(geometry), srid=4326)

            if geom.geom_type == "Polygon":
                geom = geom  # Akan ditangani jika diperlukan

            if geom.geom_type != "MultiPolygon":
                raise CommandError(f"Geometri {district_name} bukan MultiPolygon.")

            district.boundary = geom
            district.save(update_fields=["boundary"])

            imported += 1

            self.stdout.write(self.style.SUCCESS(f"Berhasil: {district_name}"))

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(f"Selesai. Total kecamatan diperbarui: {imported}")
        )

        if not_found:
            self.stdout.write(
                self.style.WARNING(f"Nama kecamatan tidak ditemukan: {not_found}")
            )
