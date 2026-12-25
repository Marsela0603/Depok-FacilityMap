import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Memeriksa data pendidikan dari OpenStreetMap"

    def handle(self, *args, **options):
        file_path = settings.BASE_DIR / "data" / "osm_pendidikan_raw.json"

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        elements = data.get("elements", [])

        self.stdout.write(f"Total objek: {len(elements)}")
        self.stdout.write("\n10 contoh objek:\n")

        for index, element in enumerate(elements[:10], start=1):
            tags = element.get("tags", {})

            name = tags.get("name", "Tidak ada nama")
            amenity = tags.get("amenity", "-")

            lat = element.get("lat")
            lon = element.get("lon")

            if lat is None or lon is None:
                center = element.get("center", {})
                lat = center.get("lat")
                lon = center.get("lon")

            self.stdout.write(
                f"{index}. {name}\n"
                f"   Jenis: {amenity}\n"
                f"   Koordinat: {lat}, {lon}\n"
                f"   OSM ID: {element.get('id')}\n"
            )
