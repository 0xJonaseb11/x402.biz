"""API key authentication and role-based access control for the gateway.

Auth is opt-in: when no API keys are configured the gateway runs open (dev mode)
so local E2E and tests work without credentials. Configure any of
`GATEWAY_ADMIN_API_KEYS`, `GATEWAY_HUMAN_API_KEYS`, or `GATEWAY_AGENT_API_KEYS`
(comma-separated) to enable enforcement.

Roles:
- admin  — full access to every route
- human  — dashboard operator: read + approve/reject spending
- agent  — autonomous actor: create tasks + read
"""

from dataclasses import dataclass
from enum import StrEnum

from fastapi import Header, HTTPException

from x402_biz.config import get_settings


class Role(StrEnum):
    ADMIN = "admin"
    HUMAN = "human"
    AGENT = "agent"


@dataclass(frozen=True)
class Principal:
    api_key: str | None
    role: Role


def _split_keys(raw: str) -> list[str]:
    return [k.strip() for k in raw.split(",") if k.strip()]


def load_api_keys() -> dict[str, Role]:
    settings = get_settings()
    mapping: dict[str, Role] = {}
    for raw, role in (
        (settings.gateway_agent_api_keys, Role.AGENT),
        (settings.gateway_human_api_keys, Role.HUMAN),
        (settings.gateway_admin_api_keys, Role.ADMIN),
    ):
        for key in _split_keys(raw):
            mapping[key] = role
    return mapping


def auth_enabled() -> bool:
    return bool(load_api_keys())


def require_roles(*allowed: Role):
    """FastAPI dependency factory enforcing that the caller holds an allowed role."""

    def dependency(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> Principal:
        if not auth_enabled():
            return Principal(api_key=None, role=Role.ADMIN)

        keys = load_api_keys()
        if not x_api_key or x_api_key not in keys:
            raise HTTPException(status_code=401, detail="invalid or missing API key")

        role = keys[x_api_key]
        if role is not Role.ADMIN and role not in allowed:
            raise HTTPException(status_code=403, detail="insufficient role for this operation")

        return Principal(api_key=x_api_key, role=role)

    return dependency
