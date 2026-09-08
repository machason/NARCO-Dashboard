"""
datasets — DEPRECATED generic ingestion engine.

Written for the pre-migration-0002 schema where DataRecord / UploadedFile /
DatasetSchema had a `department` FK. Migration 0002 (2026-09-03) replaced
`department` with `category`, so this module is kept only for reference.

For NARCO livestock Excel files use `livestock_parser.ingest_livestock_file()`.
For simple CSV/Excel uploads that match a DatasetSchema's expected_columns
directly, use the generic `ingest_file()` below (updated to use `category`
FK post-migration).
"""

import hashlib
import json
import logging
import math

import pandas as pd
from django.db import transaction

from .models import DataRecord, UploadedFile
from constants import SKIP_CATEGORIES, HEADER_ROWS

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Value cleaning — NaN / None normalisation for JSON + PostgreSQL
# ---------------------------------------------------------------------------


def _clean_value(val):
    """Convert any NaN-like value to None for JSON/PostgreSQL compatibility."""
    if val is None:
        return None
    if isinstance(val, float) and math.isnan(val):
        return None
    if isinstance(val, str) and val.strip().lower() in ("nan", "nat", ""):
        return None
    try:
        if pd.isna(val):
            return None
    except (TypeError, ValueError):
        pass
    return val


def _clean_row(row: dict) -> dict:
    """Return a new dict with all NaN-like values replaced by None."""
    return {k: _clean_value(v) for k, v in row.items()}


def _is_empty_row(row: dict) -> bool:
    """Return True when every value in *row* is None/NaN."""
    return all(v is None for v in row.values())


# ---------------------------------------------------------------------------
# File reading
# ---------------------------------------------------------------------------


def read_any(file_path: str) -> pd.DataFrame:
    """Read a CSV or Excel (.xlsx) file into a DataFrame."""
    if file_path.endswith(".csv"):
        return pd.read_csv(file_path)
    return pd.read_excel(file_path, sheet_name=0)


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------


def validate_columns(df: pd.DataFrame, expected_columns: dict) -> list[str]:
    """Return a list of missing-column error messages (empty if all present)."""
    errors: list[str] = []
    for col in expected_columns:
        if col not in df.columns:
            errors.append(f"Missing expected column: {col}")
    return errors


# ---------------------------------------------------------------------------
# Deduplication key
# ---------------------------------------------------------------------------


def row_hash(category_id: int, row: dict) -> str:
    """SHA-256 of ``category_id:canonical_json`` — the dedup key for
    DataRecord.unique_record_per_category."""
    canonical = json.dumps(row, sort_keys=True, default=str)
    return hashlib.sha256(
        f"{category_id}:{canonical}".encode()
    ).hexdigest()


# ---------------------------------------------------------------------------
# Main ingestion entry point
# ---------------------------------------------------------------------------


@transaction.atomic
def ingest_file(uploaded_file: UploadedFile) -> None:
    """Validate + bulk-upsert rows from an uploaded file.

    Uses the ``category`` FK (post-migration-0002).  For NARCO livestock
    Excel workbooks use :func:`livestock_parser.ingest_livestock_file`
    instead — this generic path is for simple CSV / Excel uploads whose
    columns match a ``DatasetSchema.expected_columns`` mapping directly.

    Sets *uploaded_file* status to INGESTED on success, FAILED on schema
    validation error.  Safe to call from a Celery task.
    """
    df = read_any(uploaded_file.file.path)

    # --- schema validation (only when a schema is attached) ---
    schema = uploaded_file.schema
    if schema is not None:
        errors = validate_columns(df, schema.expected_columns)
        if errors:
            uploaded_file.status = UploadedFile.Status.FAILED
            uploaded_file.error_log = "\n".join(errors)
            uploaded_file.save()
            logger.warning(
                "Ingestion failed for %s: %s", uploaded_file.id, errors
            )
            return

    # --- build record list ---
    records: list[DataRecord] = []
    seen_hashes: set[str] = set()
    skipped = 0

    for _, row in df.iterrows():
        payload = _clean_row(row.to_dict())

        if _is_empty_row(payload):
            skipped += 1
            continue

        rh = row_hash(uploaded_file.category_id, payload)

        if rh in seen_hashes:
            skipped += 1
            continue
        seen_hashes.add(rh)

        records.append(
            DataRecord(
                category=uploaded_file.category,
                source_file=uploaded_file,
                record_date=payload.get("date"),
                row_hash=rh,
                payload=payload,
            )
        )

    # --- bulk upsert ---
    DataRecord.objects.bulk_create(
        records,
        batch_size=500,
        update_conflicts=True,
        unique_fields=["category", "row_hash"],
        update_fields=["payload", "record_date", "ingested_at"],
    )
    uploaded_file.status = UploadedFile.Status.INGESTED
    uploaded_file.save()
    logger.info(
        "Ingested %d records for upload %s (%d skipped)",
        len(records), uploaded_file.id, skipped,
    )
