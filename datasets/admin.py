"""
datasets — admin customization.
"""

from django.contrib import admin
from .models import DatasetSchema, UploadedFile, DataRecord


@admin.register(DatasetSchema)
class DatasetSchemaAdmin(admin.ModelAdmin):
    list_display = ("category", "name", "created_at")
    list_filter = ("category__department", "category")
    search_fields = ("name", "category__name")
    ordering = ("category__department__name", "category__name", "name")


@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ("category", "status", "uploaded_by", "uploaded_at")
    readonly_fields = ("error_log",)
    list_filter = ("status", "category__department", "category")
    search_fields = ("file", "category__name")
    date_hierarchy = "uploaded_at"


@admin.register(DataRecord)
class DataRecordAdmin(admin.ModelAdmin):
    list_display = ("category", "source_file", "record_date", "ingested_at")
    list_filter = ("category__department", "category", "record_date")
    search_fields = ("row_hash", "category__name")
    readonly_fields = ("row_hash", "ingested_at", "source_file", "category", "payload")
    date_hierarchy = "record_date"
