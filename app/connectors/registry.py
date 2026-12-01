from app.connectors.demo import DemoConnector

def available_connectors():
    # Live providers are intentionally absent until API access, scopes and terms are verified.
    return {"demo": DemoConnector()}
