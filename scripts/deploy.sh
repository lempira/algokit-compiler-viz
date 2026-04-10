#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Load .env file first so variables are available for configuration
ENV_FILE="$PROJECT_ROOT/.env"
if [ -f "$ENV_FILE" ]; then
    source "$ENV_FILE"
fi

# --- CONFIGURATION ---
PROJECT_ID=${GOOGLE_CLOUD_PROJECT:-"algorand"}
REGION=${GOOGLE_CLOUD_REGION:-"us-central1"}
ARTIFACT_REPO="compiler-viz"
API_SERVICE_NAME="compiler-viz-api"
APP_SERVICE_NAME="compiler-viz-app"
SERVICE_ACCOUNT="compiler-viz-api@${PROJECT_ID}.iam.gserviceaccount.com"

# Puya versions to bake into the Docker image (latest uses git submodule)
# Auto-resolve from GitHub releases if not set
if [ -z "$PUYA_VERSIONS" ]; then
    echo "🔍 Resolving Puya versions from GitHub releases..."
    PUYA_VERSIONS=$(python3 "$SCRIPT_DIR/resolve_puya_versions.py")
fi

# puya-ts versions to bake into the Docker image
# Auto-resolve from npm registry if not set
if [ -z "$PUYATS_VERSIONS" ]; then
    echo "🔍 Resolving puya-ts versions from npm registry..."
    PUYATS_VERSIONS=$(python3 "$SCRIPT_DIR/resolve_puya_ts_versions.py")
fi

# Ensure Artifact Registry repository exists
if ! gcloud artifacts repositories describe $ARTIFACT_REPO --location=$REGION --project=$PROJECT_ID &>/dev/null; then
    echo "📦 Creating Artifact Registry repository '$ARTIFACT_REPO'..."
    gcloud artifacts repositories create $ARTIFACT_REPO \
      --repository-format=docker \
      --location=$REGION \
      --project=$PROJECT_ID
fi

echo "🚀 Starting deployment for Project: $PROJECT_ID in Region: $REGION"
echo "   Puya versions to include: $PUYA_VERSIONS"
echo "   puya-ts versions to include: $PUYATS_VERSIONS"

# --- 1. DEPLOY API ---
if [ "$SKIP_API" != "true" ]; then
    echo "------------------------------------------------"
    echo "📦 Building and Deploying API Service..."
    echo "------------------------------------------------"

    # Build and submit the image to Artifact Registry with PUYA_VERSIONS build arg
    API_IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/$ARTIFACT_REPO/$API_SERVICE_NAME"
    gcloud builds submit api/ \
      --config=api/cloudbuild.yaml \
      --substitutions="_PUYA_VERSIONS=$PUYA_VERSIONS,_PUYATS_VERSIONS=$PUYATS_VERSIONS,_TAG=$API_IMAGE" \
      --project $PROJECT_ID

    # Substitute placeholders in service.yaml
    sed -e "s|IMAGE_PLACEHOLDER|$API_IMAGE|g" \
        -e "s|PROJECT_ID_PLACEHOLDER|$PROJECT_ID|g" \
        api/service.yaml > /tmp/service-deployed.yaml

    # Deploy using gcloud run services replace (declarative deployment)
    gcloud run services replace /tmp/service-deployed.yaml \
      --region $REGION \
      --project $PROJECT_ID

    # Allow unauthenticated access
    gcloud run services add-iam-policy-binding $API_SERVICE_NAME \
      --region $REGION \
      --project $PROJECT_ID \
      --member="allUsers" \
      --role="roles/run.invoker"
else
    echo "⏩ Skipping API Deployment..."
fi

# Capture the URL of the deployed API
API_URL=$(gcloud run services describe $API_SERVICE_NAME --region $REGION --project $PROJECT_ID --format 'value(status.url)')
echo "✅ API URL: $API_URL"

# --- 2. DEPLOY APP ---
if [ "$SKIP_APP" != "true" ]; then
    echo "------------------------------------------------"
    echo "📦 Building and Deploying App Service..."
    echo "------------------------------------------------"

    # Build and submit the image using cloudbuild.yaml
    APP_IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/$ARTIFACT_REPO/$APP_SERVICE_NAME"
    gcloud builds submit app/ \
      --config=app/cloudbuild.yaml \
      --substitutions=_VITE_API_URL=$API_URL,_TAG=$APP_IMAGE \
      --project $PROJECT_ID

    # Deploy to Cloud Run
    gcloud run deploy $APP_SERVICE_NAME \
      --image $APP_IMAGE \
      --platform managed \
      --region $REGION \
      --project $PROJECT_ID \
      --allow-unauthenticated \
      --port 8080
else
    echo "⏩ Skipping App Deployment..."
fi

# Capture the URL of the deployed App
APP_URL=$(gcloud run services describe $APP_SERVICE_NAME --region $REGION --project $PROJECT_ID --format 'value(status.url)' | tr -d '\r')
echo "✅ App URL: $APP_URL"

# Also construct deterministic URL format (PROJECT_NUMBER based)
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
APP_URL_DETERMINISTIC="https://${APP_SERVICE_NAME}-${PROJECT_NUMBER}.${REGION}.run.app"
echo "✅ App URL (deterministic): $APP_URL_DETERMINISTIC"

# --- 3. UPDATE API CORS ---
if [ "$SKIP_APP" != "true" ] || [ "$CORS_ONLY" = "true" ]; then
    echo "------------------------------------------------"
    # Check current ALLOWED_ORIGINS to avoid redundant updates
    CURRENT_ALLOWED=$(gcloud run services describe $API_SERVICE_NAME \
        --region $REGION \
        --project $PROJECT_ID \
        --format 'value(spec.template.spec.containers[0].env[ALLOWED_ORIGINS])' 2>/dev/null || echo "")

    # Include both URL formats to handle old and new Cloud Run URL schemes
    DESIRED_ALLOWED="$APP_URL,$APP_URL_DETERMINISTIC,http://localhost:5173,http://localhost:3000"

    if [ "$CURRENT_ALLOWED" != "$DESIRED_ALLOWED" ]; then
        echo "🔄 Updating API CORS with App URL..."
        gcloud run services update $API_SERVICE_NAME \
          --region $REGION \
          --project $PROJECT_ID \
          --update-env-vars "^@^ALLOWED_ORIGINS=$DESIRED_ALLOWED"
        echo "✅ CORS updated to allow: $APP_URL"
    else
        echo "✨ CORS configuration is already up to date. Skipping update."
    fi
fi

echo "------------------------------------------------"
echo "🎉 Deployment Complete!"
echo "   API: $API_URL"
echo "   App: $APP_URL"
echo "------------------------------------------------"