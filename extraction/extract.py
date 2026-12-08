r"""One call for the backend: PDF in, handover document out.

From code:      from extraction.extract import extract_file
                doc = extract_file("uploads/noc.pdf")
Command line:   python -m extraction.extract samples\packs\pack_01_clean\noc.pdf
"""
import json
import sys
from pathlib import Path

from extraction.analyze_one import analyze_file
from extraction.build_handover import convert_result


def extract_file(pdf_path):
    """Send one PDF to Azure and return it in the handover format (same as one entry in "documents")."""
    raw = analyze_file(pdf_path)
    return convert_result(raw, Path(pdf_path).name)


if __name__ == "__main__":
    print(json.dumps(extract_file(sys.argv[1]), indent=2))