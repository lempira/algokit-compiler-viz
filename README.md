# AlgoKit Compiler Viz

A web-based visualization tool for the Algorand Puya compiler. Compile Algorand Python smart contracts and explore the compilation pipeline stages.

## Development

### Prerequisites

- Node.js 22+ with pnpm
- Python 3.12+ with uv
- Git (for puya submodule)

### Setup

```bash
# Clone with submodules
git clone --recursive <repo-url>
cd algokit-compiler-viz

# API setup
cd api
uv sync
uv run python scripts/setup_versions.py  # Install compiler versions

# App setup
cd ../app
pnpm install
```

### Running Locally

```bash
# Terminal 1: API (port 8000)
cd api
uv run uvicorn compiler_viz.main:app --reload

# Terminal 2: App (port 5173)
cd app
pnpm dev
```

Open http://localhost:5173

## Deploy

Deploy to Google Cloud Run.

### Prerequisites

1. **GCP Project**: `gcloud config set project <your-project>`

2. **Enable APIs**:
   ```bash
   gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
   ```

3. **Create Artifact Registry**:
   ```bash
   gcloud artifacts repositories create compiler-viz --repository-format=docker --location=us-central1
   ```

4. **Create Service Account**:
   ```bash
   gcloud iam service-accounts create compiler-viz-api --display-name="Compiler Viz API"
   ```

### Deploy

```bash
./scripts/deploy.sh
```

Puya versions are baked into the Docker image. Configure via `.env` or environment:

```bash
PUYA_VERSIONS="v5.5.0 v5.4.0"  # Versions to include (latest uses git submodule)
```

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GOOGLE_CLOUD_PROJECT` | `algokit` | GCP project ID |
| `GOOGLE_CLOUD_REGION` | `us-central1` | Deployment region |
| `PUYA_VERSIONS` | `v5.5.0 v5.4.0` | Puya versions to bake into image |
| `SKIP_API` | - | Skip API deployment |
| `SKIP_APP` | - | Skip App deployment |