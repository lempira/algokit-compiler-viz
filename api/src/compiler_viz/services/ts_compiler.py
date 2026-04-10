"""TypeScript compilation service using puya-ts via subprocess.

Invokes the @algorandfoundation/puya-ts CLI to compile .algo.ts files,
following the same pattern as the AlgoKit CLI's TypeScript compiler integration.
"""

import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

from ..models.requests import CompileRequest
from ..models.responses import (
    CompileResponse,
    CompiledContract as ResponseContract,
    CompilationMessage,
    CompilationMetrics,
    ContractPipeline,
)
from .pipeline_collector import (
    make_program_output,
    build_contract_pipeline,
    collect_awst,
    compute_stage_metrics,
)
from .version_manager import get_ts_command, get_ts_node_modules, DEFAULT_VERSION


def _find_contracts_in_output(out_dir: Path) -> list[str]:
    """Discover contract names from TEAL files in the output directory."""
    contracts = set()
    if not out_dir.exists():
        return []
    for teal_file in out_dir.glob("*.approval.teal"):
        # e.g., "HelloWorld.approval.teal" -> "HelloWorld"
        contract_name = teal_file.name.rsplit(".approval.teal", 1)[0]
        contracts.add(contract_name)
    return sorted(contracts)


def _collect_awst_for_ts(out_dir: Path) -> str | None:
    """Collect AWST output from puya-ts.

    puya-ts uses {sourceFileName}.awst (not module.awst like Python puya).
    We collect all .awst files and concatenate them.
    """
    awst_files = sorted(out_dir.glob("*.awst"))
    if not awst_files:
        return collect_awst(out_dir)  # Fallback to module.awst pattern
    contents = []
    for f in awst_files:
        contents.append(f.read_text())
    return "\n\n".join(contents) if contents else None


def _parse_ts_output(output: str) -> tuple[list[CompilationMessage], list[CompilationMessage]]:
    """Parse puya-ts stdout/stderr for errors and warnings.

    puya-ts outputs structured log lines. We parse them into
    CompilationMessage objects.
    """
    errors: list[CompilationMessage] = []
    warnings: list[CompilationMessage] = []

    for line in output.splitlines():
        line = line.strip()
        if not line:
            continue

        # puya-ts log format: "error: message" or "warning: message"
        # Also handles lines like "contract.algo.ts:10:5 error: message"
        severity = None
        if "error:" in line.lower() or "error " in line.lower():
            severity = "error"
        elif "warning:" in line.lower() or "warning " in line.lower():
            severity = "warning"

        if severity:
            msg = CompilationMessage(severity=severity, message=line, location=None)
            if severity == "error":
                errors.append(msg)
            else:
                warnings.append(msg)

    return errors, warnings


def compile_typescript(request: CompileRequest) -> CompileResponse:
    """Compile TypeScript smart contract to TEAL using puya-ts."""
    start_time = time.perf_counter()
    version = request.puya_version or DEFAULT_VERSION

    try:
        ts_command = get_ts_command(version)
    except ValueError as e:
        return CompileResponse(
            success=False,
            contracts=[],
            errors=[CompilationMessage(severity="error", message=str(e), location=None)],
            warnings=[],
            metrics=CompilationMetrics(compilation_time_seconds=0),
        )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmppath = Path(tmpdir)
        out_dir = tmppath / "out"

        # Symlink node_modules so the TS compiler can resolve
        # @algorandfoundation/algorand-typescript types
        node_modules_src = get_ts_node_modules(version)
        if node_modules_src and node_modules_src.exists():
            os.symlink(node_modules_src, tmppath / "node_modules")

        # Write input .algo.ts files
        source_paths = []
        for file in request.files:
            file_path = tmppath / file.path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(file.content)
            source_paths.append(str(file_path))

        # Build CLI command
        cmd = [
            *ts_command,
            *source_paths,
            "--out-dir", str(out_dir),
            "--output-teal",
        ]

        # ARC-56 output
        if request.options.output_arc56:
            cmd.append("--output-arc56")

        # Optimization and debug levels
        cmd.extend(["--optimization-level", str(request.options.optimization_level)])
        cmd.extend(["--debug-level", str(request.options.debug_level)])

        # Pipeline capture flags
        if request.options.capture_pipeline:
            cmd.extend([
                "--output-awst",
                "--output-ssa-ir",
                "--output-optimization-ir",
                "--output-destructured-ir",
                "--output-memory-ir",
            ])

        # Run puya-ts subprocess
        env = {**os.environ, "NO_COLOR": "1"}
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return CompileResponse(
                success=False,
                contracts=[],
                errors=[CompilationMessage(
                    severity="error",
                    message="TypeScript compilation timed out after 120 seconds",
                    location=None,
                )],
                warnings=[],
                metrics=CompilationMetrics(
                    compilation_time_seconds=round(time.perf_counter() - start_time, 3)
                ),
            )
        except FileNotFoundError:
            return CompileResponse(
                success=False,
                contracts=[],
                errors=[CompilationMessage(
                    severity="error",
                    message="puya-ts compiler not found. Ensure Node.js and @algorandfoundation/puya-ts are installed.",
                    location=None,
                )],
                warnings=[],
                metrics=CompilationMetrics(
                    compilation_time_seconds=round(time.perf_counter() - start_time, 3)
                ),
            )

        # Parse errors/warnings from output
        combined_output = (result.stdout or "") + "\n" + (result.stderr or "")
        errors, warnings = _parse_ts_output(combined_output)

        # If non-zero exit and no errors were parsed, add a generic error
        if result.returncode != 0 and not errors:
            error_detail = result.stderr.strip() or result.stdout.strip() or "Unknown error"
            errors.append(CompilationMessage(
                severity="error",
                message=f"puya-ts compilation failed (exit code {result.returncode}): {error_detail}",
                location=None,
            ))

        # Collect compiled contracts from output directory
        contracts: list[ResponseContract] = []
        contract_names = _find_contracts_in_output(out_dir)

        for name in contract_names:
            approval_teal_path = out_dir / f"{name}.approval.teal"
            clear_teal_path = out_dir / f"{name}.clear.teal"

            approval_teal = approval_teal_path.read_text() if approval_teal_path.exists() else ""
            clear_teal = clear_teal_path.read_text() if clear_teal_path.exists() else ""

            # Read ARC-56 spec if available
            arc56_spec = None
            if request.options.output_arc56:
                arc56_path = out_dir / f"{name}.arc56.json"
                if arc56_path.exists():
                    arc56_spec = json.loads(arc56_path.read_text())

            contracts.append(ResponseContract(
                name=name,
                approval_program=make_program_output(approval_teal),
                clear_program=make_program_output(clear_teal),
                arc56_spec=arc56_spec,
            ))

        # Collect pipeline stages if requested
        pipeline: list[ContractPipeline] | None = None
        if request.options.capture_pipeline and contracts:
            awst_content = _collect_awst_for_ts(out_dir)
            pipeline = [
                build_contract_pipeline(out_dir, contract.name, awst_content)
                for contract in contracts
            ]

        # Detect puya-ts version from output
        puya_ts_version = None
        version_match = re.search(r"puya-ts v?(\d+\.\d+\.\d+)", combined_output)
        if version_match:
            puya_ts_version = f"puya-ts v{version_match.group(1)}"

    compilation_time = time.perf_counter() - start_time

    return CompileResponse(
        success=len(errors) == 0,
        contracts=contracts,
        errors=errors,
        warnings=warnings,
        metrics=CompilationMetrics(compilation_time_seconds=round(compilation_time, 3)),
        puya_version=puya_ts_version,
        pipeline=pipeline,
    )