r"""Send a PDF to Azure Content Understanding and save the raw result.

Command line:  python extraction\analyze_one.py samples\packs\pack_01_clean\noc.pdf
From code:     from extraction.analyze_one import analyze_file
"""
import json
import os
import re
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()
ANALYZER_ID = "fitoutPermitPackV1"


def analyze_file(pdf_path):
    """Upload one PDF to Azure and return its full result as a dict. Raises an error if it fails."""
    endpoint = os.environ["AZURE_CU_ENDPOINT"].rstrip("/")
    key = os.environ["AZURE_CU_KEY"]
    api_version = os.getenv("AZURE_CU_API_VERSION", "2025-11-01")

    # 1. Upload the PDF
    url = f"{endpoint}/contentunderstanding/analyzers/{ANALYZER_ID}:analyzeBinary?api-version={api_version}"
    headers = {"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/octet-stream"}
    response = requests.post(url, headers=headers, data=Path(pdf_path).read_bytes(), timeout=60)
    if not response.ok:
        raise RuntimeError(f"Upload failed ({response.status_code}): {response.text}")

    # 2. Wait for the analysis to finish (checks every 3 seconds, gives up after about 5 minutes)
    status_url = response.headers["Operation-Location"]
    for _ in range(100):
        result = requests.get(status_url, headers={"Ocp-Apim-Subscription-Key": key}, timeout=30).json()
        status = result.get("status")
        if status == "Succeeded":
            return result
        if status == "Failed":
            raise RuntimeError(f"Analysis failed: {json.dumps(result.get('error', result))}")
        time.sleep(3)
    raise TimeoutError(f"Analysis of {pdf_path} took too long")


def raw_output_path(pdf_path):
    """Where to save the raw result. Replacement files and the final test pack go in their own folders."""
    pdf_path = Path(pdf_path)
    parts = pdf_path.resolve().parts
    if "replacements" in parts:
        base = Path("data/raw_replacements")
    elif "holdout" in parts:
        base = Path("data/raw_holdout")
    else:
        base = Path("data/raw")
    return base / pdf_path.parent.name / f"{pdf_path.stem}.json"


def print_fields(result):
    fields = result["result"]["contents"][0].get("fields", {})
    for name, field in fields.items():
        value = next((field[k] for k in ("valueString", "valueDate", "valueNumber") if k in field), None)
        pages = re.findall(r"D\((\d+),", field.get("source", ""))
        page = pages[0] if pages else None
        print(f"{name:16} {str(value):35} confidence={field.get('confidence')}  page={page}")


def main():
    pdf_path = Path(sys.argv[1])
    print("Analyzing", pdf_path)
    result = analyze_file(pdf_path)

    out_file = raw_output_path(pdf_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("Saved full result to", out_file)
    print()
    print_fields(result)


if __name__ == "__main__":
    main()