FROM python:3.12-slim-bookworm AS base
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Stage 1: Build older Puya versions
FROM base AS versions-builder
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*

WORKDIR /versions

# Older versions to bake in (latest/v5.6.0 uses git submodule)
ARG PUYA_VERSIONS="v5.5.0 v5.4.0"
RUN for version in $PUYA_VERSIONS; do \
      echo "Building $version..." && \
      mkdir -p /versions/$version && \
      cd /versions/$version && \
      git clone --depth 1 --branch $version https://github.com/algorandfoundation/puya.git puya && \
      uv venv .venv && \
      uv pip install ./puya --python .venv/bin/python && \
      if [ -d ./puya/stubs ]; then uv pip install ./puya/stubs --python .venv/bin/python; fi && \
      rm -rf ./puya && \
      rm -rf .venv/lib/python*/site-packages/pip* .venv/lib/python*/site-packages/setuptools*; \
    done

# Stage 2: Final image
FROM base AS final
WORKDIR /app

# Copy dependency files and puya submodule (for "latest" version)
COPY pyproject.toml uv.lock README.md ./
COPY puya ./puya

# Install dependencies
RUN uv sync --frozen --no-install-project

# Copy source code and scripts
COPY src ./src
COPY scripts ./scripts

# Install the project
RUN uv sync --frozen

# Copy pre-built versions from builder stage
COPY --from=versions-builder /versions /app/versions

EXPOSE 8080

CMD ["uv", "run", "uvicorn", "compiler_viz.main:app", "--host", "0.0.0.0", "--port", "8080"]