"""Generate synthetic fit-out permit packs with planted errors.

    python samples/generate_packs.py

Creates, for each pack in samples/packs/<pack_id>/ (held-out test packs go in samples/holdout/ instead):
  appointment_letter.pdf, ejari.pdf, noc.pdf, drawing_A-101.pdf  (some packs leave one out on purpose)
  ground_truth.json      what each document really says + the issues the checks should find
  mock_extraction.json   same format as the real extraction output, so the team can build without Azure

and replacement files for the live re-check demo in samples/replacements/<pack_id>/.

All names, companies, numbers and documents are invented. Every page is stamped
"SYNTHETIC SAMPLE - NOT A REAL DOCUMENT".
"""
import copy
import io
import json
import random
import shutil
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageFilter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
PACKS = HERE / "packs"
REPLACEMENTS = HERE / "replacements"
HOLDOUT = HERE / "holdout"   # held-out test packs: kept apart so nobody builds or tunes on them
STAMP = "SYNTHETIC SAMPLE - NOT A REAL DOCUMENT"


@dataclass
class Facts:
    """What one document says. Each document in a pack gets its own copy, so errors can be planted per file."""
    tenant: str
    unit: str
    building: str
    landlord: str
    contractor: str
    drawing_no: str
    revision: str          # letter only, e.g. "C"
    doc_date: date
    ejari_no: str
    tenant_signatory: str
    landlord_signatory: str
    contract_start: date
    area_sqm: int
    prior_revisions: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- helpers
def _stamp(c: canvas.Canvas, w: float, h: float, top: bool = False) -> None:
    c.saveState()
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(colors.red)
    c.drawCentredString(w / 2, h - 16 * mm if top else 8 * mm, STAMP)
    c.restoreState()


def _para(c, x, y, text, font="Helvetica", size=11, width=160 * mm, leading=15):
    """Very small word-wrapper. Returns the new y."""
    c.setFont(font, size)
    words, line = text.split(), ""
    for word in words:
        trial = f"{line} {word}".strip()
        if c.stringWidth(trial, font, size) > width:
            c.drawString(x, y, line)
            y -= leading
            line = word
        else:
            line = trial
    if line:
        c.drawString(x, y, line)
        y -= leading
    return y - 6


def _fmt(d: date, style: str = "A") -> str:
    return d.strftime("%d %B %Y") if style == "A" else d.strftime("%d/%m/%Y")


def _letterhead(c, w, h, name, sub, style):
    if style == "A":
        c.setFillColor(colors.HexColor("#1F3864"))
        c.rect(0, h - 32 * mm, w, 32 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 18)
        c.drawString(20 * mm, h - 18 * mm, name)
        c.setFont("Helvetica", 9)
        c.drawString(20 * mm, h - 25 * mm, sub)
        c.setFillColor(colors.black)
        return h - 48 * mm
    # style B: plain centred header with a rule
    c.setFont("Times-Bold", 16)
    c.drawCentredString(w / 2, h - 22 * mm, name.upper())
    c.setFont("Times-Roman", 9)
    c.drawCentredString(w / 2, h - 28 * mm, sub)
    c.line(20 * mm, h - 31 * mm, w - 20 * mm, h - 31 * mm)
    return h - 45 * mm


