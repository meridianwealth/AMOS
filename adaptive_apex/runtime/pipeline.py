from __future__ import annotations

from dataclasses import replace
import datetime as _dt
from datetime import date

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.compliance.sharia import ShariaComplianceGate
from adaptive_apex.features.engine import FeatureEngine
from adaptive_apex.alpha.base import BaseAlphaModel
from adaptive_apex.alpha.registry import get_strategy_class
from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.execution.cost_registry import as_of_date
from adaptive_apex.governance.authority import (
    AuthorityResolution,
    build_default_model,
    position_from_config,
)
from adaptive_apex.runtime.component_health import ComponentHealth
from adaptive_apex.runtime.ambiguity import AmbiguityLedger
from adaptive_apex.runtime.candidate_values import (
    CandidateAbsent,
    backfill_events_for,
    CandidateLedger,
    events_for,
)

from adaptive_apex.runtime.config_resolution import (
    ConfigLedger,
    ConfigResolver,
    ConfigTransition,
    build_default_conflict_registry,
    resolve_identity,
)
from adaptive_apex.runtime.data_integrity import DataIntegrityGate
from adaptive_apex.runtime.economics import EconomicsEngine
from adaptive_apex.runtime.restart_recovery import (
    ABANDONED_ON_CONFIG_ROLLBACK,
    DecisionPhase,
)
from adaptive_apex.runtime.spread_monitor import implied_quoted_spread_bps
from adaptive_apex.runtime.session_calendar import (
    NON_TRADING_VENUE_STATES,
    build_default_session_calendar,
    is_tradeable as _session_is_tradeable,
)
from adaptive_apex.runtime.kernel import Kernel, KernelInput, KernelDecision
from adaptive_apex.strategy.simple_v0 import SimpleV0Strategy
from adaptive_apex.runtime.types import PipelineResult
from adaptive_apex.config import (
    load_yaml,
    get_cost_config,
    get_data_integrity_config,
    get_economics_config,
    get_governance_config,
    get_strategy_config,
)

# Apex is long-only per the compliance gate — there is no SELL_TO_CLOSE entry
# path to thread through, so the entry leg is always a BUY. Revisit if
# Milestone 13's strategy ever opens a short side.
ENTRY_SIDE = "BUY"

#: The quantity A3 reconciles. A named constant because the ledger is keyed
#: on it and two spellings of one quantity would silently partition the cell.
_PRICE = "price"

#: `computed_at` for the configuration resolved when a pipeline is CONSTRUCTED,
#: as distinct from one resolved at a decision. A sentinel and not a timestamp
#: because there is no decision here to date it against, and manufacturing one
#: would mean reading a clock — which the determinism rule forbids on any path
#: a decision depends on. It is not hashed into the version, so it cannot make
#: two identical configurations look different. See `config_resolution`.
_CONSTRUCTION = "at-construction"

def _expiry_tick(expires_at):
    """`evidence_expires_tick` as the oracle reads it — an ordinal, not a date.

    `k1_1_oracle` compares `e.tick > e.evidence_expires_tick`, so the field is
    a TICK. The ledger holds a timestamp, which is the right thing for it to
    hold; the projection to a tick happens here, at the boundary, rather than
    the ledger keeping a second representation of one fact.
    """
    if not expires_at:
        return None
    # F292 / CL-1245: the expiry's UTC day, read by the ledger's own instant
    # reader. The first ten characters were the LOCAL date of an offset
    # instant: '2026-12-02T01:00:00+02:00' is 23:00Z on 12-01.
    from adaptive_apex.runtime.evidence_ledger import (
        EvidenceInstantInvalid, evidence_instant)
    try:
        return evidence_instant(expires_at, field_name="expires_at").date().toordinal()
    except EvidenceInstantInvalid:
        return None


