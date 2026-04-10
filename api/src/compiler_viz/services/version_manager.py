"""Manage multiple Puya compiler versions for multi-version compilation support.

Supports both Python (puya) and TypeScript (puya-ts) compiler versions.
Python versions use isolated venvs; TypeScript versions use isolated node_modules.
"""

import os
import shutil
import subprocess
import sys
import json
from pathlib import Path
from functools import lru_cache

# API directory (parent of src/)
API_DIR = Path(__file__).parent.parent.parent.parent

# Versions directory - configurable via env var for Cloud Run with gcsfuse mount
VERSIONS_DIR = Path(os.environ.get("VERSIONS_DIR", API_DIR / "versions"))

# Worker script for subprocess compilation
COMPILE_WORKER = API_DIR / "scripts" / "compile_worker.py"

# Default to the submodule version (latest)
DEFAULT_VERSION = "latest"

# puya-ts npm package name
PUYATS_NPM_PACKAGE = "@algorandfoundation/puya-ts"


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
    get_available_ts_versions.cache_clear()


# ---------------------------------------------------------------------------
# TypeScript (puya-ts) version management
# ---------------------------------------------------------------------------

def _find_npx() -> str | None:
    """Find the npx executable on the system."""
    return shutil.which("npx")


@lru_cache
def get_available_ts_versions() -> list[str]:
    """Return list of installed puya-ts versions, sorted newest first.

    Scans for directories matching versions/puya-ts-*/node_modules/.
    Always includes 'latest' if npx is available.
    """
    versions: list[str] = []

    # Check for npx availability (needed for "latest" via npx)
    if _find_npx():
        versions.append(DEFAULT_VERSION)

    # Scan for pre-installed versions
    if VERSIONS_DIR.exists():
        for d in VERSIONS_DIR.iterdir():
            if d.is_dir() and d.name.startswith("puya-ts-") and (d / "node_modules").exists():
                # Extract version from directory name: "puya-ts-1.1.0" -> "1.1.0"
                ts_version = d.name.removeprefix("puya-ts-")
                versions.append(ts_version)

    # Sort: latest first, then by semver descending
    def sort_key(v: str) -> tuple[int, ...]:
        if v == DEFAULT_VERSION:
            return (999, 999, 999)
        return _parse_version(v)

    return sorted(versions, key=sort_key, reverse=True)


def get_ts_command(version: str) -> list[str]:
    """Get the command to invoke puya-ts for a specific version.

    Args:
        version: Version string like '1.1.0' or 'latest'.

    Returns:
        Command list to invoke puya-ts (e.g., ['npx', '@algorandfoundation/puya-ts']).

    Raises:
        ValueError: If the version is not available.
    """
    npx = _find_npx()

    if version == DEFAULT_VERSION:
        if not npx:
            raise ValueError(
                "npx not found. Install Node.js to use TypeScript compilation."
            )
        return [npx, "-y", PUYATS_NPM_PACKAGE]

    # Check for pre-installed version
    version_dir = VERSIONS_DIR / f"puya-ts-{version}"
    bin_path = version_dir / "node_modules" / ".bin" / "puya-ts"

    if bin_path.exists():
        return [str(bin_path)]

    # Fallback: use npx with version pinning
    if npx:
        return [npx, "-y", f"{PUYATS_NPM_PACKAGE}@{version}"]

    raise ValueError(
        f"puya-ts version {version} is not installed and npx is not available."
    )


def get_ts_node_modules(version: str) -> Path | None:
    """Get the node_modules path for a puya-ts version.

    The TypeScript compiler needs node_modules to resolve
    @algorandfoundation/algorand-typescript type declarations.
    """
    if version != DEFAULT_VERSION:
        nm = VERSIONS_DIR / f"puya-ts-{version}" / "node_modules"
        if nm.exists():
            return nm

    # For "latest" or fallback: use the newest pre-installed version's node_modules
    for v in get_available_ts_versions():
        if v != DEFAULT_VERSION:
            nm = VERSIONS_DIR / f"puya-ts-{v}" / "node_modules"
            if nm.exists():
                return nm

    # Last resort: api-level node_modules
    api_nm = API_DIR / "node_modules"
    if api_nm.exists():
        return api_nm

    return None


def get_ts_metadata() -> dict | None:
    """Extract metadata from the puya-ts package.

    Reads targetedPuyaVersion, supportedAvmVersions, and minNodeVersion
    from the constants.d.ts declaration file in the installed package.
    """
    import re

    for v in get_available_ts_versions():
        if v == DEFAULT_VERSION:
            continue
        # The published package has constants.d.ts with literal types
        constants_path = (
            VERSIONS_DIR / f"puya-ts-{v}" / "node_modules"
            / "@algorandfoundation" / "puya-ts" / "constants.d.ts"
        )
        if not constants_path.exists():
            continue

        content = constants_path.read_text()
        metadata: dict = {}

        m = re.search(r'targetedPuyaVersion:\s*"([^"]+)"', content)
        if m:
            metadata["targeted_puya_version"] = m.group(1)

        m = re.search(r"supportedAvmVersions:.*\[([^\]]+)\]", content)
        if m:
            metadata["supported_avm_versions"] = [
                int(x.strip().rstrip("n")) for x in m.group(1).split(",") if x.strip()
            ]

        m = re.search(r'minNodeVersion:\s*"([^"]+)"', content)
        if m:
            metadata["min_node_version"] = m.group(1)

        return metadata if metadata else None

    return None


def get_ts_version_string() -> str:
    """Get the version string of the latest available puya-ts.

    Checks pre-installed versions first (fast), falls back to npx --version.
    Returns a formatted string like 'v1.1.0' for consistency with Python versions.
    """
    # Fast path: use the newest pre-installed version
    for v in get_available_ts_versions():
        if v != DEFAULT_VERSION:
            return f"v{v}"

    # Slow path: ask npx
    try:
        npx = _find_npx()
        if not npx:
            return ""
        result = subprocess.run(
            [npx, "-y", PUYATS_NPM_PACKAGE, "--version"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0:
            ver = result.stdout.strip()
            return f"v{ver}" if not ver.startswith("v") else ver
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return ""