# ---------------------------------------------------------------- documents
def appointment_letter(path: Path, f: Facts, style: str = "A") -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    body = "Helvetica" if style == "A" else "Times-Roman"
    y = _letterhead(c, w, h, f.tenant, f"Tenant, {f.building}, Dubai, UAE", style)
    c.setFont(body, 11)
    c.drawString(20 * mm, y, f"Date: {_fmt(f.doc_date, style)}"); y -= 12 * mm
    c.drawString(20 * mm, y, "To: Fit-Out Department"); y -= 5 * mm
    c.drawString(20 * mm, y, f"{f.landlord}"); y -= 12 * mm
    unit_label = f"Unit {f.unit}" if style == "A" else f"Shop No. {f.unit}"
    c.setFont(body.replace("Roman", "Bold") if style == "B" else "Helvetica-Bold", 12)
    c.drawString(20 * mm, y, f"Subject: Appointment of Fit-Out Contractor - {unit_label}"); y -= 12 * mm
    y = _para(c, 20 * mm, y,
              f"We, {f.tenant}, tenant of {unit_label} at {f.building}, hereby appoint "
              f"{f.contractor} as our fit-out contractor for the interior works at the above premises.", body)
    y = _para(c, 20 * mm, y,
              f"The works shall be carried out in accordance with drawing {f.drawing_no} Revision {f.revision} "
              f"and the fit-out guidelines of the building. The contractor is authorised to apply for and "
              f"collect all fit-out permits on our behalf.", body)
    y = _para(c, 20 * mm, y, "Please do not hesitate to contact us if you require any further information.", body)
    y -= 10 * mm
    c.setFont(body, 11)
    c.drawString(20 * mm, y, "Yours faithfully,"); y -= 18 * mm
    c.drawString(20 * mm, y, f.tenant_signatory); y -= 5 * mm
    c.drawString(20 * mm, y, f"Authorised Signatory, {f.tenant}")
    _stamp(c, w, h)
    c.save()


def ejari(path: Path, f: Facts, style: str = "A") -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(w / 2, h - 30 * mm, "Tenancy Contract Registration Certificate")
    c.setFont("Helvetica", 10)
    c.drawCentredString(w / 2, h - 37 * mm, "(Ejari - sample layout for testing)")
    end = f.contract_start + timedelta(days=364)
    tenant_label, unit_label = ("Tenant Name", "Unit No.") if style == "A" else ("Lessee", "Premises No.")
    rows = [
        ("Contract Registration No.", f.ejari_no),
        ("Registration Date", _fmt(f.doc_date, style)),
        ("Lessor", f.landlord),
        (tenant_label, f.tenant),
        ("Property Usage", "Commercial - Retail"),
        ("Building", f.building),
        (unit_label, f.unit),
        ("Area (sq m)", str(f.area_sqm)),
        ("Contract Period", f"{_fmt(f.contract_start, style)} to {_fmt(end, style)}"),
    ]
    x0, x1, x2 = 25 * mm, 85 * mm, w - 25 * mm
    y = h - 55 * mm
    for label, value in rows:
        c.rect(x0, y - 4 * mm, x1 - x0, 11 * mm)
        c.rect(x1, y - 4 * mm, x2 - x1, 11 * mm)
        c.setFont("Helvetica-Bold", 10); c.drawString(x0 + 3 * mm, y, label)
        c.setFont("Helvetica", 10); c.drawString(x1 + 3 * mm, y, value)
        y -= 11 * mm
    _stamp(c, w, h)
    c.save()


def noc(path: Path, f: Facts, style: str = "A") -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    body = "Helvetica" if style == "A" else "Times-Roman"
    y = _letterhead(c, w, h, f.landlord, f"Owner, {f.building}", style)
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(w / 2, y, "NO OBJECTION CERTIFICATE"); y -= 8 * mm
    c.setFont(body, 10)
    c.drawCentredString(w / 2, y, "Fit-Out Works"); y -= 14 * mm
    c.setFont(body, 11)
    c.drawString(20 * mm, y, f"Ref: NOC/FO/{f.unit}/{f.doc_date.year}"); y -= 6 * mm
    c.drawString(20 * mm, y, f"Date: {_fmt(f.doc_date, style)}"); y -= 12 * mm
    c.drawString(20 * mm, y, "To Whom It May Concern,"); y -= 10 * mm
    unit_label = f"Unit {f.unit}" if style == "A" else f"Shop No. {f.unit}"
    y = _para(c, 20 * mm, y,
              f"{f.landlord}, as owner of {f.building}, has no objection to {f.tenant} carrying out "
              f"fit-out works at {unit_label} through its appointed contractor, {f.contractor}.", body)
    y = _para(c, 20 * mm, y,
              f"This certificate covers the works shown on drawing {f.drawing_no} Revision {f.revision} only. "
              f"Any change to the approved drawings requires a revised NOC.", body)
    y = _para(c, 20 * mm, y, "This NOC is valid for 90 days from the date of issue.", body)
    y -= 14 * mm
    c.drawString(20 * mm, y, f.landlord_signatory); y -= 5 * mm
    c.drawString(20 * mm, y, f"Leasing Manager, {f.landlord}")
    _stamp(c, w, h)
    c.save()


