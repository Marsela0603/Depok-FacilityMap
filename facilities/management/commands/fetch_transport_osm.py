import json
from pathlib import Path

import requests

from django.core.management.base import BaseCommand, CommandError
from facilities.models import District


class Command(BaseCommand):
    help = "Mengambil data terminal dan stasiun dari OpenStreetMap"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]
        output_file = base_dir / "data" / "osm_transport_raw.json"

        # Ambil batas seluruh kecamatan Depok
        districts = District.objects.exclude(boundary__isnull=True)

        if not districts.exists():
            raise CommandError("Data batas kecamatan belum tersedia.")

        # Gabungkan seluruh batas kecamatan
        boundaries = [district.boundary for district in districts]
        combined = boundaries[0]

        for boundary in boundaries[1:]:
            combined = combined.union(boundary)

        west, south, east, north = combined.extent

        # Query terminal bus dan stasiun kereta api
        query = f"""
        [out:json][timeout:180];
        (
          nwr["amenity"="bus_station"]({south},{west},{north},{east});
          nwr["railway"="station"]({south},{west},{north},{east});
          nwr["public_transport"="station"]({south},{west},{north},{east});
        );
        out center tags;
        """

        # Daftar server Overpass
        endpoints = [
            "https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
        ]

        result = None

        # Coba satu per satu server Overpass
        for endpoint in endpoints:
            try:
                self.stdout.write(f"Menghubungi: {endpoint}")

                response = requests.post(
                    endpoint,
                    data={"data": query},
                    timeout=240,
                    headers={"User-Agent": "DepokFacilityMap/1.0"},
                )

                response.raise_for_status()

                try:
                    result = response.json()

                except ValueError:
                    preview = response.text[:300].replace("\n", " ")

                    self.stdout.write(
                        self.style.WARNING(f"Respons bukan JSON. Isi awal: {preview}")
                    )
                    result = None
                    continue

                if not isinstance(result, dict) or "elements" not in result:
                    self.stdout.write(
                        self.style.WARNING("Format JSON tidak sesuai respons Overpass.")
                    )
                    result = None
                    continue

                # Server berhasil memberikan data
                break

            except requests.RequestException as error:
                self.stdout.write(self.style.WARNING(f"Gagal: {error}"))
                result = None

        # Jika seluruh server gagal
        if result is None:
            raise CommandError(
                "Gagal mengambil data dari seluruh Overpass API. "
                "Coba kembali beberapa saat lagi."
            )

        # Ambil objek hasil query
        elements = result.get("elements", [])

        # Simpan data mentah
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(elements, file, ensure_ascii=False, indent=2)

        # Tampilkan hasil
        self.stdout.write(
            self.style.SUCCESS(
                f"Berhasil mengambil {len(elements)} objek transportasi."
            )
        )

        self.stdout.write(f"File tersimpan: {output_file}")
