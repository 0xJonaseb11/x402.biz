from langgraph.graph import END, START, StateGraph

from x402_biz.orchestrator import nodes
from x402_biz.orchestrator.state import TaskState


def build_graph():
    graph = StateGraph(TaskState)

    graph.add_node("discover", nodes.discover_node)
    graph.add_node("negotiate", nodes.negotiate_node)
    graph.add_node("authorize", nodes.authorize_node)
    graph.add_node("procure", nodes.procure_node)
    graph.add_node("execute", nodes.execute_node)
    graph.add_node("verify", nodes.verify_node)
    graph.add_node("settle", nodes.settle_node)
    graph.add_node("reputation", nodes.reputation_node)
    graph.add_node("fail", nodes.fail_node)

    graph.add_edge(START, "discover")
    graph.add_conditional_edges("discover", nodes.route_after_discover, {
        "negotiate": "negotiate",
        "fail": "fail",
    })
    graph.add_conditional_edges("negotiate", nodes.route_after_negotiate, {
        "authorize": "authorize",
        "fail": "fail",
    })
    graph.add_conditional_edges("authorize", nodes.route_after_authorize, {
        "procure": "procure",
        "fail": "fail",
        "hold": END,
    })
    graph.add_conditional_edges("procure", nodes.route_after_procure, {
        "execute": "execute",
        "fail": "fail",
    })
    graph.add_edge("execute", "verify")
    graph.add_conditional_edges("verify", nodes.route_after_verify, {
        "settle": "settle",
        "fail": "fail",
    })
    graph.add_edge("settle", "reputation")
    graph.add_edge("reputation", END)
    graph.add_edge("fail", END)

    return graph.compile()


orchestrator = build_graph()
