from abc import ABC, abstractmethod

class BaseConnector(ABC):
    name = "base"

    def __init__(self, config=None):
        self.config = config or {}

    @abstractmethod
    def get_market_event(self, symbol: str):
        pass

    def place_order(self, intent: dict):
        raise NotImplementedError("Order execution not supported for this connector")

    def get_capabilities(self):
        return {
            "market_data": False,
            "execution": False,
            "sentiment": False
        }