import logging
from uuid import uuid4

from sqlalchemy.orm import Session

from app.modules.generation.models import Generation
from app.modules.generation.providers import AIProvider, ProviderError
from app.modules.generation.schemas import GenerationRequest

logger = logging.getLogger(__name__)


class GenerationService:
    def __init__(self, provider: AIProvider, session: Session) -> None:
        self._provider = provider
        self._session = session

    def create(self, request: GenerationRequest) -> Generation:
        # Generate before using the session, so no database connection is held meanwhile.
        generation_id = f"gen_{uuid4().hex}"
        try:
            result = self._provider.generate(request.prompt, request.max_tokens)
            status = "completed"
        except ProviderError:
            logger.exception("Generation %s failed", generation_id)
            result = None
            status = "failed"

        generation = Generation(
            id=generation_id,
            status=status,
            prompt=request.prompt,
            result=result,
            max_tokens=request.max_tokens,
        )
        self._session.add(generation)
        self._session.commit()
        return generation
