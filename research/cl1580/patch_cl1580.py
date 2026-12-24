"""Apply the CL-1580 edits, preserving each file's line endings (CRLF)."""
import sys
from pathlib import Path

def patch(path, pairs):
    p = Path(path)
    raw = p.read_bytes()
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        n = text.count(old)
        if n != 1:
            sys.exit(f"{path}: expected 1 match, found {n}: {old[:60]!r}")
        text = text.replace(old, new)
    p.write_bytes(text.replace("\n", nl.decode()).encode("utf-8"))
    print("patched", path)

PIPE = "adaptive_apex/runtime/pipeline.py"
patch(PIPE, [
("""        conflict_registry=None,
        universe_observer=None,
    ):
        cfg = load_yaml(config_path)
""", """        conflict_registry=None,
        universe_observer=None,
        clock=None,
    ):
        # F345 / CL-1580 (the leftover of CL-1282, addendum 1694): the
        # decision clock, THREADED (S8) and never read unasked. A callable
        # returning epoch seconds, or None. With one, every bar shown to the
        # data-integrity gate is bounded by it, so a stamp from the future is
        # refused as FUTURE_TIMESTAMP and does not become the stream position
        # that makes every later true bar read FROZEN. None (every replay,
        # backtest and tester) keeps the gate clockless, exactly as before.
        self.clock = clock
        cfg = load_yaml(config_path)
"""),
("""    def observe(self, market_event: dict):
""", """    def _gate_now(self, now=None):
        \"\"\"The bound the integrity gate judges an event's `ts` against
        (F345 / CL-1580). An explicit `now` is the caller's and is used as
        given. Otherwise the injected clock, plus
        `venue_guard.SKEW_TOLERANCE_S`: the clock is OURS and a venue-stamped
        `ts` is the venue's, and that constant is the estate's one stated
        bound on how far the two may disagree before the clock is unverified
        (chosen a priori in venue_guard; host_clock reuses it the same way).
        Without the allowance a venue clock a fraction of a second ahead of
        ours would refuse every live bar. PROVISIONAL R-CL1580-1. No clock
        and no `now`: None, and the gate runs no future check.\"\"\"
        if now is not None:
            return now
        if self.clock is None:
            return None
        from adaptive_apex.runtime.venue_guard import SKEW_TOLERANCE_S
        return float(self.clock()) + SKEW_TOLERANCE_S

    def observe(self, market_event: dict, *, now=None):
"""),
("""        return self.data_integrity_gate.evaluate(market_event)
""", """        return self.data_integrity_gate.evaluate(
            market_event, now=self._gate_now(now))
"""),
("""        instrument: InstrumentSpec,
        market_event: dict,
    ) -> PipelineResult:
        symbol = market_event.get("symbol")
""", """        instrument: InstrumentSpec,
        market_event: dict,
        *,
        now=None,
    ) -> PipelineResult:
        # `now` (F345 / CL-1580): the decision clock for this one event,
        # threaded by the caller; else the injected `clock`; else none.
        # Only the integrity gate reads it (`_gate_now`).
        symbol = market_event.get("symbol")
"""),
("""        integrity = self.data_integrity_gate.evaluate(market_event)
""", """        integrity = self.data_integrity_gate.evaluate(
            market_event, now=self._gate_now(now))
"""),
])

patch("adaptive_apex/runtime/live_bot.py", [
("""        self.pipeline = pipeline or RuntimePipeline(
            source_health=self.source_health, ambiguity=self.ambiguity,
            capital_state=self.capital_state,
            pause_ledger=self.pause_ledger)
""", """        # F345 / CL-1580: the bot's own threaded clock reaches the default
        # pipeline's integrity gate, so a future-stamped live bar is refused
        # rather than becoming the stream position. A pipeline passed in is
        # its owner's, and is left alone.
        self.pipeline = pipeline or RuntimePipeline(
            source_health=self.source_health, ambiguity=self.ambiguity,
            capital_state=self.capital_state,
            pause_ledger=self.pause_ledger,
            clock=clock)
"""),
])
