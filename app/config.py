from pydantic import SecretStr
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
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
