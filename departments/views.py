from django.conf import settings
from django.shortcuts import render
from django.shortcuts import redirect

from departments.models import Department


def department_list(request):
    """
    Home page - show all departments.

    When the database is empty, show a friendly empty state instead of
    letting Django resolve a bogus /accounts/login/ URL.
    """
    departments = Department.objects.all()
    if not departments.exists():
        if settings.DEBUG:
            return redirect("/admin/login/")
        return render(
            request,
            "departments/empty.html",
            {"message": "No departments have been added yet. When data is loaded, "
                        "the list of departments will appear here."},
        )
    return render(
        request,
        "departments/list.html",
        {"departments": departments},
    )


def department_dashboard(request, slug):
    """Department page - list categories within the department."""
    from django.shortcuts import get_object_or_404
    department = get_object_or_404(Department, slug=slug)
    categories = department.categories.all()
    return render(request, "departments/dashboard.html", {
        "department": department,
        "categories": categories,
    })
