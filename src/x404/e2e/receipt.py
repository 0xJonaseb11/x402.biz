"""Build and persist machine-readable payment receipts for live E2E runs."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

EXPLORER_TX_URL: dict[str, str] = {
    "eip155:84532": "https://sepolia.basescan.org/tx/{tx_hash}",
    "eip155:8453": "https://basescan.org/tx/{tx_hash}",
    "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64": "https://explorer.solana.com/tx/{tx_hash}?cluster=devnet",
}


def explorer_url(network: str, tx_hash: str | None) -> str | None:
    if not tx_hash:
        return None
    template = EXPLORER_TX_URL.get(network)
    if not template:
        return None
    return template.format(tx_hash=tx_hash)


def build_task_receipt(task: dict[str, Any]) -> dict[str, Any]:
    payment = task.get("payment_receipt") or {}
    quote = task.get("quote") or {}
    provider = task.get("selected_provider") or {}
    settlement = payment.get("settlement") or {}

    network = payment.get("network") or quote.get("network") or provider.get("network") or ""
    tx_hash = payment.get("tx_signature") or settlement.get("transaction") or settlement.get("tx")

    return {
        "task_id": task.get("id"),
        "status": task.get("status"),
        "intent": task.get("intent"),
        "completed_at": datetime.now(UTC).isoformat(),
        "network": network,
        "amount_usdc": payment.get("amount_usdc") or quote.get("price_usdc"),
        "scheme": payment.get("scheme") or quote.get("scheme"),
        "tx_hash": tx_hash,
        "payer": settlement.get("payer"),
        "provider_url": provider.get("url") or quote.get("url") or payment.get("url"),
        "provider": provider.get("provider") or quote.get("provider"),
        "explorer_url": explorer_url(network, tx_hash),
        "payment_success": payment.get("success"),
        "output_artifact_uri": task.get("output_artifact_uri"),
        "verification_passed": (task.get("verification_report") or {}).get("passed"),
        "payment_receipt": payment,
        "quote": quote,
        "verification_report": task.get("verification_report"),
    }


def receipt_filename(task_id: str, network: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", network).strip("-") or "unknown"
    return f"{task_id}-{slug}-receipt.json"


def save_task_receipt(task: dict[str, Any], directory: Path) -> Path:
    receipt = build_task_receipt(task)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / receipt_filename(
        str(task.get("id") or "task"),
        str(receipt.get("network") or ""),
    )
    path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
