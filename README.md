# NARCO Dashboard

Central livestock data platform for a ranching operation: 9 ranches,
five years of cattle movement data, persisted to PostgreSQL and served
through a Django REST API with role-scoped dashboards.

## What it does

- Upload NARCO cattle Excel files (21-column standard + 17-column
  movement-tracking formats) with automatic format detection.
- Parse, validate, and ingest rows into category-agnostic `DataRecord`
  payloads.
- Role-scoped API + dashboard endpoints: uploader, viewer, and
  department-scoped aggregates (cattle over time, by ranch, breakdown).
- Forecast from historical quantities (linear regression, configurable
  horizon).
- Backfill helper for period fields after schema migrations
  (`backfill_periods.py`).

## Stack

- Backend: Django 5 + Django REST Framework + PostgreSQL
- Frontend: Django templates + Chart.js + Handsontable (read-only admin
  surface; full UI is a chart/dashboard layer)
- Data: PostgreSQL (PostgreSQL 18)

## Quick start

1. Create and activate a virtual environment.

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

2. Install the pinned dependencies.

   ```bash
   pip install -r requirements.txt
   ```

3. Choose a database. The project defaults to SQLite so it runs
   without PostgreSQL anywhere; switch to PostgreSQL by setting
   `DB_ENGINE=django.db.backends.postgresql` and the `DB_*` values
   from your working environment. `settings.py` shows the shape.

   ```bash
   cp .env.example .env
   # edit .env (DB_ENGINE, DB_NAME, DB_USER, DB_PASSWORD, DB_HOST,
   # DB_PORT, SECRET_KEY, DEBUG)
   ```

4. Run migrations.

   ```bash
   python manage.py migrate
   ```

5. Run the dev server.

   ```bash
   python manage.py runserver
   ```

   The dashboard is served at `http://localhost:8000/`. The uploaded
   files stay under `media/uploads/<year>/<month>/` and are never
   committed.

## Data

- Raw uploads live in `media/uploads/` (git-ignored). The repo keeps
  no livestock files.
- Schema migrations live under each app's `migrations/` directory and
  are committed.

## Commands worth knowing

```bash
python manage.py makemigrations          # stage new migrations
python manage.py migrate                 # apply
python manage.py loaddata                # reload seed data (if provided)
python backfill_periods.py               # migration 0003 period backfill
python ingest_cleanup.py                 # cleanup orphans + ingest pending
```

## Notes

- `datasets/ingestion.py` is retained for reference only — it used the
  pre-migration-0002 schema (`department` FK) and should not be used
  for new ingestion. Use `datasets.livestock_parser.ingest_livestock_file()`.
- The `media/` directory is git-ignored. Data files are artefacts of a
  working install, not source.
