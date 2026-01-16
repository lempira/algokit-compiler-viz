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


# Stage definitions for parsing IR files
STAGE_DEFINITIONS = [
    # (pattern suffix, id, name, category, sequence)
    ("000.ssa.ir", "000.ssa", "Initial SSA", "ssa", 0),
    ("001.ssa.opt.ir", "001.ssa.opt", "SSA Optimization 1", "ssa_opt", 1),
    ("002.ssa.opt.ir", "002.ssa.opt", "SSA Optimization 2", "ssa_opt", 2),
    ("003.ssa.opt.ir", "003.ssa.opt", "SSA Optimization 3", "ssa_opt", 3),
    ("100.ssa.array.ir", "100.array", "Array Lowering", "array", 10),
    ("200.ssa.array.opt.ir", "200.array.opt", "Array Optimization", "array", 11),
    ("300.ssa.slot.ir", "300.slot", "Slot Allocation", "slot", 20),
    ("400.destructured.ir", "400.destructured", "Destructured", "destructured", 30),
    ("500.build.mir", "500.mir", "MIR Build", "mir", 40),
    ("501.lstack.mir", "501.lstack", "Local Stack", "mir", 41),
    ("502.lstack.opt.mir", "502.lstack.opt", "Local Stack Opt", "mir", 42),
    ("503.xstack.mir", "503.xstack", "Extended Stack", "mir", 43),
    ("504.xstack.opt.mir", "504.xstack.opt", "Extended Stack Opt", "mir", 44),
    ("505.fstack.mir", "505.fstack", "Frame Stack", "mir", 45),
    ("506.fstack.opt.mir", "506.fstack.opt", "Frame Stack Opt", "mir", 46),
    ("507.mir", "507.mir", "Final MIR", "mir", 47),
]


def _compute_stage_metrics(content: str) -> dict:
    """Compute metrics for an IR stage."""
    lines = content.splitlines()
    line_count = len(lines)
    size_bytes = len(content.encode("utf-8"))

    # Count blocks (lines ending with ":" containing "block@")
    block_count = sum(1 for line in lines if line.strip().endswith(":") and "block@" in line)

    # Count operations (non-empty, non-comment lines that aren't labels)
    op_count = 0
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("//") or stripped.endswith(":"):
            continue
        op_count += 1

    return {
        "line_count": line_count,
        "block_count": block_count if block_count > 0 else None,
        "op_count": op_count if op_count > 0 else None,
        "size_bytes": size_bytes,
    }


def _collect_pipeline_stages(out_dir: Path, contract_name: str, program_type: str) -> list[dict]:
    """Collect all pipeline stages for a program from the output directory."""
    stages: list[dict] = []
    ir_dir = out_dir / f"{contract_name}.ir"

    if not ir_dir.exists():
        return stages

    # Look for IR files matching our stage definitions
    for suffix, stage_id, name, category, sequence in STAGE_DEFINITIONS:
        ir_file = ir_dir / f"{contract_name}.{program_type}.{suffix}"
        if ir_file.exists():
            content = ir_file.read_text()
            stages.append({
                "id": stage_id,
                "name": name,
                "category": category,
                "sequence": sequence,
                "content": content,
                "metrics": _compute_stage_metrics(content),
            })

    # Add TEAL as the final stage
    teal_file = out_dir / f"{contract_name}.{program_type}.teal"
    if teal_file.exists():
        content = teal_file.read_text()
        stages.append({
            "id": "teal",
            "name": "Final TEAL",
            "category": "teal",
            "sequence": 100,
            "content": content,
            "metrics": _compute_stage_metrics(content),
        })

    # Sort by sequence
    stages.sort(key=lambda s: s["sequence"])
    return stages


def _collect_awst(out_dir: Path) -> str | None:
    """Collect AWST output if available."""
    awst_file = out_dir / "module.awst"
    if awst_file.exists():
        return awst_file.read_text()
    return None


def _build_contract_pipeline(out_dir: Path, contract_name: str, awst_content: str | None) -> dict:
    """Build pipeline for a contract."""
    approval_stages = _collect_pipeline_stages(out_dir, contract_name, "approval")
    clear_stages = _collect_pipeline_stages(out_dir, contract_name, "clear")

    # Add AWST as the first stage for both programs if available
    if awst_content:
        awst_stage = {
            "id": "awst",
            "name": "AWST",
            "category": "awst",
            "sequence": -1,
            "content": awst_content,
            "metrics": _compute_stage_metrics(awst_content),
        }
        # Insert at beginning
        approval_stages.insert(0, awst_stage)
        clear_stages.insert(0, awst_stage)

    return {
        "name": contract_name,
        "approval_stages": approval_stages,
        "clear_stages": clear_stages,
    }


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

        # Check if pipeline capture is requested
        capture_pipeline = options.get("capture_pipeline", False)

        # Create PuyaPyOptions
        puya_options = PuyaPyOptions(
            paths=source_paths,
            out_dir=tmppath / "out",
            optimization_level=options.get("optimization_level", 1),
            debug_level=options.get("debug_level", 0),
            output_teal=True,
            # Pipeline capture options
            output_awst=capture_pipeline,
            output_ssa_ir=capture_pipeline,
            output_optimization_ir=capture_pipeline,
            output_destructured_ir=capture_pipeline,
            output_memory_ir=capture_pipeline,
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
                    write=capture_pipeline,  # Write files if capturing pipeline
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

        # Collect pipeline stages if requested (must be done before temp dir is deleted)
        pipeline: list[dict] | None = None
        if capture_pipeline and contracts:
            out_dir = tmppath / "out"
            awst_content = _collect_awst(out_dir)
            pipeline = [
                _build_contract_pipeline(out_dir, contract["name"], awst_content)
                for contract in contracts
            ]

    compilation_time = time.perf_counter() - start_time

    return {
        "success": len(errors) == 0,
        "contracts": contracts,
        "errors": errors,
        "warnings": warnings,
        "metrics": {"compilation_time_seconds": round(compilation_time, 3)},
        "pipeline": pipeline,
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