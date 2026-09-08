"""
datasets — Upload, schema, and ingested record models.

See blueprint §5 for the model design rationale.
"""

from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
from django.db import models
from departments.models import Category


class DatasetSchema(models.Model):
    """
    Declares what columns a category's upload SHOULD contain.
    Used for validation only — not a hard database constraint.
    """

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="schemas",
        null=True,  # Allow null for existing data
        blank=True,
    )
    name = models.CharField(max_length=100)
    # e.g. {"ranch": "str", "animal_count": "int", "date": "date"}
    expected_columns = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Dataset schemas"
        ordering = ["category__department__name", "category__name", "name"]

    def __str__(self):
        return f"{self.category.department.name if self.category else 'None'} / {self.category.name if self.category else 'None'} — {self.name}"


class UploadedFile(models.Model):
    """Tracks each upload through the pipeline:
    pending → validated → ingested/failed.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        VALIDATED = "validated", "Validated"
        INGESTED = "ingested", "Ingested"
        FAILED = "failed", "Failed"

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="uploads",
        null=True,  # Allow null for existing data
        blank=True,
    )
    schema = models.ForeignKey(
        DatasetSchema,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    file = models.FileField(upload_to="uploads/%Y/%m/")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    error_log = models.TextField(blank=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.file.name} ({self.get_status_display()})"


class DataRecord(models.Model):
    """
    One ingested row, category-agnostic. `payload` holds whatever
    columns that category's data actually has.

    `row_hash` enforces DB-level dedup (see blueprint §5).
    `record_date` is pulled out of payload for fast time-series queries.
    """

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="records",
        null=True,  # Allow null for existing data
        blank=True,
    )
    source_file = models.ForeignKey(
        UploadedFile,
        on_delete=models.CASCADE,
        related_name="records",
    )
    record_date = models.DateField(
        db_index=True, null=True, blank=True
    )
    row_hash = models.CharField(
        max_length=64, db_index=True
    )
    payload = models.JSONField()
    ingested_at = models.DateTimeField(auto_now_add=True)
    # --- period fields (migration 0003) ---
    period_type = models.CharField(
        max_length=10,
        choices=[
            ("yearly", "Yearly"),
            ("quarterly", "Quarterly"),
        ],
        default="yearly",
        db_index=True,
    )
    fiscal_year = models.PositiveIntegerField(
        null=True, blank=True, db_index=True,
    )
    quarter = models.PositiveSmallIntegerField(
        null=True, blank=True,
    )
    period_label = models.CharField(
        max_length=20, blank=True, default="",
    )

    class Meta:
        indexes = [
            models.Index(fields=["category", "record_date"]),
            GinIndex(fields=["payload"]),
            models.Index(fields=["row_hash"]),
            models.Index(fields=["category", "row_hash"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["category", "row_hash"],
                name="unique_record_per_category",
            )
        ]
        ordering = ["-record_date"]

    def __str__(self):
        d = self.record_date or "no-date"
        return f"{self.category.slug if self.category else 'none'} @ {d} — {len(self.payload)} fields"
