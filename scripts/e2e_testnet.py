"""Optional live testnet E2E runner."""

from __future__ import annotations

import argparse
import sys
import time

import httpx

from x404.config import get_settings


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
    args = parser.parse_args()

    with httpx.Client(base_url=args.base_url, timeout=30.0) as client:
        created = client.post(
            "/v1/tasks",
            json={"intent": args.intent, "budget_usdc": args.budget},
        )
        created.raise_for_status()
        task = created.json()

    task_id = task["id"]
    print(f"task created: {task_id}")

    result = poll_task(args.base_url, task_id)
    print(f"task status: {result['status']}")
    if result.get("error"):
        print(f"error: {result['error']}")

    with httpx.Client(base_url=args.base_url, timeout=30.0) as client:
        events = client.get(f"/v1/tasks/{task_id}/events")
        events.raise_for_status()
        types = [e["event_type"] for e in events.json()]
        print("events:", ", ".join(types))

    return 0 if result["status"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
