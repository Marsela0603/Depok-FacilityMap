import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import URLError, HTTPError

from django.conf import settings
from django.contrib.gis.db.models import Extent
from django.core.management.base import BaseCommand, CommandError

from facilities.models import District


class Command(BaseCommand):
    help = "Mengambil data pendidikan Kota Depok dari OpenStreetMap"

    def handle(self, *args, **options):

        # Mengambil batas area dari polygon 11 kecamatan
        result = District.objects.exclude(boundary__isnull=True).aggregate(
            extent=Extent("boundary")
        )

        extent = result["extent"]

        if not extent:
            raise CommandError("Polygon kecamatan belum tersedia di database.")

        west, south, east, north = extent

        # Query fasilitas pendidikan OSM
        query = f"""
        [out:json][timeout:120];

        (
          nwr["amenity"~"^(school|college|university)$"]
          ({south},{west},{north},{east});
        );

        out center tags;
        """

        endpoints = [
            "https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
        ]

        data = None

        for endpoint in endpoints:
            self.stdout.write(f"Mencoba server: {endpoint}")

            request = Request(
                endpoint,
                data=urlencode({"data": query}).encode("utf-8"),
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "User-Agent": "DepokFacilityMap/1.0",
                },
                method="POST",
            )

            try:
                with urlopen(request, timeout=180) as response:
                    response_text = response.read().decode("utf-8").strip()

                if not response_text:
                    print("Server mengembalikan respons kosong.")
                    continue

                try:
                    data = json.loads(response_text)
                except json.JSONDecodeError:
                    print("Respons server bukan JSON yang valid.")
                    print("Isi respons:", response_text[:300])
                    continue

                if "elements" not in data:
                    print("Respons tidak memiliki data elements.")
                    continue

                print("Data berhasil diterima dari server.")
                break

            except (URLError, HTTPError, TimeoutError) as error:
                self.stdout.write(self.style.WARNING(f"Server gagal: {error}"))

        if data is None:
            raise CommandError(
                "Semua server Overpass gagal diakses. " "Coba lagi beberapa saat."
            )

        elements = data.get("elements", [])

        if not elements:
            raise CommandError("Tidak ada data pendidikan yang ditemukan.")

        # Simpan respons asli Overpass
        output_dir = Path(settings.BASE_DIR) / "data"
        output_dir.mkdir(exist_ok=True)

        output_file = output_dir / "osm_pendidikan_raw.json"

        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

        # Hitung jenis fasilitas berdasarkan tag amenity
        counts = {"school": 0, "college": 0, "university": 0}

        for element in elements:
            amenity = element.get("tags", {}).get("amenity")

            if amenity in counts:
                counts[amenity] += 1

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Pengambilan data berhasil!"))

        self.stdout.write(f"Total objek OSM: {len(elements)}")
        self.stdout.write(f'Sekolah: {counts["school"]}')
        self.stdout.write(f'College: {counts["college"]}')
        self.stdout.write(f'Universitas: {counts["university"]}')

        self.stdout.write("")
        self.stdout.write(f"File tersimpan: {output_file}")
