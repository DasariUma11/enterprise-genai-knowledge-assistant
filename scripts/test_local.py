#!/usr/bin/env python3
"""Run a quick end-to-end local test against the running API."""

import json
import sys
from pathlib import Path

import requests

from app.core.app_settings import settings

API = settings.api_base_url.rstrip("/")
SAMPLE_FILE = Path(__file__).resolve().parents[1] / "data" / "sample" / "company_policy.txt"


def main() -> int:
    print("=== Enterprise GenAI Knowledge Assistant — Local Test ===\n")

    # 1. Health
    print("1. Health check...")
    r = requests.get(f"{API}/healthcheck", timeout=10)
    health = r.json()
    print(f"   Status: {r.status_code} | API key configured: {health.get('api_key_configured')}")
    if not health.get("api_key_configured"):
        print("\n   ERROR: Set a valid GOOGLE_API_KEY in .env, then restart the API.")
        print("   Get a free key: https://aistudio.google.com/apikey")
        return 1

    # 2. Upload
    print("\n2. Uploading sample document...")
    with open(SAMPLE_FILE, "rb") as f:
        r = requests.post(
            f"{API}/uploadDocuments",
            files={"files": (SAMPLE_FILE.name, f, "text/plain")},
            timeout=120,
        )
    print(f"   Status: {r.status_code}")
    upload = r.json()
    if r.status_code != 200:
        print(f"   Error: {json.dumps(upload, indent=2)}")
        return 1
    print(f"   {upload.get('message')}")
    for result in upload.get("results", []):
        print(f"   - {result['filename']}: {result['status']} ({result.get('chunks_added', 0)} chunks)")

    # 3. Query
    question = "How many annual leave days do employees get?"
    print(f"\n3. Querying: \"{question}\"")
    r = requests.post(
        f"{API}/query",
        json={"question": question},
        timeout=120,
    )
    print(f"   Status: {r.status_code}")
    if r.status_code != 200:
        print(f"   Error: {r.json()}")
        return 1

    data = r.json()
    print(f"\n   Answer: {data.get('answer')}")
    print(f"   Sources: {', '.join(data.get('sources', []))}")
    print(f"   Validated: {data.get('validated')}")
    print("\n=== All tests passed! ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
