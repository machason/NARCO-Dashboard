"""
Backfill script for migration 0003 — populate period fields on existing DataRecord rows.

Parses the payload__year string (e.g. "2020-2021") to extract the start fiscal_year,
sets period_type='yearly', period_label=str(payload__year), quarter=None.

Run:  cd /mnt/dev/Narco_Dashboard/Narco && python3 backfill_periods.py
"""

import os
import sys
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Narco.settings")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.db import transaction
from datasets.models import DataRecord, Category


def _parse_year_range(year_str):
    """Parse '2020-2021' into (start_year, end_year). Returns (None, None) on failure."""
    if not year_str:
        return None, None
    parts = str(year_str).strip().split("-")
    if len(parts) == 2:
        try:
            return int(parts[0].strip()), int(parts[1].strip())
        except ValueError:
            return None, None
    return None, None


@transaction.atomic
def backfill():
    cattle = Category.objects.get(department__name="Production", name="Cattle")
    records = DataRecord.objects.filter(category=cattle, fiscal_year__isnull=True)
    count = records.count()
    print(f"Backfilling {count} cattle records...")

    updated = 0
    for rec in records:
        year_str = rec.payload.get("year") if rec.payload else None
        if year_str is None:
            continue
        fy, _ = _parse_year_range(year_str)
        if fy is None:
            continue
        rec.period_type = "yearly"
        rec.fiscal_year = fy
        rec.period_label = str(year_str)
        rec.quarter = None
        rec.save(update_fields=["period_type", "fiscal_year", "period_label", "quarter"])
        updated += 1

    print(f"Done. Updated {updated} of {count} records.")


if __name__ == "__main__":
    backfill()
