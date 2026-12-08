# Extraction accuracy

Model: `gpt-5-mini` (analyzer `fitoutPermitPackV1`, Azure AI Content Understanding, API 2025-11-01).
Review threshold: fields below **0.7** confidence are flagged `needs_review`.

## Summary

| Test set | Documents | Fields correct | Flagged for review |
|---|---|---|---|
| Sample packs (`pack_01`–`pack_08`) | 30 | **210 / 210 (100%)** | 24 (11.4%) |
| Replacement files (`samples/replacements/`) | 3 | **21 / 21 (100%)** | 6 |

Only one wrong value was ever returned (in the first run, since fixed), and it had **96% confidence**, so the review flag would **not** have caught it. So far the flag has only flagged values that were correct. Its ability to catch real errors is **not yet proven**.

## Sample packs

Measured from `data/extracted/` against each pack's `ground_truth.json`.

| Measure | Result |
|---|---|
| Fields correct | **210 / 210 (100%)** |
| Fields flagged for review | 24 (11.4%) |
| Wrong values in the final run | 0 (so the flag had nothing to catch) |

### By field

| Field | Correct |
|---|---|
| `document_type` | 30 / 30 |
| `unit_number` | 30 / 30 |
| `tenant_name` | 30 / 30 |
| `document_date` | 30 / 30 |
| `contractor_name` | 30 / 30 |
| `drawing_number` | 30 / 30 |
| `drawing_revision` | 30 / 30 |

### By pack

| Pack | Correct |
|---|---|
| `pack_01_clean` | 28 / 28 |
| `pack_02_unit_mismatch` | 28 / 28 |
| `pack_03_missing_noc` | 21 / 21 |
| `pack_04_old_revision` | 28 / 28 |
| `pack_05_tenant_mismatch` | 28 / 28 |
| `pack_06_scanned_contractor_mismatch` | 28 / 28 |
| `pack_07_demo_three_issues` | 21 / 21 |
| `pack_08_alt_layout` | 28 / 28 |

`pack_08_alt_layout` uses a different layout and labels ("Lessee", "Premises No.", "Shop No.", a strip-style title block). All its values were read correctly. 3 fields were flagged for review, all `document_type`.

### What changed between runs

The first run on `pack_01`–`pack_07` scored **181 / 182 (99.5%)**. The drawing in `pack_04_old_revision` shows the date `09/11/2026`, which was read as 11 September instead of 9 November, with 96% confidence. Adding "dates use the UAE day/month/year format" to the `DocumentDate` field description fixed it. This also shows that high confidence does not guarantee a correct value.

## Replacement files (live re-check demo)

| File | Key result | Correct | Flagged |
|---|---|---|---|
| `pack_02_unit_mismatch/noc.pdf` (corrected NOC) | Unit 204 | 7 / 7 | 0 |
| `pack_04_old_revision/drawing_A-101.pdf` (reissued) | Rev C | 7 / 7 | 0 |
| `pack_01_clean/drawing_A-101.pdf` (wrong tenant, Rev D) | Saffron Lane General Trading LLC, Rev D | 7 / 7 | 6 |

The Rev D drawing lists three older revisions in its history table, and confidence dropped to 0.40–0.61 on most fields. Every value was still correct, and the review flag sends it to the coordinator.

## Known limitations

- **Values are returned as written** (e.g. `Unit 215`, `Revision C`, a trailing full stop after a company name). `build_handover.py` adds a `normalized` value to every field for comparing, so the checks should use that instead of `value`.
- **`document_type` confidence is the weakest signal.** It was correct on every document, but confidence was often low (0.26–0.86), especially on `pack_08_alt_layout`'s different layout.
- **Only one date format is tested.** Five drawings (`pack_01`–`pack_05`) have dates that could be read either way round (e.g. `03/11/2026`), and all are read correctly after the fix. Other formats (e.g. `5-Dec-2026`) have not been tested.
- **All documents are synthetic** and come from the same generator. Real permit packs (Arabic text, handwriting, stamps, poor scans, multi-page drawings) may score lower.
- **The final end-to-end test** will use a separate pack made by hand, not used while building.
