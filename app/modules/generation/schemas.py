from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class GenerationRequest(BaseModel):
    prompt: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
    ]
    max_tokens: int = Field(ge=1, le=1000, strict=True)


class GenerationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: Literal["completed", "failed"]
    prompt: str
    result: str | None
    max_tokens: int
