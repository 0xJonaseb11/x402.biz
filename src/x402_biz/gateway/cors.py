"""CORS configuration for the gateway.

Explicit origins via `CORS_ALLOW_ORIGINS` (comma-separated). In development we
default to the common Vite dev-server ports so the local dashboard can call the
gateway without extra config.
"""

from x402_biz.config import get_settings

_DEV_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def cors_origins() -> list[str]:
    settings = get_settings()
    configured = [o.strip() for o in settings.cors_allow_origins.split(",") if o.strip()]
    if configured:
        return configured
    if settings.app_env == "development":
        return list(_DEV_ORIGINS)
    return []