def drawing(path: Path, f: Facts, style: str = "A") -> None:
    size = landscape(A3)
    c = canvas.Canvas(str(path), pagesize=size)
    w, h = size
    m = 10 * mm
    c.setLineWidth(1.2)
    c.rect(m, m, w - 2 * m, h - 2 * m)

    # simple floor plan sketch so the page looks like a drawing
    px, py, pw, ph = 40 * mm, 70 * mm, 230 * mm, 170 * mm
    c.setLineWidth(3); c.rect(px, py, pw, ph)
    c.setLineWidth(1.5)
    c.line(px + 150 * mm, py, px + 150 * mm, py + 110 * mm)
    c.line(px + 150 * mm, py + 110 * mm, px + pw, py + 110 * mm)
    c.line(px, py + 60 * mm, px + 90 * mm, py + 60 * mm)
    c.setLineWidth(0.6)
    for i in range(6):
        c.rect(px + 15 * mm + i * 20 * mm, py + 100 * mm, 14 * mm, 40 * mm)
    c.setFont("Helvetica", 9)
    c.drawString(px + 160 * mm, py + 50 * mm, "STOCK / BOH")
    c.drawString(px + 40 * mm, py + 30 * mm, "SALES FLOOR")
    c.drawString(px + 160 * mm, py + 140 * mm, "FITTING ROOMS")
    c.drawString(px, py - 8 * mm, "FLOOR PLAN  1:50")

    if style == "A":
        # title block: box in the bottom-right corner, with revision table above it
        bx, bw = w - m - 130 * mm, 130 * mm
        rows = [
            ("PROJECT", f"Retail Fit-Out, {f.building}"),
            ("CLIENT / TENANT", f.tenant),
            ("UNIT", f"Unit {f.unit}"),
            ("CONTRACTOR", f.contractor),
            ("DRAWING TITLE", "Proposed Floor Plan"),
            ("DRAWING NO.", f.drawing_no),
            ("REV", f.revision),
            ("DATE", _fmt(f.doc_date, "B")),
            ("SCALE", "1:50 @ A3"),
        ]
        rh = 9 * mm
        by = m
        c.setLineWidth(0.8)
        for i, (label, value) in enumerate(reversed(rows)):
            y = by + i * rh
            c.rect(bx, y, 40 * mm, rh); c.rect(bx + 40 * mm, y, bw - 40 * mm, rh)
            c.setFont("Helvetica-Bold", 7); c.drawString(bx + 2 * mm, y + 3.2 * mm, label)
            c.setFont("Helvetica-Bold" if label == "REV" else "Helvetica", 10 if label == "REV" else 8.5)
            c.drawString(bx + 42 * mm, y + 3 * mm, value)
        # revision history (older revisions; the current one is in the REV box)
        ty = by + len(rows) * rh + 4 * mm
        c.setFont("Helvetica-Bold", 7); c.drawString(bx, ty + len(f.prior_revisions) * 6 * mm + 2 * mm, "REVISION HISTORY")
        for i, (rev, note) in enumerate(f.prior_revisions):
            yy = ty + (len(f.prior_revisions) - 1 - i) * 6 * mm
            c.setFont("Helvetica", 7)
            c.drawString(bx, yy, f"{rev}    {note}")
    else:
        # style B: horizontal strip along the bottom, different labels
        sy, sh = m, 18 * mm
        cols = [
            ("Project", f"{f.building} - Retail Fit-Out", 85),
            ("Lessee", f.tenant, 75),
            ("Shop No.", f.unit, 30),
            ("Fit-Out Contractor", f.contractor, 70),
            ("Dwg No.", f.drawing_no, 28),
            ("Revision", f.revision, 22),
            ("Issued", _fmt(f.doc_date, "B"), 30),
        ]
        x = m
        for label, value, cw in cols:
            c.rect(x, sy, cw * mm, sh)
            c.setFont("Times-Italic", 7.5); c.drawString(x + 2 * mm, sy + sh - 5 * mm, label)
            c.setFont("Times-Bold", 10); c.drawString(x + 2 * mm, sy + 4 * mm, value)
            x += cw * mm
    _stamp(c, w, h, top=True)
    c.save()


