import json

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.gis.db.models import PointField
from django.core.paginator import Paginator
from django.db import connection
from django.db.models import Count
from django.db.models.functions import Cast
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .forms import FacilityForm
from .models import Category, District, Facility
from .serializers import (
    CategorySerializer,
    DistrictSerializer,
    FacilityGeoSerializer,
)


#Perhitungan fasilitas per kecamatan
def get_spatial_counting_data():
    districts = District.objects.all().order_by("name")
    categories = Category.objects.all().order_by("name")

    results = []

    for district in districts:

        #Jika batas kecamatan belum tersedia
        if district.boundary is None:
            category_data = {
                category.name: 0 for category in categories
            }

            results.append(
                {
                    "district_id": district.id,
                    "district_name": district.name,
                    "categories": category_data,
                    "total": 0,
                }
            )

            continue

        #Mengambil fasilitas dalam batas kecamatan
        facilities = Facility.objects.annotate(
            geom_location=Cast(
                "location",
                output_field=PointField(srid=4326),
            )
        ).filter(
            geom_location__intersects=district.boundary
        )

        #Menghitung fasilitas berdasarkan kategori
        category_counts = dict(
            facilities.values("category_id")
            .annotate(total=Count("id"))
            .values_list("category_id", "total")
        )

        category_data = {
            category.name: category_counts.get(category.id, 0)
            for category in categories
        }

        results.append(
            {
                "district_id": district.id,
                "district_name": district.name,
                "categories": category_data,
                "total": sum(category_counts.values()),
            }
        )

    return {
        "total_districts": len(results),
        "total_facilities": sum(
            item["total"] for item in results
        ),
        "results": results,
    }


#Halaman dasbor
@login_required
def home(request):
    spatial_data = get_spatial_counting_data()

    data_kecamatan = spatial_data["results"]
    total_fasilitas = spatial_data["total_facilities"]

    total_pendidikan = sum(
        item["categories"].get("Pendidikan", 0)
        for item in data_kecamatan
    )

    total_kesehatan = sum(
        item["categories"].get("Kesehatan", 0)
        for item in data_kecamatan
    )

    total_transportasi = sum(
        item["categories"].get("Transportasi", 0)
        for item in data_kecamatan
    )

    data_kategori = [
        {
            "name": "Pendidikan",
            "total": total_pendidikan,
        },
        {
            "name": "Kesehatan",
            "total": total_kesehatan,
        },
        {
            "name": "Transportasi",
            "total": total_transportasi,
        },
    ]

    context = {
        "total_fasilitas": total_fasilitas,
        "total_pendidikan": total_pendidikan,
        "total_kesehatan": total_kesehatan,
        "total_transportasi": total_transportasi,
        "total_kecamatan": spatial_data["total_districts"],
        "data_kategori": data_kategori,
        "data_kecamatan": data_kecamatan,
    }

    return render(request, "facilities/index.html", context)


#Halaman peta persebaran
@login_required
def map_view(request):
    return render(request, "facilities/map.html")


#Daftar fasilitas
@login_required
def facility_list_view(request):
    facilities = (
        Facility.objects.select_related("category", "district")
        .all()
        .order_by("name")
    )

    #Pencarian fasilitas
    search = request.GET.get("search", "").strip()

    if search:
        facilities = facilities.filter(name__icontains=search)

    #Filter kategori
    category_id = request.GET.get("category", "")

    if category_id:
        facilities = facilities.filter(category_id=category_id)

    #Filter kecamatan
    district_id = request.GET.get("district", "")

    if district_id:
        facilities = facilities.filter(district_id=district_id)

    total_fasilitas = facilities.count()

    #Pagination
    paginator = Paginator(facilities, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "facilities": page_obj,
        "page_obj": page_obj,
        "total_fasilitas": total_fasilitas,
        "categories": Category.objects.all().order_by("name"),
        "districts": District.objects.all().order_by("name"),
        "search": search,
        "selected_category": category_id,
        "selected_district": district_id,
    }

    return render(
        request,
        "facilities/facility_list.html",
        context,
    )


#Fasilitas berdasarkan kategori
@login_required
def category_facility_view(request, category_name):
    category = get_object_or_404(Category, name=category_name)

    facilities = (
        Facility.objects.select_related("category", "district")
        .filter(category=category)
        .order_by("name")
    )

    #Pencarian fasilitas
    search = request.GET.get("search", "").strip()

    if search:
        facilities = facilities.filter(name__icontains=search)

    #Filter kecamatan
    district_id = request.GET.get("district", "")

    if district_id:
        facilities = facilities.filter(district_id=district_id)

    total_fasilitas = facilities.count()

    #Pagination
    paginator = Paginator(facilities, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "facilities": page_obj,
        "page_obj": page_obj,
        "total_fasilitas": total_fasilitas,
        "categories": Category.objects.all().order_by("name"),
        "districts": District.objects.all().order_by("name"),
        "search": search,
        "selected_category": str(category.id),
        "selected_district": district_id,
        "page_title": f"Fasilitas {category.name}",
    }

    return render(
        request,
        "facilities/facility_list.html",
        context,
    )


