#!/usr/bin/env python3
"""Standalone compilation script for running in version-specific venvs.

This script reads a JSON compilation request from stdin and writes
the compilation result as JSON to stdout. It's designed to be invoked
via subprocess from version_manager.py.

Input format (JSON on stdin):
{
    "files": [{"path": "contract.py", "content": "..."}],
    "options": {"optimization_level": 1, ...}
}

Output format (JSON on stdout):
{
    "success": true/false,
    "contracts": [...],
    "errors": [...],
    "warnings": [...],
    "metrics": {"compilation_time_seconds": ...}
}
"""

import json
import sys
import tempfile
import time
import traceback
from pathlib import Path

from puya.compile import awst_to_teal
from puya.compilation_artifacts import CompiledContract
from puya.log import logging_context, LogLevel
from puya.utils import pushd
from puyapy.awst_build.main import transform_ast
from puyapy.options import PuyaPyOptions
from puyapy.parse import parse_python


def _strip_comments(teal: str) -> str:
    """Strip comments from TEAL source."""
    lines = []
    for line in teal.splitlines():
        comment_idx = line.find("//")
        if comment_idx != -1:
            line = line[:comment_idx].rstrip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def _count_ops(teal_src: str) -> int:
    """Count TEAL operations (non-comment, non-empty, non-pragma lines)."""
    count = 0
    for line in teal_src.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("//") and not stripped.startswith("#pragma"):
            count += 1
    return count


def compile_contract(files: list[dict], options: dict) -> dict:
    """Compile Python smart contract to TEAL."""
    start_time = time.perf_counter()
    errors: list[dict] = []
    warnings: list[dict] = []
    contracts: list[dict] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        tmppath = Path(tmpdir)

        # Create package structure to avoid "cannot determine package root" warning
        src_dir = tmppath / "src"
        src_dir.mkdir()
        (src_dir / "__init__.py").touch()

        # Write input files inside the package
        source_paths: list[Path] = []
        for file in files:
            file_path = src_dir / file["path"]
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(file["content"])
            source_paths.append(file_path)

        # Create PuyaPyOptions
        puya_options = PuyaPyOptions(
            paths=source_paths,
            out_dir=tmppath / "out",
            optimization_level=options.get("optimization_level", 1),
            debug_level=options.get("debug_level", 0),
            output_teal=True,
        )

        # Compile with Puya
        with pushd(tmppath), logging_context() as log_ctx:
            try:
                # Parse Python source
                parse_result = parse_python(source_paths, package_search_paths="current")

                # Transform AST
                awst, compilation_targets = transform_ast(parse_result, puya_options)

                # Compile to TEAL
                compilation_set = {tid: tmppath / "out" for tid in compilation_targets}
                artifacts = awst_to_teal(
                    log_ctx,
                    puya_options,
                    compilation_set,
                    parse_result.sources_by_path,
                    awst,
                    write=False,
                )

                # Process compiled contracts
                for artifact in artifacts:
                    if isinstance(artifact, CompiledContract):
                        approval_teal = artifact.approval_program.teal_src
                        clear_teal = artifact.clear_program.teal_src

                        approval_stripped = _strip_comments(approval_teal)
                        clear_stripped = _strip_comments(clear_teal)

                        contracts.append({
                            "name": artifact.metadata.name,
                            "approval_program": {
                                "teal": approval_teal,
                                "stats": {
                                    "size_bytes": len(approval_teal.encode("utf-8")),
                                    "size_bytes_no_comments": len(approval_stripped.encode("utf-8")),
                                    "op_count": _count_ops(approval_teal),
                                },
                            },
                            "clear_program": {
                                "teal": clear_teal,
                                "stats": {
                                    "size_bytes": len(clear_teal.encode("utf-8")),
                                    "size_bytes_no_comments": len(clear_stripped.encode("utf-8")),
                                    "op_count": _count_ops(clear_teal),
                                },
                            },
                        })

            except SystemExit as e:
                # Puya raises SystemExit on errors - capture from logs
                # The exit code itself isn't useful, errors are in log_ctx.logs
                pass

            except Exception as e:
                error_msg = f"{type(e).__name__}: {e}" if str(e) else type(e).__name__
                tb_str = traceback.format_exc()
                errors.append({
                    "severity": "error",
                    "message": error_msg,
                    "location": None,
                    "traceback": tb_str,
                })

            # Collect warnings/errors from logs (always, even after exceptions)
            for log in log_ctx.logs:
                msg_dict = {
                    "severity": "error" if log.level >= LogLevel.error else "warning" if log.level >= LogLevel.warning else "info",
                    "message": log.message,
                    "location": None,
                }
                if log.level >= LogLevel.error:
                    errors.append(msg_dict)
                elif log.level >= LogLevel.warning:
                    warnings.append(msg_dict)

    compilation_time = time.perf_counter() - start_time

    return {
        "success": len(errors) == 0,
        "contracts": contracts,
        "errors": errors,
        "warnings": warnings,
        "metrics": {"compilation_time_seconds": round(compilation_time, 3)},
    }


def main():
    """Read request from stdin, compile, write result to stdout."""
    try:
        input_data = json.loads(sys.stdin.read())
        result = compile_contract(
            files=input_data["files"],
            options=input_data.get("options", {}),
        )
        print(json.dumps(result))
    except Exception as e:
        error_msg = f"{type(e).__name__}: {e}" if str(e) else type(e).__name__
        tb_str = traceback.format_exc()
        error_result = {
            "success": False,
            "contracts": [],
            "errors": [{"severity": "error", "message": error_msg, "location": None, "traceback": tb_str}],
            "warnings": [],
            "metrics": {"compilation_time_seconds": 0},
        }
        print(json.dumps(error_result))


if __name__ == "__main__":
    main()