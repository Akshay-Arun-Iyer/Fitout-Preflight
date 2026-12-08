import json
import os
import re
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()
ENDPOINT = os.environ["AZURE_CU_ENDPOINT"].rstrip("/")
KEY = os.environ["AZURE_CU_KEY"]
API_VERSION = os.getenv("AZURE_CU_API_VERSION", "2025-11-01")
ANALYZER_ID = "fitoutPermitPackV1"

pdf_path = Path(sys.argv[1])

# 1. Upload the PDF
url = f"{ENDPOINT}/contentunderstanding/analyzers/{ANALYZER_ID}:analyzeBinary?api-version={API_VERSION}"
headers = {"Ocp-Apim-Subscription-Key": KEY, "Content-Type": "application/octet-stream"}
response = requests.post(url, headers=headers, data=pdf_path.read_bytes())
print("Upload:", response.status_code)
if not response.ok:
    print(response.text)
    raise SystemExit(1)

# 2. Wait for the analysis to finish
status_url = response.headers["Operation-Location"]
while True:
    result = requests.get(status_url, headers={"Ocp-Apim-Subscription-Key": KEY}).json()
    status = result.get("status")
    print("Status:", status)
    if status in ("Succeeded", "Failed"):
        break
    time.sleep(3)

# Keep replacement and holdout results apart from the main packs
parts = pdf_path.resolve().parts
if "replacements" in parts:
    base = Path("data/raw_replacements")
elif "holdout" in parts:
    base = Path("data/raw_holdout")
else:
    base = Path("data/raw")
out_file = base / pdf_path.parent.name / f"{pdf_path.stem}.json"
out_file.parent.mkdir(parents=True, exist_ok=True)
out_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
print("Saved full result to", out_file)
if status == "Failed":
    raise SystemExit(1)

# 4. Print each field: value, confidence and page
print()
fields = result["result"]["contents"][0].get("fields", {})
for name, field in fields.items():
    value = next((field[k] for k in ("valueString", "valueDate", "valueNumber") if k in field), None)
    pages = re.findall(r"D\((\d+),", field.get("source", ""))
    page = pages[0] if pages else None
    print(f"{name:16} {str(value):35} confidence={field.get('confidence')}  page={page}")