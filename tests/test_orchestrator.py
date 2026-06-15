from decimal import Decimal

from x404.orchestrator import nodes
from x404.orchestrator.graph import build_graph
from x404.orchestrator.state import TaskState
from x404.util.money import normalize_budget


def test_graph_reaches_completed():
    graph = build_graph()
    initial: TaskState = {
        "task_id": "00000000-0000-0000-0000-000000000001",
        "status": "discovering",
        "intent": "test",
        "budget_usdc": "1.0",
        "preferred_networks": [],
    }
    result = graph.invoke(initial)
    assert result["status"] == "completed"


def test_verify_node_sets_report():
    result = nodes.verify_node({})
    assert result["verification_report"]["passed"] is True


def test_normalize_budget():
    assert normalize_budget(Decimal("1.5")) == Decimal("1.500000")
