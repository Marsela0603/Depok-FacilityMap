import json
from pathlib import Path

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand, CommandError

from facilities.models import District


class Command(BaseCommand):
    help = "Memvalidasi data transportasi final Kota Depok"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]
        input_file = base_dir / "data" / "osm_transport_final.json"

        if not input_file.exists():
            raise CommandError("File transportasi final tidak ditemukan.")

        with open(input_file, encoding="utf-8") as file:
            data = json.load(file)

        districts = list(District.objects.exclude(boundary__isnull=True))

        problems = []

        for item in data:
            name = item.get("name")
            lat = item.get("latitude")
            lon = item.get("longitude")
            district_name = item.get("district")

            if not name:
                problems.append("Ada fasilitas tanpa nama.")
                continue

            if lat is None or lon is None:
                problems.append(f"{name}: koordinat tidak tersedia.")
                continue

            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                problems.append(f"{name}: koordinat tidak valid.")
                continue

            point = Point(lon, lat, srid=4326)

            matched_district = next(
                (district for district in districts if district.name == district_name),
                None,
            )

            if matched_district is None:
                problems.append(f"{name}: kecamatan {district_name} tidak ditemukan.")
                continue

            if not matched_district.boundary.covers(point):
                problems.append(
                    f"{name}: titik berada di luar batas kecamatan " f"{district_name}."
                )

        print("\n=== HASIL VALIDASI TRANSPORTASI FINAL ===")
        print("Total data:", len(data))
        print("Data valid:", len(data) - len(problems))
        print("Jumlah masalah:", len(problems))

        if problems:
            print("\nDaftar masalah:")
            for problem in problems:
                print("-", problem)
        else:
            print("\nSemua data transportasi lolos validasi.")
