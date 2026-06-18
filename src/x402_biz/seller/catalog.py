from typing import Any

from x402.extensions.bazaar import OutputConfig, declare_discovery_extension

from x402_biz.seller.schemas import RESEARCH_OUTPUT_EXAMPLE, RESEARCH_OUTPUT_SCHEMA


def build_research_bazaar_extension() -> dict[str, Any]:
    extension = declare_discovery_extension(
        input={"query": "ethereum etf flows"},
        input_schema={
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
        output=OutputConfig(
            example=RESEARCH_OUTPUT_EXAMPLE,
            schema=RESEARCH_OUTPUT_SCHEMA,
        ),
    )
    bazaar = extension["bazaar"]
    bazaar["info"]["input"]["method"] = "GET"
    return extension
