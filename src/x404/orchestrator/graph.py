from langgraph.graph import END, START, StateGraph

from x404.orchestrator import nodes
from x404.orchestrator.state import TaskState


def build_graph():
    graph = StateGraph(TaskState)

    graph.add_node("discover", nodes.discover_node)
    graph.add_node("negotiate", nodes.negotiate_node)
    graph.add_node("procure", nodes.procure_node)
    graph.add_node("execute", nodes.execute_node)
    graph.add_node("verify", nodes.verify_node)
    graph.add_node("settle", nodes.settle_node)
    graph.add_node("fail", nodes.fail_node)

    graph.add_edge(START, "discover")
    graph.add_edge("discover", "negotiate")
    graph.add_edge("negotiate", "procure")
    graph.add_edge("procure", "execute")
    graph.add_edge("execute", "verify")
    graph.add_edge("verify", "settle")
    graph.add_edge("settle", END)

    return graph.compile()


orchestrator = build_graph()
