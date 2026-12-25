import json
from pathlib import Path

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand, CommandError

from facilities.models import Category, District, Facility


class Command(BaseCommand):
    help = "Mengimpor data transportasi final Kota Depok"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]
        input_file = base_dir / "data" / "osm_transport_final.json"

        if not input_file.exists():
            raise CommandError("File transportasi final tidak ditemukan.")

        with open(input_file, encoding="utf-8") as file:
            data = json.load(file)

        try:
            category = Category.objects.get(name="Transportasi")
        except Category.DoesNotExist:
            raise CommandError("Kategori Transportasi belum tersedia.")

        imported_count = 0
        skipped_count = 0

        for item in data:
            district = District.objects.filter(name=item["district"]).first()

            if district is None:
                self.stdout.write(
                    self.style.WARNING(f"Kecamatan tidak ditemukan: {item['district']}")
                )
                skipped_count += 1
                continue

            point = Point(item["longitude"], item["latitude"], srid=4326)

            facility_type = item["facility_type"]

            exists = Facility.objects.filter(
                name=item["name"],
                category=category,
                district=district,
                location__distance_lte=(point, 1),
            ).exists()

            if exists:
                skipped_count += 1
                continue

            Facility.objects.create(
                name=item["name"],
                category=category,
                facility_type=facility_type,
                district=district,
                location=point,
                address=None,
            )

            imported_count += 1

        total_transport = Facility.objects.filter(category=category).count()

        self.stdout.write(self.style.SUCCESS(f"Berhasil diimpor: {imported_count}"))
        self.stdout.write(f"Data dilewati: {skipped_count}")
        self.stdout.write(
            f"Total fasilitas transportasi di database: {total_transport}"
        )
