FROM python:3.12-slim-bookworm AS base
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Add Node.js 20 for puya-ts support
COPY --from=node:20-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:20-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

# Stage 1: Build older Puya (Python) versions
FROM base AS versions-builder
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*

WORKDIR /versions

# Build Python puya versions (resolved dynamically at build time)
ARG PUYA_VERSIONS=""
RUN for version in $PUYA_VERSIONS; do \
      echo "Building puya $version..." && \
      mkdir -p /versions/$version && \
      cd /versions/$version && \
      git clone --depth 1 --branch $version https://github.com/algorandfoundation/puya.git puya && \
      uv venv .venv && \
      uv pip install ./puya --python .venv/bin/python && \
      if [ -d ./puya/stubs ]; then uv pip install ./puya/stubs --python .venv/bin/python; fi && \
      rm -rf ./puya && \
      rm -rf .venv/lib/python*/site-packages/pip* .venv/lib/python*/site-packages/setuptools*; \
    done

# Build TypeScript puya-ts versions
ARG PUYATS_VERSIONS=""
RUN for version in $PUYATS_VERSIONS; do \
      echo "Building puya-ts $version..." && \
      mkdir -p /versions/puya-ts-$version && \
      cd /versions/puya-ts-$version && \
      npm init -y --silent && \
      npm install @algorandfoundation/puya-ts@$version --save-exact && \
      rm -rf package.json package-lock.json; \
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