from django.urls import path
from . import views

app_name = "analytics"
urlpatterns = [
    # JSON APIs only — page views live in dashboard app
    path("livestock-over-time/<slug:department_slug>/<slug:category_slug>/", views.livestock_over_time, name="livestock_over_time"),
    path("livestock-by-ranch/<slug:department_slug>/<slug:category_slug>/", views.livestock_by_ranch_api, name="livestock_by_ranch"),
    path("category-breakdown/<slug:department_slug>/<slug:category_slug>/", views.category_breakdown_api, name="category_breakdown"),
    path("movement-summary/<slug:department_slug>/<slug:category_slug>/", views.movement_summary_api, name="movement_summary"),
    path("forecast/<slug:department_slug>/<slug:category_slug>/", views.forecast_api, name="forecast_api"),
]