#Detail fasilitas
@login_required
def facility_detail_view(request, pk):
    facility = get_object_or_404(
        Facility.objects.select_related("category", "district"),
        pk=pk,
    )

    context = {
        "facility": facility,
    }

    return render(
        request,
        "facilities/facility_detail.html",
        context,
    )


#Tambah fasilitas
@staff_member_required
def facility_create_view(request):
    if request.method == "POST":
        form = FacilityForm(request.POST)

        if form.is_valid():
            facility = form.save()

            messages.success(
                request,
                f"Fasilitas {facility.name} berhasil ditambahkan.",
            )

            return redirect("facility-list")

    else:
        form = FacilityForm()

    context = {
        "form": form,
        "page_title": "Tambah Fasilitas",
    }

    return render(
        request,
        "facilities/facility_form.html",
        context,
    )


#Edit fasilitas
@staff_member_required
def facility_update_view(request, pk):
    facility = get_object_or_404(Facility, pk=pk)

    if request.method == "POST":
        form = FacilityForm(request.POST, instance=facility)

        if form.is_valid():
            facility = form.save()

            messages.success(
                request,
                f"Fasilitas {facility.name} berhasil diperbarui.",
            )

            return redirect("facility-list")

    else:
        form = FacilityForm(instance=facility)

    context = {
        "form": form,
        "page_title": "Edit Fasilitas",
    }

    return render(
        request,
        "facilities/facility_form.html",
        context,
    )


#Hapus fasilitas
@staff_member_required
@require_POST
def facility_delete_view(request, pk):
    facility = get_object_or_404(Facility, pk=pk)

    name = facility.name
    facility.delete()

    messages.success(
        request,
        f"Fasilitas {name} berhasil dihapus.",
    )

    return redirect("facility-list")


#Batas kecamatan
@login_required
def district_boundary_view(request):
    districts = (
        District.objects.exclude(boundary__isnull=True)
        .order_by("name")
    )

    features = []

    for district in districts:
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "id": district.id,
                    "name": district.name,
                },
                "geometry": json.loads(
                    district.boundary.geojson
                ),
            }
        )

    return JsonResponse(
        {
            "type": "FeatureCollection",
            "features": features,
        }
    )


#Query spasial per kecamatan
@login_required
def spatial_query_view(request, pk):
    district = get_object_or_404(District, pk=pk)

    if district.boundary is None:
        return JsonResponse(
            {"error": "Batas kecamatan belum tersedia."},
            status=404,
        )

    facilities = Facility.objects.annotate(
        geom_location=Cast(
            "location",
            output_field=PointField(srid=4326),
        )
    ).filter(
        geom_location__intersects=district.boundary
    )

    data = list(
        facilities.values(
            "id",
            "name",
            "facility_type",
            "category__name",
        )
    )

    return JsonResponse(
        {
            "district": district.name,
            "total": len(data),
            "facilities": data,
        }
    )


#API perhitungan spasial
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def spatial_counting_view(request):
    return Response(get_spatial_counting_data())


#Halaman analisis buffer
@login_required
def buffer_page(request):
    categories = Category.objects.all().order_by("name")

    context = {
        "categories": categories,
    }

    return render(request, "facilities/buffer.html", context)


