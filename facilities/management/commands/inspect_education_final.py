import json
from collections import Counter

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Memeriksa dataset pendidikan final"

    def handle(self, *args, **options):
        file_path = settings.BASE_DIR / "data" / "osm_pendidikan_final.json"

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        print(f"Total fasilitas final: {len(data)}")

        print("\nJumlah berdasarkan amenity:")
        for key, value in sorted(Counter(item["amenity"] for item in data).items()):
            print(f"- {key}: {value}")

        print("\nJumlah berdasarkan jenis fasilitas:")
        for key, value in sorted(
            Counter(item["facility_type"] for item in data).items()
        ):
            print(f"- {key}: {value}")

        print("\nJumlah berdasarkan kecamatan:")
        for key, value in sorted(Counter(item["district"] for item in data).items()):
            print(f"- {key}: {value}")

        print("\nPemeriksaan referensi OSM:")
        missing_refs = sum(1 for item in data if not item.get("source_osm_refs"))

        merged = sum(1 for item in data if item.get("source_object_count", 0) > 1)

        print(f"- Data tanpa referensi OSM: {missing_refs}")
        print(f"- Fasilitas hasil penggabungan: {merged}")

        print("\n10 contoh data final:")
        for item in data[:10]:
            print(
                f"- {item['name']} | "
                f"{item['facility_type']} | "
                f"{item['district']} | "
                f"OSM objects: {item['source_object_count']}"
            )
