"""
departments — admin customization.
"""

from django.contrib import admin
from .models import Department, Category, DepartmentMembership


class CategoryInline(admin.TabularInline):
    model = Category
    prepopulated_fields = {"slug": ("name",)}
    extra = 1


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "slug")
    ordering = ("name",)
    inlines = [CategoryInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "department", "slug", "created_at")
    list_filter = ("department",)
    search_fields = ("name", "department__name")
    ordering = ("department__name", "name")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(DepartmentMembership)
class DepartmentMembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "department", "role")
    list_filter = ("department", "role")
    search_fields = ("user__username", "department__name")
