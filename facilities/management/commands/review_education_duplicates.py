import json
from collections import defaultdict

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Memeriksa objek pendidikan dengan nama berulang"

    def handle(self, *args, **options):
        file_path = settings.BASE_DIR / "data" / "osm_pendidikan_depok.json"

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        grouped = defaultdict(list)

        for item in data:
            name = item.get("name", "").strip().lower()

            if name and name != "tanpa nama":
                grouped[name].append(item)

        duplicates = {name: items for name, items in grouped.items() if len(items) > 1}

        print(f"Jumlah kelompok nama berulang: {len(duplicates)}")

        for name, items in sorted(duplicates.items()):
            print(f"\nNama: {name}")
            print(f"Jumlah objek: {len(items)}")

            for item in items:
                print(
                    f"  OSM ID: {item.get('osm_id')}\n"
                    f"  OSM Type: {item.get('osm_type')}\n"
                    f"  Kecamatan: {item.get('district')}\n"
                    f"  Koordinat: {item.get('latitude')}, "
                    f"{item.get('longitude')}"
                )
