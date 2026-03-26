#!/usr/bin/env python3
"""Resolve the N most recent stable Puya releases older than the current submodule version.

Queries the GitHub releases API for algorandfoundation/puya and outputs a
space-separated list of version tags to stdout. Errors and logs go to stderr.

Usage:
    python resolve_puya_versions.py                    # default: 3 versions
    python resolve_puya_versions.py --count 2          # 2 versions
    python resolve_puya_versions.py --submodule-path api/puya
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.request

REPO = "algorandfoundation/puya"
RELEASES_URL = f"https://api.github.com/repos/{REPO}/releases"


def get_submodule_version(submodule_path: str) -> str:
    """Get the tag of the current submodule commit."""
    try:
        result = subprocess.run(
            ["git", "-C", submodule_path, "describe", "--tags", "--exact-match"],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        print(
            f"Warning: could not determine exact tag for submodule at {submodule_path}",
            file=sys.stderr,
        )
        return ""


def parse_version(tag: str) -> tuple[int, ...]:
    """Parse 'v1.2.3' into (1, 2, 3) for comparison."""
    return tuple(int(x) for x in tag.lstrip("v").split("."))


def fetch_releases(per_page: int = 30) -> list[dict]:
    """Fetch releases from the GitHub API."""
    url = f"{RELEASES_URL}?per_page={per_page}"

    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def best_patch_per_minor(tags: list[str]) -> list[str]:
    """Group tags by (major, minor) and return the highest patch for each group.

    Returns tags sorted by version descending (newest minor first).
    E.g. [v5.7.1, v5.7.0, v5.6.0, v5.5.0] -> [v5.7.1, v5.6.0, v5.5.0]
    """
    groups: dict[tuple[int, int], str] = {}
    for tag in tags:
        parsed = parse_version(tag)
        major_minor = (parsed[0], parsed[1])
        if major_minor not in groups or parsed > parse_version(groups[major_minor]):
            groups[major_minor] = tag
    # Sort by version descending
    return sorted(groups.values(), key=parse_version, reverse=True)


def resolve_versions(submodule_path: str, count: int) -> list[str]:
    """Resolve the N most recent stable releases older than the submodule version.

    For each prior minor/major version, selects the latest patch release.
    E.g. if submodule is v6.0.1: returns [v5.7.1, v5.6.2, v5.5.0] (latest patch per minor).
    """
    submodule_version = get_submodule_version(submodule_path)
    releases = fetch_releases()

    # Filter to stable releases only
    stable_tags = [
        r["tag_name"]
        for r in releases
        if not r.get("prerelease") and not r.get("draft")
    ]

    if not stable_tags:
        print("Error: no stable releases found", file=sys.stderr)
        sys.exit(1)

    # Get the best patch release for each minor version
    best_per_minor = best_patch_per_minor(stable_tags)

    if submodule_version:
        # Find the minor versions older than the submodule's minor version
        submodule_parsed = parse_version(submodule_version)
        submodule_major_minor = (submodule_parsed[0], submodule_parsed[1])
        older = [
            t for t in best_per_minor
            if (parse_version(t)[0], parse_version(t)[1]) < submodule_major_minor
        ]
        return older[:count]
    else:
        # Fallback: skip the newest minor, take next N
        print(
            "Falling back to skipping newest release and taking next versions",
            file=sys.stderr,
        )
        return best_per_minor[1 : 1 + count]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Resolve recent Puya versions for Docker build"
    )
    parser.add_argument(
        "--count",
        type=int,
        default=3,
        help="Number of older versions to resolve (default: 3)",
    )
    parser.add_argument(
        "--submodule-path",
        default="api/puya",
        help="Path to the puya git submodule (default: api/puya)",
    )
    args = parser.parse_args()

    versions = resolve_versions(args.submodule_path, args.count)

    if not versions:
        print("Warning: no versions resolved", file=sys.stderr)
        sys.exit(1)

    print(" ".join(versions))


if __name__ == "__main__":
    main()