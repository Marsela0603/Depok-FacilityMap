import json
from pathlib import Path

from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from facilities.models import Category, District, Facility


class Command(BaseCommand):
    help = "Import data pendidikan dari OpenStreetMap ke database"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]
        file_path = base_dir / "data" / "osm_pendidikan_final.json"

        if not file_path.exists():
            raise CommandError(f"File tidak ditemukan: {file_path}")

        with open(file_path, encoding="utf-8") as file:
            data = json.load(file)

        category = Category.objects.get(name="Pendidikan")

        districts = {
            district.name.lower(): district for district in District.objects.all()
        }

        created = 0
        skipped = 0
        missing_district = 0

        with transaction.atomic():
            for item in data:
                name = item.get("name", "").strip()
                district_name = item.get("district", "").strip()

                if not name:
                    skipped += 1
                    continue

                district = districts.get(district_name.lower())

                if district is None:
                    missing_district += 1
                    continue

                point = Point(
                    float(item["longitude"]), float(item["latitude"]), srid=4326
                )

                # Cegah data yang sama masuk kembali.
                exists = Facility.objects.filter(
                    name=name,
                    category=category,
                    district=district,
                    location__distance_lte=(point, D(m=1)),
                ).exists()

                if exists:
                    skipped += 1
                    continue

                Facility.objects.create(
                    name=name,
                    category=category,
                    facility_type=item["facility_type"],
                    address=None,
                    district=district,
                    location=point,
                )

                created += 1

        self.stdout.write(
            self.style.SUCCESS(f"Berhasil mengimpor {created} fasilitas pendidikan.")
        )
        self.stdout.write(f"Data dilewati: {skipped}")
        self.stdout.write(f"Kecamatan tidak ditemukan: {missing_district}")
        self.stdout.write(
            f"Total fasilitas pendidikan di database: "
            f"{Facility.objects.filter(category=category).count()}"
        )
