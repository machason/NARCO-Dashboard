"""
Narco Dashboard — Centralized constants and configuration.

This file eliminates code duplication across the codebase by centralizing
commonly used constants such as ranch sheets, skip categories, and header rows.
"""

# Ranch sheets for livestock data processing
RANCH_SHEETS = [
    "KALAMBO",
    "KONGWA",
    "RUVU",
    "MISSENYI",
    "WEST",
    "KIKULULA",
    "MZERI",
    "MKATA",
    "MABALE",
]

# Categories to skip during data processing
SKIP_CATEGORIES = {
    "TOTAL",
    "LESS 10%",
    "N.R.V.",
    "N.R.V",
    "SUB TOTAL",
    "SUB-TOTAL",
    "BREEDING STOCK",
}

# Number of header rows to skip in ranch sheet Excel files
HEADER_ROWS = 11

# Column mapping for ranch sheets (21 columns)
# Index: header name
RANCH_COLUMN_MAP = {
    0: "opening_unit_price",
    1: "opening_value_total",
    2: "category",
    3: "opening_qty",
    4: "births",
    5: "regraded_in",
    6: "bought",
    7: "transfers_in",
    8: "recoveries",
    9: "sub_total_in",
    10: "deaths",
    11: "regraded_out",
    12: "sold",
    13: "complementary",
    14: "missing",
    15: "transfers_out",
    16: "sub_total_out",
    17: "closing_qty",
    18: "closing_value",
    19: "closing_unit_price",
    20: "closing_stock_accounts",
}

# Maximum file upload size in bytes (100MB)
MAX_UPLOAD_SIZE = 100 * 1024 * 1024

# Valid file extensions for uploads
VALID_EXTENSIONS = {
    '.csv',
    '.xlsx',
}

# Valid MIME types for uploads
VALID_MIME_TYPES = {
    'text/csv',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
}

# Analytics cache timeout in seconds (5 minutes)
ANALYTICS_CACHE_TIMEOUT = 300

# Background task retry configuration
MAX_UPLOAD_RETRIES = 3
RETRY_DELAY = 300  # 5 minutes in seconds

# Linear regression forecast defaults
DEFAULT_FORECAST_YEARS = 2
MIN_HISTORICAL_DATA_POINTS = 2

# Pagination defaults
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 100

# Color palette for charts and UI
COLORS = {
    'gold': '#D9A441',
    'gold_light': 'rgba(217,164,65,0.2)',
    'gold_lighter': 'rgba(217,164,65,0.1)',
    'sky': '#6E93A1',
    'sky_light': 'rgba(110,147,161,0.2)',
    'rust': '#B5613C',
    'rust_light': 'rgba(181,97,60,0.2)',
    'success': '#10B981',
    'warning': '#F59E0B',
    'error': '#EF4444',
    'text_primary': '#EDE6D6',
    'text_dim': '#9CA89A',
    'text_faint': '#6E7A6E',
    'bg_primary': '#1B2420',
    'bg_panel': '#212C24',
    'bg_raised': '#26332B',
    'line': 'rgba(237,230,214,0.09)',
}