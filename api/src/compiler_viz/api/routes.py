from fastapi import APIRouter

from ..models.requests import CompileRequest
from ..models.responses import CompileResponse, HealthResponse, VersionMetadata, VersionsResponse
from ..services.compiler import compile_contract
from ..services.version_manager import (
    get_available_versions,
    get_available_ts_versions,
    get_ts_version_string,
    get_ts_metadata,
    DEFAULT_VERSION,
)
from importlib.metadata import version

router = APIRouter(prefix="/api/v1")


@router.post("/compile", response_model=CompileResponse)
async def compile(request: CompileRequest) -> CompileResponse:
    """Compile smart contract to TEAL (Python or TypeScript)."""
    return compile_contract(request)


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        puya_version=version("puyapy"),
        api_version="0.1.0",
        python_versions=get_available_versions(),
        typescript_versions=get_available_ts_versions(),
    )


@router.get("/versions", response_model=VersionsResponse)
async def versions() -> VersionsResponse:
    """List available compiler versions for both Python and TypeScript."""
    ts_meta = get_ts_metadata()
    return VersionsResponse(
        python_versions=get_available_versions(),
        typescript_versions=get_available_ts_versions(),
        default=DEFAULT_VERSION,
        latest_python_version=f"v{version('puyapy')}",
        latest_typescript_version=get_ts_version_string(),
        typescript_metadata=VersionMetadata(**ts_meta) if ts_meta else None,
    )