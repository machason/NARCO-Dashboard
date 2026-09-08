from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.http import JsonResponse
from departments.models import Department, Category
from django.contrib.auth.decorators import login_required
from departments.permissions import department_role_required
from datasets.models import DataRecord, UploadedFile
from constants import MAX_UPLOAD_SIZE, VALID_EXTENSIONS
import os


@login_required
@department_role_required("viewer")
def department_redirect(request, department_slug):
    """Redirect to the first category or show department overview."""
    department = get_object_or_404(Department, slug=department_slug)
    categories = department.categories.all()

    if categories.exists():
        if categories.count() == 1:
            return redirect(
                "dashboard:category_dashboard",
                department_slug=department.slug,
                category_slug=categories.first().slug,
            )
        return render(
            request, "dashboard/department.html",
            {"department": department, "categories": categories},
        )
    else:
        return render(
            request, "dashboard/department.html",
            {"department": department, "categories": []},
        )


@department_role_required("viewer")
def category_dashboard(request, department_slug, category_slug):
    """Category overview with stats and navigation."""
    department = get_object_or_404(Department, slug=department_slug)
    category = get_object_or_404(Category, department=department, slug=category_slug)

    total_records = DataRecord.objects.filter(category=category).count()
    total_uploads = UploadedFile.objects.filter(category=category).count()
    recent_uploads = UploadedFile.objects.filter(category=category).order_by("-uploaded_at")[:5]

    return render(
        request, "dashboard/category.html",
        {
            "department": department,
            "category": category,
            "total_records": total_records,
            "total_uploads": total_uploads,
            "recent_uploads": recent_uploads,
        },
    )


@department_role_required("viewer")
def analytics_dashboard(request, department_slug, category_slug):
    """Analytics page with charts for a category."""
    department = get_object_or_404(Department, slug=department_slug)
    category = get_object_or_404(Category, department=department, slug=category_slug)
    return render(
        request, "analytics/dashboard.html",
        {"department": department, "category": category},
    )


@department_role_required("viewer")
def forecast(request, department_slug, category_slug):
    """Forecast page."""
    department = get_object_or_404(Department, slug=department_slug)
    category = get_object_or_404(Category, department=department, slug=category_slug)
    return render(
        request, "analytics/forecast.html",
        {"department": department, "category": category},
    )


@department_role_required("uploader")
def upload_view(request, department_slug, category_slug):
    """Upload page for a category."""
    department = get_object_or_404(Department, slug=department_slug)
    category = get_object_or_404(Category, department=department, slug=category_slug)

    if request.method == "POST":
        from datasets.livestock_parser import ingest_livestock_file

        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            messages.error(request, "No file provided.")
            return render(request, "datasets/upload.html", {
                "department": department, "category": category,
            })

        if uploaded_file.size > MAX_UPLOAD_SIZE:
            messages.error(
                request,
                f"File too large (max {MAX_UPLOAD_SIZE // (1024*1024)}MB).",
            )
            return render(request, "datasets/upload.html", {
                "department": department, "category": category,
            })

        ext = os.path.splitext(uploaded_file.name)[1].lower()
        if ext not in VALID_EXTENSIONS:
            messages.error(request, "Invalid file type. Use .csv or .xlsx.")
            return render(request, "datasets/upload.html", {
                "department": department, "category": category,
            })

        uploaded = UploadedFile.objects.create(
            category=category,
            file=uploaded_file,
            uploaded_by=request.user,
        )

        ingest_livestock_file(uploaded)

        return redirect(
            "dashboard:category_dashboard",
            department_slug=department_slug,
            category_slug=category_slug,
        )

    return render(request, "datasets/upload.html", {
        "department": department,
        "category": category,
        "schemas": category.schemas.all(),
    })
