import json
from pathlib import Path

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand, CommandError

from facilities.models import District


class Command(BaseCommand):
    help = "Memvalidasi lokasi fasilitas kesehatan di Kota Depok"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]

        input_file = base_dir / "data" / "osm_kesehatan_raw.json"
        output_file = base_dir / "data" / "osm_kesehatan_depok.json"

        if not input_file.exists():
            raise CommandError("File data kesehatan mentah tidak ditemukan.")

        with open(input_file, encoding="utf-8") as file:
            raw_data = json.load(file)

        districts = list(District.objects.exclude(boundary=None))

        valid_data = []
        outside_count = 0
        invalid_count = 0

        for item in raw_data:
            tags = item.get("tags", {})

            # Node menggunakan lat/lon langsung.
            # Way/relation menggunakan koordinat center.
            if item["type"] == "node":
                lat = item.get("lat")
                lon = item.get("lon")
            else:
                center = item.get("center", {})
                lat = center.get("lat")
                lon = center.get("lon")

            if lat is None or lon is None:
                invalid_count += 1
                continue

            point = Point(float(lon), float(lat), srid=4326)

            matched_district = None

            for district in districts:
                if district.boundary.covers(point):
                    matched_district = district.name
                    break

            if matched_district is None:
                outside_count += 1
                continue

            valid_data.append(
                {
                    "osm_type": item["type"],
                    "osm_id": item["id"],
                    "name": tags.get("name"),
                    "amenity": tags.get("amenity"),
                    "healthcare": tags.get("healthcare"),
                    "latitude": float(lat),
                    "longitude": float(lon),
                    "district": matched_district,
                    "tags": tags,
                }
            )

        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(valid_data, file, ensure_ascii=False, indent=2)

        self.stdout.write(
            self.style.SUCCESS(f"Objek di dalam Kota Depok: {len(valid_data)}")
        )
        self.stdout.write(f"Objek di luar Depok: {outside_count}")
        self.stdout.write(f"Objek tanpa koordinat: {invalid_count}")
        self.stdout.write(f"File tersimpan: {output_file}")
