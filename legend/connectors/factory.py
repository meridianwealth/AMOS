from adaptive_apex.execution.coinbase_paper import CoinbasePaperExecutor, CoinbasePaperExecConfig
from adaptive_apex.connectors.binance_adapter import BinanceAdapter
from adaptive_apex.connectors.yahoo_adapter import YahooAdapter
from adaptive_apex.connectors.revolut_x_adapter import RevolutXAdapter
from adaptive_apex.connectors.robinhood_adapter import RobinhoodAdapter
from adaptive_apex.connectors.x_adapter import XAdapter
from adaptive_apex.connectors.alphavantage_adapter import AlphaVantageAdapter
from adaptive_apex.connectors.fred_adapter import FredAdapter
from adaptive_apex.connectors.reddit_adapter import RedditAdapter
from adaptive_apex.connectors.kraken_adapter import KrakenAdapter
from adaptive_apex.connectors.x_adapter import XAdapter
from adaptive_apex.connectors.ibkr_adapter import IBKRAdapter




def build_connector(name: str, config=None):
    name = (name or "").lower()

    if name == "ibkr":
        return IBKRAdapter(config)
    if name == "coinbase":
        cfg = config or CoinbasePaperExecConfig()
        return CoinbasePaperExecutor(config or CoinbasePaperExecConfig())
    if name == "binance":
        return BinanceAdapter(config)
    
    if name == "alpha_vantage":
        return AlphaVantageAdapter(config)

    if name == "x":
        return XAdapter(config)
    
    if name == "yahoo":
        return YahooAdapter(config)

    if name == "revolut":
        return RevolutXAdapter(config)

    if name == "robinhood":
        return RobinhoodAdapter(config)

    if name == "x":
        return XAdapter(config)
    
    if name == "fred":
        return FredAdapter(config)
    
    if name == "reddit":
        return RedditAdapter(config)

    if name == "kraken":
        return KrakenAdapter(config)
    
    raise ValueError(f"Unknown connector: {name}")