#!/usr/bin/env bash
# Quick smoke test for local Docker deployment
set -euo pipefail

BASE_URL="${BASE_URL:-http://localhost:8000}"
UI_URL="${UI_URL:-http://localhost:8501}"
MAX_WAIT=120

echo "=== Local Docker Smoke Test ==="
echo "Waiting for API at ${BASE_URL}/healthcheck (up to ${MAX_WAIT}s)..."

for i in $(seq 1 "$MAX_WAIT"); do
  if curl -sf "${BASE_URL}/healthcheck" >/dev/null 2>&1; then
    echo "API is up after ${i}s"
    break
  fi
  if [[ "$i" -eq "$MAX_WAIT" ]]; then
    echo "ERROR: API did not become ready. Is Docker running? Try: docker compose up --build"
    exit 1
  fi
  sleep 1
done

echo ""
echo "--- Health check ---"
curl -s "${BASE_URL}/healthcheck" | python3 -m json.tool

echo ""
echo "--- Upload sample document ---"
curl -sf -X POST "${BASE_URL}/uploadDocuments" \
  -F "files=@data/sample/company_policy.txt" | python3 -m json.tool

echo ""
echo "--- Query ---"
curl -sf -X POST "${BASE_URL}/query" \
  -H "Content-Type: application/json" \
  -d '{"question": "How many annual leave days do employees get?"}' | python3 -m json.tool

echo ""
echo "=== All checks passed ==="
echo "Open UI: ${UI_URL}"
