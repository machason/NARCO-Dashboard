from django.urls import path
from . import views

app_name = "dashboard"
urlpatterns = [
    # Category routes
    path("<slug:department_slug>/<slug:category_slug>/", views.category_dashboard, name="category_dashboard"),
    path("<slug:department_slug>/<slug:category_slug>/analytics/", views.analytics_dashboard, name="analytics"),
    path("<slug:department_slug>/<slug:category_slug>/forecast/", views.forecast, name="forecast"),
    path("<slug:department_slug>/<slug:category_slug>/upload/", views.upload_view, name="upload"),
    # Legacy: redirect old department-only URLs to first category
    path("<slug:department_slug>/", views.department_redirect, name="department_redirect"),
]
