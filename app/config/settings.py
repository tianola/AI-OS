import structlog
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "dev"
    log_level: str = "INFO"

    # LLM gateway (OmniRoute, OpenAI-compatible; auto/* = smart routing)
    llm_base_url: str = "http://localhost:60000/v1"
    llm_api_key: str = ""
    llm_model: str = "auto/best-chat"
    llm_routed_model: str = "auto/best-reasoning"
    llm_timeout: float = 300.0
    llm_max_retries: int = 3

    # Databases
    database_url: str = "postgresql+psycopg://aios:aios-dev-password@localhost:5432/aios"
    redis_url: str = "redis://localhost:6379/0"

    # JWT Auth (user-level RBAC)
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expiry_hours: int = 24

    # Orchestration limits
    max_iterations: int = 10
    max_runtime_seconds: int = 3600
    max_tool_calls: int = 100
    max_tokens: int = 8000
    max_retries: int = 3
    max_cost_usd: float = 10.0
    autonomy_enabled: bool = False
    require_approval_for_sensitive_actions: bool = True

    # Scheduler
    scheduler_enabled: bool = False

    # API security (optional bearer token; empty = open in dev)
    api_key: str = ""

    # Agent filesystem sandbox root (defaults to repo ./workspaces)
    workspace_root: str = ""

    @property
    def llm_headers(self) -> dict:
        return {"Authorization": f"Bearer {self.llm_api_key}"}

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def log_format(self) -> dict:
        """Return appropriate log format based on environment."""
        if self.is_production:
            return {
                "format_key": "message",
                "processors": [
                    structlog.stdlib.filter_by_level,
                    structlog.stdlib.add_logger_name,
                    structlog.stdlib.add_log_level,
                    structlog.stdlib.PositionalArgumentsFormatter(),
                    structlog.processors.TimeStamper(fmt="iso"),
                    structlog.processors.JSONRenderer(),
                ],
            }
        return {
            "format_key": "message",
            "processors": [
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.dev.ColorfulConsoleRenderer(),
            ],
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
