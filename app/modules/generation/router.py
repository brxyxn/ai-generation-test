from fastapi import APIRouter

from app.modules.generation.dependencies import GenerationServiceDep
from app.modules.generation.schemas import GenerationRequest, GenerationResponse

router = APIRouter(prefix="/generations", tags=["generation"])


@router.post("", response_model=GenerationResponse)
async def create_generation(
    request: GenerationRequest, service: GenerationServiceDep
) -> GenerationResponse:
    return await service.generate(request)
