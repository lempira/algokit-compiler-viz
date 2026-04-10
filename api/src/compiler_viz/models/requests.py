from pydantic import BaseModel, Field
from typing import Literal


class FileInput(BaseModel):
    path: str = Field(description="Virtual file path")
    content: str = Field(description="File content")


class CompileOptions(BaseModel):
    optimization_level: Literal[0, 1, 2] = 1
    debug_level: Literal[0, 1, 2] = 1
    output_arc56: bool = True
    output_source_map: bool = False
    capture_pipeline: bool = Field(
        default=False,
        description="Capture intermediate compilation stages (AWST, SSA IR, MIR)",
    )


class CompileRequest(BaseModel):
    files: list[FileInput]
    options: CompileOptions = Field(default_factory=CompileOptions)
    language: Literal["python", "typescript"] = Field(
        default="python",
        description="Source language: 'python' for Puya or 'typescript' for PuyaTs.",
    )
    puya_version: str | None = Field(
        default=None,
        description="Compiler version to use (e.g., 'v5.6.0' for Python, '1.1.0' for TypeScript). Defaults to 'latest'.",
    )