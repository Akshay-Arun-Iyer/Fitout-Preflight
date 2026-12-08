# Extraction accuracy

Model: `gpt-5-mini` (analyzer `fitoutPermitPackV1`, Azure AI Content Understanding, API 2025-11-01).
Review threshold: fields below **0.7** confidence are flagged `needs_review`.

## Summary

| Test set | Documents | Fields correct | Flagged for review |
|---|---|---|---|
| Sample packs (`samples/packs/`, 7 packs) | 26 | **182 / 182 (100%)** | 21 (11.5%) |
| Replacement files (`samples/replacements/`) | 3 | **21 / 21 (100%)** | 6 |
| **Held-out pack, unseen layout** (now `samples/packs/pack_08_alt_layout`) | 4 | **28 / 28 (100%)** | 3 |

Only one wrong value was ever returned (in the first run, since fixed), and it had **96% confidence**, so the review flag would **not** have caught it. So far the flag has only flagged values that were correct. Its ability to catch real errors is **not yet proven**.

## Sample packs

Generated 2026-12-08 from `data/extracted/` against each pack's `ground_truth.json`.

| Measure | Result |
|---|---|
| Fields correct | **182 / 182 (100.0%)** |
| Fields flagged for review | 21 (11.5%) |
| Wrong values in the final run | 0 (so the flag had nothing to catch) |

### By field

| Field | Correct |
|---|---|
| `document_type` | 26 / 26 |
| `unit_number` | 26 / 26 |
| `tenant_name` | 26 / 26 |
| `document_date` | 26 / 26 |
| `contractor_name` | 26 / 26 |
| `drawing_number` | 26 / 26 |
| `drawing_revision` | 26 / 26 |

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

### What changed between runs

The first run scored **181 / 182 (99.5%)**. The drawing in `pack_04_old_revision` shows the date `09/11/2026`, which was read as 11 September instead of 9 November, with 96% confidence. Adding "dates use the UAE day/month/year format" to the `DocumentDate` field description fixed it. This also shows that high confidence does not guarantee a correct value.

## Replacement files (live re-check demo)

| File | Key result | Correct | Flagged |
|---|---|---|---|
| `pack_02_unit_mismatch/noc.pdf` (corrected NOC) | Unit 204 | 7 / 7 | 0 |
| `pack_04_old_revision/drawing_A-101.pdf` (reissued) | Rev C | 7 / 7 | 0 |
| `pack_01_clean/drawing_A-101.pdf` (wrong tenant, Rev D) | Saffron Lane General Trading LLC, Rev D | 7 / 7 | 6 |

The Rev D drawing lists three older revisions in its history table, and confidence dropped to 0.40–0.61 on most fields. Every value was still correct, and the review flag sends it to the coordinator.

## Held-out pack (unseen layout)

After this test, the pack was moved into `samples/packs/` as `pack_08_alt_layout` and is now used for building. The result below is from the single run made while it was still held out.

Run **once**, with the final analyzer, after all tuning was finished. This is a **held-out layout, not a blind test**: its labels and planted error were known while the analyzer was being built. The team's final end-to-end test should use a new pack made independently.

The layout uses different fonts and labels ("Lessee", "Premises No.", "Shop No.") and a strip-style title block that was never seen during development.

| Document | Correct | Flagged for review |
|---|---|---|
| Appointment letter | 7 / 7 | `document_type` (0.38) |
| Drawing | 7 / 7 | `document_type` (0.26) |
| Ejari | 7 / 7 | none |
| NOC (planted unit G-181) | 7 / 7 | `document_type` (0.58) |
| **Total** | **28 / 28 (100%)** | **3** |

## Known limitations

- **Values are returned as written** (e.g. `Unit 215`, `Revision C`, a trailing full stop after a company name). `build_handover.py` adds a `normalized` value to every field for comparing, so the checks should use that instead of `value`.
- **`document_type` confidence is the weakest signal.** It was correct on every document, but confidence was often low (0.26–0.86), especially on the unseen layout.
- **The date fix is only partly tested.** Every held-out date is 15/11/2026, which cannot be read the wrong way round.
- **All documents are synthetic.** Real permit packs (Arabic text, handwriting, stamps, poor scans, multi-page drawings) may score lower.