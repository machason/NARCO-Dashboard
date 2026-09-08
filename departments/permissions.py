"""
departments — permission helpers.

Decorators:
    department_role_required(min_role) — view decorator that looks up the
    department from URL kwargs and checks membership.  Use this instead of
    calling require_department_role() manually in every view body.
"""
from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from .models import DepartmentMembership, Department


def require_department_role(user, department, min_role="viewer"):
    """
    Raise PermissionDenied if `user` is not a member of `department`
    with at least `min_role`.

    Role hierarchy: viewer < uploader < admin

    Superusers always have access to all departments.
    """
    if not user.is_authenticated:
        raise PermissionDenied
    if user.is_superuser:
        return True

    role_order = {"viewer": 0, "uploader": 1, "admin": 2}
    membership = DepartmentMembership.objects.filter(
        user=user, department=department
    ).first()
    if not membership or role_order[membership.role] < role_order[min_role]:
        raise PermissionDenied
    return membership


def get_department_queryset(request):
    """
    Return the Department queryset scoped to the requesting user.
    Superusers see all departments.
    Unauthenticated users get an empty queryset.
    """
    if not request.user.is_authenticated:
        return Department.objects.none()
    if request.user.is_superuser:
        return Department.objects.all()
    return Department.objects.filter(
        memberships__user=request.user
    ).distinct()


def department_role_required(min_role="viewer"):
    """
    Decorator for view functions that take `department_slug` (or
    `department_id`) in their URL kwargs.

    Usage::

        @department_role_required("viewer")
        def my_view(request, department_slug, ...):
            department = get_object_or_404(Department, slug=department_slug)
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            # Try department_slug first, fall back to department_id
            dept_slug = kwargs.get("department_slug")
            dept_id = kwargs.get("department_id")
            if dept_slug:
                department = get_object_or_404(Department, slug=dept_slug)
            elif dept_id:
                department = get_object_or_404(Department, pk=dept_id)
            else:
                raise PermissionDenied("No department identifier in URL kwargs.")
            require_department_role(request.user, department, min_role=min_role)
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
