"""Shared utilities for collecting compilation pipeline stages and TEAL metrics.

Used by both the Python (puya) and TypeScript (puya-ts) compiler services
to parse output directories into structured pipeline data.
"""

from pathlib import Path

from ..models.responses import (
    ContractPipeline,
    PipelineStage,
    ProgramOutput,
    ProgramStats,
    StageMetrics,
)

# Stage definitions for parsing IR files
# (pattern suffix, id, name, category, sequence)
STAGE_DEFINITIONS = [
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


def strip_comments(teal: str) -> str:
    """Strip comments from TEAL source."""
    lines = []
    for line in teal.splitlines():
        comment_idx = line.find("//")
        if comment_idx != -1:
            line = line[:comment_idx].rstrip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def count_ops(teal: str) -> int:
    """Count TEAL operations (excluding comments, labels, pragmas)."""
    ops = 0
    for line in strip_comments(teal).splitlines():
        line = line.strip()
        if not line or line.endswith(":") or line.startswith("#"):
            continue
        ops += 1
    return ops


def make_program_output(teal_src: str) -> ProgramOutput:
    """Create ProgramOutput from TEAL source."""
    teal_bytes = teal_src.encode("utf-8")
    stripped = strip_comments(teal_src)
    return ProgramOutput(
        teal=teal_src,
        stats=ProgramStats(
            size_bytes=len(teal_bytes),
            size_bytes_no_comments=len(stripped.encode("utf-8")),
            op_count=count_ops(teal_src),
        ),
    )


def compute_stage_metrics(content: str) -> StageMetrics:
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


def collect_pipeline_stages(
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
                    metrics=compute_stage_metrics(content),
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
                metrics=compute_stage_metrics(content),
            )
        )

    # Sort by sequence
    stages.sort(key=lambda s: s.sequence)
    return stages


def collect_awst(out_dir: Path) -> str | None:
    """Collect AWST output if available."""
    awst_file = out_dir / "module.awst"
    if awst_file.exists():
        return awst_file.read_text()
    return None


def build_contract_pipeline(
    out_dir: Path, contract_name: str, awst_content: str | None
) -> ContractPipeline:
    """Build pipeline for a contract."""
    approval_stages = collect_pipeline_stages(out_dir, contract_name, "approval")
    clear_stages = collect_pipeline_stages(out_dir, contract_name, "clear")

    # Add AWST as the first stage for both programs if available
    if awst_content:
        awst_stage = PipelineStage(
            id="awst",
            name="AWST",
            category="awst",
            sequence=-1,
            content=awst_content,
            metrics=compute_stage_metrics(awst_content),
        )
        # Insert at beginning
        approval_stages.insert(0, awst_stage)
        clear_stages.insert(0, awst_stage)

    return ContractPipeline(
        name=contract_name,
        approval_stages=approval_stages,
        clear_stages=clear_stages,
    )