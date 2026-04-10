#!/usr/bin/env python3
"""Bootstrap script to set up multiple puya-ts compiler versions.

This script creates isolated node_modules directories for each puya-ts version,
allowing the compiler-viz API to compile TypeScript contracts with different versions.

Usage (from api/ directory):
    uv run python scripts/setup_ts_versions.py                    # Install default versions
    uv run python scripts/setup_ts_versions.py 1.1.0 1.0.1       # Install specific versions
    uv run python scripts/setup_ts_versions.py --list             # List available versions
    uv run python scripts/setup_ts_versions.py --clean 1.0.0      # Remove a version
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

API_DIR = Path(__file__).parent.parent
VERSIONS_DIR = API_DIR / "versions"
PUYATS_NPM_PACKAGE = "@algorandfoundation/puya-ts"

DEFAULT_VERSIONS = [
    "1.1.0",
    "1.0.1",
    "1.0.0",
]


def run_command(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    print(f"  Running: {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=cwd, check=check, capture_output=True, text=True)


def list_available_versions() -> list[str]:
    """Fetch available puya-ts versions from npm registry."""
    print("Fetching available versions from npm...")
    result = run_command(["npm", "view", PUYATS_NPM_PACKAGE, "versions", "--json"])
    all_versions = json.loads(result.stdout)

    # Filter to stable versions only (no alpha/beta/rc)
    stable = [v for v in all_versions if all(tag not in v for tag in ("alpha", "beta", "rc"))]
    return sorted(stable, key=lambda v: tuple(int(x) for x in v.split(".")), reverse=True)


def setup_version(version: str) -> bool:
    """Set up a specific puya-ts version."""
    version_dir = VERSIONS_DIR / f"puya-ts-{version}"

    print(f"\n{'='*60}")
    print(f"Setting up puya-ts {version}")
    print(f"{'='*60}")

    version_dir.mkdir(parents=True, exist_ok=True)

    if (version_dir / "node_modules").exists():
        print(f"puya-ts {version} already installed at {version_dir}")
        return True

    try:
        # Initialize a minimal package.json
        run_command(["npm", "init", "-y", "--silent"], cwd=version_dir)
        # Install the specific version
        run_command(
            ["npm", "install", f"{PUYATS_NPM_PACKAGE}@{version}", "--save-exact"],
            cwd=version_dir,
        )
        # Clean up unnecessary files
        for f in ["package.json", "package-lock.json"]:
            p = version_dir / f
            if p.exists():
                p.unlink()

        print(f"Successfully set up puya-ts {version}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Failed to install puya-ts {version}: {e.stderr}")
        return False


def clean_version(version: str) -> bool:
    version_dir = VERSIONS_DIR / f"puya-ts-{version}"
    if not version_dir.exists():
        print(f"puya-ts {version} is not installed")
        return False
    print(f"Removing puya-ts {version}...")
    shutil.rmtree(version_dir)
    print(f"Successfully removed puya-ts {version}")
    return True


def list_installed_versions() -> list[str]:
    if not VERSIONS_DIR.exists():
        return []
    versions = []
    for d in VERSIONS_DIR.iterdir():
        if d.is_dir() and d.name.startswith("puya-ts-") and (d / "node_modules").exists():
            versions.append(d.name.removeprefix("puya-ts-"))
    return sorted(versions, key=lambda v: tuple(int(x) for x in v.split(".")), reverse=True)


def main():
    parser = argparse.ArgumentParser(
        description="Set up multiple puya-ts compiler versions",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("versions", nargs="*", help="Versions to install (e.g., 1.1.0 1.0.1)")
    parser.add_argument("--list", action="store_true", help="List available versions from npm")
    parser.add_argument("--installed", action="store_true", help="List installed versions")
    parser.add_argument("--clean", metavar="VERSION", help="Remove a specific version")
    parser.add_argument("--clean-all", action="store_true", help="Remove all installed versions")

    args = parser.parse_args()

    if args.list:
        versions = list_available_versions()
        print(f"\nAvailable puya-ts versions ({len(versions)}):")
        for v in versions:
            print(f"  {v}")
        return

    if args.installed:
        versions = list_installed_versions()
        if versions:
            print(f"\nInstalled puya-ts versions ({len(versions)}):")
            for v in versions:
                print(f"  {v}")
        else:
            print("\nNo puya-ts versions installed")
        return

    if args.clean:
        clean_version(args.clean)
        return

    if args.clean_all:
        for v in list_installed_versions():
            clean_version(v)
        return

    versions_to_install = args.versions if args.versions else DEFAULT_VERSIONS
    print(f"Will install {len(versions_to_install)} puya-ts version(s):")
    for v in versions_to_install:
        print(f"  - {v}")

    success_count = sum(1 for v in versions_to_install if setup_version(v))
    fail_count = len(versions_to_install) - success_count

    print(f"\n{'='*60}")
    print(f"Setup complete: {success_count} succeeded, {fail_count} failed")
    print(f"{'='*60}")

    if fail_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()