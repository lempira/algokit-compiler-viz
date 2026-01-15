from fastapi import APIRouter

from ..models.requests import CompileRequest
from ..models.responses import CompileResponse, HealthResponse, VersionsResponse
from ..services.compiler import compile_contract
from ..services.version_manager import get_available_versions, DEFAULT_VERSION
from importlib.metadata import version

router = APIRouter(prefix="/api/v1")


@router.post("/compile", response_model=CompileResponse)
async def compile(request: CompileRequest) -> CompileResponse:
    """Compile Python smart contract to TEAL."""
    return compile_contract(request)


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        puya_version=version("puyapy"),
        api_version="0.1.0",
        available_versions=get_available_versions(),
    )


@router.get("/versions", response_model=VersionsResponse)
async def versions() -> VersionsResponse:
    """List available Puya compiler versions."""

    return VersionsResponse(
        versions=get_available_versions(),
        default=DEFAULT_VERSION,
        latest_version=f"v{version('puyapy')}",
    )