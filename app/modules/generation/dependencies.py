from typing import Annotated

from fastapi import Depends

from app.core.config import SettingsDep
from app.db.session import SessionDep
from app.modules.generation.providers import AIProvider, MockAIProvider
from app.modules.generation.service import GenerationService


def get_ai_provider(settings: SettingsDep) -> AIProvider:
    match settings.ai_provider:
        case "mock":
            return MockAIProvider()


def get_generation_service(
    provider: Annotated[AIProvider, Depends(get_ai_provider)], session: SessionDep
) -> GenerationService:
    return GenerationService(provider, session)


GenerationServiceDep = Annotated[GenerationService, Depends(get_generation_service)]
