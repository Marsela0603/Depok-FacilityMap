import json

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Membersihkan dan menggabungkan data pendidikan OSM"

    def handle(self, *args, **options):
        input_path = settings.BASE_DIR / "data" / "osm_pendidikan_depok.json"

        with open(input_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        # Nama yang objek OSM-nya akan digabung.
        merge_names = {
            "lp3t-nf",
            "pesantren al-iman",
            "sd beji 3",
            "sd rri cisalak",
            "sdn depok jaya 7",
            "sekolah cakra buana",
            "sma negeri 1 depok",
            "sma negeri 1 kota depok",
            "smp al istiqomah",
            "smp harapan massa",
            "smp it darul abidin",
        }

        groups = {}
        unnamed = []

        for item in data:
            name = (item.get("name") or "").strip()

            if not name or name.lower() == "tanpa nama":
                unnamed.append(item)
                continue

            normalized_name = name.lower()

            # Kelompok nama yang telah diperiksa.
            if normalized_name in merge_names:
                key = ("merge", normalized_name)
            else:
                # Objek lain tetap menjadi fasilitas tersendiri.
                key = (
                    "single",
                    item.get("osm_type"),
                    item.get("osm_id"),
                )

            groups.setdefault(key, []).append(item)

        final_data = []

        for key, items in groups.items():
            # Cari titik yang paling dekat dengan pusat kumpulan.
            avg_lat = sum(item["latitude"] for item in items) / len(items)

            avg_lon = sum(item["longitude"] for item in items) / len(items)

            representative = min(
                items,
                key=lambda item: (
                    (item["latitude"] - avg_lat) ** 2
                    + (item["longitude"] - avg_lon) ** 2
                ),
            )

            amenity = representative.get("amenity")

            if amenity == "university":
                facility_type = "Universitas"
            elif amenity == "college":
                facility_type = "Perguruan Tinggi"
            else:
                facility_type = "Lembaga pendidikan (jenis belum terverifikasi)"

            result = {
                "name": representative["name"],
                "facility_type": facility_type,
                "amenity": amenity,
                "latitude": representative["latitude"],
                "longitude": representative["longitude"],
                "district": representative["district"],
                "source_osm_refs": [
                    {
                        "type": item.get("osm_type"),
                        "id": item.get("osm_id"),
                    }
                    for item in items
                ],
                "source_object_count": len(items),
                "tags": representative.get("tags", {}),
            }

            final_data.append(result)

        # Simpan data pendidikan yang sudah dikonsolidasikan.
        output_path = settings.BASE_DIR / "data" / "osm_pendidikan_final.json"

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(
                final_data,
                file,
                ensure_ascii=False,
                indent=4,
            )

        # Simpan data tanpa nama untuk pemeriksaan terpisah.
        unnamed_path = settings.BASE_DIR / "data" / "osm_pendidikan_tanpa_nama.json"

        with open(unnamed_path, "w", encoding="utf-8") as file:
            json.dump(
                unnamed,
                file,
                ensure_ascii=False,
                indent=4,
            )

        merged_count = sum(1 for items in groups.values() if len(items) > 1)

        self.stdout.write(self.style.SUCCESS("\nKonsolidasi data pendidikan selesai!"))

        self.stdout.write(f"Data awal: {len(data)}")
        self.stdout.write(f"Data bernama hasil konsolidasi: {len(final_data)}")
        self.stdout.write(f"Kelompok yang digabung: {merged_count}")
        self.stdout.write(f"Data tanpa nama: {len(unnamed)}")

        self.stdout.write(f"\nFile utama: {output_path}")
        self.stdout.write(f"File tanpa nama: {unnamed_path}")
