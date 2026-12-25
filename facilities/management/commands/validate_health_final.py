import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.contrib.gis.geos import Point
from facilities.models import District


class Command(BaseCommand):
    help = "Memvalidasi data final fasilitas kesehatan sebelum impor"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]
        input_file = base_dir / "data" / "osm_kesehatan_final.json"

        if not input_file.exists():
            raise CommandError("File data final kesehatan tidak ditemukan.")

        with open(input_file, encoding="utf-8") as file:
            data = json.load(file)

        errors = []
        checked = 0

        for i, item in enumerate(data, start=1):
            name = item.get("name")
            lat = item.get("latitude")
            lon = item.get("longitude")
            district_name = item.get("district")

            if not name or lat is None or lon is None:
                errors.append(f"Baris {i}: nama atau koordinat kosong.")
                continue

            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                errors.append(f"Baris {i}: koordinat tidak valid.")
                continue

            district = District.objects.filter(name=district_name).first()

            if not district:
                errors.append(f"Baris {i}: kecamatan {district_name} tidak ditemukan.")
                continue

            point = Point(lon, lat, srid=4326)

            if not district.boundary or not district.boundary.covers(point):
                errors.append(
                    f"Baris {i}: koordinat berada di luar kecamatan {district_name}."
                )
                continue

            checked += 1

        print("\n=== VALIDASI DATA KESEHATAN ===")
        print("Total data:", len(data))
        print("Data valid:", checked)
        print("Jumlah masalah:", len(errors))

        if errors:
            print("\n=== DAFTAR MASALAH ===")
            for error in errors:
                print("-", error)
        else:
            print("\nSemua data lolos validasi!")
