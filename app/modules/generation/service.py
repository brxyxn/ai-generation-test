from app.modules.generation.providers import AIProvider
from app.modules.generation.schemas import GenerationRequest, GenerationResponse


class GenerationService:
    def __init__(self, provider: AIProvider) -> None:
        self._provider = provider

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        text = await self._provider.generate(request.prompt, request.max_words)
        return GenerationResponse(text=text, provider=self._provider.name)
