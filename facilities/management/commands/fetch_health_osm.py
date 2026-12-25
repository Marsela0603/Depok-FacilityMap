import json
import time
from pathlib import Path

import requests

from django.contrib.gis.geos import GEOSGeometry
from django.core.management.base import BaseCommand, CommandError

from facilities.models import District


class Command(BaseCommand):
    help = "Mengambil data fasilitas kesehatan dari OpenStreetMap"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]
        output_file = base_dir / "data" / "osm_kesehatan_raw.json"

        districts = District.objects.exclude(boundary=None)

        if not districts.exists():
            raise CommandError("Data batas kecamatan belum tersedia.")

        geometries = [district.boundary for district in districts]

        min_x = min(geom.extent[0] for geom in geometries)
        min_y = min(geom.extent[1] for geom in geometries)
        max_x = max(geom.extent[2] for geom in geometries)
        max_y = max(geom.extent[3] for geom in geometries)

        bbox = f"{min_y},{min_x},{max_y},{max_x}"

        query = f"""
        [out:json][timeout:180];
        (
          nwr["amenity"~"^(hospital|clinic|doctors)$"]({bbox});
          nwr["healthcare"~"^(hospital|clinic|doctor|centre)$"]({bbox});
        );
        out center tags;
        """

        endpoints = [
            "https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
        ]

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
                result = response.json()

                if "elements" not in result:
                    raise ValueError("Respons tidak memiliki elemen data.")

                data = result["elements"]

                output_file.parent.mkdir(parents=True, exist_ok=True)

                with open(output_file, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=2)

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Berhasil mengambil {len(data)} objek kesehatan."
                    )
                )

                self.stdout.write(f"File tersimpan: {output_file}")
                return

            except Exception as error:
                self.stderr.write(f"Gagal: {error}")
                time.sleep(3)

        raise CommandError("Semua endpoint Overpass gagal. Silakan coba lagi nanti.")
