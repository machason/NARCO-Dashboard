from django.db.models import Sum, FloatField
from django.db.models.functions import Cast
from datasets.models import DataRecord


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


def _quarterly_grouping_legacy(year_list):
    """Legacy quarterly grouping from payload__year strings.

    Only used when fiscal_year/quarter fields are not yet populated.
    Splits each year-range string into 4 quarters, distributing the total
    evenly with remainder allocation so sums always reconcile.
    """
    result = []
    for year_val, total in year_list:
        start_year, _end_year = _parse_year_range(year_val)
        if start_year is None:
            result.append((str(year_val), total))
            continue
        base = int(total) // 4
        rem = int(total) % 4
        for q in range(1, 5):
            val = base + (1 if q <= rem else 0)
            result.append((f"{start_year} Q{q}", val))
    return result


def total_cattle_over_time(category, period="yearly"):
    """Sum of opening_qty aggregated by period across all ranches.

    Args:
        category: Category model instance.
        period: "yearly" (default) or "quarterly".

    Returns:
        List of (label, value) tuples.

        Yearly output uses ``period_label`` (e.g. "2020-2021") when
        populated (post-migration rows), falling back to ``fiscal_year``
        as a plain year string ("2020") for rows that only have the
        numeric field.  Pre-migration rows without any period fields
        fall back to grouping by ``payload__year``.

        Quarterly output uses ``fiscal_year`` + ``quarter`` when both
        are populated.  Rows that only have ``period_label`` but no
        ``quarter`` (pre-migration rows) are skipped from quarterly
        output — they contribute to yearly totals only.  This means
        quarterly charts may show fewer data points than yearly charts
        until all rows are fully backfilled with quarter info.
    """
    base_qs = (
        DataRecord.objects
        .filter(
            category=category,
            payload__ranch__in=[
                "KALAMBO", "KONGWA", "RUVU", "MISSENYI", "WEST",
                "KIKULULA", "MZERI", "MKATA",
            ],
        )
        .exclude(payload__category__in=[
            "TOTAL", "N.R.V.", "N.R.V", "SUB TOTAL", "SUB-TOTAL", "BREEDING STOCK",
        ])
    )

    # Detect whether we have the new period fields populated
    sample = base_qs.filter(fiscal_year__isnull=False).first()
    has_fiscal = sample is not None

    # Check whether we actually have quarterly data (quarter field populated)
    if has_fiscal:
        quarterly_count = base_qs.filter(quarter__isnull=False).count()
        has_quarterly = quarterly_count > 0
    else:
        has_quarterly = False

    if period == "quarterly":
        if has_fiscal and has_quarterly:
            qs = (
                base_qs
                .filter(quarter__isnull=False)
                .values("fiscal_year", "quarter")
                .order_by("fiscal_year", "quarter")
                .annotate(
                    total=Sum(Cast("payload__opening_qty", FloatField()))
                )
                .values_list("fiscal_year", "quarter", "total")
            )
            return [
                (f"{fy} Q{q}", total)
                for fy, q, total in qs
            ]
        else:
            # No quarterly data — fall back to legacy even-split from payload__year
            yearly_qs = (
                base_qs
                .values("payload__year")
                .order_by("payload__year")
                .annotate(
                    total=Sum(Cast("payload__opening_qty", FloatField()))
                )
                .values_list("payload__year", "total")
            )
            return _quarterly_grouping_legacy(yearly_qs)

    # Yearly
    if has_fiscal:
        qs = (
            base_qs
            .values("period_label", "fiscal_year")
            .order_by("period_label")
            .annotate(
                total=Sum(Cast("payload__opening_qty", FloatField()))
            )
            .values_list("period_label", "fiscal_year", "total")
        )
        result = []
        for label, fy, total in qs:
            if label:
                result.append((str(label), total))
            else:
                result.append((str(fy), total))
        return result

    # Legacy fallback — group by payload__year string
    return (
        base_qs
        .values("payload__year")
        .order_by("payload__year")
        .annotate(
            total=Sum(Cast("payload__opening_qty", FloatField()))
        )
        .values_list("payload__year", "total")
    )


