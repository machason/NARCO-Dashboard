import hashlib
import json
import logging
import math
import os
import re

import pandas as pd
from django.db import transaction

from .models import DataRecord, UploadedFile
from constants import (
    SKIP_CATEGORIES,
    RANCH_SHEETS,
    RANCH_COLUMN_MAP,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# File format detection
# ---------------------------------------------------------------------------

STANDARD_NARCO_COLS = 21   # standard NARCO cattle Excel files (21 columns)
STANDARD_HEADER_ROWS = 11  # standard NARCO files have 11 header rows

# Known sheet names in movement/movement-tracking files (17-column format).
# These are used AFTER stripping whitespace from the raw sheet name, so they
# must be stored without surrounding whitespace.
MOVEMENT_SHEETS = {"MISSENYI", "RUVU", "WEST KILL", "KONGWA", "KALAMBO",
                    "MKATA", "KIKULULA", "MZERI"}

# Sheet names that should be skipped entirely (no data rows to ingest).
SKIP_SHEET_NAMES = {"TOTAL", "TOTAL COMPANY"}

# Normalise variant sheet names to canonical ranch names.
# e.g. "WEST KILL" → "WEST" (some NARCO files spell it differently).
SHEET_NAME_NORMALISE = {
    "WEST KILL": "WEST",
}

# Column header text used to detect the 17-column movement format
MOVEMENT_HEADER_SIGNATURES = [
    "CATEGORY", "OPENING STOCK", "BIRTHS", "REGRADE IN", "BOUGHT"
]


def _detect_file_format(df: pd.DataFrame) -> str:
    """
    Detect whether a sheet is in the standard NARCO 21-column format or the
    17-column movement-tracking format.

    Returns:
        "standard" — 21-column NARCO cattle file
        "movement" — 17-column movement tracking file
        "unknown"  — neither format detected
    """
    ncols = df.shape[1]

    # Standard NARCO files have 21+ columns
    if ncols >= STANDARD_NARCO_COLS:
        return "standard"

    # 17-column movement files: check header row for known signatures
    if ncols >= 15:
        row1 = df.iloc[1] if len(df) > 1 else None
        if row1 is not None:
            first_few = [str(v).upper() for v in row1[:5]]
            if any(sig in first_few for sig in MOVEMENT_HEADER_SIGNATURES):
                return "movement"

    return "unknown"


def _detect_header_rows(df: pd.DataFrame, fmt: str) -> int:
    """Return how many rows to skip before data starts."""
    if fmt == "movement":
        # Movement files: row 0 = title, row 1 = header, data from row 2
        return 2
    # Standard NARCO: use constant
    return STANDARD_HEADER_ROWS


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def _extract_year(filename: str) -> str:
    """Extract year range from filename like 'CATTLE_2025_-_2026.xlsx'."""
    match = re.search(r'(\d{4})\s*[_-]+\s*-*\s*(\d{4})', filename)
    if match:
        return f"{match.group(1)}-{match.group(2)}"
    return "unknown"


def _clean_value(val):
    """Strip NaN/NA values to None so they don't poison JSON/PostgreSQL payloads."""
    if val is None:
        return None
    # Fast NaN check that works on numpy scalars (np.float64('nan') != np.float64('nan'))
    try:
        if val != val:
            return None
    except (TypeError, ValueError):
        pass
    # pd.isna covers pandas NA, numpy arrays, etc.
    try:
        if pd.isna(val):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(val, float) and math.isnan(val):
        return None
    if isinstance(val, str):
        stripped = val.strip().lower()
        if stripped in ("nan", "nat", ""):
            return None
        try:
            return float(val)
        except (TypeError, ValueError):
            return val.strip() or None
    return val


def _clean_row(row: dict) -> dict:
    return {k: _clean_value(v) for k, v in row.items()}


def _is_data_row(row: dict) -> bool:
    cat = row.get("category")
    if cat is None or str(cat).strip() == "":
        return False
    cat_upper = str(cat).strip().upper()
    if cat_upper in SKIP_CATEGORIES:
        return False
    return True


# ---------------------------------------------------------------------------
# Standard NARCO 21-column parsing
# ---------------------------------------------------------------------------

def parse_ranch_sheet(df: pd.DataFrame, ranch_name: str, year: str) -> list[dict]:
    """
    Parse a ranch sheet from a NARCO livestock Excel file.

    Handles varying column widths (21–25 cols across ranches) by using the
    full RANCH_COLUMN_MAP (now 21 entries, indices 0–20).  Extra trailing
    columns beyond the map are silently dropped.
    """
    fmt = _detect_file_format(df)
    if fmt == "movement":
        return _parse_movement_ranch_sheet(df, ranch_name, year)

    # --- Standard NARCO 21-column format ---
    header_rows = _detect_header_rows(df, "standard")
    df_data = df.iloc[header_rows:]
    max_idx = max(RANCH_COLUMN_MAP.keys())
    # Rename integer columns to string names so the column map matches
    rename_map = {i: RANCH_COLUMN_MAP[i] for i in range(max_idx + 1)}
    df_data = df_data.rename(columns=rename_map)
    # Select only mapped columns (drops unmapped trailing columns)
    df_aligned = df_data[list(RANCH_COLUMN_MAP.values())]
    df_clean = df_aligned.map(_clean_value)
    df_clean = df_clean.assign(ranch=ranch_name, year=year)

    if 'category' in df_clean.columns:
        df_clean = df_clean[~df_clean['category'].isin(SKIP_CATEGORIES)]

    def row_hash(row):
        row_dict = row.dropna().to_dict()
        canonical = json.dumps(row_dict, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode()).hexdigest()

    df_clean['hash'] = df_clean.apply(row_hash, axis=1)
    df_unique = df_clean.drop_duplicates(subset=['hash'])
    return df_unique.drop(columns=['hash']).to_dict(orient='records')


# ---------------------------------------------------------------------------
# Movement-tracking 17-column parsing
# ---------------------------------------------------------------------------

# Mapping from movement file column index → payload field name.
# The movement file has columns:
#   0: CATEGORY
#   1: OPENING STOCK
#   2: BIRTHS
#   3: REGRADE IN
#   4: BOUGHT
#   5: Transfer from other NARCO Ranches
#   6: RCOVERIES
#   7: SUB TOTAL
#   8: DEATHS AND LOSSES
#   9: REGRADED OUT
#   10: SOLD
#   11: Slaughtered for SALE
#   12: COMPLIMENTARY
#   13: MISSING
#   14: Transfer out to other Ranches
#   15: SUB TOTAL (out)
#   16: CLOSING STOCK

MOVEMENT_COLUMN_MAP = {
    0: "category",           # CATEGORY
    1: "opening_qty",        # OPENING STOCK
    2: "births",             # BIRTHS
    3: "regraded_in",        # REGRADE IN
    4: "bought",             # BOUGHT
    5: "transfers_in",       # Transfer from other NARCO Ranches
    6: "recoveries",         # RCOVERIES
    7: "sub_total_in",       # SUB TOTAL (in)
    8: "deaths",             # DEATHS AND LOSSES
    9: "regraded_out",       # REGRADED OUT
    10: "sold",              # SOLD
    11: "slaughtered",       # Slaughtered for SALE
    12: "complementary",     # COMPLIMENTARY
    13: "missing",           # MISSING (same field as above — duplicate concept)
    14: "transfers_out",     # Transfer out to other Ranches
    15: "sub_total_out",     # SUB TOTAL (out)
    16: "closing_qty",       # CLOSING STOCK
}


def _parse_movement_ranch_sheet(df: pd.DataFrame, ranch_name: str, year: str) -> list[dict]:
    """
    Parse a ranch sheet in the 17-column movement-tracking format.

    These files have a different column layout than the standard NARCO 21-column
    files: column 0 is "CATEGORY" (string), column 1 is "OPENING STOCK", etc.
    The parser maps these to the standard payload field names so downstream
    queries (total_cattle_over_time, movement_summary, etc.) work correctly.
    """
    # Detect header rows (movement files have 2 header rows)
    header_rows = _detect_header_rows(df, "movement")

    # Slice to data rows, then rename integer columns to string names
    df_data = df.iloc[header_rows:]
    # Rename integer columns to string names
    df_data = df_data.rename(columns=MOVEMENT_COLUMN_MAP)
    # Select only mapped columns
    df_aligned = df_data[list(MOVEMENT_COLUMN_MAP.values())]
    df_clean = df_aligned.map(_clean_value)
    df_clean = df_clean.assign(ranch=ranch_name, year=year)

    # Filter out skip categories
    if 'category' in df_clean.columns:
        df_clean = df_clean[~df_clean['category'].isin(SKIP_CATEGORIES)]

    # Compute hash for dedup
    def row_hash(row):
        row_dict = row.dropna().to_dict()
        canonical = json.dumps(row_dict, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode()).hexdigest()

    df_clean['hash'] = df_clean.apply(row_hash, axis=1)
    df_unique = df_clean.drop_duplicates(subset=['hash'])
    return df_unique.drop(columns=['hash']).to_dict(orient='records')


# ---------------------------------------------------------------------------
# Valuation sheet (same for both formats)
# ---------------------------------------------------------------------------

def parse_valuation_sheet(df: pd.DataFrame, year: str) -> list[dict]:
    records = []
    for idx in range(2, len(df)):
        row = df.iloc[idx]
        category = _clean_value(row.iloc[1]) if len(row) > 1 else None
        previous = _clean_value(row.iloc[2]) if len(row) > 2 else None
        current = _clean_value(row.iloc[3]) if len(row) > 3 else None
        change = _clean_value(row.iloc[4]) if len(row) > 4 else None

        if category is None or str(category).strip() == "":
            continue

        cat_str = str(category).strip()
        if cat_str.upper() in SKIP_CATEGORIES:
            continue

        records.append({
            "ranch": "ALL",
            "year": year,
            "category": cat_str,
            "previous_value": previous,
            "current_value": current,
            "change": change,
        })
    return records


# ---------------------------------------------------------------------------
# Main ingestion
# ---------------------------------------------------------------------------

@transaction.atomic
def ingest_livestock_file(uploaded_file: UploadedFile) -> dict:
    """Ingest a NARCO livestock Excel file with custom parsing."""
    if not uploaded_file.category:
        raise ValueError("Category is required for ingestion")

    file_path = uploaded_file.file.path
    filename = os.path.basename(uploaded_file.file.name)
    year = _extract_year(filename)

    xls = pd.ExcelFile(file_path)

    all_records = []
    summary = {"year": year, "sheets": {}, "total": 0}

    try:
        for sheet_name in xls.sheet_names:
            df = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
            records: list[dict] = []

            if sheet_name == "L-VATUATION":
                records = parse_valuation_sheet(df, year)
                summary["sheets"][sheet_name] = len(records)
            elif sheet_name in RANCH_SHEETS:
                records = parse_ranch_sheet(df, sheet_name, year)
                summary["sheets"][sheet_name] = len(records)
            elif sheet_name in SKIP_SHEET_NAMES:
                # "TOTAL", "TOTAL COMPANY", etc. — no data rows to ingest.
                summary["sheets"][sheet_name] = 0
                continue
            else:
                # Try to detect format for unrecognized sheet names (movement files
                # with variant names like "WEST KILL", "MKATA " with trailing space).
                fmt = _detect_file_format(df)
                if fmt == "movement":
                    clean_name = sheet_name.strip()
                    if clean_name in MOVEMENT_SHEETS:
                        # Normalise to canonical ranch name (e.g. "WEST KILL" → "WEST").
                        ranch_name = SHEET_NAME_NORMALISE.get(clean_name, clean_name)
                        records = _parse_movement_ranch_sheet(df, ranch_name, year)
                        summary["sheets"][sheet_name] = len(records)
                    else:
                        summary["sheets"][sheet_name] = 0
                else:
                    summary["sheets"][sheet_name] = 0

            all_records.extend(records)
            summary["total"] += len(records)

        data_records = []
        seen_hashes = set()

        for rec in all_records:
            canonical = json.dumps(rec, sort_keys=True, default=str)
            rh = hashlib.sha256(f"{uploaded_file.category_id}:{canonical}".encode()).hexdigest()
            if rh in seen_hashes:
                continue
            seen_hashes.add(rh)

            date_value = rec.get('date') or rec.get('timestamp') or rec.get('record_date')
            if date_value:
                try:
                    rec['record_date'] = pd.to_datetime(date_value).date()
                except (ValueError, TypeError):
                    pass

            data_records.append(DataRecord(
                category=uploaded_file.category,
                source_file=uploaded_file,
                record_date=rec.get('record_date'),
                row_hash=rh,
                period_label=year,
                payload=rec,
            ))

        # Post-process: ensure no NaN/NA values leak into JSON payloads
        for rec in all_records:
            for key in list(rec.keys()):
                v = rec[key]
                if v is None:
                    continue
                try:
                    if pd.isna(v):
                        rec[key] = None
                except (TypeError, ValueError):
                    pass

        DataRecord.objects.bulk_create(
            data_records,
            batch_size=500,
            update_conflicts=True,
            unique_fields=["category", "row_hash"],
            update_fields=["payload", "ingested_at", "record_date", "period_label"],
        )

        uploaded_file.status = UploadedFile.Status.INGESTED
        uploaded_file.save()

        return summary
    except Exception as e:
        # The outer @transaction.atomic block may already be aborted.
        # Use a savepoint so the status update can commit independently.
        with transaction.atomic():
            uploaded_file.status = UploadedFile.Status.FAILED
            uploaded_file.error_log = str(e)
            uploaded_file.save()
        raise