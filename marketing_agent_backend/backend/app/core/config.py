"""
Centralised, env-driven configuration.
Corresponds to the "Access notes" board (role/tier mapping) plus every
external system referenced across Dia.1 / Dia.2 / Dia.3.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- MS SQL ---
    db_driver: str = "ODBC Driver 18 for SQL Server"
    db_server: str = "localhost"
    db_name: str = "MarketingAgentDB"
    db_user: str = "sa_user"
    db_password: str = "change-me"
    db_trust_cert: str = "yes"

    # --- LLM ---
    anthropic_api_key: str = ""
    llm_model: str = "claude-sonnet-4-6"

    # --- Vector DB ---
    vector_db_path: str = "./vector_store"
    vector_collection: str = "policy_product_docs"

    # --- External chatbot / ticketing (tool 1e) ---
    external_bot_url: str = "https://external-ticketing.example.com/api/tickets"
    external_bot_api_key: str = "change-me"

    # --- Speech (stage 2b) ---
    stt_provider_url: str = "https://your-stt-provider/api/transcribe"
    tts_provider_url: str = "https://your-tts-provider/api/synthesize"

    # --- App ---
    app_env: str = "dev"
    log_level: str = "INFO"

    @property
    def sqlalchemy_database_uri(self) -> str:
        return (
            f"mssql+pyodbc://{self.db_user}:{self.db_password}"
            f"@{self.db_server}/{self.db_name}"
            f"?driver={self.db_driver.replace(' ', '+')}"
            f"&TrustServerCertificate={self.db_trust_cert}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


# --- Access notes board: Manager vs Employee(product-based) access ---
# employee_tier -> (role, scope)
#   role  : "manager" | "employee"
#   scope : "all" (manager sees org-wide) | "product" (employee limited to own prod_id)
TIER_ROLE_MAP: dict[str, dict[str, str]] = {
    "M1": {"role": "manager", "scope": "all"},
    "M2": {"role": "manager", "scope": "all"},
    "A1": {"role": "employee", "scope": "product"},
    "A2": {"role": "employee", "scope": "product"},
    "A3": {"role": "employee", "scope": "product"},
}


def resolve_access(employee_tier: str) -> dict[str, str]:
    """Fallback to most restrictive (employee/product) access if tier is unknown."""
    return TIER_ROLE_MAP.get(employee_tier, {"role": "employee", "scope": "product"})
