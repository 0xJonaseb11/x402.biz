"""Optional live testnet E2E runner."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import httpx

from x402_biz.config import get_settings
from x402_biz.e2e.lifecycle import assert_success_lifecycle, missing_lifecycle_events
from x402_biz.e2e.receipt import save_task_receipt
from x402_biz.networks import BASE_SEPOLIA, DEFAULT_TESTNET_NETWORKS, resolve_networks


def poll_task(base_url: str, task_id: str, timeout_sec: float = 120.0) -> dict:
    deadline = time.monotonic() + timeout_sec
    with httpx.Client(base_url=base_url, timeout=30.0) as client:
        while time.monotonic() < deadline:
            response = client.get(f"/v1/tasks/{task_id}")
            response.raise_for_status()
            body = response.json()
            if body["status"] in ("completed", "failed"):
                return body
            time.sleep(1.0)
    raise TimeoutError(f"task {task_id} did not finish within {timeout_sec}s")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a live E2E task against the gateway")
    parser.add_argument("--base-url", default=f"http://127.0.0.1:{get_settings().app_port}")
    parser.add_argument("--intent", default="research solana defi trends")
    parser.add_argument("--budget", default="5")
    parser.add_argument(
        "--network",
        action="append",
        dest="networks",
        metavar="CAIP2",
        help=(
            "Preferred payment network (repeatable). "
            "Default: Base Sepolia + Solana Devnet. Aliases: base-sepolia, solana-devnet"
        ),
    )
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument(
        "--receipt-dir",
        default="receipts",
        help="Directory for JSON payment receipts on success (default: receipts/)",
    )
    parser.add_argument(
        "--no-receipt",
        action="store_true",
        help="Skip writing a receipt file after successful completion",
    )
    args = parser.parse_args()

    preferred_networks = (
        resolve_networks(args.networks) if args.networks else list(DEFAULT_TESTNET_NETWORKS)
    )

    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        print("error: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY required", file=sys.stderr)
        return 2
    needs_evm = BASE_SEPOLIA in preferred_networks
    needs_svm = any(n.startswith("solana:") for n in preferred_networks)
    if needs_evm and not settings.evm_private_key:
        print("error: EVM_PRIVATE_KEY required for Base Sepolia payments", file=sys.stderr)
        return 2
    if needs_svm and not settings.svm_private_key:
        print("error: SVM_PRIVATE_KEY required for Solana Devnet payments", file=sys.stderr)
        return 2
    if not needs_evm and not needs_svm:
        print("error: no supported networks in --network list", file=sys.stderr)
        return 2

    print("networks:", ", ".join(preferred_networks))

    with httpx.Client(base_url=args.base_url, timeout=30.0) as client:
        created = client.post(
            "/v1/tasks",
            json={
                "intent": args.intent,
                "budget_usdc": args.budget,
                "preferred_networks": preferred_networks,
            },
        )
        created.raise_for_status()
        task = created.json()

    task_id = task["id"]
    print(f"task created: {task_id}")

    result = poll_task(args.base_url, task_id, timeout_sec=args.timeout)
    print(f"task status: {result['status']}")
    if result.get("error"):
        print(f"error: {result['error']}")

    with httpx.Client(base_url=args.base_url, timeout=30.0) as client:
        events = client.get(f"/v1/tasks/{task_id}/events")
        events.raise_for_status()
        event_rows = events.json()
        types = [e["event_type"] for e in event_rows]
        print("events:", ", ".join(types))

    if result["status"] == "completed":
        try:
            assert_success_lifecycle(set(types))
            print("lifecycle: ok")
        except AssertionError as exc:
            missing = missing_lifecycle_events(set(types))
            print(f"lifecycle: missing {', '.join(missing)}", file=sys.stderr)
            print(str(exc), file=sys.stderr)
            return 1

        if not args.no_receipt:
            receipt_path = save_task_receipt(result, Path(args.receipt_dir))
            tx = (result.get("payment_receipt") or {}).get("tx_signature")
            print(f"receipt saved: {receipt_path}")
            if tx:
                print(f"tx hash: {tx}")

    return 0 if result["status"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
