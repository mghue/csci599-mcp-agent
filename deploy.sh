#!/usr/bin/env bash
set -euo pipefail

if [ -f .env ]; then
  set -a
  source .env
  set +a
fi

: "${GCP_PROJECT_ID:?Set GCP_PROJECT_ID in .env before deploying}"
: "${OPENAI_API_KEY:?Set OPENAI_API_KEY in .env before deploying}"
: "${OPENAI_BASE_URL:?Set OPENAI_BASE_URL in .env before deploying}"
: "${OPENAI_MODEL:?Set OPENAI_MODEL in .env before deploying}"

gcloud config set project "$GCP_PROJECT_ID"
gcloud services enable run.googleapis.com cloudbuild.googleapis.com

gcloud builds submit --tag "gcr.io/${GCP_PROJECT_ID}/csci599-a1"

gcloud run deploy csci599-a1 \
  --image "gcr.io/${GCP_PROJECT_ID}/csci599-a1" \
  --platform managed \
  --region us-west1 \
  --allow-unauthenticated \
  --memory 512Mi \
  --min-instances 0 \
  --max-instances 1 \
  --set-env-vars "OPENAI_API_KEY=${OPENAI_API_KEY},OPENAI_BASE_URL=${OPENAI_BASE_URL},OPENAI_MODEL=${OPENAI_MODEL},MCP_SERVERS_CONFIG=/app/mcp_config.json"
