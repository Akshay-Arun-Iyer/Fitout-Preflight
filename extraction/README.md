# Extraction (Person 1)

Reads each permit document with **Azure AI Content Understanding** and returns the key fields with a **confidence score**, **page reference** and a **needs-review flag**.

## Output: what the rest of the team uses

One file per pack in **`data/extracted/<pack_id>.json`**. Same format as `samples/packs/<pack_id>/mock_extraction.json`, plus three new keys:

| Key | Where | Meaning |
|---|---|---|
| `needs_review` | each field | `true` if confidence is below the review threshold. Show it to the coordinator to confirm |
| `document_type_needs_review` | each document | Same, for the document type |
| `review_threshold` | each pack | The threshold used (currently **0.7**) |

Example field:

```json
"unit_number": {
  "value": "Unit 215",
  "confidence": 0.904,
  "page": 1,
  "regions": [{"page": 1, "polygon": [3.78, 3.36, 4.35, 3.36, 4.35, 3.54, 3.78, 3.54]}],
  "needs_review": false
}
```

- Values are returned **as written** on the document (`Unit 215`, `Revision C`). Normalising them for comparison is done in the checks.
- A field the document doesn't contain has `value: null` (e.g. the Ejari has no contractor or drawing).
- `regions` gives the position on the page (in inches) so the UI can highlight it.

## Fields

| Field | Appointment letter | Ejari | NOC | Drawing |
|---|---|---|---|---|
| `document_type` | ✓ | ✓ | ✓ | ✓ |
| `unit_number` | ✓ | ✓ | ✓ | ✓ |
| `tenant_name` | ✓ | ✓ | ✓ | ✓ |
| `contractor_name` | ✓ | – | ✓ | ✓ |
| `drawing_number` | referenced | – | referenced | ✓ |
| `drawing_revision` | referenced | – | approved rev | ✓ |
| `document_date` | ✓ | ✓ | ✓ | ✓ |

## Accuracy

**182 / 182 fields correct (100%)** across the 7 packs in `samples/packs/`, with 21 fields (11.5%) flagged for review. Full report: [`docs/extraction-accuracy.md`](../docs/extraction-accuracy.md).

The first run scored 99.5%. A drawing date written `09/11/2026` was read as 11 September. Adding the UAE day/month rule to the field description fixed it. The held-out pack in `samples/holdout/` has not been run yet. It's the real test on an unseen layout.

## Files

| File | What it does | Needs Azure? |
|---|---|---|
| `analyzer.json` | Field definitions for the Content Understanding analyzer (model: `gpt-5-mini`) | – |
| `create_analyzer.py` | Creates the analyzer `fitoutPermitPackV1` in Azure | Yes |
| `analyze_one.py` | Sends one PDF to Azure and saves the raw result to `data/raw/` | Yes |
| `build_handover.py` | Turns `data/raw/` into `data/extracted/`, adding the needs-review flag | No |
| `evaluate.py` | Scores `data/extracted/` against ground truth and writes `docs/extraction-accuracy.md` | No |

## How to run (Windows, PowerShell, from the repo root)

One-time setup:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install requests python-dotenv
```

Create `.env` in the repo root (never commit it):
```
AZURE_CU_ENDPOINT=<Foundry resource endpoint>
AZURE_CU_KEY=<key>
AZURE_CU_API_VERSION=2025-11-01
```

With Azure (re-run when the lab resource changes):
```powershell
python extraction\create_analyzer.py
Get-ChildItem samples\packs -Recurse -Filter *.pdf | ForEach-Object { python extraction\analyze_one.py $_.FullName }
```

Without Azure (works from the saved results):
```powershell
python extraction\build_handover.py
python extraction\evaluate.py
```

## Notes

- We use temporary lab subscriptions, so the Foundry resource name, endpoint and key change each session. Only `.env` needs updating; the code stays the same.
- Analyzer IDs can't contain hyphens, hence `fitoutPermitPackV1`.
- Run every script from the **repo root**, not from inside `extraction/`.