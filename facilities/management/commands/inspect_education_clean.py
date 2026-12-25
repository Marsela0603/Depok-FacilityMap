import json
from collections import Counter
from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Memeriksa kualitas data pendidikan Depok"

    def handle(self, *args, **options):
        file_path = settings.BASE_DIR / "data" / "osm_pendidikan_depok.json"

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        print(f"Total data: {len(data)}")

        named = [
            item for item in data if item.get("name") and item["name"] != "Tanpa nama"
        ]

        unnamed = len(data) - len(named)

        print(f"Memiliki nama: {len(named)}")
        print(f"Tanpa nama: {unnamed}")

        print("\nJumlah berdasarkan amenity:")
        for key, value in Counter(
            item.get("amenity", "Tidak diketahui") for item in data
        ).items():
            print(f"- {key}: {value}")

        print("\nInformasi school:level:")
        levels = Counter(
            item["tags"].get("school:level", "Tidak tersedia") for item in data
        )

        for key, value in levels.items():
            print(f"- {key}: {value}")

        print("\n10 nama fasilitas pertama:")
        for item in named[:10]:
            print(f"- {item['name']} " f"({item['amenity']}) - {item['district']}")

        print("\nPotensi duplikasi nama:")
        name_counts = Counter(item["name"].strip().lower() for item in named)

        duplicates = {name: count for name, count in name_counts.items() if count > 1}

        if duplicates:
            for name, count in duplicates.items():
                print(f"- {name}: {count} objek")
        else:
            print("Tidak ditemukan nama yang berulang.")
