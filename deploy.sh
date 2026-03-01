#!/bin/bash
# ==============================================================================
# StoryForge — Automated Cloud Run Deployment Script
# ==============================================================================
# This script automates the full deployment pipeline.
# Earns +0.2 bonus points for the Gemini Live Agent Challenge.
#
# Prerequisites:
#   1. gcloud CLI installed and authenticated
#   2. GEMINI_API_KEY set as environment variable or in .env
#   3. GCP project 'storyforge' with billing enabled
#
# Usage:
#   chmod +x deploy.sh
#   ./deploy.sh
# ==============================================================================

set -euo pipefail

# --- Configuration ---
PROJECT_ID="${GCP_PROJECT_ID:-storyforge}"
REGION="${GCP_REGION:-us-central1}"
SERVICE_NAME="storyforge-api"
MIN_INSTANCES=0
MAX_INSTANCES=10
MEMORY="1Gi"
CPU=2

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 StoryForge Deployment Script${NC}"
echo "=================================="
echo "Project:  $PROJECT_ID"
echo "Region:   $REGION"
echo "Service:  $SERVICE_NAME"
echo ""

# --- Step 1: Set GCP project ---
echo -e "${YELLOW}[1/6] Setting GCP project...${NC}"
gcloud config set project "$PROJECT_ID"

# --- Step 2: Enable required APIs ---
echo -e "${YELLOW}[2/6] Enabling required GCP APIs...${NC}"
gcloud services enable \
    run.googleapis.com \
    cloudbuild.googleapis.com \
    artifactregistry.googleapis.com \
    firestore.googleapis.com \
    texttospeech.googleapis.com \
    storage.googleapis.com \
    aiplatform.googleapis.com \
    --quiet

# --- Step 3: Check for GEMINI_API_KEY ---
echo -e "${YELLOW}[3/6] Checking environment...${NC}"
if [ -z "${GEMINI_API_KEY:-}" ]; then
    if [ -f .env ]; then
        export $(grep -v '^#' .env | xargs)
    fi
fi

if [ -z "${GEMINI_API_KEY:-}" ]; then
    echo -e "${RED}❌ GEMINI_API_KEY not found. Set it in .env or as env variable.${NC}"
    exit 1
fi
echo "   ✅ GEMINI_API_KEY found"

# --- Step 4: Build and deploy to Cloud Run ---
echo -e "${YELLOW}[4/6] Building and deploying to Cloud Run...${NC}"
cd backend

gcloud run deploy "$SERVICE_NAME" \
    --source . \
    --region "$REGION" \
    --allow-unauthenticated \
    --set-env-vars "GEMINI_API_KEY=$GEMINI_API_KEY,GCP_PROJECT_ID=$PROJECT_ID,GCP_LOCATION=$REGION" \
    --memory "$MEMORY" \
    --cpu "$CPU" \
    --min-instances "$MIN_INSTANCES" \
    --max-instances "$MAX_INSTANCES" \
    --timeout 300 \
    --concurrency 80 \
    --quiet

cd ..

# --- Step 5: Get the service URL ---
echo -e "${YELLOW}[5/6] Getting service URL...${NC}"
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
    --region "$REGION" \
    --format "value(status.url)")

echo "   🌐 Service URL: $SERVICE_URL"

# --- Step 6: Health check ---
echo -e "${YELLOW}[6/6] Running health check...${NC}"
HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$SERVICE_URL/health")

if [ "$HTTP_STATUS" -eq 200 ]; then
    echo -e "${GREEN}✅ Deployment successful!${NC}"
    echo ""
    echo "=================================="
    echo "🎉 StoryForge is live at:"
    echo "   $SERVICE_URL"
    echo ""
    echo "API endpoints:"
    echo "   POST $SERVICE_URL/api/story/create"
    echo "   POST $SERVICE_URL/api/story/{id}/refine"
    echo "   GET  $SERVICE_URL/api/story/{id}"
    echo "=================================="
else
    echo -e "${RED}⚠️  Health check returned HTTP $HTTP_STATUS${NC}"
    echo "   The service may still be starting up. Check Cloud Run logs:"
    echo "   gcloud run services logs read $SERVICE_NAME --region $REGION"
fi
