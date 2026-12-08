import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

PACKS_DIR = Path("samples/packs")
EXTRACTED_DIR = Path("data/extracted")
REPORT_FILE = Path("docs/extraction-accuracy.md")


def normalise(value, field):
    """Compare loosely: ignore case, spaces, punctuation and labels like 'Rev' or 'Unit'."""
    text = str(value or "").lower()
    if field == "drawing_revision":
        text = re.sub(r"^\s*rev(ision)?\.?", "", text)
    if field == "unit_number":
        text = re.sub(r"^\s*(unit|shop)(\s*no\.?)?", "", text)
    return re.sub(r"[^a-z0-9]", "", text)


def is_correct(expected, actual, field):
    if expected is None:  # the document doesn't contain this field, so it should come back empty
        return not actual
    return normalise(expected, field) == normalise(actual, field)


def main():
    total = correct = 0
    per_field = defaultdict(lambda: [0, 0])  # field -> [correct, total]
    per_pack = {}
    mistakes = []
    flagged_right = flagged_wrong = missed_wrong = 0

    for truth_file in sorted(PACKS_DIR.glob("*/ground_truth.json")):
        truth = json.loads(truth_file.read_text(encoding="utf-8"))
        pack_id = truth["pack_id"]
        extracted_file = EXTRACTED_DIR / f"{pack_id}.json"
        if not extracted_file.exists():
            print(f"Skipping {pack_id}: no extraction yet")
            continue
        extracted = json.loads(extracted_file.read_text(encoding="utf-8"))
        docs = {d["file_name"]: d for d in extracted["documents"]}
        pack_correct = pack_total = 0

        for doc in truth["documents"]:
            got = docs.get(doc["file_name"])
            checks = {"document_type": doc["document_type"], **doc["fields"]}
            for field, expected in checks.items():
                if got is None:
                    actual, flagged = None, False
                elif field == "document_type":
                    actual, flagged = got["document_type"], got["document_type_needs_review"]
                else:
                    actual, flagged = got["fields"][field]["value"], got["fields"][field]["needs_review"]

                ok = is_correct(expected, actual, field)
                total += 1
                pack_total += 1
                per_field[field][1] += 1
                if ok:
                    correct += 1
                    pack_correct += 1
                    per_field[field][0] += 1
                else:
                    mistakes.append((pack_id, doc["file_name"], field, expected, actual, flagged))

                if flagged and ok:
                    flagged_right += 1
                elif flagged and not ok:
                    flagged_wrong += 1
                elif not ok:
                    missed_wrong += 1

        per_pack[pack_id] = (pack_correct, pack_total)

    if total == 0:
        print("Nothing to evaluate. Run extraction\\build_handover.py first.")
        return

    flagged = flagged_right + flagged_wrong
    lines = [
        "# Extraction accuracy",
        "",
        f"Generated {date.today().isoformat()} from `data/extracted/` against each pack's `ground_truth.json`.",
        "The final test pack (`samples/holdout/`) is not included.",
        "",
        "## Summary",
        "",
        "| Measure | Result |",
        "|---|---|",
        f"| Fields correct | **{correct} / {total} ({correct / total:.1%})** |",
        f"| Fields flagged for review | {flagged} ({flagged / total:.1%}) |",
        f"| Wrong values caught by the review flag | {flagged_wrong} |",
        f"| Wrong values NOT flagged (silent errors) | {missed_wrong} |",
        "",
        "## By field",
        "",
        "| Field | Correct |",
        "|---|---|",
    ]
    for field, (ok, n) in per_field.items():
        lines.append(f"| `{field}` | {ok} / {n} |")
    lines += ["", "## By pack", "", "| Pack | Correct |", "|---|---|"]
    for pack_id, (ok, n) in per_pack.items():
        lines.append(f"| `{pack_id}` | {ok} / {n} |")
    lines += ["", "## Mistakes", ""]
    if mistakes:
        lines += ["| Pack | File | Field | Expected | Got | Flagged? |", "|---|---|---|---|---|---|"]
        for m in mistakes:
            lines.append(f"| {m[0]} | {m[1]} | {m[2]} | {m[3]} | {m[4]} | {'yes' if m[5] else 'no'} |")
    else:
        lines.append("None.")

    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Fields correct: {correct}/{total} ({correct / total:.1%})")
    print(f"Flagged for review: {flagged}  |  wrong but not flagged: {missed_wrong}")
    for m in mistakes:
        print(f"  MISTAKE {m[0]}/{m[1]} {m[2]}: expected {m[3]!r}, got {m[4]!r}")
    print(f"Report written to {REPORT_FILE}")


if __name__ == "__main__":
    main()