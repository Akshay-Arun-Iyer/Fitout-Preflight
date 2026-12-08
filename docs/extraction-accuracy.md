# Extraction accuracy

Generated 2026-12-08 from `data/extracted/` against each pack's `ground_truth.json`.
The held-out pack (`samples/holdout/`) is not included.

## Summary

| Measure | Result |
|---|---|
| Fields correct | **182 / 182 (100.0%)** |
| Fields flagged for review | 21 (11.5%) |
| Wrong values caught by the review flag | 0 |
| Wrong values NOT flagged (silent errors) | 0 |

## By field

| Field | Correct |
|---|---|
| `document_type` | 26 / 26 |
| `unit_number` | 26 / 26 |
| `tenant_name` | 26 / 26 |
| `document_date` | 26 / 26 |
| `contractor_name` | 26 / 26 |
| `drawing_number` | 26 / 26 |
| `drawing_revision` | 26 / 26 |

## By pack

| Pack | Correct |
|---|---|
| `pack_01_clean` | 28 / 28 |
| `pack_02_unit_mismatch` | 28 / 28 |
| `pack_03_missing_noc` | 21 / 21 |
| `pack_04_old_revision` | 28 / 28 |
| `pack_05_tenant_mismatch` | 28 / 28 |
| `pack_06_scanned_contractor_mismatch` | 28 / 28 |
| `pack_07_demo_three_issues` | 21 / 21 |

## Mistakes

None.
