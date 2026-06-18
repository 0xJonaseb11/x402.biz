from typing import Any

from pydantic import BaseModel, Field


class ReputationRecord(BaseModel):
    provider: str
    score: float = Field(ge=0, le=100)
    sample_size: int = Field(ge=0)
    networks: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
