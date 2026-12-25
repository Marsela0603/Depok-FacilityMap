import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.contrib.gis.geos import Point

from facilities.models import Category, District, Facility


class Command(BaseCommand):
    help = "Mengimpor data final fasilitas kesehatan ke database"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]
        input_file = base_dir / "data" / "osm_kesehatan_final.json"

        if not input_file.exists():
            raise CommandError("File data kesehatan final tidak ditemukan.")

        with open(input_file, encoding="utf-8") as file:
            data = json.load(file)

        category = Category.objects.filter(name="Kesehatan").first()

        if not category:
            raise CommandError("Kategori Kesehatan belum tersedia.")

        imported = 0
        skipped = 0

        for item in data:
            district = District.objects.filter(name=item["district"]).first()

            if not district:
                self.stdout.write(
                    self.style.WARNING(f"Kecamatan tidak ditemukan: {item['district']}")
                )
                skipped += 1
                continue

            point = Point(float(item["longitude"]), float(item["latitude"]), srid=4326)

            # Cegah duplikasi berdasarkan nama, kategori,
            # kecamatan, dan jarak lokasi maksimal 1 meter.
            duplicate = Facility.objects.filter(
                name=item["name"],
                category=category,
                district=district,
                location__distance_lte=(point, 1),
            ).exists()

            if duplicate:
                skipped += 1
                continue

            Facility.objects.create(
                name=item["name"],
                category=category,
                facility_type=item["facility_type"],
                district=district,
                location=point,
                address=None,
            )

            imported += 1

        total = Facility.objects.filter(category=category).count()

        print("\n=== HASIL IMPOR DATA KESEHATAN ===")
        print("Berhasil diimpor:", imported)
        print("Data dilewati:", skipped)
        print("Total fasilitas kesehatan di database:", total)
