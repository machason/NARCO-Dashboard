from django.urls import path
from . import views

app_name = "datasets"
urlpatterns = [
    path("upload-livestock/<slug:department_slug>/<slug:category_slug>/", views.upload_livestock, name="upload_livestock"),
]
