import json
from pathlib import Path
from collections import Counter, defaultdict

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Menyiapkan data final fasilitas kesehatan Kota Depok"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parents[3]

        input_file = base_dir / "data" / "osm_kesehatan_depok.json"
        final_file = base_dir / "data" / "osm_kesehatan_final.json"
        review_file = base_dir / "data" / "osm_kesehatan_review.json"
        unnamed_file = base_dir / "data" / "osm_kesehatan_tanpa_nama.json"

        if not input_file.exists():
            raise CommandError("File data kesehatan Depok tidak ditemukan.")

        with open(input_file, encoding="utf-8") as file:
            data = json.load(file)

        # Nama yang sudah diketahui merupakan fasilitas kesehatan,
        # tetapi jenis atau identitasnya masih perlu diperiksa.
        review_names = {
            "bidan",
            "bidan ny ida",
            "bidan mery lestanty",
            "herbal insani",
            "dniwika",
            "gmm blok j1 no 37",
            "plong cimanggis",
            "h. sayuti",
            "dahlia",
            "klinik 24 jam",
            "klinik ibu dan anak",
        }

        # Objek yang bukan fasilitas kesehatan sesuai kategori project.
        excluded_names = {
            "school",
        }

        # Dua kelompok duplikat yang sudah diperiksa sebelumnya.
        merge_names = {
            "klinik tugu sawangan",
            "klinik depok medika",
        }

        unnamed = []
        review = []
        excluded = []
        candidates = []

        def classify(item):
            name = item["name"].strip()
            normalized = name.lower()

            if normalized in excluded_names:
                return None

            if normalized in review_names:
                return None

            # Puskesmas
            if normalized.startswith(("puskesmas", "puskemas")):
                return "Puskesmas"

            # Rumah sakit
            if (
                normalized.startswith("rs ")
                or normalized.startswith("rsia ")
                or normalized.startswith("rsu ")
                or normalized.startswith("rsud ")
                or normalized.startswith("rumah sakit")
                or " hospital" in normalized
            ):
                return "Rumah Sakit"

            # Klinik berdasarkan nama yang jelas
            if "klinik" in normalized or "clinic" in normalized:
                return "Klinik"

            # Tag OSM sebagai bukti pendukung
            if item.get("healthcare") == "clinic":
                return "Klinik"

            return None

        for item in data:
            name = (item.get("name") or "").strip()

            if not name:
                unnamed.append(item)
                continue

            normalized = name.lower()

            if normalized in excluded_names:
                excluded.append(
                    {
                        **item,
                        "reason": "Bukan fasilitas kesehatan yang menjadi cakupan project",
                    }
                )
                continue

            if normalized in review_names:
                review.append(
                    {**item, "reason": "Nama atau jenis fasilitas perlu diverifikasi"}
                )
                continue

            facility_type = classify(item)

            if facility_type is None:
                review.append(
                    {
                        **item,
                        "reason": "Belum cukup bukti untuk menentukan jenis fasilitas",
                    }
                )
                continue

            candidates.append({**item, "facility_type": facility_type})

        # Kelompokkan nama yang sudah diketahui duplikatnya.
        grouped = defaultdict(list)

        for item in candidates:
            normalized = item["name"].strip().lower()

            if normalized in merge_names:
                grouped[normalized].append(item)
            else:
                # Objek lain tetap menjadi fasilitas tersendiri.
                grouped[f'{normalized}_{item["osm_type"]}_{item["osm_id"]}'].append(
                    item
                )

        final_data = []

        for group in grouped.values():
            # Jika satu objek, langsung gunakan.
            if len(group) == 1:
                representative = group[0].copy()
            else:
                # Pilih titik yang paling dekat dengan rata-rata koordinat.
                avg_lat = sum(x["latitude"] for x in group) / len(group)
                avg_lon = sum(x["longitude"] for x in group) / len(group)

                representative = min(
                    group,
                    key=lambda x: (
                        (x["latitude"] - avg_lat) ** 2 + (x["longitude"] - avg_lon) ** 2
                    ),
                ).copy()

            representative["source_osm_refs"] = [
                {"type": item["osm_type"], "id": item["osm_id"]} for item in group
            ]

            representative["source_object_count"] = len(group)

            # Format data yang akan digunakan untuk import.
            final_data.append(
                {
                    "name": representative["name"],
                    "facility_type": representative["facility_type"],
                    "latitude": representative["latitude"],
                    "longitude": representative["longitude"],
                    "district": representative["district"],
                    "source_osm_refs": representative["source_osm_refs"],
                    "source_object_count": representative["source_object_count"],
                    "tags": representative["tags"],
                }
            )

        # Simpan seluruh hasil pemeriksaan.
        final_file.parent.mkdir(parents=True, exist_ok=True)

        for path, content in [
            (final_file, final_data),
            (review_file, review),
            (unnamed_file, unnamed),
        ]:
            with open(path, "w", encoding="utf-8") as file:
                json.dump(content, file, ensure_ascii=False, indent=2)

        print("\n=== HASIL PERSIAPAN DATA KESEHATAN ===")
        print("Total objek awal:", len(data))
        print("Data final:", len(final_data))
        print("Data perlu verifikasi:", len(review))
        print("Data tanpa nama:", len(unnamed))
        print("Data dikeluarkan:", len(excluded))

        print("\n=== JENIS FASILITAS FINAL ===")
        for name, total in sorted(
            Counter(item["facility_type"] for item in final_data).items()
        ):
            print(f"{name}: {total}")

        print("\n=== DATA FINAL PER KECAMATAN ===")
        for name, total in sorted(
            Counter(item["district"] for item in final_data).items()
        ):
            print(f"{name}: {total}")

        print("\n=== FILE YANG DIBUAT ===")
        print("Final:", final_file)
        print("Review:", review_file)
        print("Tanpa nama:", unnamed_file)
