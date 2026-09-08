#!/usr/bin/env python3
"""
Clean up orphan/broken uploads and ingest the pending CATTLE_2024-2025.xlsx
with the fixed parser (handles both 21-column NARCO and 17-column movement formats).
"""
import os, sys, django

os.environ['DJANGO_SETTINGS_MODULE'] = 'Narco.settings'
django.setup()

from datasets.models import DataRecord, UploadedFile
from datasets.livestock_parser import ingest_livestock_file
from departments.models import Category

cattle = Category.objects.get(department__name='Production', name='Cattle')

print("=== Current DB state ===")
for uf in UploadedFile.objects.filter(category=cattle).order_by('-uploaded_at'):
    recs = DataRecord.objects.filter(source_file=uf).count()
    print(f"  {uf.file.name:50s} {uf.get_status_display():8s} {recs:>3} recs  {uf.file.size:>8} bytes")

# Step 1: Delete orphan/broken upload records
print("\n=== Deleting orphan/broken UploadedFile records ===")
deleted = 0
for uf in list(UploadedFile.objects.filter(category=cattle)):
    fn = os.path.basename(uf.file.name)
    is_broken = (
        uf.status == 'ingested' and DataRecord.objects.filter(source_file=uf).count() == 0
    ) or fn in ('test_upload.xlsx', 'CATTLE_2025-2026_TEST.xlsx', 'CATTLE_2025-2026_TEST_ho795Kr.xlsx')
    if is_broken:
        print(f"  Deleting: {fn} (status={uf.get_status_display()}, recs={DataRecord.objects.filter(source_file=uf).count()})")
        # Delete any DataRecords referencing this file first
        DataRecord.objects.filter(source_file=uf).delete()
        uf.delete()
        deleted += 1
print(f"Deleted {deleted} orphan uploads")

print("\n=== Current DB state after cleanup ===")
for uf in UploadedFile.objects.filter(category=cattle).order_by('-uploaded_at'):
    recs = DataRecord.objects.filter(source_file=uf).count()
    print(f"  {uf.file.name:50s} {uf.get_status_display():8s} {recs:>3} recs  {uf.file.size:>8} bytes")

# Step 2: Ingest pending files
print("\n=== Ingesting pending files ===")
pending = UploadedFile.objects.filter(category=cattle, status='pending')
print(f"Pending files: {pending.count()}")
for uf in pending:
    fn = os.path.basename(uf.file.name)
    fsize = os.path.getsize(uf.file.path)
    print(f"  Ingesting: {fn} ({fsize} bytes)...")
    try:
        summary = ingest_livestock_file(uf)
        records = DataRecord.objects.filter(source_file=uf)
        print(f"    OK: {summary['total']} records, {len(summary['sheets'])} sheets")
        for sheet, cnt in sorted(summary['sheets'].items()):
            if cnt > 0:
                print(f"      {sheet.strip()}: {cnt}")
        # Show sample
        print(f"    Sample records:")
        for r in records[:3]:
            nn = {k: v for k, v in r.payload.items()
                  if v is not None and k not in ('ranch', 'year', 'record_date')}
            print(f"      {r.ranch}: {nn}")
    except Exception as e:
        print(f"    ERROR: {e}")
        import traceback
        traceback.print_exc()

# Final state
print("\n=== Final state ===")
total = DataRecord.objects.filter(category=cattle).count()
print(f"Total cattle records: {total}")
for uf in UploadedFile.objects.filter(category=cattle).order_by('-uploaded_at')[:8]:
    recs = DataRecord.objects.filter(source_file=uf).count()
    print(f"  {os.path.basename(uf.file.name):50s} {uf.get_status.display():8s} {recs:>3} recs  {uf.file.size:>8} bytes")

# Also report data for analytics verification
from analytics.queries import total_cattle_over_time, movement_summary
print(f"\n=== Analytics verification ===")
y = list(total_cattle_over_time(cattle, period='yearly'))
print(f"Yearly totals ({len(y)} points):")
for lbl, val in y:
    print(f"  {lbl}: {int(val):,}")
print(f"Yearly total: {sum(v for _, v in y):,.0f}")

ms = movement_summary(cattle)
print(f"\nMovement summary (all time):")
print(f"  births={ms['births']:,.0f} deaths={ms['deaths']:,.0f} bought={ms['bought']:,.0f} sold={ms['sold']:,.0f}")

print("\nDone.")
