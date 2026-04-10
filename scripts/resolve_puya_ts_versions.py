#!/usr/bin/env python3
"""Resolve stable puya-ts versions from the npm registry.

Outputs a space-separated list of version strings to stdout
for use in Docker build args.

Usage:
    python resolve_puya_ts_versions.py                # default: all stable versions
    python resolve_puya_ts_versions.py --count 2      # latest 2 stable versions
"""

import argparse
import json
import subprocess
import sys

PUYATS_NPM_PACKAGE = "@algorandfoundation/puya-ts"


def parse_version(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def fetch_stable_versions() -> list[str]:
    """Fetch stable puya-ts versions from npm registry."""
    result = subprocess.run(
        ["npm", "view", PUYATS_NPM_PACKAGE, "versions", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    all_versions = json.loads(result.stdout)

    stable = [
        v for v in all_versions
        if all(tag not in v for tag in ("alpha", "beta", "rc"))
    ]
    return sorted(stable, key=parse_version, reverse=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolve puya-ts versions for Docker build")
    parser.add_argument("--count", type=int, default=0, help="Limit to N most recent (0 = all)")
    args = parser.parse_args()

    versions = fetch_stable_versions()

    if not versions:
        print("Warning: no stable puya-ts versions found", file=sys.stderr)
        sys.exit(1)

    if args.count > 0:
        versions = versions[:args.count]

    print(" ".join(versions))


if __name__ == "__main__":
    main()