from fastapi import APIRouter, status

from app.modules.generation.dependencies import GenerationServiceDep
from app.modules.generation.models import Generation
from app.modules.generation.schemas import GenerationRequest, GenerationResponse

router = APIRouter(prefix="/generations", tags=["generation"])


@router.post("", response_model=GenerationResponse, status_code=status.HTTP_201_CREATED)
def create_generation(request: GenerationRequest, service: GenerationServiceDep) -> Generation:
    return service.create(request)


@router.get("/{generation_id}", response_model=GenerationResponse)
def get_generation(generation_id: str, service: GenerationServiceDep) -> Generation:
    return service.get(generation_id)
