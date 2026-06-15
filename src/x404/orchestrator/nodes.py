from typing import Any

from x404.orchestrator.state import TaskState


def discover_node(state: TaskState) -> dict[str, Any]:
    return {"status": "negotiating", "candidates": []}


def negotiate_node(state: TaskState) -> dict[str, Any]:
    return {"status": "procuring"}


def procure_node(state: TaskState) -> dict[str, Any]:
    return {"status": "executing"}


def execute_node(state: TaskState) -> dict[str, Any]:
    return {"status": "verifying"}


def verify_node(state: TaskState) -> dict[str, Any]:
    return {"status": "settling", "verification_report": {"passed": True, "checks": []}}


def settle_node(state: TaskState) -> dict[str, Any]:
    return {"status": "completed"}


def fail_node(state: TaskState) -> dict[str, Any]:
    return {"status": "failed", "error": state.get("error") or "orchestrator failure"}
