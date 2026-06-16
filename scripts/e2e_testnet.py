"""Optional live testnet E2E runner."""

from __future__ import annotations

import argparse
import sys
import time

import httpx

from x404.config import get_settings
from x404.e2e.lifecycle import assert_success_lifecycle, missing_lifecycle_events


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
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args()

    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        print("error: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY required", file=sys.stderr)
        return 2
    if not settings.evm_private_key and not settings.svm_private_key:
        print(
            "error: set EVM_PRIVATE_KEY and/or SVM_PRIVATE_KEY for x402 payments",
            file=sys.stderr,
        )
        return 2

    with httpx.Client(base_url=args.base_url, timeout=30.0) as client:
        created = client.post(
            "/v1/tasks",
            json={"intent": args.intent, "budget_usdc": args.budget},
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

    return 0 if result["status"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
