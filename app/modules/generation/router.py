from fastapi import APIRouter, status

from app.modules.generation.dependencies import GenerationServiceDep
from app.modules.generation.models import Generation
from app.modules.generation.schemas import GenerationRequest, GenerationResponse

router = APIRouter(prefix="/generations", tags=["generation"])


@router.post("", response_model=GenerationResponse, status_code=status.HTTP_201_CREATED)
def create_generation(request: GenerationRequest, service: GenerationServiceDep) -> Generation:
    return service.create(request)
