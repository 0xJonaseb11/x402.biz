from decimal import Decimal
from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", ".ENV"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = Field(default=8000, validation_alias=AliasChoices("APP_PORT", "PORT"))
    log_level: str = "INFO"

    supabase_url: str = ""
    supabase_service_role_key: str = ""

    bazaar_search_url: str = (
        "https://api.cdp.coinbase.com/platform/v2/x402/discovery/search"
    )
    bazaar_resources_url: str = (
        "https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources"
    )
    bazaar_search_limit: int = 10
    bazaar_catalog_limit: int = 50
    discovery_registry_limit: int = 20

    evm_private_key: str = ""
    svm_private_key: str = ""
    x402_request_timeout: float = 60.0

    spend_level2_auto_approve: bool = True
    spend_daily_cap_usdc: Decimal = Decimal("1000")

    x402_facilitator_url: str = "https://x402.org/facilitator"
    x402_local_facilitator: bool = False
    evm_facilitator_private_key: str = ""
    base_sepolia_rpc_url: str = "https://base-sepolia-rpc.publicnode.com"
    x402_public_base_url: str = ""
    x402_seller_evm_pay_to: str = ""
    x402_seller_svm_pay_to: str = ""
    x402_seller_research_price: str = "$0.01"

    monitor_spend_alert_usdc: Decimal = Decimal("50")

    artifact_bucket: str = ""

    gateway_admin_api_keys: str = ""
    gateway_human_api_keys: str = ""
    gateway_agent_api_keys: str = ""
    cors_allow_origins: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
