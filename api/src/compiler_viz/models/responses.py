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


class CompileResponse(BaseModel):
    success: bool
    contracts: list[CompiledContract]
    errors: list[CompilationMessage]
    warnings: list[CompilationMessage]
    metrics: CompilationMetrics
    puya_version: str | None = None


class HealthResponse(BaseModel):
    status: str
    puya_version: str
    api_version: str
    available_versions: list[str]


class VersionsResponse(BaseModel):
    versions: list[str]
    default: str
    latest_version: str