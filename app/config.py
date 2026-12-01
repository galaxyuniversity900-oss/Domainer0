from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "DOMAIN SENTINEL"
    database_url: str = "sqlite:///./domain_sentinel.db"
    paper_capital_usd: float = 5.0
    execution_mode: str = "paper"
    allow_live_trading: bool = False
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
