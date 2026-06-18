DEFAULT_RESEARCH_QUERY = "general research"


def run_research(query: str) -> dict[str, object]:
    cleaned = query.strip()
    if not cleaned:
        raise ValueError("query is required")

    return {
        "summary": f"Research summary for: {cleaned}",
        "query": cleaned,
        "sources": [],
    }
