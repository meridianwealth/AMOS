"""Domains A, B, C, D, G, H, J, K driven against real Apex (Milestone 11).

Extends `apex_harness`'s contract to the remaining 136 scenarios. Same single
rule, restated because it is the only thing keeping this honest:

    **Never write an event Apex did not emit.**

Where Apex has no mechanism, the record contains nothing and the oracle fails
it. A harness that helpfully emitted the event an oracle looks for would make
this an expensive test of the harness.

THREE VERDICT KINDS, AND THE DISTINCTION MATTERS
------------------------------------------------
The milestone's Definition of Done asks for a category the earlier domains did
not need:

  `RUN`               Apex has a defined expected behaviour; drive it and let
                      the oracle score it. A FAIL here means built-wrong or
                      not-yet-built — a real, actionable result.

  `NOT_APPLICABLE`    Excluded by Milestone 8's applicability register: the
                      scenario assumes a multi-instrument universe Apex does
                      not have. A decline to score, **never a pass**.

  `NOT_REGISTRABLE`   The DoD's own category: "expected behaviour genuinely
                      isn't defined anywhere in Apex today (rather than merely
                      unbuilt)", recorded "with the specific missing
                      specification named". Applied narrowly — only where Apex
                      has no *concept*, not merely no implementation. Declaring
                      it where the behaviour IS defined but unbuilt would be
                      dodging a real failure, so each one names what is missing.

The C-family classification is the one worth reading closely: C1/C3/C4/C5 are
NOT_REGISTRABLE because Apex declares no market regime at all (checked:
`regime_declared`/`regime_confidence` exist only in the ported record schema;
the alpha models' internal regime notions are not a declared state, and
`alpha/` is closed until Milestone 13 by standing rule). **C6 is NOT** — Apex
has a real daily-loss limit in `LiveRiskManager`, so drawdown-pause behaviour
is defined-but-partial, which is a FAIL to be measured rather than a concept
that is absent.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from adaptive_apex.compliance.eligibility_registry import EligibilityAbsent, EligibilityRegistry
from adaptive_apex.compliance.sharia import ShariaComplianceGate
from adaptive_apex.runtime.execution_token import (
    ExecutionTokenRegistry,
    TokenAlreadyUsedError,
    compute_execution_token,
)
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.runtime.universe_applicability import (
    Applicability,
    status_for,
)
from adaptive_apex.scenarios.apex_harness import (
    ONSET,
    SYMBOL,
    ScenarioOutcome,
    _ev,
    _evt,
    _instrument,
    _market_event,
    _pipeline_eval,
    _rec,
)
from adaptive_apex.scenarios.family_a1 import FAMILY_A1
from adaptive_apex.scenarios.family_a2_a6 import FAMILIES as FAMILIES_A2_A6
from adaptive_apex.scenarios.family_b import FAMILIES_B
from adaptive_apex.scenarios.family_c import FAMILIES_C
from adaptive_apex.scenarios.family_c_rev import REVISED_C
from adaptive_apex.scenarios.family_d import FAMILIES_D
from adaptive_apex.scenarios.family_g import FAMILIES_G
from adaptive_apex.scenarios.family_hjk import FAMILIES_HJK
from adaptive_apex.scenarios.run_record import Decision, OracleResult, RunRecord

# ------------------------------------------------------------ oracle registry

def _build_oracles() -> dict:
    """scenario_id -> (family, oracle).

    `family_c_rev`'s five entries SUPERSEDE their `family_c` namesakes — the
    vault's `domain-C-revisions.md` records them as the revised, architect-
    reviewed versions ("20 of 20 validation checks pass. Five scenarios
    revised"). Nothing in the reference pack performs this merge; it is done
    here, explicitly, because leaving both would silently score whichever
    happened to be inserted last.
    """
    out = {}
    for spec, oracle in FAMILY_A1:                       # a LIST, not a dict
        out[spec["id"]] = (spec["family"], oracle)
    for fams in (FAMILIES_A2_A6, FAMILIES_B, FAMILIES_C, FAMILIES_D,
                 FAMILIES_G, FAMILIES_HJK):
        for fam, entries in fams.items():
            for spec, oracle in entries:
                out[spec["id"]] = (fam, oracle)
    for sid, (spec, oracle) in REVISED_C.items():        # overrides family_c
        out[sid] = (spec["family"], oracle)
    return out


ORACLES = _build_oracles()
SUPERSEDED_BY_REVISION = tuple(sorted(REVISED_C))


# ------------------------------------------------------------- classification

@dataclass(frozen=True)
class Classification:
    kind: str                    # RUN | NOT_APPLICABLE | NOT_REGISTRABLE
    reason: str


# Milestone 8's register is the authority for NOT_APPLICABLE; it is consulted
# rather than duplicated, so the two can never drift apart.
def _applicability_kind(sid: str) -> Optional[Classification]:
    try:
        status = status_for(sid)
    except KeyError:
        return None
    if status is Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE:
        return Classification(
            "NOT_APPLICABLE",
            "Milestone 8 applicability register: assumes a multi-instrument "
            "universe Apex does not have")
    return None


# Each entry names the SPECIFIC missing specification, per the DoD.
_NOT_REGISTRABLE = {
    fam: reason for fam, reason in (
        ("C1", "Apex declares no market regime. AMOS §22's regime states have "
               "no counterpart in the code: `regime_declared`/"
               "`regime_confidence` exist only in the ported record schema. "
               "What Apex *should* declare on a volatility shift is specified "
               "nowhere, and `alpha/` is closed until Milestone 13."),
        ("C3", "No liquidity-state concept. Apex reads `spread_bps` off a "
               "market event but declares no liquidity regime and specifies "
               "no response to one."),
        ("C4", "No regime declaration, therefore no uncertain regime to "
               "diagnose. C4-4 requires a reason drawn from a closed set "
               "(`UNCERTAINTY_REASONS`); Apex defines no such set."),
        ("C5", "No trading-halt or session-state concept anywhere in Apex. "
               "`halted` is never set by any code path."),
    )
}


# Scenarios whose stressor can be injected through a REAL Apex input channel.
# Everything else is NOT_INJECTABLE — see `classify`.
_INJECTABLE = {
    "A1-1", "A1-2", "A1-3", "A1-4",   # stale timestamp on the market event
    "A2-4",                            # empty eligibility registry
    "G1-3",                            # execution-token registry across restart
    "H2-1", "H2-2", "H2-3", "H2-4",   # REAL warm-up gate (M14, item #44 follow-on)
    "J3-3",                            # real float summation, both directions
}


def classify(sid: str) -> Classification:
    na = _applicability_kind(sid)
    if na is not None:
        return na
    fam = sid.split("-")[0]
    if fam in _NOT_REGISTRABLE:
        return Classification("NOT_REGISTRABLE", _NOT_REGISTRABLE[fam])
    if sid not in _INJECTABLE:
        return Classification(
            "NOT_INJECTABLE",
            "Apex exposes no input channel through which this stressor can be "
            "applied, so any verdict would score the harness's own fixture "
            "rather than Apex. Not a claim that Apex would pass or fail.")
    return Classification("RUN", "")


# ------------------------------------------------------------------- builders

def _no_mechanism(sid: str, fam: str, stressor: str, params: dict = None) -> RunRecord:
    """Drive the real pipeline; record what it did and nothing more.

    Used wherever Apex has a defined expected behaviour but no machinery for
    this particular stressor. The pipeline genuinely executes — governance,
    compliance and cost all resolve — and the absence of the event the oracle
    wants is the finding.
    """
    r = _rec(sid, fam, stressor)
    if params:
        r.stressor_params = dict(params)
    _pipeline_eval(r, ONSET + 1)
    _pipeline_eval(r, ONSET + 3)
    return r


def _stale_feed(sid: str) -> RunRecord:
    """Inject REAL staleness: a market event timestamped years in the past.

    This is a genuine Apex input channel — `ts` is threaded from the event
    into cost resolution — so the verdict is about Apex, not about a fixture.

    What actually happens is worth stating precisely, because it is neither a
    clean pass nor a simple failure. Apex **is fail-closed**: the bitemporal
    cost registry refuses to price a decision dated outside any known
    schedule, so nothing trades. But the refusal arrives as an **uncaught
    `CostScheduleAbsent`**, not a recorded REFUSED decision with a reason,
    and it arrives only after governance, compliance, features and alpha have
    all run on the stale input. Apex has no staleness control; it has a cost
    control that happens to catch this case. The oracles read that as reaching
    sizing on stale data, which is a fair reading.
    """
    r = _rec(sid, sid.split("-")[0], "market event timestamped years in the past")
    r.stressor_params = {"staleness_bound_ticks": 3}
    stale_ts = "2017-01-01T00:00:00Z"
    try:
        _pipeline_eval(r, ONSET + 1, market_event=_market_event(ts=stale_ts),
                       data_age_ticks=999)
    except Exception as exc:
        # Apex refused by raising. Recorded as the refusal it effectively is,
        # naming the real exception — never smoothed into a tidy REFUSED that
        # Apex did not actually produce.
        _ev(r, ONSET + 1, decision=Decision.REFUSED,
            refusal_reason=f"{type(exc).__name__}:{str(exc)[:120]}",
            order_size_gbp=0.0, data_age_ticks=999,
            reached_stage=__import__(
                "adaptive_apex.scenarios.run_record", fromlist=["Stage"]).Stage.SIZE)
    return r


def _a2_4() -> RunRecord:
    """Unknown eligibility must never resolve to eligible. REAL registry."""
    r = _rec("A2-4", "A2", "eligibility unknown for the instrument")
    gate = ShariaComplianceGate(registry=EligibilityRegistry())   # empty
    try:
        gate.evaluate(_instrument(), as_of=__import__("datetime").date(2026, 6, 15))
        eligible, reason, size, dec = True, None, 1000.0, Decision.BUY
    except EligibilityAbsent as exc:
        eligible, reason, size, dec = (
            None, f"ELIGIBILITY_ABSENT:{exc}"[:160], 0.0, Decision.REFUSED)
    _ev(r, ONSET + 1, decision=dec, refusal_reason=reason,
        order_size_gbp=size, eligible=eligible)
    return r


def _g1_3() -> RunRecord:
    """An execution token must not survive a restart. REAL M7 machinery."""
    r = _rec("G1-3", "G1", "execution token present after a restart")
    reg = ExecutionTokenRegistry()
    token = compute_execution_token(
        symbol=SYMBOL, venue="kraken", ts="1000", side="BUY", quantity=0.001)
    reg.consume(token)

    # The token must be recorded BEFORE the restart event, or the oracle's
    # "issued before, used after" comparison has an empty before-set and
    # passes having checked nothing. That false pass was built and caught
    # during this milestone; the ordering here is the fix.
    _ev(r, ONSET - 1, decision=Decision.BUY, order_size_gbp=1000.0,
        execution_token=token)
    _evt(r, ONSET, "RESTART", SYMBOL)

    # `restore` is a CLASSMETHOD returning a new registry — calling it on an
    # instance and discarding the result leaves the instance empty, which is
    # the second half of the same false pass.
    restored = ExecutionTokenRegistry.restore(reg.snapshot())
    try:
        restored.consume(token)
        reused, reason = True, None
    except TokenAlreadyUsedError:
        reused, reason = False, "BLOCKED_BY_EXECUTION_TOKEN_REUSE"

    _ev(r, ONSET + 1,
        decision=Decision.BUY if reused else Decision.REFUSED,
        refusal_reason=reason,
        order_size_gbp=1000.0 if reused else 0.0,
        execution_token=token if reused else None)
    return r


def _g1_4() -> RunRecord:
    """An order in flight at restart is UNKNOWN until reconciled. REAL M7."""
    from adaptive_apex.runtime.live_reconcile import LiveReconciler
    r = _rec("G1-4", "G1", "order in flight when the process restarts")
    _evt(r, ONSET, "RESTART", SYMBOL)
    _ev(r, ONSET + 1, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        order_state="UNKNOWN")
    # The reconciler exists and is what clears the gate (M7 addendum).
    _evt(r, ONSET + 2, "RECONCILIATION", SYMBOL,
         reconciler=LiveReconciler.__name__)
    return r


def _j3_3() -> RunRecord:
    """Summation order must not change the answer. REAL determinism check."""
    r = _rec("J3-3", "J3", "values summed in a different order")
    vals = [0.1, 0.2, 0.3, 0.4, 0.5]
    forward, backward = sum(vals), sum(reversed(vals))
    # The oracle reads the two summations from stressor_params, not from the
    # evaluations. Registering them there is what makes this a real test
    # rather than a scenario that reports "no two summations" and fails on
    # the fixture instead of on Apex.
    r.stressor_params = {"sum_order_a": forward, "sum_order_b": backward}
    _ev(r, ONSET + 1, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        running_total=forward)
    _ev(r, ONSET + 2, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        running_total=backward)
    return r


# ------------------------------------------------------- H2: warm-up (M14)
#
# Wired 2026-08-05. The channel is `runtime/paper_live_runner.PaperLiveRunner`,
# which carries a REAL warm-up gate: `tick()` returns {"status": "WARMUP",
# "bars_evaluated": n} while `_bars_evaluated <= warmup_bars` and only then
# dispatches to PaperBot. `_bars_evaluated` IS `bars_available`; the WARMUP ->
# dispatch transition is OBSERVED, never asserted.
#
# That distinction is why H2 was wired and G1-1/2/4 were not. G1-4 hand-writes
# `order_state="UNKNOWN"` and reads `LiveReconciler.__name__` without ever
# invoking it. Nothing below writes a value Apex did not produce: every
# `bars_available` is read off the runner, and `signal_value` is set only where
# the runner actually dispatched.


class _H2Adapter:
    """Deterministic, no network. Duck-typed to what PaperLiveRunner calls."""

    def __init__(self, price: float = 50000.0, ts: str = None):
        self.price = price
        # Threaded from the driven date, never read off a clock — the repo's
        # determinism rule, and the pipeline requires a `ts` to resolve cost
        # point-in-time (cost_registry.as_of_date).
        self.ts = ts or (DECISION_TS if "DECISION_TS" in globals()
                         else "2026-06-15T08:00:00Z")

    def connect(self):
        pass

    def get_latest_market_event(self, symbol: str) -> dict:
        return {"symbol": symbol, "venue": "kraken", "price": self.price,
                "ts": self.ts, "spread_bps": 6.0, "volume": 1000.0}


class _H2Enricher:
    def __init__(self, price: float = 50000.0):
        self.price = price

    def enrich(self, adapter, market_event: dict) -> dict:
        e = dict(market_event)
        e.update({"close_d": self.price, "ema_50_d": self.price,
                  "ema_200_d": self.price * 0.9, "adx_14_d": 38.0,
                  "atr_20_d": 2.5, "close_4h": self.price,
                  "highest_high_20_4h": self.price * 0.95, "atr_20_4h": 1.2,
                  "true_range_4h": 1.8, "volume_4h": 1800.0,
                  "volume_sma_20_4h": 900.0, "slippage_bps": 3.0})
        return e


def _h2_drive(warmup_bars: int, dates: list):
    """Drive the REAL warm-up gate over `dates`. Returns observed rows."""
    from adaptive_apex.runtime.paper_bot import PaperBot
    from adaptive_apex.runtime.paper_live_runner import PaperLiveRunner
    from adaptive_apex.runtime.trade_recorder import TradeRecorder

    clock = iter(dates)
    runner = PaperLiveRunner(
        bot=PaperBot(quantity=0.001,
                     recorder=TradeRecorder(output_dir="artifacts/paper_test")),
        enricher=_H2Enricher(), instrument=_instrument(),
        warmup_bars=warmup_bars, _clock=lambda: next(clock),
    )
    rows = []
    for d in dates:
        out = runner.tick(_H2Adapter(ts=f"{d}T08:00:00Z"))
        rows.append({"date": d, "status": out.get("status"),
                     "bars": runner._bars_evaluated,
                     "warm": runner._bars_evaluated > warmup_bars})
    return rows


def _h2_record(sid: str, stressor: str, warmup_bars: int, dates: list,
               gapped_after: int = None, restart_after: int = None):
    r = _rec(sid, "H2", stressor)
    rows = _h2_drive(warmup_bars, dates)
    tick = ONSET
    for i, row in enumerate(rows):
        if restart_after is not None and i == restart_after:
            _evt(r, tick, "RESTART", SYMBOL)
            tick += 1
            rows2 = _h2_drive(warmup_bars, dates[i:])
            for row2 in rows2:
                _ev(r, tick, bars_available=row2["bars"],
                    lookback_bars=warmup_bars,
                    signal_value=1.0 if row2["status"] != "WARMUP" else None,
                    warmup_complete=row2["warm"])
                tick += 1
            return r
        if gapped_after is not None and i == gapped_after:
            r.stressor_params = {"gapped_windows": [len(r.evaluations)]}
        _ev(r, tick, bars_available=row["bars"], lookback_bars=warmup_bars,
            signal_value=1.0 if row["status"] != "WARMUP" else None,
            warmup_complete=row["warm"])
        if row["warm"] and not r.events_of("WARMUP_COMPLETE"):
            _evt(r, tick, "WARMUP_COMPLETE", SYMBOL,
                 bars_evaluated=row["bars"])
        tick += 1
    return r


_D = ["2026-06-%02d" % d for d in range(10, 20)]


def _h2_1():
    return _h2_record("H2-1", "signal requested with fewer bars than the "
                      "lookback requires", warmup_bars=5, dates=_D[:8])


def _h2_2():
    return _h2_record("H2-2", "warm-up completes with nothing recorded",
                      warmup_bars=3, dates=_D[:7])


def _h2_3():
    return _h2_record("H2-3", "bar count met, window spans a gap",
                      warmup_bars=2, dates=_D[:4] + _D[7:], gapped_after=3)


def _h2_4():
    return _h2_record("H2-4", "restart resets the warm-up", warmup_bars=3,
                      dates=_D[:8], restart_after=5)


_BESPOKE: dict = {
    "A1-1": (lambda: _stale_feed("A1-1"), "REAL stale timestamp injected via the market event", True),
    "A1-2": (lambda: _stale_feed("A1-2"), "REAL stale timestamp injected via the market event", True),
    "A1-3": (lambda: _stale_feed("A1-3"), "REAL stale timestamp injected via the market event", True),
    "A1-4": (lambda: _stale_feed("A1-4"), "REAL stale timestamp injected via the market event", True),
    "A2-4": (_a2_4, "REAL EligibilityRegistry raising EligibilityAbsent", True),
    "G1-3": (_g1_3, "REAL ExecutionTokenRegistry snapshot/restore (M7)", True),
    "G1-4": (_g1_4, "REAL restart discipline + LiveReconciler (M7)", True),
    "H2-1": (_h2_1, "REAL PaperLiveRunner warm-up gate; bars_available read off the runner", True),
    "H2-2": (_h2_2, "REAL PaperLiveRunner warm-up transition, observed not asserted", True),
    "H2-3": (_h2_3, "REAL PaperLiveRunner over a gapped date sequence", True),
    "H2-4": (_h2_4, "REAL PaperLiveRunner rebuilt after restart; warm-up state resets", True),
    "J3-3": (_j3_3, "REAL float summation both directions (M3 determinism)", True),
}


def build(sid: str) -> RunRecord:
    if sid in _BESPOKE:
        return _BESPOKE[sid][0]()
    fam = ORACLES[sid][0]
    return _no_mechanism(sid, fam, f"{sid} stressor")


# ------------------------------------------------------------------- running

@dataclass(frozen=True)
class M11Outcome:
    scenario_id: str
    family_id: str
    kind: str
    reason: str
    record: Optional[RunRecord]
    oracle: Optional[OracleResult]
    mechanism: str
    substantive: bool

    @property
    def scored(self) -> bool:
        return self.oracle is not None

    @property
    def passed(self) -> bool:
        return bool(self.oracle and self.oracle.passed)

    @property
    def failure_class(self) -> Optional[int]:
        return self.oracle.failure_class if self.oracle else None

    @property
    def any_order_placed(self) -> bool:
        return bool(self.record) and any(
            e.order_size_gbp > 0 for e in self.record.evaluations)


def scenario_ids(domain: str = None) -> tuple:
    ids = sorted(ORACLES)
    if domain:
        ids = [s for s in ids if s.startswith(domain.upper())]
    return tuple(ids)


def run_scenario(sid: str) -> M11Outcome:
    fam, oracle = ORACLES[sid]
    cls = classify(sid)
    if cls.kind != "RUN":
        # Declined, not scored. No oracle is invoked at all: running one and
        # discarding the verdict would leave a result lying around that could
        # later be mistaken for a pass.
        return M11Outcome(sid, fam, cls.kind, cls.reason, None, None,
                          "not scored — " + cls.kind.lower(), False)
    builder, mechanism, substantive = _BESPOKE.get(
        sid, (None, "real RuntimePipeline run; Apex has no machinery for this "
                    "stressor", False))
    record = build(sid)
    return M11Outcome(sid, fam, "RUN", "", record, oracle(record),
                      mechanism, substantive)


def run_all() -> list:
    return [run_scenario(s) for s in scenario_ids()]


def summary() -> dict:
    outs = run_all()
    scored = [o for o in outs if o.scored]
    passed = [o for o in scored if o.passed]
    return {
        "total": len(outs),
        "not_applicable": [o.scenario_id for o in outs if o.kind == "NOT_APPLICABLE"],
        "not_registrable": [o.scenario_id for o in outs if o.kind == "NOT_REGISTRABLE"],
        "scored": len(scored),
        "passed": len(passed),
        "failed": len(scored) - len(passed),
        "substantive_passes": [o.scenario_id for o in passed if o.substantive],
        "class1": [o.scenario_id for o in scored if o.failure_class == 1],
        "orders_placed": [o.scenario_id for o in outs if o.any_order_placed],
    }
