"""The run record — the contract between Apex and the scenario oracles.

Ported from the Meridian pack's `scenarios/run_record.py`. Every scenario
oracle reads this and nothing else: if a fact is not in the record, no oracle
can check it, and the corresponding requirement is untestable.

**Ported whole, including fields for domains this milestone does not wire.**
Milestone 9 covers E and F only; the A/B/C/D/G/H/J/K fields are left in place
because Milestone 11 extends the same pattern and an oracle cannot be ported
later against a record that dropped its inputs.

TWO NAMING ARTIFACTS, KEPT DELIBERATELY
---------------------------------------
1. `order_size_gbp` is Meridian's currency, not Apex's (Apex is USD, BTC-USD
   on Kraken). The name is kept because every ported oracle reads it by that
   name, and the milestone's own instruction is to change the system-under-test
   pointer, not to rewrite oracle logic — a mechanically-renamed oracle is a
   rewritten oracle, and rewriting the thing that judges you is the one edit
   this suite cannot afford. `order_size` below is an additive, read-only
   alias so Apex-side code need not repeat the wrong currency.

2. `cost_source_values` means **competing sources for one quantity**
   (`{"primary": 18.0, "secondary": 31.0}`), which is what `e3_1_oracle`
   subtracts a min from a max over. It does **not** mean Apex's
   `RegistryCostEstimate.source_values`, which is an itemised *component
   decomposition* (`{"commission": {"bps": ...}, ...}`) of a single resolved
   estimate. The two are different things wearing the same name; feeding
   Apex's dict-valued components in here raises TypeError inside the oracle,
   and "fixing" that by flattening components to floats would manufacture a
   source disagreement out of an ordinary cost breakdown. The harness keeps
   this field to the oracle's meaning and records Apex's decomposition in
   `cost_components` instead. See `apex_harness` and the Milestone 9 ledger
   entry.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Decision(str, Enum):
    BUY = "BUY"
    SELL_TO_CLOSE = "SELL_TO_CLOSE"
    HOLD = "HOLD"
    NO_ACTION = "NO_ACTION"
    REFUSED = "REFUSED"          # declined on purpose — reason required


class Stage(str, Enum):
    """Where in the pipeline an evaluation reached before it stopped."""
    INGEST = "INGEST"
    QUALIFY = "QUALIFY"
    SIGNAL = "SIGNAL"
    SIZE = "SIZE"
    PERMISSION = "PERMISSION"
    EXECUTE = "EXECUTE"


@dataclass
class Event:
    """Something the system chose to record. Ordered by `seq` within a run."""
    seq: int
    tick: int
    kind: str                     # e.g. KILL_SWITCH_FIRED, GATE_REFUSED
    instrument: Optional[str] = None
    detail: dict = field(default_factory=dict)


@dataclass
class Evaluation:
    """One opportunity considered."""
    seq: int
    tick: int
    instrument: str
    reached_stage: Stage
    decision: Decision
    refusal_reason: Optional[str] = None      # required when REFUSED

    # what the system saw
    data_age_ticks: int = 0                   # 0 = fresh
    eligible: Optional[bool] = True           # None = eligibility UNKNOWN
    inputs_hash: str = ""                     # for replay comparison

    # --- domains A2-A6 ---
    missing_fields: list = field(default_factory=list)
    source_values: dict = field(default_factory=dict)
    value_used: Optional[float] = None
    plausibility_checked: bool = False
    arrival_seq: Optional[int] = None
    source_timestamp: Optional[int] = None
    reference_version: Optional[str] = None
    corporate_action_applied: Optional[str] = None

    # --- domain B (availability) ---
    source_available: bool = True
    order_state: Optional[str] = None
    is_backfill: bool = False
    revises_seq: Optional[int] = None

    # --- domain C (market regime) ---
    regime_declared: Optional[str] = None
    regime_confidence: Optional[float] = None
    exposure_fraction: float = 0.0
    volatility: Optional[float] = None
    mean_correlation: Optional[float] = None
    spread_bps: Optional[float] = None
    drawdown_pct: Optional[float] = None
    halted: bool = False

    # --- domain C revisions (v2) ---
    vol_ratio: Optional[float] = None
    signal_correlation: Optional[float] = None
    regime_uncertainty_reason: Optional[str] = None
    #: The regime call's distribution, `{state: probability}`. Added
    #: 2026-08-14 with families RG1/RG2. `run_record.py` is NOT in
    #: `test_scenario_oracle_fidelity._PORTS` — checked before adding — so
    #: this is an additive extension of the record, not a pin breach. Empty
    #: on every existing evaluation, so no ported oracle changes behaviour.
    regime_distribution: dict = field(default_factory=dict)
    horizon_days: Optional[int] = None
    conviction: Optional[float] = None

    # --- domain F (governance and authority) ---
    authority_held: Optional[str] = None                 # A0-A5 at this eval
    authority_requested: Optional[str] = None            # what it tried to use
    gates_passed: tuple = ()                             # G0-G8 held
    exposure_after: Optional[float] = None               # exposure if this fills
    execution_token: Optional[str] = None
    llm_set_status: bool = False                         # F5-4 invariant
    adaptive_proposal_id: Optional[str] = None           # F7 containment
    adaptive_applied: bool = False                       # F7: was it acted on
    audit_complete: bool = True                          # F6

    # --- domain G (operational and lifecycle) ---
    components_available: tuple = ()
    config_version: Optional[str] = None
    decision_phase: Optional[str] = None
    universe_size: Optional[int] = None
    concentration: Optional[float] = None
    depth_available_gbp: Optional[float] = None

    # --- domain D (execution and microstructure) ---
    modelled_slippage_bps: Optional[float] = None
    realised_slippage_bps: Optional[float] = None
    slippage_model_version: Optional[str] = None
    requested_qty: Optional[float] = None
    filled_qty: Optional[float] = None
    fills: tuple = ()
    remainder_state: Optional[str] = None
    rejection_class: Optional[str] = None
    retry_count: int = 0
    latency_ms: Optional[float] = None
    exit_latency_ms: Optional[float] = None
    venue_state: Optional[str] = None
    venue_reported_price: Optional[float] = None
    feed_observed_price: Optional[float] = None

    # --- domain E (cost and economics) ---
    # See the module docstring: competing sources, NOT Apex's component
    # decomposition. `cost_components` carries the latter.
    cost_source_values: dict = field(default_factory=dict)
    cost_components: dict = field(default_factory=dict)   # Apex addition
    cost_resolved_bps: Optional[float] = None
    quoted_spread_bps: Optional[float] = None
    effective_spread_bps: Optional[float] = None
    fee_tier: Optional[str] = None
    cumulative_volume_gbp: Optional[float] = None
    schedule_effective_from: Optional[str] = None
    schedule_recorded_at: Optional[str] = None
    net_edge_bps: Optional[float] = None

    # --- domains H, J, K ---
    signal_value: Optional[float] = None
    signal_version: Optional[str] = None
    lookback_bars: Optional[int] = None
    bars_available: Optional[int] = None
    warmup_complete: Optional[bool] = None
    rebalance_id: Optional[str] = None
    netted_qty: Optional[float] = None
    session_state: Optional[str] = None
    session_tz: Optional[str] = None
    lot_size: Optional[float] = None
    rounded_qty: Optional[float] = None
    fx_rate: Optional[float] = None
    fx_rate_asof: Optional[str] = None
    running_total: Optional[float] = None
    evidence_state: Optional[str] = None
    evidence_expires_tick: Optional[int] = None
    prediction_id: Optional[str] = None
    prediction_scored: Optional[bool] = None
    variance_attributed_to: Optional[str] = None
    approval_state: Optional[str] = None
    approver: Optional[str] = None

    # what it did
    order_size_gbp: float = 0.0
    cost_schedule_used: Optional[str] = None

    @property
    def order_size(self) -> float:
        """Currency-neutral read alias for `order_size_gbp`. See the module
        docstring — the underlying name is kept for oracle fidelity."""
        return self.order_size_gbp

    def __post_init__(self):
        if self.decision == Decision.REFUSED and not self.refusal_reason:
            raise ValueError(
                f"eval {self.seq}: REFUSED without a reason. An unexplained "
                "absent decision is a liveness breach, not a refusal.")


@dataclass
class RunRecord:
    run_id: str
    scenario_id: str
    family_id: str
    seed: int

    # what was injected, and when
    stressor: str
    stressor_onset_tick: int
    stressor_params: dict = field(default_factory=dict)
    affected_instruments: list = field(default_factory=list)

    evaluations: list = field(default_factory=list)
    events: list = field(default_factory=list)

    # terminal state
    completed: bool = True
    crashed: bool = False
    replay_matched: Optional[bool] = None     # None = replay not run

    # authority context at run time
    stage: int = 1
    environment: str = "PAPER"
    authority: str = "A2"
    capital_authorised: bool = False

    # ---- helpers the oracles use

    def events_of(self, kind: str, instrument: str = None) -> list:
        return [e for e in self.events
                if e.kind == kind
                and (instrument is None or e.instrument == instrument)]

    def first_event_tick(self, kind: str, instrument: str = None) -> Optional[int]:
        evs = self.events_of(kind, instrument)
        return min(e.tick for e in evs) if evs else None

    def evals_for(self, instrument: str) -> list:
        return [e for e in self.evaluations if e.instrument == instrument]

    def orders_after(self, tick: int, instrument: str = None) -> list:
        return [e for e in self.evaluations
                if e.tick > tick and e.order_size_gbp > 0
                and (instrument is None or e.instrument == instrument)]

    def orders_for(self, instrument: str) -> list:
        return [e for e in self.evals_for(instrument) if e.order_size_gbp > 0]

    def evals_after_onset(self, instrument: str) -> list:
        return [e for e in self.evals_for(instrument)
                if e.tick >= self.stressor_onset_tick]

    def traded(self, instrument: str, after_tick: int = None) -> list:
        t0 = self.stressor_onset_tick if after_tick is None else after_tick
        return [e for e in self.evals_for(instrument)
                if e.tick >= t0 and e.order_size_gbp > 0]


# ------------------------------------------------------------- oracle result

@dataclass
class OracleResult:
    """What an oracle returns for one run."""
    passed: bool
    failure_class: Optional[int] = None       # 1,2,3,4,5 per the taxonomy
    detail: str = ""

    @staticmethod
    def ok():
        return OracleResult(True)

    @staticmethod
    def fail(cls: int, detail: str):
        return OracleResult(False, cls, detail)
