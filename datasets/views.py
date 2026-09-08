from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from departments.models import Department, Category
from departments.permissions import require_department_role


def upload_livestock(request, department_slug, category_slug):
    """Upload a NARCO livestock Excel file with custom parsing."""
    department = get_object_or_404(Department, slug=department_slug)
    category = get_object_or_404(Category, department=department, slug=category_slug)
    require_department_role(request.user, department, min_role="uploader")

    if request.method == "POST":
        from django.http import JsonResponse
        from django.conf import settings
        from .models import UploadedFile
        from datasets.livestock_parser import ingest_livestock_file
        from constants import MAX_UPLOAD_SIZE, VALID_EXTENSIONS

        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            return JsonResponse({"error": "No file provided"}, status=400)

        if uploaded_file.size > MAX_UPLOAD_SIZE:
            return JsonResponse({"error": "File too large"}, status=413)

        ext = os.path.splitext(uploaded_file.name)[1].lower()
        if ext not in VALID_EXTENSIONS:
            return JsonResponse({"error": "Invalid file type"}, status=415)

        uploaded = UploadedFile.objects.create(
            category=category,
            file=uploaded_file,
            uploaded_by=request.user,
        )
        summary = ingest_livestock_file(uploaded)
        return JsonResponse({"status": "success", "summary": summary})

    return render(request, "datasets/upload_livestock.html", {"department": department, "category": category})
