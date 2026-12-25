import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Menyiapkan data transportasi final Kota Depok"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]

        input_file = base_dir / "data" / "osm_transport_depok.json"
        output_file = base_dir / "data" / "osm_transport_final.json"

        if not input_file.exists():
            raise CommandError("File data transportasi tidak ditemukan.")

        with open(input_file, encoding="utf-8") as file:
            data = json.load(file)

        selected_names = {
            "Depok Baru": "Stasiun",
            "Citayam": "Stasiun",
            "Pondok Rajeg": "Stasiun",
            "Depok": "Stasiun",
            "Universitas Indonesia": "Stasiun",
            "Pondok Cina": "Stasiun",
            "Harjamukti": "Stasiun",
            "Terminal Bus Jatijajar Depok": "Terminal",
            "Terminal Depok Baru": "Terminal",
            "Terminal Depok Margonda": "Terminal",
        }

        final_data = []
        found_names = set()

        for item in data:
            name = item.get("name")

            if name not in selected_names:
                continue

            facility_type = selected_names[name]

            final_data.append(
                {
                    "osm_type": item["osm_type"],
                    "osm_id": item["osm_id"],
                    "name": name,
                    "facility_type": facility_type,
                    "latitude": item["latitude"],
                    "longitude": item["longitude"],
                    "district": item["district"],
                    "tags": item.get("tags", {}),
                }
            )

            found_names.add(name)

        missing_names = set(selected_names) - found_names

        if missing_names:
            raise CommandError(f"Data berikut tidak ditemukan: {sorted(missing_names)}")

        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(final_data, file, ensure_ascii=False, indent=2)

        self.stdout.write(
            self.style.SUCCESS(
                f"Berhasil menyiapkan {len(final_data)} data transportasi."
            )
        )

        self.stdout.write(f"File tersimpan: {output_file}")
