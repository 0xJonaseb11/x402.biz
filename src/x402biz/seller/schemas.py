RESEARCH_OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["summary", "query"],
    "properties": {
        "summary": {"type": "string"},
        "query": {"type": "string"},
        "sources": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
}

RESEARCH_OUTPUT_EXAMPLE = {
    "summary": "Brief research summary for the query.",
    "query": "ethereum etf flows",
    "sources": [],
}
