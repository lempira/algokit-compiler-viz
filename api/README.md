# Compiler Viz API

## Multi-Version Puya Support

The API supports compiling with multiple Puya versions. By default, only `latest` (the submodule version) is available.

### Adding More Versions

From the `api/` directory:

```bash
# Install specific versions
uv run python scripts/setup_versions.py v5.5.0 v5.4.0

# Install default set of versions
uv run python scripts/setup_versions.py

# List available tags from GitHub
uv run python scripts/setup_versions.py --list

# List installed versions
uv run python scripts/setup_versions.py --installed

# Remove a version
uv run python scripts/setup_versions.py --clean v5.4.0
```

Versions are installed to `versions/<version>/` with isolated virtual environments.