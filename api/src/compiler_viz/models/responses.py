from pydantic import BaseModel
from typing import Any, Literal


class SourceLocation(BaseModel):
    file: str
    line: int
    column: int | None = None
    end_line: int | None = None
    end_column: int | None = None


class CompilationMessage(BaseModel):
    severity: Literal["error", "warning", "info"]
    message: str
    location: SourceLocation | None = None
    traceback: str | None = None


class ProgramStats(BaseModel):
    size_bytes: int
    size_bytes_no_comments: int
    op_count: int


class ProgramOutput(BaseModel):
    teal: str
    stats: ProgramStats


class CompiledContract(BaseModel):
    name: str
    approval_program: ProgramOutput
    clear_program: ProgramOutput
    arc56_spec: dict[str, Any] | None = None


class CompilationMetrics(BaseModel):
    compilation_time_seconds: float


class StageMetrics(BaseModel):
    """Metrics for a compilation stage."""

    line_count: int
    block_count: int | None = None
    op_count: int | None = None
    size_bytes: int


class PipelineStage(BaseModel):
    """A single stage in the compilation pipeline."""

    id: str  # e.g., "000.ssa", "400.destructured", "teal"
    name: str  # Human-readable name
    category: Literal["awst", "ssa", "ssa_opt", "array", "slot", "destructured", "mir", "teal"]
    sequence: int  # Order in pipeline
    content: str  # Full stage content
    metrics: StageMetrics


class ContractPipeline(BaseModel):
    """Pipeline stages for a single contract."""

    name: str
    approval_stages: list[PipelineStage]
    clear_stages: list[PipelineStage]


class CompileResponse(BaseModel):
    success: bool
    contracts: list[CompiledContract]
    errors: list[CompilationMessage]
    warnings: list[CompilationMessage]
    metrics: CompilationMetrics
    puya_version: str | None = None
    pipeline: list[ContractPipeline] | None = None


class HealthResponse(BaseModel):
    status: str
    puya_version: str
    api_version: str
    python_versions: list[str]
    typescript_versions: list[str]


class VersionMetadata(BaseModel):
    """Metadata about a compiler version's capabilities and targets."""
    targeted_puya_version: str | None = None
    supported_avm_versions: list[int] = []
    min_node_version: str | None = None


class VersionsResponse(BaseModel):
    python_versions: list[str]
    typescript_versions: list[str]
    default: str
    latest_python_version: str
    latest_typescript_version: str
    typescript_metadata: VersionMetadata | None = None