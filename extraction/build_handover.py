"""Turn the saved Azure results into the team's handover format.

    data/raw/              -> data/extracted/
    data/raw_replacements/ -> data/extracted_replacements/
    data/raw_holdout/      -> data/extracted_holdout/

From code:  from extraction.build_handover import convert_result
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

FOLDERS = [
    (Path("data/raw"), Path("data/extracted")),
    (Path("data/raw_replacements"), Path("data/extracted_replacements")),
    (Path("data/raw_holdout"), Path("data/extracted_holdout")),
]
REVIEW_THRESHOLD = 0.7  # fields below this confidence get flagged for a person to check

# Azure field name -> the name the rest of the team uses
FIELD_NAMES = {
    "UnitNumber": "unit_number",
    "TenantName": "tenant_name",
    "ContractorName": "contractor_name",
    "DrawingNumber": "drawing_number",
    "DrawingRevision": "drawing_revision",
    "DocumentDate": "document_date",
}


def get_value(field):
    for key in ("valueString", "valueDate", "valueNumber"):
        if key in field:
            return field[key]
    return None


def get_regions(source):
    # Azure gives locations like "D(1,1.2,3.4,...)": page number, then the corners of the box
    regions = []
    for page, coords in re.findall(r"D\((\d+),([^)]*)\)", source or ""):
        regions.append({"page": int(page), "polygon": [float(c) for c in coords.split(",")]})
    return regions


def normalise(value, field):
    """A clean version of the value for comparing across documents.
    'Unit 215' -> '215', 'Revision C' -> 'C', 'Bluepoint Interiors LLC.' -> 'BLUEPOINT INTERIORS LLC'."""
    if value is None:
        return None
    text = " ".join(str(value).split())  # remove extra spaces
    if field == "document_date":
        return text  # already YYYY-MM-DD
    if field == "unit_number":
        text = re.sub(r"^(unit|shop|office|premises)?\s*(no\.?|number)?\s*[:#]?\s*", "", text, flags=re.IGNORECASE)
    if field == "drawing_revision":
        text = re.sub(r"^rev(ision)?\.?\s*", "", text, flags=re.IGNORECASE)
    return text.rstrip(".,;: ").upper()


def needs_review(confidence):
    return confidence is not None and confidence < REVIEW_THRESHOLD


def convert_result(raw, file_name):
    """Turn one Azure result (dict) into one handover document (dict)."""
    content = raw["result"]["contents"][0]
    azure_fields = content.get("fields", {})

    doc_type_field = azure_fields.get("DocumentType", {})
    doc_type_conf = doc_type_field.get("confidence")

    fields = {}
    for azure_name, our_name in FIELD_NAMES.items():
        field = azure_fields.get(azure_name, {})
        value = get_value(field)
        confidence = field.get("confidence")
        regions = get_regions(field.get("source"))
        fields[our_name] = {
            "value": value,
            "normalized": normalise(value, our_name),
            "confidence": confidence,
            "page": regions[0]["page"] if regions else None,
            "regions": regions,
            "needs_review": needs_review(confidence),
        }

    return {
        "file_name": file_name,
        "document_type": get_value(doc_type_field) or "other",
        "document_type_confidence": doc_type_conf,
        "document_type_needs_review": needs_review(doc_type_conf),
        "page_count": content.get("endPageNumber", 1) - content.get("startPageNumber", 1) + 1,
        "fields": fields,
    }


def build_folder(raw_dir, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    for pack_dir in sorted(p for p in raw_dir.iterdir() if p.is_dir()):
        documents = []
        analyzer_id = None
        for raw_file in sorted(pack_dir.glob("*.json")):
            raw = json.loads(raw_file.read_text(encoding="utf-8"))
            documents.append(convert_result(raw, raw_file.stem + ".pdf"))
            analyzer_id = raw["result"].get("analyzerId")

        pack = {
            "pack_id": pack_dir.name,
            "analyzer_id": analyzer_id,
            "extracted_at": datetime.now(timezone.utc).isoformat(),
            "review_threshold": REVIEW_THRESHOLD,
            "documents": documents,
        }
        out_file = out_dir / f"{pack_dir.name}.json"
        out_file.write_text(json.dumps(pack, indent=2), encoding="utf-8")

        flags = sum(f["needs_review"] for d in documents for f in d["fields"].values())
        flags += sum(d["document_type_needs_review"] for d in documents)
        print(f"{pack_dir.name}: {len(documents)} documents, {flags} fields need review -> {out_file}")


def main():
    for raw_dir, out_dir in FOLDERS:
        if raw_dir.exists():
            print(f"--- {raw_dir} -> {out_dir}")
            build_folder(raw_dir, out_dir)


if __name__ == "__main__":
    main()