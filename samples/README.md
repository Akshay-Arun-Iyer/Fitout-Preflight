# Sample permit packs

Synthetic Dubai retail fit-out permit packs for testing and the demo. Every company, name and number is invented, and every page is stamped "SYNTHETIC SAMPLE - NOT A REAL DOCUMENT".

Packs for building and testing are in `packs/`. The held-out test pack is kept separately in `holdout/`.

Each pack has up to 4 documents:

| File | What it is | Key details on it |
|---|---|---|
| `appointment_letter.pdf` | Tenant appoints the fit-out contractor | Tenant, unit, contractor, drawing no. + revision, date |
| `ejari.pdf` | Registered tenancy certificate | Tenant, landlord, unit, building, date |
| `noc.pdf` | Landlord's No Objection Certificate | Tenant, unit, contractor, approved drawing no. + revision, date |
| `drawing_A-101.pdf` | Floor plan with a title block (bottom-right) | Tenant, unit, contractor, drawing no., current revision, date |

## The packs

| Pack | Planted problem | What the checks should find |
|---|---|---|
| `pack_01_clean` | None | No issues |
| `pack_02_unit_mismatch` | NOC says Unit 240, others say 204 | Unit number mismatch on the NOC |
| `pack_03_missing_noc` | No NOC in the pack | Missing document |
| `pack_04_old_revision` | Drawing is Rev B; letter and NOC approve Rev C | Outdated drawing revision |
| `pack_05_tenant_mismatch` | Drawing still shows the previous tenant | Tenant name mismatch on the drawing |
| `pack_06_scanned_contractor_mismatch` | Scanned (image-only, slightly tilted); letter names a different contractor | Contractor mismatch on the appointment letter |
| `pack_07_demo_three_issues` | **Demo opener.** NOC missing, Ejari says Unit 251 (others say 215), drawing is Rev B (letter says Rev C) | All three: missing document, unit mismatch, outdated revision |

## Held-out test pack (`holdout/`)

| Pack | Planted problem | What the checks should find |
|---|---|---|
| `holdout_unseen_layout` | Different layout and labels ("Lessee", "Shop No.", title block as a strip); NOC says G-181 instead of G-118 | Unit number mismatch |

**Don't use this pack while building or tuning anything.** Run it once at the end to show the system works on a layout it has never seen.

## Files in each pack

- `ground_truth.json`: what each document really says, and the issues that should be found. Used to measure extraction accuracy and to test the rules.
- `mock_extraction.json`: the same data in the extraction output format, so teammates can build the checks and UI before Azure is ready.

## Replacement files (live re-check demo)

`replacements/<pack>/` holds a new version of one file. Swap it in to show the app re-checking live:

| Folder | File | What should happen |
|---|---|---|
| `pack_02_unit_mismatch` | `noc.pdf` | Corrected NOC (Unit 204): the mismatch clears |
| `pack_04_old_revision` | `drawing_A-101.pdf` | Reissued at Rev C: the outdated revision issue clears |
| `pack_01_clean` | `drawing_A-101.pdf` | Rev D drawing with the wrong tenant: issues reopen |

## Regenerating

```powershell
pip install reportlab pypdfium2 pillow
python samples/generate_packs.py
```
