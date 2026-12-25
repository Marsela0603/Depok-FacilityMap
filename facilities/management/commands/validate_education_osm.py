import json

from django.conf import settings
from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand

from facilities.models import District


class Command(BaseCommand):
    help = "Memeriksa fasilitas pendidikan berdasarkan batas Kota Depok"

    def handle(self, *args, **options):
        file_path = settings.BASE_DIR / "data" / "osm_pendidikan_raw.json"

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        elements = data.get("elements", [])

        districts = District.objects.exclude(boundary__isnull=True)

        valid_data = []
        outside_count = 0
        invalid_count = 0

        for element in elements:
            tags = element.get("tags", {})

            lat = element.get("lat")
            lon = element.get("lon")

            if lat is None or lon is None:
                center = element.get("center", {})
                lat = center.get("lat")
                lon = center.get("lon")

            if lat is None or lon is None:
                invalid_count += 1
                continue

            point = Point(float(lon), float(lat), srid=4326)

            matched_district = None

            for district in districts:
                if district.boundary.covers(point):
                    matched_district = district
                    break

            if matched_district:
                valid_data.append(
                    {
                        "osm_id": element.get("id"),
                        "osm_type": element.get("type"),
                        "name": tags.get("name", "Tanpa nama"),
                        "amenity": tags.get("amenity"),
                        "latitude": float(lat),
                        "longitude": float(lon),
                        "district": matched_district.name,
                        "tags": tags,
                    }
                )
            else:
                outside_count += 1

        output_path = settings.BASE_DIR / "data" / "osm_pendidikan_depok.json"

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(valid_data, file, ensure_ascii=False, indent=4)

        self.stdout.write(self.style.SUCCESS("\nValidasi wilayah selesai!"))

        self.stdout.write(f"Total data awal: {len(elements)}")
        self.stdout.write(f"Di dalam Depok: {len(valid_data)}")
        self.stdout.write(f"Di luar Depok: {outside_count}")
        self.stdout.write(f"Koordinat tidak valid: {invalid_count}")

        self.stdout.write(f"\nFile hasil: {output_path}")

        self.stdout.write("\nJumlah fasilitas per kecamatan:")

        district_counts = {}

        for item in valid_data:
            name = item["district"]
            district_counts[name] = district_counts.get(name, 0) + 1

        for name, count in sorted(district_counts.items()):
            self.stdout.write(f"- {name}: {count}")
