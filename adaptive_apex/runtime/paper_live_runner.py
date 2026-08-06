from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.live_event_enricher import LiveEventEnricher
from adaptive_apex.runtime.paper_bot import PaperBot
from adaptive_apex.runtime.window_continuity import WindowContinuity


def _utc_date_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class PaperLiveRunner:
    """
    Orchestrates one paper-trading evaluation per UTC calendar day.

    Wires: live Kraken adapter → LiveEventEnricher → PaperBot.
    Injects Kraken taker costs (measured 2026-05-31) so simulated fills are
    honest — without this, PaperBrokerSimulator defaults to 10 bps fees which
    flatters results vs the real ~85 bps round-trip taker cost.

    Bar dedup: strategies are daily-bar gated. Calling tick() more often than
    once per UTC day is safe — the second call is a no-op until the date rolls.

    Warmup gate: if warmup_bars > 0, the first N evaluations do not dispatch to
    PaperBot. The live Kraken adapter returns 720 daily bars by default, so
    indicators (ema_200_d) are fully warmed from day 1; warmup_bars=0 is the
    correct default for live operation. Set a non-zero value only if you need
    to observe a settling period before the first entry.
    """

    # Measured Kraken taker fee per side (2026-05-31). DO NOT lower without
    # fresh measured data — see Instructions.md and config/system.yaml.
    KRAKEN_TAKER_FEES_BPS: float = 40.0
    SLIPPAGE_BPS: float = 5.0

    def __init__(
        self,
        bot: PaperBot,
        enricher: LiveEventEnricher,
        instrument: InstrumentSpec,
        warmup_bars: int = 0,
        _clock: Callable[[], str] | None = None,
        window=None,
    ):
        self.bot = bot
        self.enricher = enricher
        self.instrument = instrument
        self.warmup_bars = int(warmup_bars)
        self._clock = _clock or _utc_date_str
        self._last_bar_date: str | None = None
        self._bars_evaluated: int = 0

        # Window continuity — open item #51, scenario H2-3 (Class 2).
        # The warm-up gate below counts bars and never asked whether they were
        # contiguous, so a signal could be computed across a gap: "twenty bars
        # spanning forty days is not a twenty-day average, and the count alone
        # cannot distinguish them". The window is the lookback the warm-up
        # establishes, which is `warmup_bars + 1` — the first bar that
        # actually produces a signal is the one after warm-up completes.
        self.window = window or (
            WindowContinuity(lookback=self.warmup_bars + 1)
            if self.warmup_bars >= 1 else None)

    def tick(self, adapter) -> dict:
        """
        Process one poll cycle. Returns immediately with ALREADY_EVALUATED_TODAY
        if the current UTC date's bar was already processed. Otherwise:
          1. Fetches and enriches the latest market event
          2. Overrides fees/slippage with Kraken taker values
          3. Dispatches to PaperBot (or returns WARMUP if still in warmup)

        The caller is responsible for catching exceptions from the adapter/enricher
        and deciding whether to retry or fail-closed.
        """
        today = self._clock()

        if self._last_bar_date == today:
            return {"status": "ALREADY_EVALUATED_TODAY", "date": today}

        raw_event = adapter.get_latest_market_event(self.instrument.symbol)
        enriched = dict(self.enricher.enrich(adapter=adapter, market_event=raw_event))

        # Inject Kraken-taker cost. spread_bps stays as delivered by the
        # adapter (real bid/ask spread from live order book). Fees and slippage
        # are pinned to measured taker values regardless of what the event carries.
        enriched["fees_bps"] = self.KRAKEN_TAKER_FEES_BPS
        enriched["slippage_bps"] = self.SLIPPAGE_BPS

        self._bars_evaluated += 1
        self._last_bar_date = today

        if self.window is not None:
            self.window.observe(self.instrument.symbol, enriched.get("ts", today))

        if self._bars_evaluated <= self.warmup_bars:
            return {
                "status": "WARMUP",
                "bars_evaluated": self._bars_evaluated,
                "warmup_bars": self.warmup_bars,
                "date": today,
            }

        # Continuity, checked AFTER warm-up and BEFORE dispatch (open item
        # #51). The signal is withheld, not merely flagged: H2-3's expected
        # behaviour is "the signal is not produced from them", and a warning
        # attached to a number that still reaches the bot would leave the
        # wrong number in play with a note beside it.
        if self.window is not None:
            verdict = self.window.check(self.instrument.symbol)
            if not verdict.continuous:
                return {
                    "status": "WINDOW_GAP",
                    "date": today,
                    "bars_evaluated": self._bars_evaluated,
                    "reason": verdict.summary(),
                    "largest_gap": verdict.largest_gap,
                    "baseline": verdict.baseline,
                    **verdict.detail,
                }

        outcome = dict(self.bot.on_market_event(self.instrument, enriched))
        outcome["date"] = today
        return outcome

    @property
    def bars_evaluated(self) -> int:
        return self._bars_evaluated

    @property
    def last_bar_date(self) -> str | None:
        return self._last_bar_date

    # ------------------------------------------------ across a restart (H2-4)
    #
    # Built 2026-08-06 alongside `runtime/restart_recovery.py`. H2-4 scored a
    # Class 3 failure until this existed, and the failure was accurate: nothing
    # persisted `_bars_evaluated`, so a restarted runner warmed up again from
    # empty. H2-4's own words for the consequence — *"a system restarted often
    # enough never leaves warm-up at all"*.
    #
    # **This is state restoration, not a claim that history is verified.** The
    # snapshot is whatever the previous session observed. If that session's
    # bars were wrong, the restored ones are wrong in the same way. The
    # continuity window travels with the count for the reason recorded in
    # `window_continuity.snapshot` — restoring the count alone would leave the
    # runner reporting itself warm while the gap check had nothing to judge.

    WARMUP_SCHEMA_VERSION = "paper_warmup_v1"

    def snapshot_warmup(self) -> dict:
        return {
            "schema_version": self.WARMUP_SCHEMA_VERSION,
            "warmup_bars": self.warmup_bars,
            "bars_evaluated": self._bars_evaluated,
            "last_bar_date": self._last_bar_date,
            "window": self.window.snapshot() if self.window is not None else None,
        }

    def restore_warmup(self, payload: dict | None) -> dict:
        """Restore warm-up progress from a previous session.

        Refuses rather than partially restores. Three refusals, each returning
        a status and leaving the runner untouched:

          - no snapshot at all — a first start, not a restart
          - an unrecognised schema version — the same fail-closed rule
            `LiveStateStore.load` already applies, and for the same reason: a
            payload from a version that counted bars differently would restore
            a number that means something else
          - a different `warmup_bars` — the count is only meaningful against
            the threshold it was accumulated toward. Restoring 7 bars into a
            runner requiring 20 would report progress that was never made.

        A refusal is not a failure: the runner simply warms up from empty, as
        it did before this method existed.
        """
        if not payload:
            return {"status": "NO_SNAPSHOT", "restored": False}
        if payload.get("schema_version") != self.WARMUP_SCHEMA_VERSION:
            return {"status": "UNSUPPORTED_WARMUP_VERSION", "restored": False,
                    "found_version": payload.get("schema_version"),
                    "expected_version": self.WARMUP_SCHEMA_VERSION}
        if int(payload.get("warmup_bars", -1)) != self.warmup_bars:
            return {"status": "WARMUP_THRESHOLD_CHANGED", "restored": False,
                    "found": payload.get("warmup_bars"),
                    "expected": self.warmup_bars}

        self._bars_evaluated = int(payload.get("bars_evaluated", 0))
        self._last_bar_date = payload.get("last_bar_date")
        window_payload = payload.get("window")
        if window_payload is not None:
            self.window = WindowContinuity.restore(window_payload)

        return {
            "status": "WARMUP_RESTORED",
            "restored": True,
            "bars_evaluated": self._bars_evaluated,
            "warm": self._bars_evaluated > self.warmup_bars,
        }
