from django.urls import path
from . import views

app_name = "departments"
urlpatterns = [
    path("", views.department_list, name="department_list"),
    path("<slug:slug>/", views.department_dashboard, name="department_dashboard"),
]
