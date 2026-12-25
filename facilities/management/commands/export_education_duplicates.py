import json
from collections import defaultdict

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Ekspor objek pendidikan dengan nama berulang ke GeoJSON"

    def handle(self, *args, **options):
        input_path = settings.BASE_DIR / "data" / "osm_pendidikan_depok.json"

        with open(input_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        grouped = defaultdict(list)

        for item in data:
            name = item.get("name", "").strip().lower()

            if name and name != "tanpa nama":
                grouped[name].append(item)

        features = []

        for name, items in grouped.items():
            if len(items) <= 1:
                continue

            for item in items:
                features.append(
                    {
                        "type": "Feature",
                        "geometry": {
                            "type": "Point",
                            "coordinates": [item["longitude"], item["latitude"]],
                        },
                        "properties": {
                            "name": item["name"],
                            "osm_id": item["osm_id"],
                            "osm_type": item["osm_type"],
                            "district": item["district"],
                            "amenity": item["amenity"],
                        },
                    }
                )

        geojson = {"type": "FeatureCollection", "features": features}

        output_path = settings.BASE_DIR / "data" / "osm_pendidikan_duplicates.geojson"

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(geojson, file, ensure_ascii=False, indent=4)

        self.stdout.write(
            self.style.SUCCESS(f"Berhasil mengekspor {len(features)} objek.")
        )

        self.stdout.write(f"File: {output_path}")
