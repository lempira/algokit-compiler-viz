"""Manage multiple Puya compiler versions for multi-version compilation support."""

import subprocess
import sys
import json
from pathlib import Path
from functools import lru_cache

# API directory (parent of src/)
API_DIR = Path(__file__).parent.parent.parent.parent

# Versions directory sits alongside the api source
VERSIONS_DIR = API_DIR / "versions"

# Worker script for subprocess compilation
COMPILE_WORKER = API_DIR / "scripts" / "compile_worker.py"

# Default to the submodule version (latest)
DEFAULT_VERSION = "latest"


def _parse_version(version: str) -> tuple[int, ...]:
    """Parse version string like 'v5.6.0' into tuple (5, 6, 0) for sorting."""
    return tuple(int(x) for x in version.lstrip("v").split("."))


@lru_cache
def get_available_versions() -> list[str]:
    """Return list of pre-installed Puya versions, sorted newest first.

    Returns:
        List of version strings like ['v5.6.0', 'v5.5.0', ...].
        Always includes 'latest' which uses the submodule version.
    """
    versions = [DEFAULT_VERSION]

    if VERSIONS_DIR.exists():
        for d in VERSIONS_DIR.iterdir():
            if d.is_dir() and (d / ".venv").exists():
                versions.append(d.name)

    # Sort versions (latest first, then by semver descending)
    def sort_key(v: str) -> tuple[int, ...]:
        if v == DEFAULT_VERSION:
            return (999, 999, 999)  # latest always first
        return _parse_version(v)

    return sorted(versions, key=sort_key, reverse=True)


def get_python_executable(version: str) -> Path:
    """Get the Python executable for a specific Puya version.

    Args:
        version: Version string like 'v5.6.0' or 'latest'.

    Returns:
        Path to the Python executable in the version's venv.

    Raises:
        ValueError: If the version is not installed.
    """
    if version == DEFAULT_VERSION:
        # Use the current interpreter (running server's venv)
        return Path(sys.executable)

    venv_path = VERSIONS_DIR / version / ".venv"
    if not venv_path.exists():
        raise ValueError(f"Puya version {version} is not installed")

    if sys.platform == "win32":
        return venv_path / "Scripts" / "python.exe"
    return venv_path / "bin" / "python"


def get_puya_path(version: str) -> Path | None:
    """Get the Puya source path for a specific version.

    Args:
        version: Version string like 'v5.6.0' or 'latest'.

    Returns:
        Path to the Puya source directory, or None for 'latest' (uses submodule).
    """
    if version == DEFAULT_VERSION:
        return None  # Use submodule via normal imports

    puya_path = VERSIONS_DIR / version / "puya"
    if not puya_path.exists():
        raise ValueError(f"Puya version {version} source not found")

    return puya_path


def compile_with_version(
    version: str,
    files: list[dict],
    options: dict,
) -> dict:
    """Execute compilation in the specified version's environment.

    For non-latest versions, this runs compilation in a subprocess
    to avoid import conflicts between Puya versions.

    Args:
        version: Version string like 'v5.6.0' or 'latest'.
        files: List of file dicts with 'path' and 'content' keys.
        options: Compilation options dict.

    Returns:
        Compilation result dict matching CompileResponse schema.
    """
    if version == DEFAULT_VERSION:
        # Use in-process compilation (faster)
        return None  # Signal to use normal compilation

    python = get_python_executable(version)

    # Prepare input for subprocess
    input_data = json.dumps({
        "files": files,
        "options": options,
    })

    # Run compilation in isolated subprocess
    result = subprocess.run(
        [str(python), str(COMPILE_WORKER)],
        input=input_data,
        capture_output=True,
        text=True,
        timeout=60,
    )

    if result.returncode != 0:
        return {
            "success": False,
            "contracts": [],
            "errors": [{
                "severity": "error",
                "message": f"Compilation subprocess failed: {result.stderr}",
                "location": None,
            }],
            "warnings": [],
            "metrics": {"compilation_time_seconds": 0},
        }

    # Take the last line - Puya may output logging to stdout before our JSON
    stdout_lines = result.stdout.strip().split('\n')
    return json.loads(stdout_lines[-1])


def clear_version_cache() -> None:
    """Clear the cached list of available versions.

    Call this after installing or removing versions.
    """
    get_available_versions.cache_clear()