def to_scanned(pdf_path: Path, seed: int) -> None:
    """Re-save a PDF as a slightly tilted, blurry, greyscale 'scan' (image-only, no text layer)."""
    import pypdfium2 as pdfium
    rnd = random.Random(seed)
    pdf = pdfium.PdfDocument(str(pdf_path))
    pages = []
    for page in pdf:
        img = page.render(scale=150 / 72).to_pil().convert("L")
        img = img.rotate(rnd.uniform(-1.2, 1.2), expand=True, fillcolor=255)
        img = img.filter(ImageFilter.GaussianBlur(0.6))
        noise = Image.effect_noise(img.size, 18).convert("L")
        img = Image.blend(img, noise, 0.06)
        pages.append(img.convert("RGB"))
    pdf.close()
    buf = io.BytesIO()
    pages[0].save(buf, format="PDF", save_all=True, append_images=pages[1:], resolution=150)
    pdf_path.write_bytes(buf.getvalue())


# ---------------------------------------------------------------- packs
BUILDERS = {
    "appointment_letter": ("appointment_letter.pdf", appointment_letter),
    "ejari": ("ejari.pdf", ejari),
    "noc": ("noc.pdf", noc),
    "drawing": (None, drawing),  # file name depends on drawing number
}


def base_facts(i: int) -> Facts:
    tenants = ["Saffron Lane Trading LLC", "Cedar & Thread Fashion LLC", "Nuvo Optics Retail LLC",
               "Little Dune Toys Trading LLC", "Copperleaf Home Store LLC", "Arcadia Sports Gear LLC",
               "Pearl Bay Cosmetics LLC", "Lumen Lane Electronics LLC"]
    contractors = ["Bluepoint Interiors LLC", "Falcon Fit-Out Contracting LLC", "Meridian Interior Works LLC"]
    units = ["117", "204", "G-12", "F-08", "312", "B-21", "G-118", "215"]
    d = date(2026, 11, 3) + timedelta(days=i * 2)
    return Facts(
        tenant=tenants[i], unit=units[i], building="Marina Crescent Mall",
        landlord="Marina Crescent Properties LLC", contractor=contractors[i % 3],
        drawing_no="A-101", revision="C", doc_date=d,
        ejari_no=f"2026{110000 + i * 731}", tenant_signatory=["R. Menon", "S. Haddad", "L. Ortega", "A. Khan", "M. Fernandes", "J. Lee", "N. Rahman", "K. Patel"][i],
        landlord_signatory="D. Al Marri", contract_start=date(2026, 10, 1), area_sqm=80 + i * 15,
        prior_revisions=[("A", "First issue for landlord review"), ("B", "Updated per landlord comments")],
    )


def expected_fields(doc_type: str, f: Facts) -> dict:
    """The values a correct extraction should return for each document (as written on it)."""
    unit = f.unit
    common = {"unit_number": unit, "tenant_name": f.tenant, "document_date": f.doc_date.isoformat()}
    if doc_type == "appointment_letter":
        return {**common, "contractor_name": f.contractor, "drawing_number": f.drawing_no, "drawing_revision": f"Rev {f.revision}"}
    if doc_type == "ejari":
        return {**common, "contractor_name": None, "drawing_number": None, "drawing_revision": None}
    if doc_type == "noc":
        return {**common, "contractor_name": f.contractor, "drawing_number": f.drawing_no, "drawing_revision": f"Rev {f.revision}"}
    return {**common, "contractor_name": f.contractor, "drawing_number": f.drawing_no, "drawing_revision": f"Rev {f.revision}"}


def file_name(doc_type: str, f: Facts) -> str:
    return BUILDERS[doc_type][0] or f"drawing_{f.drawing_no}.pdf"


