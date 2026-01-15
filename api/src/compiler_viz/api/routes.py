from fastapi import APIRouter

from ..models.requests import CompileRequest
from ..models.responses import CompileResponse, HealthResponse
from ..services.compiler import compile_contract

router = APIRouter(prefix="/api/v1")


@router.post("/compile", response_model=CompileResponse)
async def compile(request: CompileRequest) -> CompileResponse:
    """Compile Python smart contract to TEAL."""
    return compile_contract(request)


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Health check endpoint."""
    from importlib.metadata import version

    return HealthResponse(
        status="healthy",
        puya_version=version("puyapy"),
        api_version="0.1.0",
    )