from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class ExecutionManifest:
    task_id: str
    intent: str
    provider_url: str
    network: str
    price_usdc: str
    content_hash: str
    output_bytes: int
    executed_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "intent": self.intent,
            "provider_url": self.provider_url,
            "network": self.network,
            "price_usdc": self.price_usdc,
            "content_hash": self.content_hash,
            "output_bytes": self.output_bytes,
            "executed_at": self.executed_at,
        }


def build_manifest(
    *,
    task_id: str,
    intent: str,
    provider_url: str,
    network: str,
    price_usdc: str,
    content_hash: str,
    output_bytes: int,
) -> ExecutionManifest:
    return ExecutionManifest(
        task_id=task_id,
        intent=intent,
        provider_url=provider_url,
        network=network,
        price_usdc=price_usdc,
        content_hash=content_hash,
        output_bytes=output_bytes,
        executed_at=datetime.now(UTC).isoformat(),
    )
