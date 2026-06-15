from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class ServiceCandidate(BaseModel):
    service: str
    provider: str
    url: str
    price_usdc: Decimal
    asset: str | None = None
    network: str
    scheme: str = "exact"
    reputation_score: float = Field(ge=0, le=100)
    description: str | None = None
    input_schema: dict[str, Any] | None = None
    output_schema: dict[str, Any] | None = None
    rank_score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        data = self.model_dump(mode="json")
        data["price_usdc"] = str(self.price_usdc)
        return data
