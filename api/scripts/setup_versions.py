#!/usr/bin/env python3
"""Bootstrap script to set up multiple Puya compiler versions.

This script creates isolated virtual environments for each Puya version,
allowing the compiler-viz API to compile contracts with different versions.

Usage (from api/ directory):
    uv run python scripts/setup_versions.py                    # Install default versions
    uv run python scripts/setup_versions.py v5.5.0 v5.4.0     # Install specific versions
    uv run python scripts/setup_versions.py --list            # List available tags
    uv run python scripts/setup_versions.py --clean v5.4.0    # Remove a version
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

# API root (api/ directory)
API_DIR = Path(__file__).parent.parent
VERSIONS_DIR = API_DIR / "versions"
PUYA_REPO_URL = "https://github.com/algorandfoundation/puya.git"

# Default versions to install (recent stable releases)
DEFAULT_VERSIONS = [
    "v5.6.0",
    "v5.5.0",
    "v5.4.0",
    "v5.3.2",
    "v5.2.0",
]


def run_command(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    """Run a shell command with proper error handling."""
    print(f"  Running: {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=cwd, check=check, capture_output=True, text=True)


def list_available_tags() -> list[str]:
    """Fetch and list available Puya version tags from GitHub."""
    print("Fetching available tags from GitHub...")
    result = run_command(["git", "ls-remote", "--tags", PUYA_REPO_URL])

    tags = []
    for line in result.stdout.splitlines():
        if "refs/tags/v" in line and "^{}" not in line:
            tag = line.split("refs/tags/")[1]
            tags.append(tag)

    # Sort by semver descending
    def parse_version(v: str) -> tuple[int, ...]:
        return tuple(int(x) for x in v.lstrip("v").split("."))

    return sorted(tags, key=parse_version, reverse=True)


def setup_version(version: str) -> bool:
    """Set up a specific Puya version.

    Args:
        version: Version tag like 'v5.6.0'.

    Returns:
        True if setup succeeded, False otherwise.
    """
    version_dir = VERSIONS_DIR / version
    puya_dir = version_dir / "puya"
    venv_dir = version_dir / ".venv"

    print(f"\n{'='*60}")
    print(f"Setting up Puya {version}")
    print(f"{'='*60}")

    # Create version directory
    version_dir.mkdir(parents=True, exist_ok=True)

    # Clone Puya at specific tag (shallow clone for speed)
    if not puya_dir.exists():
        print(f"Cloning Puya {version}...")
        try:
            run_command([
                "git", "clone",
                "--depth", "1",
                "--branch", version,
                PUYA_REPO_URL,
                str(puya_dir),
            ])
        except subprocess.CalledProcessError as e:
            print(f"ERROR: Failed to clone {version}: {e.stderr}")
            return False
    else:
        print(f"Puya source already exists at {puya_dir}")

    # Create virtual environment using uv
    if not venv_dir.exists():
        print(f"Creating virtual environment with uv...")
        try:
            run_command(["uv", "venv", str(venv_dir)])
        except subprocess.CalledProcessError as e:
            print(f"ERROR: Failed to create venv: {e.stderr}")
            return False
    else:
        print(f"Virtual environment already exists at {venv_dir}")

    # Install Puya in editable mode using uv
    print(f"Installing Puya {version}...")
    try:
        run_command(["uv", "pip", "install", "-e", str(puya_dir), "--python", str(venv_dir / "bin" / "python")])
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Failed to install Puya: {e.stderr}")
        return False

    # Install algopy stubs
    stubs_dir = puya_dir / "stubs"
    if stubs_dir.exists():
        print(f"Installing algopy stubs...")
        try:
            run_command(["uv", "pip", "install", "-e", str(stubs_dir), "--python", str(venv_dir / "bin" / "python")])
        except subprocess.CalledProcessError as e:
            print(f"ERROR: Failed to install algopy stubs: {e.stderr}")
            return False
    else:
        print(f"WARNING: Stubs directory not found at {stubs_dir}")

    print(f"Successfully set up Puya {version}")
    return True


def clean_version(version: str) -> bool:
    """Remove a specific Puya version.

    Args:
        version: Version tag like 'v5.6.0'.

    Returns:
        True if cleanup succeeded, False otherwise.
    """
    version_dir = VERSIONS_DIR / version

    if not version_dir.exists():
        print(f"Version {version} is not installed")
        return False

    print(f"Removing Puya {version}...")
    shutil.rmtree(version_dir)
    print(f"Successfully removed Puya {version}")
    return True


def list_installed_versions() -> list[str]:
    """List currently installed Puya versions."""
    if not VERSIONS_DIR.exists():
        return []

    versions = []
    for d in VERSIONS_DIR.iterdir():
        if d.is_dir() and (d / ".venv").exists():
            versions.append(d.name)

    def parse_version(v: str) -> tuple[int, ...]:
        return tuple(int(x) for x in v.lstrip("v").split("."))

    return sorted(versions, key=parse_version, reverse=True)


def main():
    parser = argparse.ArgumentParser(
        description="Set up multiple Puya compiler versions",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "versions",
        nargs="*",
        help="Version tags to install (e.g., v5.6.0 v5.5.0). If none specified, installs default versions.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available version tags from GitHub",
    )
    parser.add_argument(
        "--installed",
        action="store_true",
        help="List currently installed versions",
    )
    parser.add_argument(
        "--clean",
        metavar="VERSION",
        help="Remove a specific version",
    )
    parser.add_argument(
        "--clean-all",
        action="store_true",
        help="Remove all installed versions",
    )

    args = parser.parse_args()

    # Handle --list
    if args.list:
        tags = list_available_tags()
        print(f"\nAvailable Puya versions ({len(tags)} tags):")
        print("-" * 40)
        for tag in tags[:20]:  # Show top 20
            print(f"  {tag}")
        if len(tags) > 20:
            print(f"  ... and {len(tags) - 20} more")
        return

    # Handle --installed
    if args.installed:
        versions = list_installed_versions()
        if versions:
            print(f"\nInstalled Puya versions ({len(versions)}):")
            print("-" * 40)
            for v in versions:
                print(f"  {v}")
        else:
            print("\nNo Puya versions installed")
        return

    # Handle --clean
    if args.clean:
        clean_version(args.clean)
        return

    # Handle --clean-all
    if args.clean_all:
        versions = list_installed_versions()
        if not versions:
            print("No versions to clean")
            return
        for v in versions:
            clean_version(v)
        return

    # Install versions
    versions_to_install = args.versions if args.versions else DEFAULT_VERSIONS

    print(f"Will install {len(versions_to_install)} Puya version(s):")
    for v in versions_to_install:
        print(f"  - {v}")

    success_count = 0
    fail_count = 0

    for version in versions_to_install:
        if setup_version(version):
            success_count += 1
        else:
            fail_count += 1

    print(f"\n{'='*60}")
    print(f"Setup complete: {success_count} succeeded, {fail_count} failed")
    print(f"{'='*60}")

    if fail_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()