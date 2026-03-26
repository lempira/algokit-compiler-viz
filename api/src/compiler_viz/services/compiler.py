import tempfile
import time
import json
import traceback
from importlib.metadata import version as get_package_version
from pathlib import Path

from puya.compile import awst_to_teal
from puya.log import logging_context, LogLevel
from puya.compilation_artifacts import CompiledContract
from puya.utils import pushd
from puyapy.awst_build.main import transform_ast
from puyapy.compile import output_awst
from puyapy.parse import parse_python
from puyapy.options import PuyaPyOptions

from ..models.requests import CompileRequest
from ..models.responses import (
    CompileResponse,
    CompiledContract as ResponseContract,
    CompilationMessage,
    CompilationMetrics,
    ContractPipeline,
    PipelineStage,
    ProgramOutput,
    ProgramStats,
    SourceLocation,
    StageMetrics,
)
from .version_manager import compile_with_version, DEFAULT_VERSION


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
    ("508.lowered.teal", "508.lowered", "Lowered TEAL", "teal", 50),
    ("509.peephole.teal", "509.peephole", "Peephole Opt", "teal", 51),
    ("510.block.teal", "510.block", "Block Opt", "teal", 52),
]


def _get_puya_version() -> str:
    """Get the current Puya version string."""
    return f"v{get_package_version('puyapy')}"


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


def _count_ops(teal: str) -> int:
    """Count TEAL operations (excluding comments, labels, pragmas)."""
    ops = 0
    for line in _strip_comments(teal).splitlines():
        line = line.strip()
        if not line or line.endswith(":") or line.startswith("#"):
            continue
        ops += 1
    return ops


def _make_program_output(teal_src: str) -> ProgramOutput:
    """Create ProgramOutput from TEAL source."""
    teal_bytes = teal_src.encode("utf-8")
    stripped = _strip_comments(teal_src)
    return ProgramOutput(
        teal=teal_src,
        stats=ProgramStats(
            size_bytes=len(teal_bytes),
            size_bytes_no_comments=len(stripped.encode("utf-8")),
            op_count=_count_ops(teal_src),
        ),
    )


def _compute_stage_metrics(content: str) -> StageMetrics:
    """Compute metrics for an IR stage."""
    lines = content.splitlines()
    line_count = len(lines)
    size_bytes = len(content.encode("utf-8"))

    # Count blocks (lines ending with ":")
    block_count = sum(1 for line in lines if line.strip().endswith(":") and "block@" in line)

    # Count operations (non-empty, non-comment lines that aren't labels)
    op_count = 0
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("//") or stripped.endswith(":"):
            continue
        op_count += 1

    return StageMetrics(
        line_count=line_count,
        block_count=block_count if block_count > 0 else None,
        op_count=op_count if op_count > 0 else None,
        size_bytes=size_bytes,
    )


def _collect_pipeline_stages(
    out_dir: Path, contract_name: str, program_type: str
) -> list[PipelineStage]:
    """Collect all pipeline stages for a program from the output directory."""
    stages: list[PipelineStage] = []
    ir_dir = out_dir / f"{contract_name}.ir"

    if not ir_dir.exists():
        return stages

    # Look for IR files matching our stage definitions
    for suffix, stage_id, name, category, sequence in STAGE_DEFINITIONS:
        ir_file = ir_dir / f"{contract_name}.{program_type}.{suffix}"
        if ir_file.exists():
            content = ir_file.read_text()
            stages.append(
                PipelineStage(
                    id=stage_id,
                    name=name,
                    category=category,
                    sequence=sequence,
                    content=content,
                    metrics=_compute_stage_metrics(content),
                )
            )

    # Add TEAL as the final stage
    teal_file = out_dir / f"{contract_name}.{program_type}.teal"
    if teal_file.exists():
        content = teal_file.read_text()
        stages.append(
            PipelineStage(
                id="teal",
                name="Final TEAL",
                category="teal",
                sequence=100,
                content=content,
                metrics=_compute_stage_metrics(content),
            )
        )

    # Sort by sequence
    stages.sort(key=lambda s: s.sequence)
    return stages


def _collect_awst(out_dir: Path) -> str | None:
    """Collect AWST output if available."""
    awst_file = out_dir / "module.awst"
    if awst_file.exists():
        return awst_file.read_text()
    return None


def _build_contract_pipeline(
    out_dir: Path, contract_name: str, awst_content: str | None
) -> ContractPipeline:
    """Build pipeline for a contract."""
    approval_stages = _collect_pipeline_stages(out_dir, contract_name, "approval")
    clear_stages = _collect_pipeline_stages(out_dir, contract_name, "clear")

    # Add AWST as the first stage for both programs if available
    if awst_content:
        awst_stage = PipelineStage(
            id="awst",
            name="AWST",
            category="awst",
            sequence=-1,
            content=awst_content,
            metrics=_compute_stage_metrics(awst_content),
        )
        # Insert at beginning
        approval_stages.insert(0, awst_stage)
        clear_stages.insert(0, awst_stage)

    return ContractPipeline(
        name=contract_name,
        approval_stages=approval_stages,
        clear_stages=clear_stages,
    )


