import csv
from pathlib import Path

from django.contrib.gis.geos import Point
from django.db import transaction

from facilities.models import Facility, Category, District


# ==========================================
# KONFIGURASI
# ==========================================

BASE_DIR = Path.cwd()
DATA_DIR = BASE_DIR / "data"

FILES = [
    "data_pendidikan.csv",
    "data_kesehatan.csv",
    "data_transportasi.csv",
]

categories = {
    obj.name.strip().casefold(): obj
    for obj in Category.objects.all()
}

districts = {
    obj.name.strip().casefold(): obj
    for obj in District.objects.all()
}

total_imported = 0
total_skipped = 0
rejected = []

# Mencegah duplikat berdasarkan nama dan koordinat
existing = set()

for name, location in Facility.objects.values_list(
    "name", "location"
):
    if location:
        existing.add((
            name.strip().casefold(),
            round(location.y, 6),
            round(location.x, 6),
        ))


# ==========================================
# PROSES IMPORT
# ==========================================

with transaction.atomic():

    for filename in FILES:

        file_path = DATA_DIR / filename

        print(f"\nMemproses: {filename}")

        imported = 0
        skipped = 0

        with open(
            file_path,
            mode="r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            for row_number, row in enumerate(reader, start=2):

                name = (row.get("name") or "").strip()
                facility_type = (
                    row.get("facility_type") or ""
                ).strip()

                address = (
                    row.get("address") or ""
                ).strip()

                district_name = (
                    row.get("district") or ""
                ).strip()

                category_name = (
                    row.get("category") or ""
                ).strip()

                reason = None

                category = categories.get(
                    category_name.casefold()
                )

                district = districts.get(
                    district_name.casefold()
                )

                try:
                    latitude = float(row["latitude"])
                    longitude = float(row["longitude"])

                except (ValueError, TypeError, KeyError):
                    latitude = None
                    longitude = None
                    reason = "Koordinat tidak valid"

                # Validasi data
                if not name:
                    reason = "Nama fasilitas kosong"

                elif not category:
                    reason = "Kategori tidak ditemukan"

                elif not district:
                    reason = "Kecamatan tidak ditemukan"

                elif latitude is not None and longitude is not None:

                    # Batas perkiraan wilayah Depok
                    if not (
                        -6.5 <= latitude <= -6.3
                        and 106.7 <= longitude <= 106.9
                    ):
                        reason = "Koordinat di luar batas perkiraan Depok"

                # Periksa duplikat
                if reason is None:

                    key = (
                        name.casefold(),
                        round(latitude, 6),
                        round(longitude, 6),
                    )

                    if key in existing:
                        reason = "Data duplikat"

                # Simpan data bermasalah ke log
                if reason:

                    skipped += 1

                    rejected.append({
                        "file": filename,
                        "baris": row_number,
                        "name": name,
                        "latitude": row.get("latitude"),
                        "longitude": row.get("longitude"),
                        "alasan": reason,
                    })

                    continue

                # Simpan ke PostGIS
                Facility.objects.create(
                    name=name,
                    facility_type=facility_type,
                    address=address,
                    category=category,
                    district=district,
                    location=Point(
                        longitude,
                        latitude,
                        srid=4326
                    ),
                )

                existing.add(key)
                imported += 1

        total_imported += imported
        total_skipped += skipped

        print(f"Berhasil: {imported}")
        print(f"Dilewati: {skipped}")


# ==========================================
# SIMPAN LOG DATA BERMASALAH
# ==========================================

log_path = DATA_DIR / "log_import_fasilitas.csv"

with open(
    log_path,
    mode="w",
    encoding="utf-8-sig",
    newline=""
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "file",
            "baris",
            "name",
            "latitude",
            "longitude",
            "alasan",
        ]
    )

    writer.writeheader()
    writer.writerows(rejected)


print("\n================================")
print("IMPORT SELESAI")
print("================================")
print("Total berhasil:", total_imported)
print("Total dilewati:", total_skipped)
print("Total database:", Facility.objects.count())
print("Log:", log_path)