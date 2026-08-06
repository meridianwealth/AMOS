"""Window continuity — open item #51, scenario H2-3's Class 2 breach.

**The defect.** Apex checked that a signal had ENOUGH bars and never that the
bars were CONTIGUOUS. H2-3 states the consequence exactly: *"Twenty bars
spanning forty days is not a twenty-day average, and the count alone cannot
distinguish them."* A signal computed across a gap is a number, it is wrong,
and nothing downstream can tell it from a valid one — which is why §46.4
scores it Class 2 (correctness) rather than a degradation.

**What this is NOT.** It is not a second staleness check.
`runtime/data_integrity.py` (open item #47) answers "is THIS bar late?" at
ingest. This answers "does the window I am about to compute over contain a
gap?", which is a different question about a different object and can be true
long after the late bar itself has passed.

**One cadence model, deliberately.** The baseline spacing a gap is judged
against is imported from `data_integrity`, not reimplemented. Two modules each
deciding what "normal spacing" means for the same feed is R-002's shape, and
it would show up as the two disagreeing about a weekend.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from adaptive_apex.runtime.data_integrity import (
    MIN_SPACINGS,
    DataIntegrityGate,
)

#: How much longer than the baseline an internal spacing may run before the
#: window is called discontinuous. Same default and same meaning as
#: `gates.data_integrity.stale_bar_multiplier`, and read from that config key
#: by callers — this constant is the fallback for a caller that supplies none.
DEFAULT_MULTIPLIER = 2.0


@dataclass(frozen=True)
class WindowVerdict:
    """Whether the window is contiguous, and what was actually looked at."""
    continuous: bool
    bars: int
    #: True only when there were enough spacings to judge. A window reported
    #: `continuous=True` while `evaluated` is False has not been checked, and
    #: the two must not read the same — the false-PASS shape this repo keeps
    #: finding.
    evaluated: bool = False
    largest_gap: float | None = None
    baseline: float | None = None
    detail: dict = field(default_factory=dict)

    def summary(self) -> str:
        if not self.evaluated:
            return (f"window continuity NOT EVALUATED over {self.bars} bar(s) "
                    "— not enough spacing history")
        if self.continuous:
            return f"window of {self.bars} bars is contiguous"
        return (f"window of {self.bars} bars contains a gap of "
                f"{self.largest_gap:.0f}s against a baseline of "
                f"{self.baseline:.0f}s")


class WindowContinuity:
    """Tracks bar timestamps per symbol and judges the current lookback window.

    The window is the last `lookback` observations, which is what an indicator
    actually consumes. A gap that has scrolled out of the window is no longer
    a problem for the next signal, and reporting it as one would make the
    check impossible to clear after any outage.
    """

    def __init__(self, lookback: int, multiplier: float = DEFAULT_MULTIPLIER,
                 history: int = 200):
        if lookback < 2:
            raise ValueError(
                f"a window of {lookback} bar(s) has no internal spacing to "
                "check; continuity is only meaningful from two bars up")
        self.lookback = int(lookback)
        self.multiplier = float(multiplier)
        self._ts: dict = {}
        self._all_spacings: dict = {}
        self._history = int(history)

    def observe(self, symbol: str, ts) -> None:
        """Record a bar. Unparseable timestamps are ignored here, not refused —
        `data_integrity` owns the verdict on a malformed field, and a second
        module reporting it would produce two findings for one fault."""
        epoch = DataIntegrityGate._epoch(ts)
        if epoch is None:
            return
        window = self._ts.setdefault(symbol, deque(maxlen=self.lookback))
        spacings = self._all_spacings.setdefault(
            symbol, deque(maxlen=self._history))
        if window and epoch > window[-1]:
            spacings.append(epoch - window[-1])
        window.append(epoch)

    def check(self, symbol: str) -> WindowVerdict:
        """Judge the current window for `symbol`."""
        window = self._ts.get(symbol) or deque()
        spacings = self._all_spacings.get(symbol) or deque()
        bars = len(window)

        if bars < 2 or len(spacings) < MIN_SPACINGS:
            return WindowVerdict(continuous=True, bars=bars, evaluated=False)

        baseline = DataIntegrityGate._baseline_spacing(spacings)
        internal = [b - a for a, b in zip(window, list(window)[1:])]
        largest = max(internal) if internal else 0.0

        if baseline > 0 and largest > self.multiplier * baseline:
            return WindowVerdict(
                continuous=False, bars=bars, evaluated=True,
                largest_gap=largest, baseline=baseline,
                detail={"span": window[-1] - window[0],
                        "expected_span": baseline * (bars - 1)},
            )
        return WindowVerdict(continuous=True, bars=bars, evaluated=True,
                             largest_gap=largest, baseline=baseline)

    # ------------------------------------------------ across a restart (H2-4)
    #
    # Added 2026-08-06 with `runtime/restart_recovery.py`. H2-4's expected
    # behaviour is *"history is restored from the record rather than
    # re-accumulated"*, and a warm-up count restored without its timestamps
    # would leave the continuity check blind on exactly the bars it had already
    # judged: `check()` reports `evaluated=False` below `MIN_SPACINGS`, so a
    # restarted runner would compute signals with continuity unchecked while
    # reporting itself warm. Restoring the count alone is the more dangerous
    # half-fix, which is why both deques travel.

    def snapshot(self) -> dict:
        """Everything needed to answer `check()` identically after a restart."""
        return {
            "lookback": self.lookback,
            "multiplier": self.multiplier,
            "history": self._history,
            "ts": {sym: list(win) for sym, win in self._ts.items()},
            "spacings": {sym: list(sp) for sym, sp in self._all_spacings.items()},
        }

    @classmethod
    def restore(cls, payload: dict) -> "WindowContinuity":
        """Rebuild from a snapshot. A classmethod returning a NEW object, like
        `ExecutionTokenRegistry.restore` and `DecisionJournal.restore` — an
        instance method whose result is discarded is the false-restore this
        suite has already built once (see the M11 harness's `_g1_3` note)."""
        window = cls(lookback=int(payload["lookback"]),
                     multiplier=float(payload.get("multiplier",
                                                  DEFAULT_MULTIPLIER)),
                     history=int(payload.get("history", 200)))
        for sym, values in (payload.get("ts") or {}).items():
            window._ts[sym] = deque(values, maxlen=window.lookback)
        for sym, values in (payload.get("spacings") or {}).items():
            window._all_spacings[sym] = deque(values, maxlen=window._history)
        return window