def build_doc(folder: Path, doc_type: str, f: Facts, style: str, scanned: bool, seed: int, name: str | None = None) -> str:
    name = name or file_name(doc_type, f)
    BUILDERS[doc_type][1](folder / name, f, style)
    if scanned:
        to_scanned(folder / name, seed)
    return name


def mock_extraction(pack_id: str, docs: list[dict], scanned: bool) -> dict:
    rnd = random.Random(pack_id)
    out = []
    for d in docs:
        fields = {}
        for k, v in d["fields"].items():
            conf = round(rnd.uniform(0.82, 0.93) if scanned else rnd.uniform(0.94, 0.99), 3)
            fields[k] = {"value": v, "confidence": conf if v is not None else None,
                         "page": 1 if v is not None else None, "regions": []}
        out.append({"file_name": d["file_name"], "document_type": d["document_type"],
                    "document_type_confidence": 0.98, "page_count": 1, "fields": fields})
    return {"pack_id": pack_id, "analyzer_id": "mock", "extracted_at": datetime(2026, 12, 2, tzinfo=timezone.utc).isoformat(),
            "documents": out}


# Each pack: which facts change on which document, which document is missing, layout, scanned, expected issues.
PACKS_SPEC = [
    dict(id="pack_01_clean", note="Everything consistent. Should produce no issues.", overrides={}, missing=[], style="A", scanned=False, issues=[]),
    dict(id="pack_02_unit_mismatch", note="NOC says a different unit number from the other documents.",
         overrides={"noc": {"unit": "240"}}, missing=[], style="A", scanned=False,
         issues=[{"type": "mismatch", "field": "unit_number", "documents": ["noc.pdf"], "detail": "NOC says 240; other documents say 204"}]),
    dict(id="pack_03_missing_noc", note="The landlord NOC is missing from the pack.",
         overrides={}, missing=["noc"], style="A", scanned=False,
         issues=[{"type": "missing_document", "field": "document_type", "documents": [], "detail": "No NOC in the pack"}]),
    dict(id="pack_04_old_revision", note="Drawing is Rev B but the NOC and appointment letter approve Rev C.",
         overrides={"drawing": {"revision": "B", "prior_revisions": [("A", "First issue for landlord review")]}}, missing=[], style="A", scanned=False,
         issues=[{"type": "outdated_revision", "field": "drawing_revision", "documents": ["drawing_A-101.pdf"], "detail": "Drawing is Rev B; NOC and appointment letter refer to Rev C"}]),
    dict(id="pack_05_tenant_mismatch", note="Drawing title block still shows the previous tenant's name.",
         overrides={"drawing": {"tenant": "Olive & Oak Cafe LLC"}}, missing=[], style="A", scanned=False,
         issues=[{"type": "mismatch", "field": "tenant_name", "documents": ["drawing_A-101.pdf"], "detail": "Drawing says Olive & Oak Cafe LLC; other documents say Copperleaf Home Store LLC"}]),
    dict(id="pack_06_scanned_contractor_mismatch", note="Scanned (image-only) pack. Appointment letter names a different contractor from the NOC and drawing.",
         overrides={"appointment_letter": {"contractor": "Falcon Fit-Out Contracting LLC"}}, missing=[], style="A", scanned=True,
         issues=[{"type": "mismatch", "field": "contractor_name", "documents": ["appointment_letter.pdf"], "detail": "Appointment letter names Falcon Fit-Out Contracting LLC; NOC and drawing name Meridian Interior Works LLC"}]),
    dict(id="holdout_unseen_layout", holdout=True, note="HELD-OUT TEST PACK: different layout and labels. Do not look at it or tune on it until final testing. NOC has the wrong unit.",
         overrides={"noc": {"unit": "G-181"}}, missing=[], style="B", scanned=False,
         issues=[{"type": "mismatch", "field": "unit_number", "documents": ["noc.pdf"], "detail": "NOC says G-181; other documents say G-118"}]),
    dict(id="pack_07_demo_three_issues", note="DEMO OPENER: three problems in one pack. NOC missing, Ejari has the wrong unit, drawing is an old revision.",
         overrides={"ejari": {"unit": "251"},
                    "drawing": {"revision": "B", "prior_revisions": [("A", "First issue for landlord review")]}},
         missing=["noc"], style="A", scanned=False,
         issues=[{"type": "missing_document", "field": "document_type", "documents": [], "detail": "No NOC in the pack"},
                 {"type": "mismatch", "field": "unit_number", "documents": ["ejari.pdf"], "detail": "Ejari says 251; appointment letter and drawing say 215"},
                 {"type": "outdated_revision", "field": "drawing_revision", "documents": ["drawing_A-101.pdf"], "detail": "Drawing is Rev B; appointment letter refers to Rev C"}]),
]

