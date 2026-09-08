from django.shortcuts import render
from departments.models import Department


def department_list(request):
    """Home page - show all departments."""
    departments = Department.objects.all()
    return render(request, "departments/list.html", {"departments": departments})


def department_dashboard(request, slug):
    """Department page - list categories within the department."""
    from django.shortcuts import get_object_or_404
    department = get_object_or_404(Department, slug=slug)
    categories = department.categories.all()
    return render(request, "departments/dashboard.html", {
        "department": department,
        "categories": categories,
    })
