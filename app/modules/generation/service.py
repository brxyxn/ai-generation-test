from uuid import uuid4

from sqlalchemy.orm import Session

from app.modules.generation.models import Generation
from app.modules.generation.providers import AIProvider
from app.modules.generation.schemas import GenerationRequest


class GenerationService:
    def __init__(self, provider: AIProvider, session: Session) -> None:
        self._provider = provider
        self._session = session

    def create(self, request: GenerationRequest) -> Generation:
        # Generate before using the session, so no database connection is held meanwhile.
        result = self._provider.generate(request.prompt, request.max_tokens)
        generation = Generation(
            id=f"gen_{uuid4().hex}",
            status="completed",
            prompt=request.prompt,
            result=result,
            max_tokens=request.max_tokens,
        )
        self._session.add(generation)
        self._session.commit()
        return generation