#Analisis buffer
@login_required
def buffer_analysis_api(request):
    category_id = request.GET.get("category", "")
    radius = request.GET.get("radius", "1000")

    allowed_radii = ["500", "1000", "2000", "3000"]

    #Validasi radius
    if radius not in allowed_radii:
        return JsonResponse(
            {"error": "Radius tidak valid."},
            status=400,
        )

    #Validasi kategori
    if not category_id.isdigit():
        return JsonResponse(
            {"error": "Pilih kategori fasilitas."},
            status=400,
        )

    if not Category.objects.filter(pk=category_id).exists():
        return JsonResponse(
            {"error": "Kategori tidak ditemukan."},
            status=404,
        )

    radius = int(radius)

    #Nama tabel dan kolom
    quote = connection.ops.quote_name

    table = quote(Facility._meta.db_table)
    pk_col = quote(Facility._meta.pk.column)

    location_col = quote(
        Facility._meta.get_field("location").column
    )

    name_col = quote(
        Facility._meta.get_field("name").column
    )

    category_col = quote(
        Facility._meta.get_field("category").column
    )

    #Buffer dalam satuan meter
    sql = f"""
        SELECT
            {pk_col},
            {name_col},

            ST_AsGeoJSON(
                {location_col}::geometry
            ) AS point_geojson,

            ST_AsGeoJSON(
                ST_Buffer(
                    {location_col}::geography,
                    %s
                )::geometry
            ) AS buffer_geojson

        FROM {table}

        WHERE {category_col} = %s
          AND {location_col} IS NOT NULL
    """

    with connection.cursor() as cursor:
        cursor.execute(sql, [radius, int(category_id)])
        rows = cursor.fetchall()

    features = []

    for facility_id, name, point, buffer in rows:
        properties = {
            "id": facility_id,
            "name": name,
            "radius": radius,
        }

        #Titik fasilitas
        features.append(
            {
                "type": "Feature",
                "geometry": json.loads(point),
                "properties": {
                    **properties,
                    "layer": "facility",
                },
            }
        )

        #Area buffer
        features.append(
            {
                "type": "Feature",
                "geometry": json.loads(buffer),
                "properties": {
                    **properties,
                    "layer": "buffer",
                },
            }
        )

    return JsonResponse(
        {
            "type": "FeatureCollection",
            "features": features,
            "count": len(rows),
            "radius": radius,
        }
    )


#Halaman fasilitas terdekat
@login_required
def nearest_page(request):
    categories = Category.objects.all().order_by("name")

    context = {
        "categories": categories,
    }

    return render(request, "facilities/nearest.html", context)


#Analisis fasilitas terdekat
@login_required
def nearest_facility_api(request):
    category_id = request.GET.get("category", "")

    #Validasi koordinat
    try:
        lat = float(request.GET.get("lat", ""))
        lng = float(request.GET.get("lng", ""))

    except (ValueError, TypeError):
        return JsonResponse(
            {"error": "Koordinat tidak valid."},
            status=400,
        )

    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return JsonResponse(
            {"error": "Koordinat di luar rentang."},
            status=400,
        )

    #Validasi kategori
    if not category_id.isdigit():
        return JsonResponse(
            {"error": "Pilih kategori fasilitas."},
            status=400,
        )

    if not Category.objects.filter(pk=category_id).exists():
        return JsonResponse(
            {"error": "Kategori tidak ditemukan."},
            status=404,
        )

    #Nama tabel dan kolom
    quote = connection.ops.quote_name

    table = quote(Facility._meta.db_table)
    pk_col = quote(Facility._meta.pk.column)

    name_col = quote(
        Facility._meta.get_field("name").column
    )

    location_col = quote(
        Facility._meta.get_field("location").column
    )

    category_col = quote(
        Facility._meta.get_field("category").column
    )

    #Menghitung jarak fasilitas
    sql = f"""
        SELECT
            {pk_col},
            {name_col},

            ST_X({location_col}::geometry),
            ST_Y({location_col}::geometry),

            ST_Distance(
                {location_col}::geography,
                ST_SetSRID(
                    ST_MakePoint(%s, %s),
                    4326
                )::geography
            ) AS distance

        FROM {table}

        WHERE {category_col} = %s
          AND {location_col} IS NOT NULL

        ORDER BY distance ASC, {pk_col} ASC

        LIMIT 1
    """

    with connection.cursor() as cursor:
        cursor.execute(sql, [lng, lat, int(category_id)])
        result = cursor.fetchone()

    if result is None:
        return JsonResponse(
            {"error": "Tidak ada fasilitas dalam kategori ini."},
            status=404,
        )

    facility_id, name, facility_lng, facility_lat, distance = result

    return JsonResponse(
        {
            "id": facility_id,
            "name": name,
            "latitude": facility_lat,
            "longitude": facility_lng,
            "distance": round(distance, 2),
        }
    )


#API fasilitas
class FacilityListAPIView(generics.ListAPIView):
    serializer_class = FacilityGeoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = (
            Facility.objects.select_related("category", "district")
            .all()
            .order_by("name")
        )

        category_id = self.request.query_params.get("category")
        district_id = self.request.query_params.get("district")
        search = self.request.query_params.get("search")

        if category_id:
            queryset = queryset.filter(category_id=category_id)

        if district_id:
            queryset = queryset.filter(district_id=district_id)

        if search:
            queryset = queryset.filter(name__icontains=search)

        return queryset


#API kategori
class CategoryListAPIView(generics.ListAPIView):
    queryset = Category.objects.all().order_by("name")
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]


#API kecamatan
class DistrictListAPIView(generics.ListAPIView):
    queryset = District.objects.all().order_by("name")
    serializer_class = DistrictSerializer
    permission_classes = [IsAuthenticated]


#Login
class FacilityLoginView(LoginView):
    template_name = "registration/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy("home")


#Logout
class FacilityLogoutView(LogoutView):
    next_page = reverse_lazy("login")