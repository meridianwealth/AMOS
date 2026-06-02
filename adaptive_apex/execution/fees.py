from dataclasses import dataclass


@dataclass(frozen=True)
class FeeSchedule:
    venue: str
    maker_bps: float
    taker_bps: float


DEFAULT_FEE_SCHEDULES = {
    "coinbase": FeeSchedule(venue="coinbase", maker_bps=10.0, taker_bps=20.0),
    "binance": FeeSchedule(venue="binance", maker_bps=10.0, taker_bps=10.0),
# Measured 2026-05-31 against real Kraken spot fills (lowest volume tier):
    # taker fee = 40 bps/side. Maker = 25 bps/side per Kraken's published
    # lowest-tier schedule (not yet independently measured). Previous values
    # (16/26) understated taker by 14 bps/side and were never validated.
    "kraken": FeeSchedule(venue="kraken", maker_bps=25.0, taker_bps=40.0),
    "ibkr": FeeSchedule(venue="ibkr", maker_bps=5.0, taker_bps=5.0),
    "paper_default": FeeSchedule(venue="paper_default", maker_bps=10.0, taker_bps=10.0),
}


class FeeEngine:
    def __init__(self, schedules=None):
        self.schedules = schedules or DEFAULT_FEE_SCHEDULES

    def get_schedule(self, venue: str) -> FeeSchedule:
        return self.schedules.get((venue or "").lower(), self.schedules["paper_default"])

    def get_fee_bps(self, venue: str, liquidity_role: str = "maker_like") -> float:
        schedule = self.get_schedule(venue)
        if liquidity_role in {"taker", "taker_like"}:
            return float(schedule.taker_bps)
        return float(schedule.maker_bps)

    def calc_fee_quote(
        self,
        venue: str,
        qty: float,
        price: float,
        liquidity_role: str = "maker_like",
    ) -> float:
        fee_bps = self.get_fee_bps(venue=venue, liquidity_role=liquidity_role)
        notional = float(qty) * float(price)
        return notional * fee_bps / 10000.0