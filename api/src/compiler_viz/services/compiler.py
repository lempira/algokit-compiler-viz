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
from puyapy.parse import parse_python
from puyapy.options import PuyaPyOptions

from ..models.requests import CompileRequest
from ..models.responses import (
    CompileResponse,
    CompiledContract as ResponseContract,
    CompilationMessage,
    CompilationMetrics,
    ProgramOutput,
    ProgramStats,
    SourceLocation,
)
from .version_manager import compile_with_version, DEFAULT_VERSION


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

        options = PuyaPyOptions(
            paths=source_paths,
            out_dir=tmppath / "out",
            optimization_level=request.options.optimization_level,
            debug_level=request.options.debug_level,
            output_teal=True,
            output_arc56=request.options.output_arc56,
            output_source_map=request.options.output_source_map,
        )

        with pushd(tmppath), logging_context() as log_ctx:
            try:
                # Parse and transform
                # Use "current" to use the running interpreter's paths (server's venv)
                parse_result = parse_python(source_paths, package_search_paths="current")
                awst, compilation_targets = transform_ast(parse_result, options)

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
                    write=request.options.output_arc56,  # Write if we need ARC56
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

    compilation_time = time.perf_counter() - start_time

    return CompileResponse(
        success=len(errors) == 0,
        contracts=contracts,
        errors=errors,
        warnings=warnings,
        metrics=CompilationMetrics(compilation_time_seconds=round(compilation_time, 3)),
        puya_version=_get_puya_version(),
    )