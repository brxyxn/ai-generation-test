from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


class GenerationRequest(BaseModel):
    prompt: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
    ]
    max_words: int = Field(default=100, ge=1, le=1000)


class GenerationResponse(BaseModel):
    text: str
    provider: str