def compile_contract(request: CompileRequest) -> CompileResponse:
    """Compile Python smart contract to TEAL."""
    version = request.puya_version or DEFAULT_VERSION

    # For non-latest versions, delegate to subprocess compilation
    if version != DEFAULT_VERSION:
        result = compile_with_version(
            version=version,
            files=[{"path": f.path, "content": f.content} for f in request.files],
            options=request.options.model_dump(),
        )
        if result is not None:
            return CompileResponse(**result, puya_version=version)

    # In-process compilation for latest version
    start_time = time.perf_counter()
    errors: list[CompilationMessage] = []
    warnings: list[CompilationMessage] = []
    contracts: list[ResponseContract] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        tmppath = Path(tmpdir)

        # Create package structure to avoid "cannot determine package root" warning
        src_dir = tmppath / "src"
        src_dir.mkdir()
        (src_dir / "__init__.py").touch()

        # Write input files inside the package
        source_paths = []
        for file in request.files:
            file_path = src_dir / file.path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(file.content)
            source_paths.append(file_path)

        # Enable pipeline output flags if capture_pipeline is requested
        capture_pipeline = request.options.capture_pipeline
        options = PuyaPyOptions(
            paths=source_paths,
            out_dir=tmppath / "out",
            optimization_level=request.options.optimization_level,
            debug_level=request.options.debug_level,
            output_teal=True,
            output_arc56=request.options.output_arc56,
            output_source_map=request.options.output_source_map,
            # Pipeline capture options
            output_awst=capture_pipeline,
            output_ssa_ir=capture_pipeline,
            output_optimization_ir=capture_pipeline,
            output_destructured_ir=capture_pipeline,
            output_memory_ir=capture_pipeline,
            output_teal_intermediates=capture_pipeline,
        )

        with pushd(tmppath), logging_context() as log_ctx:
            try:
                # Parse and transform
                # Use "current" to use the running interpreter's paths (server's venv)
                parse_result = parse_python(source_paths, package_search_paths="current")
                awst, compilation_targets = transform_ast(parse_result, options)

                # Write AWST if pipeline capture is enabled
                if capture_pipeline:
                    output_awst(awst, options.out_dir)

                # Compile
                compilation_set = {
                    tid: tmppath / "out" for tid in compilation_targets
                }
                artifacts = awst_to_teal(
                    log_ctx,
                    options,
                    compilation_set,
                    parse_result.sources_by_path,
                    awst,
                    write=request.options.output_arc56 or capture_pipeline,  # Write if we need ARC56 or pipeline
                )

                # Process artifacts
                for artifact in artifacts:
                    if isinstance(artifact, CompiledContract):
                        arc56_spec = None
                        if request.options.output_arc56:
                            arc56_path = tmppath / "out" / f"{artifact.metadata.name}.arc56.json"
                            if arc56_path.exists():
                                arc56_spec = json.loads(arc56_path.read_text())

                        contracts.append(
                            ResponseContract(
                                name=artifact.metadata.name,
                                approval_program=_make_program_output(
                                    artifact.approval_program.teal_src
                                ),
                                clear_program=_make_program_output(
                                    artifact.clear_program.teal_src
                                ),
                                arc56_spec=arc56_spec,
                            )
                        )

            except SystemExit:
                # Puya raises SystemExit on errors - capture from logs
                pass

            except Exception as e:
                error_msg = f"{type(e).__name__}: {e}" if str(e) else type(e).__name__
                tb_str = traceback.format_exc()
                errors.append(
                    CompilationMessage(
                        severity="error",
                        message=error_msg,
                        location=None,
                        traceback=tb_str,
                    )
                )

            # Capture logs (always, even after exceptions)
            for log in log_ctx.logs:
                loc = None
                if log.location:
                    loc = SourceLocation(
                        file=str(log.location.file),
                        line=log.location.line,
                        column=log.location.column,
                    )
                msg = CompilationMessage(
                    severity="error" if log.level >= LogLevel.error else "warning" if log.level >= LogLevel.warning else "info",
                    message=log.message,
                    location=loc,
                )
                if log.level >= LogLevel.error:
                    errors.append(msg)
                elif log.level >= LogLevel.warning:
                    warnings.append(msg)

        # Collect pipeline stages if requested (must be done before temp dir is deleted)
        pipeline: list[ContractPipeline] | None = None
        if capture_pipeline and contracts:
            out_dir = tmppath / "out"
            awst_content = _collect_awst(out_dir)
            pipeline = [
                _build_contract_pipeline(out_dir, contract.name, awst_content)
                for contract in contracts
            ]

    compilation_time = time.perf_counter() - start_time

    return CompileResponse(
        success=len(errors) == 0,
        contracts=contracts,
        errors=errors,
        warnings=warnings,
        metrics=CompilationMetrics(compilation_time_seconds=round(compilation_time, 3)),
        puya_version=_get_puya_version(),
        pipeline=pipeline,
    )