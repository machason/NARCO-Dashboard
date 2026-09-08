"""
Analytics JSON API endpoints.

All endpoints are @login_required + @department_role_required("viewer")
(except where noted).  Page views live in the dashboard app — this app
only exposes JSON APIs.
"""

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.http import JsonResponse

from departments.models import Category
from departments.permissions import department_role_required


def _get_category(request, department_slug, category_slug):
    """Shared helper: look up the category, raising 404 on mismatch."""
    return get_object_or_404(
        Category,
        department__slug=department_slug,
        slug=category_slug,
    )


# ---------------------------------------------------------------------------
# Time-series: total cattle over time
# ---------------------------------------------------------------------------


@login_required
@department_role_required("viewer")
def livestock_over_time(request, department_slug, category_slug):
    """JSON API: total cattle over time.

    Query params:
        period  ``yearly`` (default) or ``quarterly``
    """
    category = _get_category(request, department_slug, category_slug)
    from .queries import total_cattle_over_time

    period = request.GET.get("period", "yearly")
    if period not in ("yearly", "quarterly"):
        period = "yearly"

    data = list(total_cattle_over_time(category, period=period))
    return JsonResponse({
        "labels": [str(label) for label, _ in data],
        "values": [value for _, value in data],
        "period": period,
    })


# ---------------------------------------------------------------------------
# Breakdown by ranch
# ---------------------------------------------------------------------------


@login_required
@department_role_required("viewer")
def livestock_by_ranch_api(request, department_slug, category_slug):
    """JSON API: cattle breakdown by ranch.

    Query params:
        year  optional year-range slug, e.g. ``2025-2026``
    """
    category = _get_category(request, department_slug, category_slug)
    from .queries import livestock_by_ranch

    year = request.GET.get("year") or None
    data = list(livestock_by_ranch(category, year=year))
    return JsonResponse({
        "labels": [str(label) for label, _ in data],
        "values": [value for _, value in data],
    })


# ---------------------------------------------------------------------------
# Breakdown by livestock category
# ---------------------------------------------------------------------------


@login_required
@department_role_required("viewer")
def category_breakdown_api(request, department_slug, category_slug):
    """JSON API: cattle breakdown by livestock category.

    Query params:
        year  optional year-range slug
        ranch optional ranch name
    """
    category = _get_category(request, department_slug, category_slug)
    from .queries import category_breakdown

    year = request.GET.get("year") or None
    ranch = request.GET.get("ranch") or None
    data = list(category_breakdown(category, ranch=ranch, year=year))
    return JsonResponse({
        "labels": [str(label) for label, _ in data],
        "values": [value for _, value in data],
    })


# ---------------------------------------------------------------------------
# Movement summary (births / deaths / bought / sold)
# ---------------------------------------------------------------------------


@login_required
@department_role_required("viewer")
def movement_summary_api(request, department_slug, category_slug):
    """JSON API: total births, deaths, bought, sold.

    Query params:
        year  optional year-range slug
        ranch optional ranch name
    """
    category = _get_category(request, department_slug, category_slug)
    from .queries import movement_summary

    year = request.GET.get("year") or None
    ranch = request.GET.get("ranch") or None
    data = movement_summary(category, ranch=ranch, year=year)
    return JsonResponse(data)


# ---------------------------------------------------------------------------
# Forecast
# ---------------------------------------------------------------------------


@login_required
@department_role_required("viewer")
def forecast_api(request, department_slug, category_slug):
    """JSON API: forecast data (linear regression on yearly totals).

    Query params:
        years  number of years to forecast ahead (default 2)
    """
    category = _get_category(request, department_slug, category_slug)
    from .queries import forecast_cattle

    years_ahead = int(request.GET.get("years", 2))
    data = forecast_cattle(category, years_ahead=years_ahead)
    return JsonResponse(data)
