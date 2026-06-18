from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PaidResourceResult:
    url: str
    status_code: int
    network: str
    scheme: str
    body: str
    success: bool
    tx_signature: str | None
    settlement: dict[str, Any] | None

    def to_receipt(self, amount_usdc: str) -> dict[str, Any]:
        return {
            "url": self.url,
            "status_code": self.status_code,
            "network": self.network,
            "scheme": self.scheme,
            "amount_usdc": amount_usdc,
            "success": self.success,
            "tx_signature": self.tx_signature,
            "settlement": self.settlement,
            "response_body": self.body[:8000],
        }