# Replacement files for the live re-check demo
REPLACEMENT_SPEC = [
    dict(pack="pack_02_unit_mismatch", doc="noc", overrides={"doc_date_shift": 3}, name="noc.pdf",
         effect="Corrected NOC (Unit 204). Replacing noc.pdf should clear the unit mismatch."),
    dict(pack="pack_04_old_revision", doc="drawing", overrides={}, name="drawing_A-101.pdf",
         effect="Drawing reissued at Rev C. Replacing the drawing should clear the outdated revision issue."),
    dict(pack="pack_01_clean", doc="drawing", overrides={"revision": "D", "tenant": "Saffron Lane General Trading LLC",
                                                         "prior_revisions": [("A", "First issue for landlord review"), ("B", "Updated per landlord comments"), ("C", "Issued for permit")]},
         name="drawing_A-101.pdf",
         effect="Rev D drawing with the wrong tenant name. Replacing the drawing should REOPEN issues: tenant mismatch, and Rev D does not match the Rev C in the NOC."),
]


def facts_for(base: Facts, overrides: dict) -> Facts:
    o = dict(overrides)
    shift = o.pop("doc_date_shift", 0)
    f = replace(copy.deepcopy(base), **o)
    if shift:
        f.doc_date = f.doc_date + timedelta(days=shift)
    return f


def main() -> None:
    for d in (PACKS, REPLACEMENTS, HOLDOUT):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    bases = {}
    for i, spec in enumerate(PACKS_SPEC):
        base = base_facts(i)
        bases[spec["id"]] = base
        folder = (HOLDOUT if spec.get("holdout") else PACKS) / spec["id"]
        folder.mkdir()
        docs = []
        for j, doc_type in enumerate(["appointment_letter", "ejari", "noc", "drawing"]):
            if doc_type in spec["missing"]:
                continue
            f = facts_for(base, spec["overrides"].get(doc_type, {}))
            name = build_doc(folder, doc_type, f, spec["style"], spec["scanned"], seed=i * 10 + j)
            docs.append({"file_name": name, "document_type": doc_type, "fields": expected_fields(doc_type, f)})
        gt = {"pack_id": spec["id"], "description": spec["note"], "layout": spec["style"], "scanned": spec["scanned"],
              "documents": docs, "expected_issues": spec["issues"]}
        (folder / "ground_truth.json").write_text(json.dumps(gt, indent=2), encoding="utf-8")
        (folder / "mock_extraction.json").write_text(
            json.dumps(mock_extraction(spec["id"], docs, spec["scanned"]), indent=2), encoding="utf-8")
        print(f"{spec['id']}: {len(docs)} documents")

    for k, r in enumerate(REPLACEMENT_SPEC):
        folder = REPLACEMENTS / r["pack"]
        folder.mkdir(exist_ok=True)
        f = facts_for(bases[r["pack"]], r["overrides"])
        build_doc(folder, r["doc"], f, "A", False, seed=100 + k, name=r["name"])
        (folder / "README.txt").write_text(f"{r['name']}: {r['effect']}\n", encoding="utf-8")
        gt = {"file_name": r["name"], "document_type": r["doc"], "fields": expected_fields(r["doc"], f), "effect": r["effect"]}
        (folder / "ground_truth.json").write_text(json.dumps(gt, indent=2), encoding="utf-8")
        print(f"replacement for {r['pack']}: {r['name']}")


if __name__ == "__main__":
    main()