def livestock_by_ranch(category, year=None):
    """Sum of opening_qty grouped by ranch.

    Args:
        category: Category model instance.
        year: Optional year-range string (e.g. "2025-2026") to filter by
              ``period_label``.  When omitted, aggregates across all years.
    """
    qs = DataRecord.objects.filter(category=category)
    if year:
        qs = qs.filter(period_label=year)
    return (
        qs.exclude(payload__category__in=[
            "TOTAL", "N.R.V.", "N.R.V", "SUB TOTAL", "SUB-TOTAL", "BREEDING STOCK",
        ])
        .exclude(payload__ranch="ALL")
        .values("payload__ranch")
        .order_by("payload__ranch")
        .annotate(
            total=Sum(Cast("payload__opening_qty", FloatField()))
        )
        .values_list("payload__ranch", "total")
    )


def category_breakdown(category, ranch=None, year=None):
    """Sum of opening_qty grouped by livestock category.

    Args:
        category: Category model instance.
        ranch: Optional ranch filter on ``payload__ranch``.
        year: Optional year-range string to filter by ``period_label``.
    """
    qs = DataRecord.objects.filter(category=category)
    if ranch:
        qs = qs.filter(payload__ranch=ranch)
    if year:
        qs = qs.filter(period_label=year)
    return (
        qs.exclude(payload__category__in=[
            "TOTAL", "N.R.V.", "N.R.V", "SUB TOTAL", "SUB-TOTAL", "BREEDING STOCK",
        ])
        .exclude(payload__ranch="ALL")
        .values("payload__category")
        .order_by("payload__category")
        .annotate(
            total=Sum(Cast("payload__opening_qty", FloatField()))
        )
        .values_list("payload__category", "total")
    )


def movement_summary(category, ranch=None, year=None):
    """Total births, deaths, bought, sold across all time (or filtered).

    Args:
        category: Category model instance.
        ranch: Optional ranch filter.
        year: Optional year-range string to filter by ``period_label``.
    """
    qs = DataRecord.objects.filter(category=category)
    if ranch:
        qs = qs.filter(payload__ranch=ranch)
    if year:
        qs = qs.filter(period_label=year)

    result = (
        qs.exclude(payload__category__in=[
            "TOTAL", "N.R.V.", "N.R.V", "SUB TOTAL", "SUB-TOTAL", "BREEDING STOCK",
        ])
        .exclude(payload__ranch="ALL")
        .aggregate(
            births=Sum(Cast("payload__births", FloatField())),
            deaths=Sum(Cast("payload__deaths", FloatField())),
            bought=Sum(Cast("payload__bought", FloatField())),
            sold=Sum(Cast("payload__sold", FloatField())),
        )
    )

    return {k: v or 0 for k, v in result.items()}


def forecast_cattle(category, years_ahead=2):
    """Simple linear regression forecast of total cattle.

    Uses yearly grouping internally.  Forecast is computed from the yearly
    totals regardless of the display period, so quarterly views don't
    produce misleading regression inputs.

    Returns:
        dict with keys: historical, forecast, slope, r_squared, intercept, trend
    """
    import statistics

    historical = list(total_cattle_over_time(category, period="yearly"))

    if len(historical) < 2:
        return {
            "historical": historical,
            "forecast": [],
            "slope": 0,
            "r_squared": 0,
        }

    x = list(range(len(historical)))
    y = [float(v) for _, v in historical]
    labels = [str(l) for l, _ in historical]

    n = len(x)
    x_mean = statistics.mean(x)
    y_mean = statistics.mean(y)

    numerator = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x, y))
    denominator = sum((xi - x_mean) ** 2 for xi in x)

    if denominator == 0:
        slope = 0
    else:
        slope = numerator / denominator

    intercept = y_mean - slope * x_mean

    y_pred = [slope * xi + intercept for xi in x]
    ss_res = sum((yi - yp) ** 2 for yi, yp in zip(y, y_pred))
    ss_tot = sum((yi - y_mean) ** 2 for yi in y)
    r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0

    # Parse last label to figure out next year range
    last_label = labels[-1] if labels else "2025-2026"
    parts = last_label.split("-")
    if len(parts) == 2:
        try:
            start_year = int(parts[0])
            end_year = int(parts[1])
        except ValueError:
            start_year = 2025
            end_year = 2026
    else:
        start_year = 2025
        end_year = 2026

    forecast = []
    for i in range(1, years_ahead + 1):
        x_future = len(historical) - 1 + i
        y_future = slope * x_future + intercept
        f_label = f"{start_year + i}-{end_year + i}"
        forecast.append((f_label, round(y_future)))

    return {
        "historical": historical,
        "forecast": forecast,
        "slope": round(slope),
        "r_squared": round(r_squared, 3),
        "intercept": round(intercept),
        "trend": "up" if slope > 0 else "down" if slope < 0 else "flat",
    }
