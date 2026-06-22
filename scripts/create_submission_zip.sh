#!/bin/bash
# Create submission zip for capstone project
# Usage: bash scripts/create_submission_zip.sh

set -e
cd "$(dirname "$0")/.."
PARENT_DIR="$(dirname "$(pwd)")"
ZIP_NAME="enterprise-genai-knowledge-assistant-submission.zip"

echo "Creating submission zip..."
cd "$PARENT_DIR"
zip -r "$ZIP_NAME" enterprise-genai-knowledge-assistant \
  -x "enterprise-genai-knowledge-assistant/venv/*" \
  -x "enterprise-genai-knowledge-assistant/.env" \
  -x "enterprise-genai-knowledge-assistant/data/chroma_db/*" \
  -x "enterprise-genai-knowledge-assistant/data/uploads/*" \
  -x "enterprise-genai-knowledge-assistant/logs/*" \
  -x "enterprise-genai-knowledge-assistant/deploy/.env" \
  -x "enterprise-genai-knowledge-assistant/deploy/venv/*" \
  -x "enterprise-genai-knowledge-assistant/deploy/.rendered/*" \
  -x "enterprise-genai-knowledge-assistant/.cursor/*" \
  -x "enterprise-genai-knowledge-assistant/__pycache__/*" \
  -x "enterprise-genai-knowledge-assistant/**/__pycache__/*" \
  -x "enterprise-genai-knowledge-assistant/.DS_Store"

echo "Created: $PARENT_DIR/$ZIP_NAME"
