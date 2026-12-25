import json
from pathlib import Path

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand, CommandError

from facilities.models import District


class Command(BaseCommand):
    help = "Memvalidasi lokasi fasilitas transportasi di Kota Depok"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]

        input_file = base_dir / "data" / "osm_transport_raw.json"
        output_file = base_dir / "data" / "osm_transport_depok.json"

        if not input_file.exists():
            raise CommandError("File transportasi mentah tidak ditemukan.")

        with open(input_file, encoding="utf-8") as file:
            data = json.load(file)

        districts = list(District.objects.exclude(boundary__isnull=True))

        valid_data = []
        outside_count = 0
        no_coordinate_count = 0

        for item in data:
            # Objek OSM dapat berupa node atau way/relation
            if item["type"] == "node":
                lat = item.get("lat")
                lon = item.get("lon")
            else:
                center = item.get("center", {})
                lat = center.get("lat")
                lon = center.get("lon")

            if lat is None or lon is None:
                no_coordinate_count += 1
                continue

            point = Point(float(lon), float(lat), srid=4326)

            matched_district = None

            for district in districts:
                if district.boundary.covers(point):
                    matched_district = district.name
                    break

            if matched_district:
                tags = item.get("tags", {})

                valid_data.append(
                    {
                        "osm_type": item["type"],
                        "osm_id": item["id"],
                        "name": tags.get("name"),
                        "latitude": float(lat),
                        "longitude": float(lon),
                        "district": matched_district,
                        "tags": tags,
                    }
                )
            else:
                outside_count += 1

        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(valid_data, file, ensure_ascii=False, indent=2)

        print("\n=== HASIL VALIDASI TRANSPORTASI ===")
        print("Total objek awal:", len(data))
        print("Objek di dalam Kota Depok:", len(valid_data))
        print("Objek di luar Depok:", outside_count)
        print("Objek tanpa koordinat:", no_coordinate_count)
        print("\nFile tersimpan:", output_file)
