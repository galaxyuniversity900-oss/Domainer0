from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "DOMAIN SENTINEL"
    database_url: str = "sqlite:///./domain_sentinel.db"
    paper_capital_usd: float = 5.0
    execution_mode: str = "paper"
    allow_live_trading: bool = False
    godaddy_api_key: SecretStr | None = None
    godaddy_customer_id: str = "MY"
    afternic_api_key: SecretStr | None = None
    afternic_api_secret: SecretStr | None = None
    sedo_partner_id: int | None = None
    sedo_sign_key: SecretStr | None = None
    local_llm_enabled: bool = False
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:3b-instruct"
    ollama_timeout_seconds: int = 45
    market_monitor_enabled: bool = False
    market_monitor_interval_seconds: int = 21600
    @field_validator("godaddy_api_key", "afternic_api_key", "afternic_api_secret", "sedo_sign_key", mode="before")
    @classmethod
    def empty_secrets_are_unset(cls, value):
        return None if value is None or (isinstance(value, str) and not value.strip()) else value

    @field_validator("sedo_partner_id", mode="before")
    @classmethod
    def empty_partner_id_is_unset(cls, value):
        return None if value is None or (isinstance(value, str) and not value.strip()) else value

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
