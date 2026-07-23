from adaptive_apex.connectors.base import BaseConnector


class RobinhoodAdapter(BaseConnector):
    name = "robinhood"

    def get_capabilities(self):
        return {
            "market_data": False,
            "execution": False
        }

    def get_market_event(self, symbol: str):
        raise NotImplementedError("Robinhood API requires auth — not wired yet")