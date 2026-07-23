from adaptive_apex.connectors.base import BaseConnector


class RevolutXAdapter(BaseConnector):
    name = "revolut"

    def get_capabilities(self):
        return {
            "market_data": False,
            "execution": False
        }

    def get_market_event(self, symbol: str):
        raise NotImplementedError("Revolut market data not implemented yet")