from django.db import models
from django.conf import settings


class Department(models.Model):
    """A department that owns its data and dashboard."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Category(models.Model):
    """A category within a department (e.g., Cattle under Planning)."""

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=100)
    slug = models.SlugField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("department", "slug")
        ordering = ["name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return f"{self.department.name} — {self.name}"


class DepartmentMembership(models.Model):
    """Links a user to a department with a role."""

    class Role(models.TextChoices):
        VIEWER = "viewer", "Viewer"
        UPLOADER = "uploader", "Uploader"
        ADMIN = "admin", "Admin"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE
    )
    department = models.ForeignKey(
        Department, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.VIEWER
    )

    class Meta:
        unique_together = ("user", "department")
        ordering = ["department__name", "user__username"]

    def __str__(self):
        return f"{self.user} — {self.department} ({self.role})"
