from app.config import settings
from app.connectors.demo import DemoConnector
from app.connectors.godaddy import GoDaddyAuctionsConnector

def available_connectors():
    connectors = {"demo": DemoConnector()}
    if settings.godaddy_api_key:
        connectors["godaddy_auctions"] = GoDaddyAuctionsConnector(
            settings.godaddy_api_key.get_secret_value(), settings.godaddy_customer_id)
    return connectors
