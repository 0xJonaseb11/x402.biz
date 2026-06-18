import json
from typing import Any


def check_output_present(output_body: str | None) -> tuple[bool, str | None]:
    if not output_body or not output_body.strip():
        return False, "output is empty"
    return True, None


def check_hash_integrity(output_body: str, expected_hash: str) -> tuple[bool, str | None]:
    from x402_biz.execution.hashing import content_hash

    actual = content_hash(output_body)
    if actual != expected_hash:
        return False, f"hash mismatch expected={expected_hash[:16]} actual={actual[:16]}"
    return True, None


def check_payment_proof(receipt: dict[str, Any] | None) -> tuple[bool, str | None]:
    if not receipt:
        return False, "payment receipt missing"
    if not receipt.get("success"):
        return False, "payment receipt not successful"
    if not receipt.get("tx_signature"):
        return False, "payment tx_signature missing"
    return True, None


def check_schema_conformance(
    output_body: str, schema: dict[str, Any] | None
) -> tuple[bool, str | None]:
    if not schema:
        return True, None

    required = schema.get("required") or []
    if not required:
        return True, None

    try:
        parsed = json.loads(output_body)
    except json.JSONDecodeError:
        return False, "output is not valid JSON for schema validation"

    if not isinstance(parsed, dict):
        return False, "output JSON must be an object"

    for key in required:
        if key not in parsed:
            return False, f"missing required field: {key}"

    return True, None
