import json
from pathlib import Path
from collections import Counter, defaultdict

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Memeriksa kualitas data kesehatan hasil validasi"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]
        file_path = base_dir / "data" / "osm_kesehatan_depok.json"

        if not file_path.exists():
            raise CommandError("File data kesehatan Depok tidak ditemukan.")

        with open(file_path, encoding="utf-8") as file:
            data = json.load(file)

        named = [item for item in data if item.get("name")]
        unnamed = [item for item in data if not item.get("name")]

        print("\n=== RINGKASAN DATA KESEHATAN ===")
        print("Total data:", len(data))
        print("Memiliki nama:", len(named))
        print("Tanpa nama:", len(unnamed))

        print("\n=== BERDASARKAN AMENITY ===")
        for key, total in Counter(
            item.get("amenity") or "Tidak tersedia" for item in data
        ).items():
            print(f"{key}: {total}")

        print("\n=== BERDASARKAN HEALTHCARE ===")
        for key, total in Counter(
            item.get("healthcare") or "Tidak tersedia" for item in data
        ).items():
            print(f"{key}: {total}")

        print("\n=== BERDASARKAN KECAMATAN ===")
        for key, total in sorted(Counter(item["district"] for item in data).items()):
            print(f"{key}: {total}")

        print("\n=== 15 DATA PERTAMA ===")
        for item in data:
            print(
                f'{item.get("name") or "Tanpa nama"} | '
                f'amenity={item.get("amenity")} | '
                f'healthcare={item.get("healthcare")} | '
                f'kecamatan={item["district"]}'
            )

        print("\n=== NAMA YANG BERULANG ===")
        name_groups = defaultdict(list)

        for item in named:
            normalized = item["name"].strip().lower()
            name_groups[normalized].append(item)

        duplicates = {
            name: items for name, items in name_groups.items() if len(items) > 1
        }

        if not duplicates:
            print("Tidak ditemukan nama berulang.")
        else:
            for name, items in duplicates.items():
                print(f"\n{name}: {len(items)} objek")
                for item in items:
                    print(
                        f'  - {item["osm_type"]}/{item["osm_id"]} | '
                        f'{item["district"]} | '
                        f'{item["latitude"]}, {item["longitude"]}'
                    )
