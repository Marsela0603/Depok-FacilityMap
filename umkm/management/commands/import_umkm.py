from decimal import Decimal, InvalidOperation

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand
from openpyxl import load_workbook

from umkm.models import CoffeeShop


def parse_number(value):
    if value is None:
        return None
    try:
        return Decimal(str(value).strip().replace(",", "."))
    except InvalidOperation:
        return None


class Command(BaseCommand):
    help = "Import UMKM Coffee Shop dari Excel"

    def add_arguments(self, parser):
        parser.add_argument("file_path")

    def handle(self, *args, **options):
        workbook = load_workbook(
            options["file_path"], data_only=True
        )
        sheet = workbook["Form Responses 1"]

        created = 0
        updated = 0
        skipped = 0

        for row_number, row in enumerate(
            sheet.iter_rows(min_row=2, values_only=True),
            start=2,
        ):
            name = str(row[2] or "").strip()
            district = str(row[4] or "").strip()

            lat = parse_number(row[5])
            lon = parse_number(row[6])

            # Lewati data di luar Depok
            if not district.startswith("3276"):
                skipped += 1
                self.stdout.write(
                    f"Baris {row_number}: kecamatan perlu dicek"
                )
                continue

            # Koordinat yang tidak valid harus diperiksa
            if (
                not name
                or lat is None
                or lon is None
                or not lat.is_finite()
                or not lon.is_finite()
                or not (-90 <= lat <= 90)
                or not (-180 <= lon <= 180)
            ):
                skipped += 1
                self.stdout.write(
                    f"Baris {row_number}: nama/koordinat invalid"
                )
                continue

            rating = parse_number(row[7])
            if (
                rating is not None
                and (
                    not rating.is_finite()
                    or not (0 <= rating <= 5)
                )
            ):
                rating = None

            # Jumlah review: terima bilangan bulat
            # atau pemisah ribuan titik
            review_text = str(row[8] or "").strip()
            review_count = (
                int(review_text.replace(".", ""))
                if review_text.replace(".", "").isdigit()
                else None
            )

            obj, is_created = CoffeeShop.objects.update_or_create(
                source_row=row_number,
                defaults={
                    "name": name,
                    "franchise": str(row[3] or "").strip(),
                    "district": district,
                    "location": Point(
                        float(lon), float(lat), srid=4326
                    ),
                    "rating": rating,
                    "review_count": review_count,
                    "price_range": str(row[9] or "").strip(),
                    "road_type": str(row[10] or "").strip(),
                    "online_order": (
                        str(row[11]).strip().lower() == "ya"
                    ),
                },
            )

            if is_created:
                created += 1
            else:
                updated += 1

        workbook.close()

        self.stdout.write(
            self.style.SUCCESS(
                f"Baru: {created}, diperbarui: {updated}, "
                f"dilewati: {skipped}"
            )
        )