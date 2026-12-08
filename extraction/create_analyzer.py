import json
import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()
ENDPOINT = os.environ["AZURE_CU_ENDPOINT"].rstrip("/")
KEY = os.environ["AZURE_CU_KEY"]
API_VERSION = os.getenv("AZURE_CU_API_VERSION", "2025-11-01")
ANALYZER_ID = "fitoutPermitPackV1"

headers = {"Ocp-Apim-Subscription-Key": KEY, "Content-Type": "application/json"}

with open("extraction/analyzer.json", encoding="utf-8") as f:
    definition = json.load(f)

url = f"{ENDPOINT}/contentunderstanding/analyzers/{ANALYZER_ID}?api-version={API_VERSION}&allowReplace=true"
response = requests.put(url, headers=headers, json=definition)
print("Create request:", response.status_code)
if not response.ok:
    print(response.text)
    raise SystemExit(1)

# Creating an analyzer takes a few seconds, so keep checking until it's done
status_url = response.headers["Operation-Location"]
while True:
    result = requests.get(status_url, headers=headers).json()
    status = result.get("status")
    print("Status:", status)
    if status in ("Succeeded", "Failed"):
        break
    time.sleep(3)

if status == "Failed":
    print(json.dumps(result, indent=2))