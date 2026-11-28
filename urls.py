"""NARCO-Dashboard URL configuration.

Root router: mounts each app's urls.py and defines the top-level
dashboard entry point.
"""

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("dashboard.urls")),
    path("departments/", include("departments.urls")),
    path("datasets/", include("datasets.urls")),
    path("analytics/", include("analytics.urls")),
]
