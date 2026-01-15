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


class CompileRequest(BaseModel):
    files: list[FileInput]
    options: CompileOptions = Field(default_factory=CompileOptions)