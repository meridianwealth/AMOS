from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.backtesting.event_replay import HistoricalEventReplay
from adaptive_apex.runtime.paper_bot import PaperBot


@dataclass(frozen=True)
class BacktestRunResult:
    event_count: int
    outcomes: list[dict]
    portfolio_snapshot: dict
    open_positions_snapshot: list[dict]


class BacktestRunner:
    """
    Reuses the paper bot for historical replay.

    Owns:
    - event loop across historical rows
    - collecting bot outcomes

    Does not own:
    - metrics calculation
    - alpha logic
    - economics logic
    """

    def __init__(
        self,
        instrument: InstrumentSpec,
        bot: PaperBot | None = None,
    ):
        self.instrument = instrument
        self.bot = bot or PaperBot()

    def run(self, rows: list[dict]) -> BacktestRunResult:
        replay = HistoricalEventReplay(rows)
        outcomes: list[dict] = []
        event_count = 0

        for event in replay.stream():
            outcome = self.bot.on_market_event(
                instrument=self.instrument,
                market_event=event,
            )
            outcomes.append(outcome)
            event_count += 1

        return BacktestRunResult(
            event_count=event_count,
            outcomes=outcomes,
            portfolio_snapshot=self.bot.portfolio_snapshot(),
            open_positions_snapshot=self.bot.open_positions_snapshot(),
        )