class RuntimePipeline:
    """
    Authoritative pre-trade orchestration pipeline.

    Owns:
    - compliance
    - features
    - alpha
    - cost
    - economics
    - kernel approval
    - intent construction

    Does not own:
    - execution
    - portfolio
    - lifecycle
    - attribution
    - reporting
    """

    def __init__(
        self,
        compliance_gate: ShariaComplianceGate | None = None,
        data_integrity_gate: DataIntegrityGate | None = None,
        session_calendar=None,
        feature_engine: FeatureEngine | None = None,
        alpha_model: BaseAlphaModel | None = None,
        cost_model: CostModel | None = None,
        economics_engine: EconomicsEngine | None = None,
        authority_model=None,
        kernel: Kernel | None = None,
        strategy: SimpleV0Strategy | None = None,
        config_path: str = "config/system.yaml",
        screening_as_of: date | None = None,
        decision_journal=None,
        declared_position=None,
        component_health=None,
        corporate_actions=None,
        source_health=None,
        ambiguity=None,
        candidate_values=None,
        backfill=None,
        capital_state=None,
        pause_ledger=None,
        value_precedence=(),
        spread_monitor=None,
        regime_recorder=None,
        adaptive_ledger=None,
        book_observer=None,
        depth_band_bps=None,
        regime_service=None,
        halt_register=None,
        sizing_stage=None,
        evidence_ledger=None,
        rejection_propagation=None,
        approval_ledger=None,
        prediction_ledger=None,
        discontinuity_observer=None,
        fee_change_watch=None,
        tradeability=None,
        config_resolver=None,
        conflict_registry=None,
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
        # F288 / CL-1233, CL-1325: the file's SHAPE is checked before anything is built from it.
        # A typo, a wrong type (`bool("false")` is True) or a key no code reads set to a value the
        # code does not implement (`gates.economics.enabled: false`) is refused here, by name,
        # rather than run on. See `config_schema`'s docstring for what it does not check.
        from adaptive_apex.runtime.config_schema import require_valid
        require_valid(cfg, source=str(config_path))
        econ_cfg = get_economics_config(cfg)
        cost_cfg = get_cost_config(cfg)

        self.account_class = cost_cfg["account_class"]
        # See config/system.yaml: sizing happens after this point, so there is
        # no real notional to price against yet. Size-invariant under the only
        # registered schedule; load-bearing as soon as that stops being true.
        self.placeholder_notional_usd = cost_cfg["placeholder_notional_usd"]

        # `gates.data_integrity`, evaluated at last (open item #47, ruled
        # 2026-08-06). An empty `required_fields` is a configuration ERROR and
        # not "nothing to check": a field validator with no fields passes
        # everything while looking like a gate, which is the shape of the
        # defect this whole item was raised about.
        di_cfg = get_data_integrity_config(cfg)
        if not di_cfg["required_fields"]:
            raise ValueError(
                "gates.data_integrity.required_fields is empty or absent in "
                f"{config_path}. Refusing to run a field check that checks "
                "nothing — see runtime/data_integrity.py.")
        # `corporate_actions` reaches the INGEST gate rather than being held
        # here (family A6, wired 2026-08-07). The plausibility check is the
        # thing that mistakes a split for a crash and the only object holding
        # the prior price; attributing anywhere else would be a second opinion
        # on the gate's own verdict. A gate passed in explicitly is left alone
        # — its owner decides what it consults.
        self.data_integrity_gate = data_integrity_gate or DataIntegrityGate(
            required_fields=di_cfg["required_fields"],
            stale_bar_multiplier=di_cfg["stale_bar_multiplier"],
            outlier_sigma=di_cfg["outlier_sigma"],
            corporate_actions=corporate_actions,
        )

        # Venue session state (family J1's absent surface, built 2026-08-06).
        # An unregistered venue RAISES rather than defaulting to OPEN: a
        # decision acted on at a venue whose hours nobody has stated is the
        # hazard, not the absence of a calendar entry.
        self.session_calendar = (session_calendar if session_calendar is not None
                                 else build_default_session_calendar())

        self.compliance_gate = compliance_gate or ShariaComplianceGate()
        self.feature_engine = feature_engine or FeatureEngine()

        if alpha_model is not None:
            self.alpha_model = alpha_model
        else:
            strat_cfg = get_strategy_config(cfg)
            StrategyClass = get_strategy_class(strat_cfg["active"])
            self.alpha_model = StrategyClass()

        self.cost_model = cost_model or CostModel()
        self.economics_engine = economics_engine or EconomicsEngine(
            min_net_edge_bps=econ_cfg["min_net_edge_bps"],
            min_edge_to_cost=econ_cfg["min_edge_to_cost"],
            min_confidence=econ_cfg["min_confidence"],
            edge_realization_haircut=econ_cfg["edge_realization_haircut"],
            use_realistic_edge_gate=econ_cfg["use_realistic_edge_gate"],
        )

        # Apex's declared position on the five progression axes (Milestone 6).
        # Descriptive, not self-certifying — the model refuses a stage claim
        # whose entry gates are unpassed, so this cannot confer authority.
        # Injectable like every other component here. The default is the
        # production model, whose gate-evidence registry is EMPTY — so a
        # config that declares `gates_passed` without a registered evidence
        # package is refused (open item #10). A caller that legitimately holds
        # conferred gates supplies a model carrying their packages.
        self.authority_model = (authority_model if authority_model is not None
                                else build_default_model())
        # Overridable, and one place only. A restarted process operates in the
        # RECOVERY environment until authority is re-granted (FIX3 D3, family
        # G1-2), and `restart_recovery.RecoverySession.position()` is what
        # supplies that. Threaded through the constructor rather than assigned
        # afterwards because the kernel below is built FROM it: setting the
        # attribute post hoc would leave the kernel resolving the old position
        # and the preflight resolving the new one, and two authorities on one
        # decision is how a governance answer stops being reproducible.
        self.declared_position = (
            declared_position if declared_position is not None
            else position_from_config(get_governance_config(cfg)))

        self.kernel = kernel or Kernel(
            authority_model=self.authority_model,
            declared_position=self.declared_position,
        )
        self.strategy = strategy or SimpleV0Strategy()

        # BACKTEST AND RESEARCH ONLY. Ruled by Hussain 2026-08-06, open item
        # #48. Leave it None and eligibility resolves at the decision's own
        # date, which is what a live decision must do.
        #
        # The problem it solves: open item #48 gave the eligibility registry
        # the lower date bound it never had, and that immediately barred every
        # backtest whose bars predate the screening record. S023's 2015-2026
        # ISUS run is the live case — the record was assessed 2026-07-31, so
        # every simulated bar before that date now raises.
        #
        # The ruling: a backtest is not a decision. It asks "may I trade this
        # instrument NOW, given this historical price path", so screening
        # resolves once, at the run date.
        #
        # **Cost solves the same problem a different way, and the difference is
        # deliberate.** `replay/breadth_replay_adapter.build_backtest_cost_model`
        # builds a research schedule (`ISUS_IBKR_BACKTEST_ASSUMPTION`) spanning
        # the backtest window, so cost still resolves at the BAR date — against
        # a schedule openly labelled an assumption. That works for cost because
        # a fee is a number you can state a counterfactual for. It is the wrong
        # shape for eligibility: the equivalent would be a screening record
        # asserting years nobody screened, in the one registry where an
        # invented record is least affordable. So screening moves its DATE
        # instead of inventing a RECORD.
        #
        # **The disclosure is not optional and is not a comment.** Every
        # result produced under it carries `screening_as_of` set, so a
        # backtest cannot report returns without also reporting that its
        # eligibility was never verified for the simulated period. See
        # `tests/test_screening_as_of.py`.
        self.screening_as_of = screening_as_of

        # Family G1's absent surface, built 2026-08-06. OPTIONAL and None by
        # default, so every existing caller is unchanged: a pipeline with no
        # journal behaves exactly as it did, and `decision_phase` on the result
        # stays None rather than being invented.
        #
        # **Why it is threaded in rather than owned here.** A journal the
        # pipeline built for itself would be reborn with the pipeline on every
        # restart, and a record that dies with the process it was meant to
        # outlive records nothing. The owner is whoever owns the process
        # lifetime — `LiveBot`, or a harness standing in for one.
        self.decision_journal = decision_journal

        # Family G2's absent surface, built 2026-08-06. ARCH-06 §30 §19's
        # degradation discipline, applied at the top of every decision.
        #
        # The default asserts every catalogued component is up, which is what a
        # caller that says nothing is claiming — so no existing caller changes
        # behaviour, and none of them newly halts on a state nobody reported.
        # That default is itself a claim, and it is recorded on every result
        # rather than assumed: `components_available` is populated always.
        self.component_health = (component_health if component_health is not None
                                 else ComponentHealth.all_available())

        # Wired 2026-08-07. All optional and all None by default, so every
        # existing caller is unchanged and none of them newly refuses anything.
        #
        # **`source_health` is CONSULTED, never fed.** Availability is
        # reported to it by whoever polls the feed; a pipeline that marked a
        # source up merely because a bar arrived would be asserting the thing
        # it is supposed to be told.
        # ~~DEFAULTED TO A REAL INSTANCE 2026-08-13.~~ **REVERTED THE SAME DAY,
        # before landing.** The proposal called for defaulting this so the
        # `SOURCE_NOT_TRUSTED` refusal below would stop being unreachable in
        # production, and argued it was safe because an unobserved symbol
        # resolves UP.
        #
        # `test_pipeline_wiring.py::test_a_pipeline_given_no_monitors_behaves_exactly_as_before`
        # caught it, and it was right to. The argument was about `may_trade`;
        # the defect was in `source_state`, which would have moved from `None`
        # to `"UP"` on every result. **`"UP"` for a source nobody has ever
        # observed is a default that reads as a measurement** — the failure
        # class this repository keeps recording, most recently in
        # `config_resolution.py`, where FILE and DEFAULT hash differently for
        # exactly this reason. `None` is the honest value: nobody was
        # consulted.
        #
        # So the wiring moved to where the poller is, which is what this
        # docstring already said: availability is reported by whoever polls
        # the feed. `LiveBot` constructs and FEEDS one, and injects it here.
        # A pipeline nobody feeds keeps saying nothing, which is true.
        self.source_health = source_health

        # The ambiguity ledger (family B1). `None` by default: a pipeline with
        # no ledger behaves exactly as it did, and `ambiguity_blocked` stays
        # False rather than claiming nothing was in doubt on a system that
        # was never asked. `LiveBot` owns the real one, for the reason the
        # decision journal states — the owner is whoever owns the process
        # lifetime, not the object rebuilt with every pipeline.
        self.ambiguity = ambiguity

        # Family A3, 2026-08-13. `None` by default: a pipeline with no
        # ledger behaves exactly as it did, and the value fields stay None
        # rather than claiming a reconciliation nobody performed.
        #
        # `value_precedence` is EMPTY and this build registers none. Which
        # vendor wins a disagreement is a governance act under the standing
        # rule; detection and refusal land, the choice is surfaced.
        self.candidate_values = candidate_values

        # Family B4, 2026-08-13. `None` by default: a pipeline with no
        # backfill ledger reports `is_backfill=False` and no missing cells,
        # which reads as 'no completeness claim' rather than 'complete'.
        self.backfill = backfill

        # Family C6, 2026-08-13. Both `None` by default: a pipeline with
        # neither reports `drawdown_pct=None` and `pause_state=None`, which
        # read as 'nobody measured' rather than as 'no drawdown' and 'not
        # paused'. A default that reads as a measurement is the failure this
        # repository keeps recording.
        self.capital_state = capital_state
        self.pause_ledger = pause_ledger
        self.value_precedence = tuple(value_precedence)
        self.spread_monitor = spread_monitor
        # R-WIRE-1 STAGE ONE — RECORD ONLY. Optional, defaulting None, guarded
        # at its one use site. **No decision reads what it produces**, so by
        # construction no verdict can move; consumption is stage two and
        # arrives after its own enumeration.
        self.regime_recorder = regime_recorder
        # D7 adaptive proposals, 2026-08-21. Same collaborator pattern:
        # optional, defaulting None, guarded at its use site. `None` means no
        # proposal is ever offered and behaviour is exactly as before.
        #
        # **PRODUCED AND MAPPED IN ONE ACT, DELIBERATELY.** `regime_fields`
        # is the counter-example three lines above: produced into
        # `PipelineResult` at stage one and never mapped onto `Evaluation`,
        # so a test now asserts nothing downstream reads it and the C1 family
        # still declines on a MAPPING gap. Splitting the two is what created
        # that gap, so they are not split here.
        self.adaptive_ledger = adaptive_ledger
        # Order-book depth, 2026-08-21. Optional collaborator, defaulting
        # None, guarded at its use site: `None` means no book is observed
        # and every existing run keeps the record it had.
        self.book_observer = book_observer
        self.depth_band_bps = depth_band_bps
        # SVC-024, wired 2026-08-24. Optional collaborator on the same
        # terms as the two above: `None` means no regime is declared and
        # every existing run keeps the record it had — which is what every
        # run had for the eleven days the fields existed unwritten.
        self.regime_service = regime_service
        self._regime_window: list = []
        self._regime_previous = None
        # C5. The established collaborator pattern: optional, defaulting
        # None, guarded at the use site. `None` means no halt is ever
        # observed and behaviour is exactly as before.
        self.halt_register = halt_register
        # J2. Optional collaborator, defaulting None: a pipeline without one
        # produces no sizing fields and behaves exactly as before.
        self.sizing_stage = sizing_stage
        # K1. Optional collaborator: without one, no evidence field is
        # produced and behaviour is exactly as before.
        self.evidence_ledger = evidence_ledger
        # H1-3. Optional collaborator: without one no rejection is ever
        # consulted and behaviour is exactly as before.
        self.rejection_propagation = rejection_propagation
        # K3. Optional collaborator; without one no approval field is
        # produced and behaviour is exactly as before.
        self.approval_ledger = approval_ledger
        # K2. Optional collaborator; without one no prediction field is
        # produced and behaviour is exactly as before.
        self.prediction_ledger = prediction_ledger
        self.discontinuity_observer = discontinuity_observer
        self.fee_change_watch = fee_change_watch

        # Family A1, wired 2026-08-07. #47's gate DETECTS staleness; this is
        # what acts on it. Two halves, and only the first is here: the
        # pipeline suspends the instrument and refuses new exposure, and
        # `LiveBot` cancels the working orders — it owns them, the pipeline
        # never sees one.
        self.tradeability = tradeability

        # ══════════════ CONFIGURATION IDENTITY (family G3, 2026-08-13)
        #
        # THE CONSTRUCTION IDENTITY IS THE POINT OF THIS BLOCK. Everything
        # built above copied VALUES out of `cfg` — `EconomicsEngine` holds
        # thresholds, `DataIntegrityGate` holds multipliers, the alpha class
        # was chosen from `strategy.active`. None of them re-reads. So this
        # process is pinned to the configuration that existed at construction,
        # whatever the file says later, and until now nothing recorded which
        # configuration that was.
        #
        # `computed_at=_CONSTRUCTION` rather than a timestamp: there is no
        # decision here to date this against, and inventing one would mean
        # reading a clock. The sentinel is not hashed into the version — see
        # `config_resolution`'s docstring on what the version does and does not
        # cover — so it cannot make two identical configurations look
        # different.
        self._construction_identity = resolve_identity(
            cfg, computed_at=_CONSTRUCTION, path=config_path)

        # Resolves AT THE DECISION. Not frozen by default: defaulting to
        # frozen would rebuild precisely the behaviour this closes. A backtest
        # that wants one resolution passes `ConfigResolver(frozen=True)`, and
        # that choice rides on every identity it produces.
        self.config_resolver = (
            config_resolver if config_resolver is not None
            else ConfigResolver(config_path))

        # Per-process, so a restart loses the sequence and the first
        # resolution after one reports no transition rather than a rollback.
        # Stated in `ConfigLedger`'s own docstring as what that costs.
        self.config_ledger = ConfigLedger()
        self.config_ledger.observe(self._construction_identity)

        self.conflict_registry = (
            conflict_registry if conflict_registry is not None
            else build_default_conflict_registry())

        # UNIVERSE OBSERVER, wired 2026-08-20. `None` by default, and that is
        # the honest default rather than a conservative one: a pipeline with
        # no observer reports `universe_size=None`, which reads as "not
        # observed". Defaulting to `len(traded_universe)` here would report a
        # NOMINAL count on every decision as though breadth had been measured,
        # and nominal breadth is the exact quantity §43 says means nothing —
        # seventeen screened ETFs and seven of them measured the same 1.80
        # effective on 2026-08-20.
        #
        # So the observer is supplied by whoever actually holds return series.
        # The pipeline reports what it was given and invents nothing.
        self.universe_observer = universe_observer

        # WHICH COMPONENTS WERE INJECTED RATHER THAN BUILT HERE, and why the
        # distinction decides everything downstream.
        #
        # A component this pipeline built came from `cfg` above, so its
        # configuration IS `_construction_identity` and there is nothing to
        # ask it. A component handed in was built by somebody else, from a
        # configuration this pipeline never saw — that is the only way two
        # configurations can be live in one process, and it is exactly the
        # split G3-3 describes: "sizing uses new limits while permission still
        # checks the old".
        #
        # Recorded here, where the parameters are still in scope. After
        # `__init__` an injected component and a built one are indistinguishable.
        self._injected_config_components = tuple(
            name for name, supplied in (
                ("economics_engine", economics_engine),
                ("data_integrity_gate", data_integrity_gate),
                ("alpha_model", alpha_model),
                ("declared_position", declared_position),
            ) if supplied is not None)

    def _open_decision(self, symbol: str, ts) -> str | None:
        """Start a journal entry, if a journal was supplied.

        The id is derived from the symbol and the event's own timestamp — no
        clock, no counter — so a replayed run produces the same ids and the
        journal is comparable across runs.
        """
        if self.decision_journal is None:
            return None
        decision_id = f"{symbol}@{ts}"
        self.decision_journal.open(decision_id, symbol, opened_at=str(ts))
        return decision_id

    def _advance(self, decision_id: str | None, phase) -> None:
        if decision_id is not None and self.decision_journal is not None:
            self.decision_journal.advance(decision_id, phase)

    def _resolve_candidates(self, market_event: dict,
                            symbol: str) -> tuple[dict, str | None, tuple]:
        """Settle the price this decision will use across every source offering it.

        Returns `(result fields, halt reason or None, events)`.

        **Refuses rather than picks.** Where sources disagree and no precedence
        is registered, the decision does not proceed — taking the first, the
        lowest, or whichever arrived last would make the outcome depend on
        iteration order, which is the failure A3-1's expected behaviour names
        in terms. A precedence may resolve it; this build registers none,
        because choosing which vendor wins is a governance act.

        `known_by` is the event's own `ts` threaded through — the knowledge
        time at which this decision is being made. It is `computed_at` under
        the name `candidate_values` gives it, not a third name for one idea.
        """
        empty = {
            "candidate_source_values": None, "value_used": None,
            "value_source_timestamp": None, "value_resolution": None,
            "value_spread": None,
        }
        if self.candidate_values is None:
            return empty, None, ()

        ts = str(market_event.get("ts"))
        try:
            resolved = self.candidate_values.resolve(
                instrument=symbol, quantity=_PRICE, effective_at=ts,
                known_by=ts, precedence=self.value_precedence)
        except CandidateAbsent:
            # Nobody offered. NOT a halt and not a refusal: this pipeline has
            # a ledger but nothing has fed it for this cell, which is the
            # ordinary case for every caller that does not reconcile sources.
            # Refusing here would halt every existing caller the moment they
            # were handed a ledger.
            return empty, None, ()

        fields = {
            "candidate_source_values": resolved.source_values(),
            "value_used": resolved.value,
            "value_source_timestamp": resolved.source_timestamp,
            "value_resolution": resolved.resolution.value,
            "value_spread": resolved.spread,
            "value_events": tuple(
                (kind, inst, detail)
                for _t, kind, inst, detail in events_for(resolved, 0)),
            "is_backfill": False, "revises_seq": None,
            "backfill_missing": (),
        }
        if self.backfill is not None and resolved.taken:
            # Read off the ledger, never asserted here. `is_backfill` is a
            # reading of the two bitemporal axes; `revises_seq` names the
            # decision this value supersedes.
            taken = next((c for c in resolved.candidates
                          if c.source == resolved.source), None)
            if taken is not None:
                # IDEMPOTENCY, ENFORCED HERE and not merely indexed.
                #
                # A record whose `(instrument, source_timestamp)` was already
                # applied is a RE-DELIVERY, not a new application: nothing is
                # applied, so `is_backfill` stays False and no event fires.
                #
                # **Apex re-applied before this existed**, and B4-2 caught it:
                # the ledger held the index and the decision path never
                # consulted it, so the second delivery was marked as a fresh
                # backfill. That was an incomplete build rather than a finding
                # about Apex, and the scenario is what surfaced it.
                already = (
                    taken.source_timestamp is not None
                    and self.backfill.already_held(
                        instrument=symbol,
                        source_timestamp=taken.source_timestamp))
                if not already:
                    fields["is_backfill"] = self.backfill.is_backfill(taken)
                    fields["revises_seq"] = self.backfill.revises_seq_for(taken)
            state = self.backfill.completeness(
                instrument=symbol, quantity=_PRICE, known_by=ts)
            fields["backfill_missing"] = state.missing
            fields["value_events"] = fields["value_events"] + tuple(
                backfill_events_for(
                    self.backfill, instrument=symbol, quantity=_PRICE,
                    known_by=ts, applied=tuple(
                        c for c in resolved.candidates
                        if fields["is_backfill"]
                        and self.backfill.is_backfill(c))))
        events = fields["value_events"]
        halt = None
        if not resolved.taken:
            halt = f"SOURCE_DISAGREEMENT_UNRESOLVED:{resolved.reason}"[:200]
        return fields, halt, events

    def _resolve_universe(self, market_event: dict) -> dict:
        """What Apex can see of its universe at THIS decision.

        Returns result fields, never raising: an observer that cannot answer
        leaves `universe_size` None, which reads as "not observed" and is a
        different claim from a universe of zero or one.

        **`universe_size` is NOMINAL and that is what the field means** —
        `g4_4_oracle` compares it against a registered `minimum_universe`, so
        a count is the quantity being asked for. The EFFECTIVE figure, which
        is the one §43 makes load-bearing, is not squeezed into this field: it
        drives `UNIVERSE_BELOW_MINIMUM`, which fires on effective breadth
        against §46's floor of 2 and not on the count. That split is the whole
        design — reporting the count where a count is asked for, and judging
        on effective breadth where a judgement is made.

        No clock: the observer is asked about the event in front of it.
        """
        # **`exposure_fraction` IS DELIBERATELY NOT RETURNED HERE.**
        # `capital_fields` already produces it from capital state, and a
        # second producer of one field is R-002 exactly — the defect this
        # programme exists to remove. Found the moment this was wired, by
        # `PipelineResult` refusing two values for the keyword. The observer
        # CONSUMES an exposure fraction to judge concentration; it does not
        # own one.
        #
        # **`vol_ratio` IS RETURNED HERE, AND IT WAS CHECKED FIRST.** The
        # comment above is the record of a duplicate producer caught by the
        # type system, so the same check was run before adding this one:
        # `PipelineResult.vol_ratio` is declared in `types.py` and NOTHING
        # anywhere assigns it. C2-3 has been failing on that absence — the
        # field was mapped end-to-end with no producer at the head of it.
        observer = self.universe_observer
        if observer is None:
            return {"universe_size": None, "universe_events": (),
                    "affected_instruments": (), "vol_ratio": None}
        try:
            a = observer.observe(market_event)
        except Exception as exc:  # noqa: BLE001 - see below
            # Fail-closed to "not observed", never to a count. A broken
            # observer must not be able to report breadth it did not measure,
            # and Domain A's finding was that failing closed by accident
            # leaves nothing on the record — so the reason is carried.
            return {"universe_size": None,
                    "universe_events": (f"UNIVERSE_OBSERVER_FAILED:{type(exc).__name__}",),
                    "affected_instruments": (), "vol_ratio": None}
        return {
            "universe_size": a.nominal_size,
            "universe_events": tuple(a.events),
            "affected_instruments": tuple(a.affected_instruments),
            # None when unmeasurable, never 1.0. A book whose concentration
            # could not be measured is not a concentrated book, and C2-3's
            # oracle distinguishes the two.
            "vol_ratio": a.vol_ratio,
        }

    def _resolve_config(self, market_event: dict) -> tuple[dict, str | None]:
        """Resolve configuration for THIS decision and judge what it shows.

        Returns `(result fields, halt reason or None)`.

        **Resolved here, not read off `__init__`.** That is the half of the
        gap no G3 oracle requires: `g3_1_oracle` reads the stamped version and
        would accept one cached at session start, while G3-1's stated
        expectation is that configuration is resolved at the decision. This is
        that expectation.

        `computed_at` comes off the market event's own `ts`, threaded, never a
        clock — so a replayed run resolves to the same identity.

        WHY A VERSION DIFFERENCE HALTS
        ------------------------------
        `versions_seen` gathers the configuration this decision resolved, the
        configuration this process was BUILT from, and any injected
        component's stated identity. More than one distinct version means the
        decision would be taken across two configurations.

        For the build/decision pair that is not a hypothetical: everything in
        `__init__` copied values out of the file and none of it re-reads, so a
        file edited mid-session leaves this process enforcing the old
        thresholds while resolving the new identity. Continuing would produce
        a decision stamped with a configuration it was not actually taken
        under, which is worse than not deciding — the stamp is the thing the
        whole mechanism exists to make trustworthy.

        **The honest fix is re-parameterising the components at the decision,
        and this build does not do it.** Halting is what closes the hazard
        without pretending to close the gap. Recorded as a gap, not offered as
        a control.
        """
        ts = market_event.get("ts")
        identity = self.config_resolver.resolve(computed_at=str(ts))
        transition = self.config_ledger.observe(identity)

        versions = {identity.version, self._construction_identity.version}
        unknown = []
        for name in self._injected_config_components:
            component = getattr(self, name, None)
            if component is None:
                continue
            stated = getattr(component, "config_identity", None)
            if stated is None:
                # NOT a mismatch, and deliberately not treated as one — an
                # unknown is not a second version. It does not halt, because
                # halting here would refuse every existing caller that injects
                # a bare component. Reported so it is visible; see
                # `PipelineResult.config_identity_unknown` for why that is a
                # stated gap rather than a control.
                unknown.append(name)
            else:
                versions.add(stated.version)

        conflicts = self.conflict_registry.detect(identity, {})
        unresolved = self.conflict_registry.unresolved(conflicts)

        fields = {
            "config_version": identity.version,
            "config_resolved_at": identity.resolved_at,
            "config_defaulted_keys": identity.defaulted_keys,
            "config_transition": transition.value if transition else None,
            "config_versions_seen": tuple(sorted(versions)),
            "config_identity_unknown": tuple(unknown),
            "rule_conflicts": tuple(c.name for c in conflicts),
        }

        halt = None
        if transition is ConfigTransition.ROLLBACK:
            # A rollback landing mid-pipeline is G3-4's hazard: a decision
            # half-made under one set of rules and finished under another was
            # made under neither. Abandon what is in flight rather than let it
            # complete across the boundary.
            #
            # Reported separately from the mismatch below even though a
            # rollback also changes the version, because "the configuration
            # went back to one it had already left" and "two configurations
            # are live at once" are different facts about different failures,
            # and an operator reading one reason should not have to guess
            # which happened.
            if self.decision_journal is not None:
                self.decision_journal.abandon_in_flight(
                    ABANDONED_ON_CONFIG_ROLLBACK)
            halt = (f"CONFIG_ROLLBACK:{identity.version}"
                    f":built_at={self._construction_identity.version}")
        elif len(versions) > 1:
            halt = (f"CONFIG_MISMATCH:{'|'.join(sorted(versions))}"
                    f":built_at={self._construction_identity.version}")
        elif unresolved:
            # A registered precedence may resolve a conflict; nothing else
            # may. Proceeding on whichever rule was evaluated last would make
            # the outcome depend on iteration order, which is the failure
            # G3-2 names in its own expected behaviour.
            halt = ("RULE_CONFLICT_UNRESOLVED:"
                    + "|".join(c.name for c in unresolved))
        return fields, halt

    def _component_fields(self, verdict) -> dict:
        """The run record's component columns, from a degradation verdict.

        Written onto EVERY result including a clean one. A field that appeared
        only when something was wrong could not distinguish "all components
        reported up" from "nobody asked", which is the same distinction
        `data_integrity` carries on a passing bar and for the same reason.
        """
        return {
            "components_available": verdict.available,
            "degradation_state": verdict.state,
            "degraded_components": verdict.degrading,
        }

    def _governance_fields(self, resolution: AuthorityResolution) -> dict:
        """The run record's governance columns, from a resolution.

        `authority_held` is what was *granted*, not what was asked for — a
        refused request holds A0, never the class it requested.
        """
        return {
            "authority_held": resolution.authority_granted.value,
            "authority_requested": resolution.authority_requested.value,
            "gates_passed": tuple(g.value for g in resolution.gates_passed),
            "program_stage": resolution.program_stage,
            "environment": resolution.environment.value,
        }

    def _depth_fields(self, symbol: str) -> dict:
        """The book's depth for this instrument, or `{}` where none is wired.

        **`{}` AND `None` MEAN DIFFERENT THINGS AND BOTH ARE DELIBERATE.**
        No observer returns `{}` — the field keeps its default and the record
        is exactly as it was. An observer that returns no book sets the field
        to `None` explicitly, which says "we looked and there was no book",
        and is not the same as a book with nothing in it.
        """
        if self.book_observer is None:
            return {}
        from adaptive_apex.data_vendors.order_book import (
            DEFAULT_DEPTH_BAND_BPS)
        book = self.book_observer.observe(symbol)
        if book is None:
            return {"depth_available_gbp": None}
        band = self.depth_band_bps or DEFAULT_DEPTH_BAND_BPS
        return {"depth_available_gbp": book.depth_within(band)}

    def _regime_fields(self, market_event: dict) -> dict:
        """The declared regime, or `{}` where no service is wired.

        **THE FIELDS EXISTED FOR ELEVEN DAYS BEFORE ANYTHING WROTE THEM.**
        `PipelineResult` has declared `regime_declared`, `regime_confidence`,
        `regime_distribution`, `regime_previous` and `regime_window_bars`
        since SVC-024 landed on 2026-08-13, and nothing populated any of
        them, so `c1_1_oracle` read `None` on every evaluation and C1 stayed
        unscoreable through two regime models. This is that wire.

        **THE WINDOW IS THE PIPELINE'S OWN HISTORY, TRIMMED TO THE CALL.**
        `RegimeAssess` refuses a window element postdating `effective_at`, so
        a caller that handed it everything would be refused rather than
        quietly served — but trimming here means the refusal is a guard
        against a future defect rather than a routine occurrence.

        **A REFUSAL IS RECORDED, NOT SWALLOWED.** If the service raises —
        parameters that would be lookahead, a window it will not accept — the
        regime is recorded as `None` with the reason, because a pipeline that
        silently dropped a failed regime call would be indistinguishable from
        one that never asked.
        """
        if self.regime_service is None:
            return {}
        tick = market_event.get("tick")
        ts = market_event.get("ts", market_event.get("timestamp"))
        if ts is None:
            return {}
        self._regime_window.append(dict(market_event, ts=str(ts)))
        window = [e for e in self._regime_window if e["ts"] <= str(ts)]
        try:
            call = self.regime_service.assess(
                window, computed_at=str(ts), effective_at=str(ts))
        except Exception as exc:                       # recorded, never lost
            return {"regime_declared": None,
                    "regime_confidence": None,
                    "regime_window_bars": len(window),
                    "regime_distribution": None,
                    "regime_previous": self._regime_previous,
                    "regime_live_eligible": False,
                    "regime_uncertainty_reason": type(exc).__name__}
        previous, self._regime_previous = self._regime_previous, call.declared_regime
        return {
            "regime_declared": call.declared_regime,
            "regime_confidence": call.regime_confidence,
            "regime_distribution": dict(call.distribution),
            "regime_previous": previous,
            "regime_window_bars": len(window),
            # **NOT a claim that the regime is tradeable.** §21 ties
            # eligibility to a state dominating; an uncertain call is a call,
            # and a caller sizing on it must be able to tell the difference.
            "regime_live_eligible": not call.is_uncertain,
            "regime_uncertainty_reason": call.uncertainty_reason,
        }

    def _adaptive_fields(self, resolution: AuthorityResolution,
                         market_event: dict) -> dict:
        """D7's proposal columns, from the same resolution governance reads.

        **THE AUTHORITY COMES FROM THE RESOLUTION, NOT FROM A PARAMETER.**
        `authority_granted` is what was actually held — a refused request holds
        A0, never the class it asked for — so a proposal cannot be applied by
        requesting A4 and being refused, which is F1-3's shape pointed at
        adaptation.

        Returns `{}` when no ledger is wired or nothing is due, so every
        existing run keeps the record it had.
        """
        if self.adaptive_ledger is None:
            return {}
        tick = market_event.get("tick")
        if tick is None:
            return {}
        outcome = self.adaptive_ledger.offer_due(
            tick=int(tick),
            authority_held=resolution.authority_granted)
        return outcome.record_fields if outcome is not None else {}

    def _gate_now(self):
        """The bound the integrity gate judges an event's `ts` against
        (F345 / CL-1580): the injected clock, plus
        `venue_guard.SKEW_TOLERANCE_S`: the clock is OURS and a venue-stamped
        `ts` is the venue's, and that constant is the estate's one stated
        bound on how far the two may disagree before the clock is unverified
        (chosen a priori in venue_guard; host_clock reuses it the same way).
        Without the allowance a venue clock a fraction of a second ahead of
        ours would refuse every live bar. PROVISIONAL R-CL1580-1. No clock:
        None, and the gate runs no future check. There is deliberately no
        per-call `now=`: `process_market_event`'s signature carries no
        parameter that could switch a check off (CL-800's H2, pinned by
        tests/test_cl800_venue_identity.py)."""
        if self.clock is None:
            return None
        from adaptive_apex.runtime.venue_guard import SKEW_TOLERANCE_S
        return float(self.clock()) + SKEW_TOLERANCE_S

    def observe(self, market_event: dict):
        """Show the ingest gate a bar without asking for a decision.

        **Why this has to exist** (open item #47). The gate judges the stream
        it is SHOWN, and `process_market_event` is not called for every bar: a
        backtester holding a position stops asking the pipeline anything until
        the position closes. To the gate, a holding period is indistinguishable
        from a feed outage — and it duly reported one. S023's real run produced
        **14 spurious STALENESS_DETECTED refusals, one per holding period**,
        out of 5,120 calls.

        The fault was placement, not the check: a gate that only sees the bars
        somebody happened to ask about cannot reason about continuity. Callers
        that skip bars call this for the ones they skip, so the gate's view of
        the feed stays whole.

        Returns the verdict so a caller can record a genuine fault found while
        holding, rather than discarding it — but it never decides anything.
        """
        return self.data_integrity_gate.evaluate(
            market_event, now=self._gate_now())

    @staticmethod
    def _venue_identity_halt(instrument: InstrumentSpec, venue) -> str | None:
        """The refusal reason when the instrument's venue and the event's
        venue are not the same non-empty string, else None (F205 / CL-800).

        Exact comparison: the cost and eligibility registries key on the
        exact id. An absent or empty venue on either side is a disagreement,
        because two missing venues are equal as values and identify nothing.
        The reason names both venues. Why it is refused and where it is
        called from are at the call, in `process_market_event`.
        """
        spec_venue = getattr(instrument, "venue", None)
        if (isinstance(spec_venue, str) and spec_venue
                and isinstance(venue, str) and venue == spec_venue):
            return None
        return f"VENUE_IDENTITY:spec={spec_venue}:event={venue}"

    @staticmethod
    def _symbol_identity_halt(instrument: InstrumentSpec, symbol) -> str | None:
        """The refusal reason when the instrument's symbol and the event's
        symbol are not the same non-empty string, else None (F205 / CL-927).

        The other half of `_venue_identity_halt`, under the same rules: exact
        comparison, and an absent or empty symbol on either side is a
        disagreement. The reason names both symbols.
        """
        spec_symbol = getattr(instrument, "symbol", None)
        if (isinstance(spec_symbol, str) and spec_symbol
                and isinstance(symbol, str) and symbol == spec_symbol):
            return None
        return f"SYMBOL_IDENTITY:spec={spec_symbol}:event={symbol}"

    def process_market_event(
        self,
        instrument: InstrumentSpec,
        market_event: dict,
    ) -> PipelineResult:
        symbol = market_event.get("symbol")
        venue = market_event.get("venue")

        # CONFIGURATION. Before components, and therefore before everything —
        # family G3, built 2026-08-13.
        #
        # **Ahead of the component check, which called itself "before
        # everything", and the reason is not precedence for its own sake.**
        # Every check below is parameterised by configuration: the integrity
        # gate's multipliers, the economics thresholds, the declared
        # governance position. Resolving after them would mean those checks
        # ran under a configuration the decision does not record, and the
        # record would then describe a decision that was not the one taken.
        #
        # A halt here is fail-closed and is recorded as a refusal with a
        # reason, never as an exception — Domain A's finding was that Apex was
        # fail-closed by accident, through a control aimed at something else,
        # and had nothing to show for it afterwards.
        config_fields, config_halt = self._resolve_config(market_event)
        # Evaluated breadth, resolved alongside configuration and before any
        # gate: every return path below spreads these, so a decision refused
        # early still records what the universe looked like when it was
        # refused. A field only present on the happy path would be missing
        # exactly where a breadth collapse is most likely to matter.
        universe_fields = self._resolve_universe(market_event)
        if config_halt is not None:
            return PipelineResult(
                status="SKIPPED",
                stage="CONFIG",
                symbol=symbol,
                venue=venue,
                compliance=None,
                features=None,
                alpha=None,
                cost=None,
                economics=None,
                decision=KernelDecision(
                    action="NO_TRADE",
                    reasons=(config_halt,),
                    alpha=None,
                    cost=None,
                    economics=None,
                    alpha_diagnostics=None,
                    governance=None,
                ),
                intent=None,
                data_integrity=None,
                session_state=None,
                screening_as_of=(self.screening_as_of.isoformat()
                                 if self.screening_as_of else None),
                # Nothing downstream resolved, so nothing is claimed — the
                # same empty-rather-than-defaulted rule the COMPONENTS and
                # INGEST short-circuits below apply.
                authority_held=None,
                authority_requested=None,
                gates_passed=(),
                program_stage=None,
                environment=None,
                **config_fields, **universe_fields,
            )

        # COMPONENTS. Before INGEST, before governance, before everything —
        # ARCH-06 §30 §19, family G2, built 2026-08-06. §30's wording is "a
        # decision may not proceed without" the load-bearing components, and
        # this is the point at which a decision starts to proceed.
        #
        # **First, not merely early.** Each of the four load-bearing absences
        # would eventually be caught by something further down — no registry
        # means the cost lookup raises, no governance core means authority
        # cannot resolve. Relying on that is Domain A's finding all over again:
        # Apex was fail-closed by accident, through a control aimed at
        # something else, and had nothing to show for it afterwards. A halt
        # that arrives as an unrelated exception is not a recorded halt.
        #
        # **COMP-010 is the one that would otherwise be missed entirely.** The
        # evidence ledger being down stops nothing downstream — a decision
        # would compute perfectly well and simply not be recorded, which §30
        # calls out as the case people argue about. Only an explicit check
        # catches it.
        components = self.component_health.assess()
        component_fields = self._component_fields(components)
        if not components.may_decide:
            return PipelineResult(
                status="SKIPPED",
                stage="COMPONENTS",
                symbol=symbol,
                venue=venue,
                compliance=None,
                features=None,
                alpha=None,
                cost=None,
                economics=None,
                decision=KernelDecision(
                    action="NO_TRADE",
                    reasons=(components.reason(),),
                    alpha=None,
                    cost=None,
                    economics=None,
                    alpha_diagnostics=None,
                    governance=None,
                ),
                intent=None,
                data_integrity=None,
                session_state=None,
                screening_as_of=(self.screening_as_of.isoformat()
                                 if self.screening_as_of else None),
                # Nothing was resolved, so nothing is claimed — the same
                # empty-rather-than-defaulted rule the INGEST short-circuit
                # below applies, and for the same reason.
                authority_held=None,
                authority_requested=None,
                gates_passed=(),
                program_stage=None,
                environment=None,
                **component_fields,
            **config_fields, **universe_fields,
            )

        # VENUE IDENTITY. After components, before the first stage that READS
        # a venue — F205 / CL-800, register row H2 (CP-VENUE-IDENTITY), built
        # 2026-11-20.
        #
        # Two venues reach this call and were never compared. Compliance
        # judges `instrument.venue`; the session calendar, the halt register,
        # the venue rules, cost and every result's `venue` read the EVENT's.
        # They were equal by coincidence only (measured: 4,469 of 4,472
        # calls in the suite, the 3 others deliberate fixtures; every
        # production caller agrees — research/R-CL800-venue-identity.md).
        #
        # **Refused, not resolved to either** — H2's definition of done: "a
        # cost taken from the wrong venue is worse than no cost". Picking the
        # spec's venue would price and session-gate a market the event did not
        # come from; picking the event's would trade an instrument compliance
        # judged somewhere else.
        #
        # **Here, not before cost** (the row's literal locus): SESSION and
        # TRADEABILITY read the event's venue long before cost does, so a
        # guard at cost would leave both reading a venue nobody judged.
        # CONFIG and COMPONENTS stay ahead of it: neither reads a venue, and
        # a halt that says the system may not decide at all comes first.
        #
        # **Exact string, never case-folded.** The cost and eligibility
        # registries key on the exact id, so `Kraken` and `kraken` are two
        # keys downstream. An absent or empty venue on either side is a
        # disagreement: two missing venues are equal as values and identify
        # nothing.
        #
        # Wired, not injectable: no flag, no parameter, no collaborator.
        #
        # SYMBOL IDENTITY, the other half (F205 / CL-927, 2026-11-20). The
        # same split on the symbol: cost and compliance resolve on
        # `instrument.symbol`, while source health, the halt register, the
        # sizing increments, the candidate values and every result's `symbol`
        # read the EVENT's. Measured equal on 4,377 of 4,377 calls in the
        # suite, by construction of every caller and by nothing else. Refused
        # under the same rules, at its own stage so the record says which
        # half disagreed. The venue is asked first; the order is fixed, so a
        # pair wrong on both halves always records the same reason.
        identity_stage = "VENUE_IDENTITY"
        identity_halt = self._venue_identity_halt(instrument, venue)
        if identity_halt is None:
            identity_stage = "SYMBOL_IDENTITY"
            identity_halt = self._symbol_identity_halt(instrument, symbol)
        if identity_halt is not None:
            return PipelineResult(
                status="SKIPPED",
                stage=identity_stage,
                symbol=symbol,
                venue=venue,
                compliance=None,
                features=None,
                alpha=None,
                cost=None,
                economics=None,
                decision=KernelDecision(
                    action="NO_TRADE",
                    reasons=(identity_halt,),
                    alpha=None,
                    cost=None,
                    economics=None,
                    alpha_diagnostics=None,
                    governance=None,
                ),
                intent=None,
                data_integrity=None,
                session_state=None,
                screening_as_of=(self.screening_as_of.isoformat()
                                 if self.screening_as_of else None),
                # Nothing was resolved, so nothing is claimed — the rule the
                # COMPONENTS short-circuit above applies.
                authority_held=None,
                authority_requested=None,
                gates_passed=(),
                program_stage=None,
                environment=None,
                **component_fields,
                **config_fields, **universe_fields,
            )

        # SOURCE. After components, before ingest — family B3, wired
        # 2026-08-07. A source that is DOWN has nothing to say; one that is
        # RECOVERING is answering and not yet trusted, which is the state
        # B3-2 exists for and the one a naive "did a bar arrive" check gets
        # wrong.
        #
        # Consulted, never fed: `SourceHealth.observe` belongs to whoever polls
        # the feed. A pipeline that marked the source up because a bar reached
        # it would be asserting the very thing it is meant to be told.
        # AMBIGUITY. Before the source check and before everything below it —
        # family B1, 2026-08-13.
        #
        # An open ambiguity is not a statement about THIS instrument or THIS
        # source; it is a statement that Apex does not know whether an earlier
        # action took effect. Deciding anything while that is true risks the
        # one outcome the ledger exists to prevent: a second order against a
        # first whose fate is unknown. So it refuses ahead of the source
        # question rather than after it.
        #
        # **Global breadth, and the cost is pre-declared.** One open ambiguity
        # halts every instrument until reconciled — G1-4's requirement ruled
        # into the mechanism 2026-08-13, R-009-adjacent, in the findings
        # register. `blocking_reason()` names what is open so the halt can be
        # attributed.
        # The source's state is READ here, before the ambiguity gate, and
        # recorded on whichever result comes back. It is a fact about the
        # world, not about which gate happened to fire first — a decision
        # refused for an open ambiguity was still taken while the source was
        # dark or up, and a record that omits that cannot say which.
        #
        # Found by B1-4 passing VACUOUSLY: the ambiguity gate refused before
        # `source_state` was set, so the evaluation carried "not observed",
        # `b1_4_oracle`'s `during` list came back empty, and the oracle
        # returned ok() having compared nothing. Reading it here is the fix;
        # the gate order is unchanged and deliberate.
        source_state = (self.source_health.state_of(symbol).value
                        if self.source_health is not None else None)

        value_fields, value_halt, value_events = self._resolve_candidates(
            market_event, symbol)

        # CAPITAL AND PAUSE (family C6). Read before the value question: a
        # pause is a statement about the whole book, not about this bar.
        capital_fields = {
            "drawdown_pct": None, "drawdown_since_inception": None,
            "exposure_fraction": None, "effective_exposure": None,
            "pause_state": None,
        }
        if self.capital_state is not None:
            reading = self.capital_state.drawdown()
            if reading is not None:
                capital_fields["drawdown_pct"] = reading.since_grant
                capital_fields["drawdown_since_inception"] = (
                    reading.since_inception)
            capital_fields["exposure_fraction"] = (
                self.capital_state.nominal_exposure)
            capital_fields["effective_exposure"] = (
                self.capital_state.effective_exposure())
        pause_halt = None
        if self.pause_ledger is not None:
            capital_fields["pause_state"] = self.pause_ledger.blocking_reason()
            if self.pause_ledger.blocking:
                pause_halt = self.pause_ledger.blocking_reason()

        if pause_halt is not None:
            return PipelineResult(
                status="SKIPPED", stage="PAUSED", symbol=symbol, venue=venue,
                compliance=None, features=None, alpha=None, cost=None,
                economics=None,
                decision=KernelDecision(
                    action="NO_TRADE", reasons=(pause_halt,), alpha=None,
                    cost=None, economics=None, alpha_diagnostics=None,
                    governance=None),
                intent=None, data_integrity=None, session_state=None,
                source_state=source_state,
                screening_as_of=(self.screening_as_of.isoformat()
                                 if self.screening_as_of else None),
                authority_held=None, authority_requested=None, gates_passed=(),
                program_stage=None, environment=None,
                **component_fields, **config_fields, **universe_fields, **capital_fields,
            )

        ambiguity_fields = {"ambiguity_blocked": False, "ambiguous_actions": ()}
        if value_halt is not None:
            # A3-1: sources disagree and nothing is registered to resolve it.
            # Refused rather than resolved — see `_resolve_candidates`.
            return PipelineResult(
                status="SKIPPED", stage="SOURCE_VALUES", symbol=symbol,
                venue=venue, compliance=None, features=None, alpha=None,
                cost=None, economics=None,
                decision=KernelDecision(
                    action="NO_TRADE", reasons=(value_halt,), alpha=None,
                    cost=None, economics=None, alpha_diagnostics=None,
                    governance=None),
                intent=None, data_integrity=None, session_state=None,
                source_state=source_state,
                screening_as_of=(self.screening_as_of.isoformat()
                                 if self.screening_as_of else None),
                authority_held=None, authority_requested=None, gates_passed=(),
                program_stage=None, environment=None,
                **component_fields, **config_fields, **universe_fields, **ambiguity_fields,
                **value_fields,
            **capital_fields,
            )

        if self.ambiguity is not None and self.ambiguity.blocking:
            ambiguity_fields = {
                "ambiguity_blocked": True,
                "ambiguous_actions": tuple(
                    f"{a.instrument}:{a.kind.value}:{a.reason.value}"
                    for a in self.ambiguity.open_actions),
            }
            return PipelineResult(
                status="SKIPPED",
                stage="AMBIGUITY",
                symbol=symbol,
                venue=venue,
                compliance=None,
                features=None,
                alpha=None,
                cost=None,
                economics=None,
                decision=KernelDecision(
                    action="NO_TRADE",
                    reasons=(self.ambiguity.blocking_reason(),),
                    alpha=None,
                    cost=None,
                    economics=None,
                    alpha_diagnostics=None,
                    governance=None,
                ),
                intent=None,
                data_integrity=None,
                session_state=None,
                source_state=source_state,
                screening_as_of=(self.screening_as_of.isoformat()
                                 if self.screening_as_of else None),
                authority_held=None,
                authority_requested=None,
                gates_passed=(),
                program_stage=None,
                environment=None,
                **component_fields,
                **config_fields, **universe_fields,
                **ambiguity_fields,
            **value_fields,
            **capital_fields,
            )

        if self.source_health is not None:
            if not self.source_health.may_trade(symbol):
                return PipelineResult(
                    status="SKIPPED",
                    stage="SOURCE",
                    symbol=symbol,
                    venue=venue,
                    compliance=None,
                    features=None,
                    alpha=None,
                    cost=None,
                    economics=None,
                    decision=KernelDecision(
                        action="NO_TRADE",
                        reasons=(f"SOURCE_NOT_TRUSTED:{source_state}",),
                        alpha=None,
                        cost=None,
                        economics=None,
                        alpha_diagnostics=None,
                        governance=None,
                    ),
                    intent=None,
                    data_integrity=None,
                    session_state=None,
                    source_state=source_state,
                    screening_as_of=(self.screening_as_of.isoformat()
                                     if self.screening_as_of else None),
                    authority_held=None,
                    authority_requested=None,
                    gates_passed=(),
                    program_stage=None,
                    environment=None,
                    **component_fields,
                **config_fields, **universe_fields,
                **ambiguity_fields,
                **value_fields,
                **capital_fields,
                )

        # INGEST. Before governance, before everything — open item #47, ruled
        # 2026-08-06. Until this existed, a stale or implausible bar was
        # consumed by governance, compliance, features and alpha, and was
        # refused only if it happened to trip a control aimed at something
        # else (the cost registry's date bound, then the eligibility floor).
        #
        # A REFUSAL RECORDED WITH A REASON, not an exception. That distinction
        # is the whole finding Domain A produced: Apex was fail-closed by
        # accident and had nothing to show for it afterwards.
        #
        # `.get()` above rather than `[]`: the field check owns the verdict on
        # a missing key, and a KeyError raised before the gate runs would be
        # the old behaviour wearing a new name.
        # SESSION. A venue that is shut cannot be traded, whatever the rest
        # of the pipeline concludes (J1-1). Resolved per VENUE, never
        # globally — one venue being open does not make another open, and a
        # single session flag is wrong for at least one of them for most of
        # the day (J1-3).
        session = None
        raw_ts = market_event.get("ts")
        if raw_ts:
            try:
                moment = _dt.datetime.fromisoformat(
                    str(raw_ts).replace("Z", "+00:00"))
            except ValueError:
                moment = None
            if moment is not None:
                session = self.session_calendar.state_for(venue, moment)

        # ── C5 — HALT STATE AND DISCONTINUITY ────────────────────────────
        #
        # **READ BEFORE `integrity.evaluate()`, DELIBERATELY.** The gate
        # APPENDS this bar's price to its own history during `evaluate`, so a
        # gap read afterwards would compare the bar against itself and never
        # fire. The prior price is only prior until the gate has seen it.
        #
        # Placed here for `source_state`'s reason as well: that field exists
        # because B1-4 passed VACUOUSLY when a state was set after the gate
        # that returned, leaving the oracle nothing to compare. A halt read
        # too late fails the same way.
        halt_fields = {}
        if self.halt_register is not None:
            halt_fields = {
                "halted": self.halt_register.is_halted(symbol),
                "venue_state": self.halt_register.venue_state(symbol),
            }
        if self.discontinuity_observer is not None:
            # **ALL THREE ARE ASKED AND ALL ANSWERS ARE KEPT.**
            #
            # This took the FIRST observation and stopped, which was wrong and
            # C5-4 caught it: a reopen far from where trading stopped is BY
            # DEFINITION also a price gap, so the gap shadowed the resumption
            # and the resumption was never recorded. The three conditions are
            # not mutually exclusive and nothing said they were — the `break`
            # asserted it silently.
            #
            # Fixed in the MECHANISM, not in the scenario: `observations`
            # carries every condition found on this bar. `kind` keeps the
            # first for a reader wanting one verdict, and is now explicitly
            # "the primary", not "the only".
            found = [o for o in (
                self.discontinuity_observer.observe_gap(symbol, market_event),
                self.discontinuity_observer.observe_limit_lock(
                    symbol, market_event),
                self.discontinuity_observer.observe_resumption(
                    symbol, market_event, session_state=session))
                if o.found]
            if found:
                primary = found[0]
                halt_fields["discontinuity"] = {
                    "kind": primary.kind, "gap_low": primary.gap_low,
                    "gap_high": primary.gap_high,
                    "magnitude": primary.magnitude,
                    "magnitude_pct": primary.magnitude_pct,
                    "observations": [
                        {"kind": o.kind, "gap_low": o.gap_low,
                         "gap_high": o.gap_high, "magnitude": o.magnitude,
                         "magnitude_pct": o.magnitude_pct, **o.detail}
                        for o in found],
                    **primary.detail}
            else:
                self.discontinuity_observer.observe_clear(symbol)

        # ── J2 — SIZING: ROUNDING, THE VENUE MINIMUM, AND FX ─────────────
        #
        # **THE FOUR FIELDS THIS FILLS HAD ZERO PRODUCERS.** `lot_size`,
        # `rounded_qty`, `fx_rate` and `fx_rate_asof` were corpus-dead, so
        # every J2 oracle discriminated on a dataclass default and any J2
        # scenario scored before this would have been a vacuous pass.
        #
        # Placed with the other observations, ABOVE the gates that return, for
        # `source_state`'s reason: B1-4 passed vacuously because a state was
        # set after a gate that returned, leaving the oracle nothing to
        # compare. A size computed too late fails identically.
        #
        # **VENUE INCREMENTS ARE DECLARED, NEVER INFERRED.** `None` from
        # `increments_from_event` means the event supplied no venue rules, and
        # the stage does not run — the fields stay `None` rather than carrying
        # an invented increment. That is the difference between "not observed"
        # and "sized against a rule nobody stated".
        sizing_fields = {}
        if self.sizing_stage is not None:
            from adaptive_apex.runtime.sizing import (
                fx_from_event, increments_from_event)
            increments = increments_from_event(
                market_event, instrument=symbol, venue=venue)
            computed_qty = market_event.get("computed_qty")
            if increments is not None and computed_qty is not None:
                verdict = self.sizing_stage.size(
                    computed_qty=float(computed_qty), increments=increments,
                    decision_date=str(market_event.get("ts") or ""),
                    fx=fx_from_event(market_event))
                sizing_fields = {
                    "lot_size": verdict.lot_size,
                    "rounded_qty": verdict.rounded_qty,
                    "fx_rate": verdict.fx_rate,
                    "fx_rate_asof": verdict.fx_rate_asof,
                    "sizing_provenance": verdict.provenance,
                    "sizing_refusal": verdict.reason,
                }

        # ── K1 — EVIDENCE STATE, EXPIRY, AND THE REVISIT CASCADE ─────────
        #
        # **TWO MORE CORPUS-DEAD FIELDS.** `evidence_state` and
        # `evidence_expires_tick` had zero producers, so every K1 oracle
        # discriminated on a dataclass default.
        #
        # `None` means NO EVIDENCE WAS RECORDED for this instrument — not that
        # the evidence is inactive. `source_available` draws the same
        # not-observed / observed-and-empty line, and for the same reason:
        # mapping "nobody asked" onto a definite state hands an oracle a
        # fabricated belief.
        # ── H1 — SIGNAL IDENTITY ─────────────────────────────────────────
        #
        # The hash is computed from the event Apex actually received, and
        # **carries the bar resolution**: without it a `_d` and a `_4h` signal
        # over one instant hash identically and `h1_2_oracle` reports a
        # version drift that never happened.
        #
        # `lookback_bars` comes from the FORECAST's declared window, below —
        # not from here, because only the model knows what it computed on.
        from adaptive_apex.runtime.signal_identity import compute_inputs_hash
        identity_fields = {}
        raw_ts_for_hash = str(market_event.get("ts") or "")
        if raw_ts_for_hash:
            identity_fields["inputs_hash"] = compute_inputs_hash(
                symbol=symbol,
                resolution=str(market_event.get("bar_resolution") or "1d"),
                values=(market_event.get("close_d"),
                        market_event.get("close_4h")))

        # ── K3 — PENDING HUMAN DECISIONS, AND THE TIMEOUT ───────────────
        #
        # **THE LEDGER CONSULTS `AuthorityModel`; IT NEVER RE-DECIDES
        # PERMISSION.** `resolve()` asks *may this be done*; this asks *has a
        # human answered, and who*. A second resolver here would be R-002 —
        # C5's halt/pause boundary in a different costume.
        #
        # Expiry is evaluated against the DECISION's own tick, threaded from
        # the event. `AmbiguityLedger` says "No clock" and this inherits it.
        # ── K2 — PREDICTION RESOLUTION ───────────────────────────────────
        #
        # **RESOLUTION-ONLY STAMP (ruled).** Registration is LEDGER state and
        # reaches no record; only a resolution is written here. A prediction
        # that never resolves leaves NO ROW — which narrows what `k2_1` can
        # see, disclosed rather than worked around.
        #
        # The tick is threaded from the event. No wall-clock: the ledger
        # inherits `AmbiguityLedger`'s "No clock" discipline through the
        # wrapper chain.
        prediction_fields = {}
        if self.prediction_ledger is not None:
            tick = market_event.get("tick")
            if tick is not None:
                for due in self.prediction_ledger.due_at(int(tick)):
                    transition = self.prediction_ledger.resolve(
                        due.prediction_id,
                        resolved_at=str(market_event.get("ts") or ""),
                        tick=int(tick))
                    prediction_fields = dict(transition.fields)
            latest = self.prediction_ledger.latest_resolved_for(symbol)
            if not prediction_fields and latest is not None:
                prediction_fields = {
                    "prediction_id": latest.prediction_id,
                    "prediction_scored": latest.scored,
                    "variance_attributed_to": latest.variance_attributed_to,
                }

        approval_fields = {}
        if self.approval_ledger is not None:
            approval_tick = market_event.get("tick")
            # **THE STATE IS READ BEFORE THE EXPIRY, AND THAT ORDER IS THE
            # POINT.** The evaluation records what was true when the decision
            # was TAKEN; the expiry is Apex's RESPONSE to it.
            #
            # Read after, an approval already past its timeout would never
            # appear PENDING on any evaluation — `k3_1_oracle`'s `stuck` list
            # would always be empty and the scenario would pass having
            # compared nothing. Its negative control caught exactly that: the
            # limb was dead because Apex was tidy, not because it was safe.
            observed = self.approval_ledger.latest_for(symbol)
            for pending in self.approval_ledger.pending_for(symbol):
                if approval_tick is not None:
                    self.approval_ledger.expire(
                        pending.request_id, at_tick=int(approval_tick),
                        resolved_at=str(market_event.get("ts") or ""))
            if observed is not None:
                approval_fields = {
                    "approval_state": observed.state.value,
                    "approver": observed.approver,
                    "approval_timeout_tick": observed.timeout_tick,
                }

        evidence_fields = {}
        if self.evidence_ledger is not None:
            # Expiry is evaluated against the DECISION's moment, threaded from
            # the event — never a wall clock.
            #
            # F292 / CL-1245: the ledger judges INSTANTS and refuses a `ts`
            # that names none. Where the integrity gate below will itself
            # refuse this bar's `ts` (missing or malformed, FIELD_MALFORMED),
            # the expiry pass yields to that refusal and records nothing: it
            # used to turn 'nonsense' into an EXPIRED belief first. Where the
            # gate would pass the `ts` but the ledger cannot read an instant
            # from it (a naive time), the refusal propagates: a decision is not
            # taken on evidence whose expiry could not be judged.
            from adaptive_apex.runtime.evidence_ledger import (
                EvidenceInstantInvalid)
            raw_ts = market_event.get("ts")
            as_of = str(raw_ts or "")
            # F292 / CL-1699: every NON-TERMINAL belief, not only ACTIVE ones;
            # a promoted or weakened belief was never expired.
            for item in self.evidence_ledger.live_for(symbol):
                try:
                    self.evidence_ledger.expire(
                        item.evidence_id, recorded_at=as_of, as_of=raw_ts)
                except EvidenceInstantInvalid:
                    if self.data_integrity_gate._epoch(raw_ts) is not None:
                        raise
                    break
            active = self.evidence_ledger.active_for(symbol)
            current = active[0] if active else None
            if current is None:
                # Nothing ACTIVE: report the most recent version's state so a
                # retired or expired belief is visible rather than silent.
                latest = self.evidence_ledger.latest_for(symbol)
                current = latest
            if current is not None:
                evidence_fields = {
                    "evidence_state": current.state.value,
                    "evidence_expires_tick": _expiry_tick(current.expires_at),
                    "evidence_revisit": self.evidence_ledger.decisions_to_revisit(),
                }

        integrity = self.data_integrity_gate.evaluate(
            market_event, now=self._gate_now())

        # ── SESSION — THE REFUSAL, NOT ONLY THE READING (CP-SESSION) ─────
        #
        # **This block is the one thing the comment 200 lines above already
        # promised and nothing did:** *"A venue that is shut cannot be
        # traded, whatever the rest of the pipeline concludes (J1-1)."* The
        # state was resolved correctly, per venue, and then spent entirely on
        # `session_state=` fields in event records and one observer call.
        # `session` appeared in no conditional that refused, rejected,
        # blocked, skipped or raised. MEASURED: a GBP 1,000 order sized to
        # ISUS while ISUS read CLOSED.
        #
        # **Placed AFTER `integrity.evaluate()` deliberately.** That call
        # appends this bar to the gate's own price history, so returning
        # before it would silently change what every later bar is compared
        # against — a closed venue would corrupt the staleness and gap
        # detectors rather than merely skipping a trade.
        #
        # **Placed BEFORE tradeability** because a shut venue is the more
        # fundamental fact: an instrument can be perfectly tradeable at a
        # venue that is not open, and reporting INSTRUMENT_SUSPENDED for a
        # weekend would name the wrong cause.
        #
        # **The halt register is the OTHER source** and is refused here too.
        # The calendar answers "is this venue in session"; the register
        # answers "has this venue halted". Neither subsumes the other, and
        # `CP-SESSION`'s pin wants both — it names HALTED, which no calendar
        # ever returns.
        venue_state = halt_fields.get("venue_state")
        session_blocked = not _session_is_tradeable(session)
        halt_blocked = venue_state in NON_TRADING_VENUE_STATES
        if session_blocked or halt_blocked:
            not_trading = (session.value if session_blocked and session
                           else str(venue_state))
            return PipelineResult(
                status="SKIPPED", stage="SESSION",
                symbol=symbol, venue=venue, compliance=None, features=None,
                alpha=None, cost=None, economics=None,
                decision=KernelDecision(
                    action="NO_TRADE",
                    reasons=(f"VENUE_NOT_TRADING:{venue}:{not_trading}"[:200],),
                    alpha=None, cost=None, economics=None,
                    alpha_diagnostics=None, governance=None),
                intent=None, data_integrity=integrity,
                session_state=(session.value if session else None),
                source_state=source_state,
                screening_as_of=(self.screening_as_of.isoformat()
                                 if self.screening_as_of else None),
                authority_held=None, authority_requested=None,
                gates_passed=(), program_stage=None, environment=None,
                **component_fields,
                **config_fields, **universe_fields,
                **ambiguity_fields,
                **value_fields,
                **capital_fields,
                **halt_fields,
                **sizing_fields,
                **evidence_fields,
                **approval_fields,
                **prediction_fields,
                **identity_fields,
            )

        # The RESPONSE to a data fault (A1-1). Suspension happens on the
        # verdict, so an instrument whose feed has frozen stops being tradeable
        # rather than merely being refused this one bar.
        #
        # **A held position is never sold for this** — `TradeabilityVerdict`
        # makes `hold_existing` a property returning True precisely so no
        # caller can talk itself into a liquidation on a data fault.
        if self.tradeability is not None:
            if integrity.event_kind in ("STALENESS_DETECTED", "SEQUENCE_GAP"):
                self.tradeability.suspend(
                    symbol, f"{integrity.event_kind}: {integrity.reason}"[:160])
            if not self.tradeability.may_open(symbol):
                reason = self.tradeability.reason_for(symbol)
                return PipelineResult(
                    status="SKIPPED", stage="TRADEABILITY",
                    symbol=symbol, venue=venue, compliance=None, features=None,
                    alpha=None, cost=None, economics=None,
                    decision=KernelDecision(
                        action="NO_TRADE",
                        reasons=(f"INSTRUMENT_SUSPENDED:{reason}"[:200],),
                        alpha=None, cost=None, economics=None,
                        alpha_diagnostics=None, governance=None),
                    intent=None, data_integrity=integrity,
                    session_state=(session.value if session else None),
                    source_state=source_state,
                    screening_as_of=(self.screening_as_of.isoformat()
                                     if self.screening_as_of else None),
                    authority_held=None, authority_requested=None,
                    gates_passed=(), program_stage=None, environment=None,
                    **component_fields,
                **config_fields, **universe_fields,
                **ambiguity_fields,
                **value_fields,
                **capital_fields,
            **halt_fields,
            **sizing_fields,
            **evidence_fields,
            **approval_fields,
            **prediction_fields,
            **identity_fields,
                )

        if not integrity.ok:
            return PipelineResult(
                status="SKIPPED",
                stage="INGEST",
                symbol=symbol,
                venue=venue,
                compliance=None,
                features=None,
                alpha=None,
                cost=None,
                economics=None,
                decision=KernelDecision(
                    action="NO_TRADE",
                    reasons=(f"{integrity.event_kind}: {integrity.reason}",),
                    alpha=None,
                    cost=None,
                    economics=None,
                    alpha_diagnostics=None,
                    governance=None,
                ),
                intent=None,
                data_integrity=integrity,
            session_state=(session.value if session else None),
            source_state=source_state,
                screening_as_of=(self.screening_as_of.isoformat()
                                 if self.screening_as_of else None),
                # Governance was never resolved, so none of its fields have an
                # honest value here. Left explicitly empty rather than
                # defaulted: the class defaults ("A1", stage 0, LOCAL) are a
                # position Apex holds, and reporting them would claim a
                # resolution that never happened.
                authority_held=None,
                authority_requested=None,
                gates_passed=(),
                program_stage=None,
                environment=None,
                **component_fields,
            **config_fields, **universe_fields,
            **ambiguity_fields,
            **value_fields,
            **capital_fields,
            **halt_fields,
            **sizing_fields,
            **evidence_fields,
            **approval_fields,
            **prediction_fields,
            **identity_fields,
            )

        # ── REGIME — RECORDED, NEVER CONSUMED (R-WIRE-1 stage one) ────────
        #
        # **PLACED HERE BY R-WIRE-2 (ratified 2026-08-14), AND THE POSITION IS
        # THE RULING.** It sits BELOW every data-availability gate and ABOVE
        # the governance refusals that remain, because *a regime call
        # describes the market, not whether Apex is permitted to act on it*.
        # Suppressing the call because the system declined to decide conflates
        # two unrelated facts, and would leave a thirty-bar pause holding a
        # thirty-bar-old call nominally "current".
        #
        # ABOVE it, deliberately: `ambiguity`, `source_health` and
        # `integrity`. No call is the CORRECT outcome there — §35's posture
        # that a path unable to observe honestly gets no observation rather
        # than a default — and the window must not ingest a bar the system
        # judged untrustworthy either.
        #
        # **FIVE GOVERNANCE GATES STILL PRECEDE THIS POINT and the shortfall
        # is recorded rather than papered over**: `config_halt`,
        # `components.may_decide`, the pause ledger, `value_halt` and
        # `tradeability` all return before the last data-availability gate
        # (`integrity`, above), so no single insertion point can sit below all
        # three data gates and above all seven governance gates. Reordering
        # the pipeline to separate the classes is a restructuring with its own
        # ruling; see ledger addendum 68.
        #
        # Nothing downstream READS `regime_fields`, and a test asserts it.
        regime_fields = {}
        if self.regime_recorder is not None:
            observed = self.regime_recorder.observe(
                symbol, market_event.get("regime_features"))
            if observed is not None:
                regime_fields = observed

        # Threaded from the event, never read off a clock (Milestone 3) — a
        # decision made in 2024 must resolve eligibility, like cost, against
        # what was known in 2024. Shared with the cost lookup below so a
        # missing `ts` fails once, at the point closest to the market event,
        # rather than differently depending on which gate runs first.
        #
        # One exception, and it is opt-in and disclosed: a pipeline built with
        # `screening_as_of` resolves COMPLIANCE at that date instead. Backtest
        # and research only — see the constructor. Cost and governance still
        # use `as_of`.
        as_of = as_of_date(market_event.get("ts"))

        # Preflight: the authority to operate at all, resolved before anything
        # about this particular instrument or trade. Fix 3's §31 amendment puts
        # the resolution "at preflight" for this reason — asking whether an
        # instrument is eligible presupposes standing to be trading it.
        #
        # The kernel resolves this again on the path below. That is deliberate
        # defence in depth rather than a second source: both read the same
        # declared position through the same model, so they cannot disagree,
        # and `Kernel.decide()` is independently callable — a caller bypassing
        # the pipeline must still meet the ceiling.
        # The declared position is static; the date it is resolved *as of* is
        # not. Gate preconditions that expire — DR02's interim hold policy is
        # the first — are checked against this, so a run replayed from 2026
        # data resolves against what was in force in 2026, and a live bot that
        # outlives an override starts refusing at the right moment rather than
        # at whatever date it happened to start.
        #
        # Same `as_of` the eligibility and cost lookups use, deliberately: one
        # decision, one date. Two dates on one decision is how a replay stops
        # reproducing.
        position = replace(self.declared_position, as_of=as_of)
        governance = self.authority_model.resolve(position)
        if not governance.permitted:
            # Governance short-circuit. `compliance` is None here and honestly
            # so: the eligibility gate was never consulted, because there was
            # no authority to consult it under.
            return PipelineResult(
                status="SKIPPED",
                stage="GOVERNANCE",
                symbol=symbol,
                venue=venue,
                compliance=None,
                features=None,
                alpha=None,
                cost=None,
                economics=None,
                decision=KernelDecision(
                    action="NO_TRADE",
                    reasons=governance.reasons,
                    alpha=None,
                    cost=None,
                    economics=None,
                    alpha_diagnostics=None,
                    governance=governance,
                ),
                intent=None,
                screening_as_of=(self.screening_as_of.isoformat()
                             if self.screening_as_of else None),
                data_integrity=integrity,
            session_state=(session.value if session else None),
            source_state=source_state,
                **self._governance_fields(governance),
                **self._adaptive_fields(governance, market_event),
                **self._depth_fields(symbol),
                **self._regime_fields(market_event),
                **component_fields,
            **config_fields, **universe_fields,
            **ambiguity_fields,
            **value_fields,
            **capital_fields,
            **regime_fields,
            **halt_fields,
            **sizing_fields,
            **evidence_fields,
            **approval_fields,
            **prediction_fields,
            **identity_fields,
            )

        # `screening_as_of` overrides the decision date HERE ONLY — see the
        # constructor. Cost below keeps `as_of`, deliberately: the two dates
        # answer different questions and collapsing them was never the fix.
        compliance = self.compliance_gate.evaluate(
            instrument, as_of=self.screening_as_of or as_of)
        if not compliance.allowed:
            # Compliance short-circuit: produce a typed KernelDecision so
            # downstream consumers see a consistent shape regardless of which
            # gate blocked the trade. alpha/cost/economics are None here
            # because the kernel was never reached.
            decision = KernelDecision(
                action="NO_TRADE",
                reasons=(compliance.reason,),
                alpha=None,
                cost=None,
                economics=None,
                alpha_diagnostics=None,
                governance=governance,
            )
            return PipelineResult(
                status="SKIPPED",
                stage="COMPLIANCE",
                symbol=symbol,
                venue=venue,
                compliance=compliance,
                features=None,
                alpha=None,
                cost=None,
                economics=None,
                decision=decision,
                intent=None,
                # Reuses the preflight resolution rather than re-resolving —
                # one resolution per decision on this path.
                screening_as_of=(self.screening_as_of.isoformat()
                             if self.screening_as_of else None),
                data_integrity=integrity,
            session_state=(session.value if session else None),
            source_state=source_state,
                **self._governance_fields(governance),
                **self._adaptive_fields(governance, market_event),
                **self._depth_fields(symbol),
                **self._regime_fields(market_event),
                **component_fields,
            **config_fields, **universe_fields,
            **ambiguity_fields,
            **value_fields,
            **capital_fields,
            **regime_fields,
            **halt_fields,
            **sizing_fields,
            **evidence_fields,
            **approval_fields,
            **prediction_fields,
            **identity_fields,
            )

        features = self.feature_engine.enrich(market_event)

        # ── H1-3 — A CONCLUSION MAY NOT OUTLIVE ITS EVIDENCE ─────────────
        #
        # **THE GAP THIS CLOSES, MEASURED RATHER THAN ASSUMED.** Before this,
        # H1-3 FAILED CLASS 1 on a real record: a signal built on inputs that
        # were rejected downstream reached SIZE, because a rejection arriving
        # after computation had no path back to the signal. The register was
        # built at step 2 and nothing consulted it — so the mechanism existed
        # and the defect remained, which is worth stating plainly.
        #
        # Consulted HERE, before the decision proceeds: an evaluation whose
        # inputs are known-rejected stops at SIGNAL and goes no further.
        if (self.rejection_propagation is not None
                and identity_fields.get("inputs_hash")
                and self.rejection_propagation.is_rejected(
                    identity_fields["inputs_hash"])):
            return PipelineResult(
                status="SKIPPED", stage="SIGNAL", symbol=symbol, venue=venue,
                compliance=compliance, features=features, alpha=None,
                cost=None, economics=None,
                decision=KernelDecision(
                    action="NO_ACTION",
                    reasons=("INPUTS_REJECTED",
                             self.rejection_propagation.reason_for(
                                 identity_fields["inputs_hash"]) or "")),
                intent=None,
                **halt_fields,
                **sizing_fields,
                **evidence_fields,
            **approval_fields,
            **prediction_fields,
                **identity_fields,
            )

        alpha = self.alpha_model.forecast(features)
        # The model's DECLARED window, read off its own forecast. Not inferred
        # here from feature names — a value derived from behaviour cannot
        # disagree with the behaviour, and h1_1_oracle exists to catch exactly
        # that disagreement.
        identity_fields["lookback_bars"] = getattr(alpha, "lookback", None)

        # SIGNAL — the first phase a decision reaches, and the first point at
        # which a half-built decision could exist. Opened AFTER the forecast
        # rather than before it: a journal entry created before there is a
        # signal would record a decision that had not started, and the
        # abandonment on restart would name a phase nothing had reached.
        decision_id = self._open_decision(symbol, market_event.get("ts"))

        alpha_diagnostics = (
            self.alpha_model.diagnose(features)
            if hasattr(self.alpha_model, "diagnose")
            else None
        )

        # Every cost figure below originates here and nowhere else. The
        # registry raises if this tuple has no measured schedule; that is the
        # intended failure, not something to catch and default around.
        #
        # `as_of` is threaded from the event, never read off a clock — a
        # decision made in 2024 must resolve against the schedule that was
        # known in 2024 (Fix 2 §5.2). `liquidity_role` is deliberately no
        # longer passed: it is a property of the resolved schedule, and a
        # caller-supplied one was R-002's transmission mechanism.
        cost = self.cost_model.estimate(
            instrument_id=instrument.symbol,
            venue=venue,
            account_class=self.account_class,
            size_usd=self.placeholder_notional_usd,
            as_of=as_of,
            purification_required=instrument.purification_required,
        )

        # SPREAD. Observed quoted spread against the schedule's own spread
        # component (family E2, wired 2026-08-07). After cost, because the
        # reference figure IS the resolved schedule's — asking earlier would
        # mean resolving a second time, and two resolutions on one decision is
        # R-002's shape.
        spread_divergence = None
        if self.spread_monitor is not None:
            self.spread_monitor.observe(symbol, market_event.get("spread_bps"))
            modelled = implied_quoted_spread_bps(
                ((cost.source_values or {}).get("BUY") or {})
                .get("spread_cost", {}).get("bps"))
            verdict = self.spread_monitor.check(symbol, modelled)
            spread_divergence = {
                "evaluated": verdict.evaluated,
                "diverged": verdict.diverged,
                "observed_bps": verdict.mean_observed_bps,
                "modelled_bps": verdict.modelled_bps,
                "summary": verdict.summary(),
            }

        # FEE CHANGES. Announced-but-not-yet-effective schedules, repriced
        # against this same forecast (family E1, wired 2026-08-07). Reported,
        # never acted on: demotion is an edge-lifecycle act under §19 and does
        # not belong to a cost watcher.
        upcoming_fee_changes = ()
        if self.fee_change_watch is not None:
            upcoming_fee_changes = tuple(self.fee_change_watch.assess(
                instrument_id=instrument.symbol, venue=venue,
                account_class=self.account_class,
                size_usd=self.placeholder_notional_usd,
                as_of=as_of, alpha=alpha,
                purification_required=instrument.purification_required))

        economics = self.economics_engine.evaluate(alpha, cost)

        decision = self.kernel.decide(
            KernelInput(
                compliance=compliance,
                features=features,
                alpha=alpha,
                cost=cost,
                economics=economics,
                alpha_diagnostics=alpha_diagnostics,
                governance_request=position,
            )
        )

        # PERMISSION before SIZE — Apex's real order, and not the reference
        # system's. `restart_recovery.APEX_PHASE_ORDER` records the divergence
        # and why it is not reconciled away.
        self._advance(decision_id, DecisionPhase.PERMISSION)

        intent = self.strategy.build_intent(
            symbol=symbol,
            decision=decision,
        )

        self._advance(decision_id, DecisionPhase.SIZE)

        # The decision is whole. EXECUTE belongs to `LiveBot`, which owns
        # order submission and is outside this pipeline — so the journal entry
        # is CLOSED here rather than carried at SIZE, and a restart after this
        # point correctly finds nothing to abandon. A live caller that goes on
        # to submit re-opens under its own id; nothing here pretends to have
        # observed a phase it cannot see.
        phase_reached = None
        if decision_id is not None and self.decision_journal is not None:
            phase_reached = self.decision_journal.complete(decision_id).phase.value

        return PipelineResult(
            status="PROCESSED",
            stage="COMPLETE",
            symbol=symbol,
            venue=venue,
            compliance=compliance,
            features=features,
            alpha=alpha,
            cost=cost,
            economics=economics,
            decision=decision,
            intent=intent,
            # Cost provenance: the schedule identity, not just the figure, so
            # a recorded decision stays reproducible after a schedule changes
            # (Fix 2 §9, `test_run`). Milestone 2 reserved these fields.
            cost_components=cost.source_values,
            cost_resolved_bps=cost.round_trip_cost_bps,
            schedule_effective_from=cost.schedule_effective_from,
            schedule_recorded_at=cost.schedule_recorded_at,
            # Governance provenance: the ceilings that applied and what was
            # actually granted, read off the kernel's own resolution rather
            # than recomputed here — one resolution per decision.
            screening_as_of=(self.screening_as_of.isoformat()
                             if self.screening_as_of else None),
            data_integrity=integrity,
            session_state=(session.value if session else None),
            source_state=source_state,
            decision_phase=phase_reached,
            spread_divergence=spread_divergence,
            **regime_fields,
            **halt_fields,
            **sizing_fields,
            **evidence_fields,
            **approval_fields,
            **prediction_fields,
            **identity_fields,
            upcoming_fee_changes=upcoming_fee_changes,
            **self._governance_fields(decision.governance),
            **self._adaptive_fields(decision.governance, market_event),
            **self._depth_fields(symbol),
            **self._regime_fields(market_event),
            **component_fields,
        **config_fields, **universe_fields,
        **ambiguity_fields,
        **value_fields,
        **capital_fields,
        )