from app.config import settings
from app.connectors.demo import DemoConnector
from app.connectors.godaddy import GoDaddyAuctionsConnector
from app.connectors.afternic import AfternicPortfolioConnector

def available_connectors():
    connectors = {"demo": DemoConnector()}
    if settings.godaddy_api_key:
        connectors["godaddy_auctions"] = GoDaddyAuctionsConnector(
            settings.godaddy_api_key.get_secret_value(), settings.godaddy_customer_id)
    if settings.afternic_api_key and settings.afternic_api_secret:
        connectors["afternic"] = AfternicPortfolioConnector(
            settings.afternic_api_key.get_secret_value(), settings.afternic_api_secret.get_secret_value())
    return connectors
