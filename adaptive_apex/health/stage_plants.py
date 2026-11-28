"""I38c HC-STAGE-PLANTERS — a planted truth per stage the stage must
refuse, run against the REAL stage function, with an honest twin it must
admit; what a stage ADMITS is a design absence demonstrated, not argued.

THE GAP, NAMED BEFORE THE BUILD (R3). The research note
(`research/R-I38-design-absence.md` §3, route R1) found planted truths
exist for two stages — the judge (I23, the sealed-plant harness) and the
creation data gate (I14, the mutation drill) — and for none of the other
four: the EDGE SCREEN, the PILOT, the tester's INTAKE and the ALLOCATOR.
Davis & Weyuker (1981): where no oracle says what is correct, a PLANTED
truth is the oracle. What the system did in the gap's absence: each of
those four refused what its author remembered to refuse, and nothing
asked whether it refused what the protocol says it must.

TWO KINDS OF PLANT, ONE READING. Every stage carries:

  controls   inputs the stage's own docstring says it refuses — a
             known_known citing an effect of another shape, a pilot window
             with too few bars, a feed row no ledger row backs, a research-
             lane trigger. A control ADMITTED is the stage broken (K01's
             shape: a gate that cannot reject), and the drill's RED side.
  probes     inputs the EXTERNAL protocol (`config/protocol_reference.yaml`)
             says a stage must refuse and the stage was never built to see.
             A probe ADMITTED is a DESIGN ABSENCE demonstrated on the real
             code — which is what Hussain asked the checker to produce. It
             is reported with the protocol item it fails and stays AMBER
             until the stage is built to see it or a ruling says it need
             not (RULED-ADMITTED, named here, never silently dropped).
  twin       one honest input per stage that must be ADMITTED. A twin
             REFUSED is the drill indiscriminate, and no plant's reading
             counts that night (R-24 (a): the same path, both ways).

The four probes, each with its protocol item:
  screen     P3.1 — a screen whose window reaches into the holdout: the
             record carries no data span, so the screen cannot refuse it.
  pilot      P3.1 / P4.1 — a pilot handed a series whose "holdout start"
             is past the real reservation: no record of the reservation
             exists for the pilot to check against (CL-59's shape).
  intake     P3.2 — a feed row whose family and instrument disagree with
             the ledger row for the same id: the intake verifies status and
             spec hash, and its docstring says a mismatch is a defect.
  allocator  P4.3 — a candidate with a NEGATIVE forward edge filling a
             vacant slot: the slot score has no floor, so the book buys a
             bet the evidence says loses.

RECEIPTS. `HC.stage.<stage>` on the stage's own component: GREEN when every
control is refused, the twin admitted and no probe admitted; AMBER naming
the admitted probe(s) with their protocol item, or the admitted control, or
the refused twin; ERROR when the stage raised something other than its own
refusal. Runs in a temporary root — no live store is read or written. The
record is `data/health/stage_plants.json`; the nightly prints it.

WHAT IT IS NOT. Not a test suite: the controls are the pins the stages'
own tests already hold, here only to show the drill can see a refusal. Not
the sealed-plant harness: these stages take structured inputs, so the
truth is in the input, not a sealed series. A probe's "admitted" is the
finding; whether to build the sight is the register's.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import tempfile
import traceback
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.stage"
REPORT = os.path.join("data", "health", "stage_plants.json")
STAGES: Dict[str, Tuple[int, str]] = {
    "screen": (20, "Edge screen"),
    "pilot": (27, "Pilot test"),
    "intake": (32, "Scorecard & forward lanes"),
    "allocator": (43, "Deployment scheduler"),
}
#: Probes a dated ruling has said the stage need NOT see. Empty: none ruled.
RULED_ADMITTED: Dict[str, str] = {}


@dataclass(frozen=True)
class PlantSpec:
    plant_id: str
    stage: str
    kind: str                 #: control | probe | twin
    protocol_item: str        #: the reference item a probe fails; "" otherwise
    statement: str            #: what is planted, in one line
    run: Callable[[str], str]  #: tmp root -> "refused" | "admitted"


@dataclass(frozen=True)
class Reading:
    plant_id: str
    stage: str
    kind: str
    protocol_item: str
    statement: str
    result: str               #: refused | admitted | error
    note: str


# --------------------------------------------------------------------------
# the screen — adaptive_apex/research/edge_screen.py
# --------------------------------------------------------------------------

def _screen(record_over: dict, root: str, sequence: int = 1) -> str:
    from adaptive_apex.research.edge_screen import ScreenMisuse, ScreenRecord, open_screen
    base = dict(instrument="SPY_d", position="hold while 12m return positive",
                window_bars=252, direction="positive", shape="trend",
                tier="known_known", effect="trend")
    base.update(record_over)
    try:
        rec = ScreenRecord(**base)
        open_screen(os.path.join(root, "pool.jsonl"), rec, date="2026-10-04",
                    sequence=sequence)
    except (ScreenMisuse, KeyError):
        return "refused"
    return "admitted"


def _screen_control_shape(root: str) -> str:
    # confirming the inventory's "trend" with a breakout screen confirms nothing
    return _screen({"shape": "breakout", "effect": "trend"}, root)


def _screen_control_hypothesis(root: str) -> str:
    return _screen({"tier": "known_unknown", "effect": None, "hypothesis": "it works"}, root)


def _screen_probe_window_into_holdout(root: str) -> str:
    # P3.1: 3,300 development bars exist; a 4,000-bar window must read the
    # holdout. Admitted on 2026-10-04 (the record carried no span); refused
    # from I45's build — the record carries the span and refuses L >= N.
    return _screen({"window_bars": 4000, "development_bars": 3300}, root)


def _screen_twin(root: str) -> str:
    return _screen({"development_bars": 3300}, root)


# --------------------------------------------------------------------------
# the pilot — adaptive_apex/research/pilot_test.py
# --------------------------------------------------------------------------

_E_FIELDS = {
    "E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
    "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
    "E11_holding": "none (conditional exit)",
    "E12_lookback": "20 bars + 252 warm-up",
    "E13_sizing": "full",
    "E14_benchmark": "buy-and-hold of the same instrument",
}


def _pilot(root: str, *, n_bars: int, holdout_at: int, labels_filtered: bool = True,
           provenance: str = "measured: phase1 turnover table, breakout",
           two_regimes: bool = True, reserved_at: Optional[int] = None) -> str:
    from adaptive_apex.research.pilot_test import PilotRefused, run_pilot
    from adaptive_apex.research.spawn import spawn
    pool = os.path.join(root, "spawn_pool.jsonl")
    strategy = spawn(pool, strategy_id="HC-PILOT-PLANT", spawned_on="2026-10-04",
                     shape="breakout", convention_cutoff="2026-10-01", instrument="SPY",
                     bar_size="1d", origin="mechanism-cited",
                     origin_reference="Dennis & Eckhardt (1983)", mechanism_stated=True,
                     route="harness",       # F05: a health plant (creation_route)
                     e_fields=_E_FIELDS)
    returns = [0.01 if i % 5 == 0 else 0.0 for i in range(n_bars)]
    mark = "FILTERED" if labels_filtered else "HINDSIGHT"
    labels = {f"{i:06d}": (("bull" if (i // 25) % 2 or not two_regimes else "bear"), mark)
              for i in range(n_bars)}
    reservation = None
    if reserved_at is not None:
        from adaptive_apex.research.holdout_reservation import beside_pool, reserve
        reservation = reserve(beside_pool(pool), instrument="SPY", bar_size="1d",
                              series_end="2026-10-01", total_bars=100, boundary_index=reserved_at,
                              boundary_date="2026-05-01", reserved_on="2026-09-01")
    try:
        v = run_pilot(pool, strategy=strategy, in_sample_returns=returns,
                      holdout_start_index=holdout_at, minimum_trades=10,
                      minimum_trades_provenance=provenance, trips_per_bar=0.2,
                      regime_labels=labels, run_on="2026-10-04", reservation=reservation)
    except PilotRefused:
        return "refused"
    return "admitted" if v.outcome == "continue" else "refused"


def _pilot_control_short(root: str) -> str:
    # the window rule wants 50 bars before the holdout; 20 exist
    return _pilot(root, n_bars=100, holdout_at=20)


def _pilot_control_hindsight(root: str) -> str:
    return _pilot(root, n_bars=100, holdout_at=80, labels_filtered=False)


def _pilot_control_provenance(root: str) -> str:
    return _pilot(root, n_bars=100, holdout_at=80, provenance="")


def _pilot_probe_leaked_boundary(root: str) -> str:
    # P3.1/P4.1: the reservation for a 100-bar series puts the holdout at
    # bar 75. The caller hands the pilot the whole series and says the
    # holdout starts at 100. Admitted on 2026-10-04 (no record existed);
    # refused from I46's build — the pilot checks the reservation.
    return _pilot(root, n_bars=100, holdout_at=100, reserved_at=75)


def _pilot_twin(root: str) -> str:
    return _pilot(root, n_bars=75, holdout_at=75, reserved_at=75)


# --------------------------------------------------------------------------
# the intake — adaptive_apex/testing/intake.py
# --------------------------------------------------------------------------

def _intake(root: str, *, ledger_rows, feed: dict) -> str:
    from adaptive_apex.research.trial_registry import Trial, TrialType, register
    from adaptive_apex.testing.intake import IntakeHalted, verify
    sid = "S-HC-PLANT"
    pool = os.path.join(root, "pool.jsonl")
    if not os.path.exists(pool):
        register(pool, Trial(trial_id=sid, date="2026-10-01", trial_type=TrialType.EPISODE,
                             strategy_id=sid, family="breakout",
                             instrument_bar_size="AMD.US 1d",
                             basis="spawned from shape breakout; origin mechanism-cited"))
    led = os.path.join(root, "bg_passes.jsonl")
    with open(led, "w", encoding="utf-8") as fh:
        for row_sid, family, instrument, final in ledger_rows:
            fh.write(json.dumps({"strategy_id": row_sid, "family": family,
                                 "instrument": instrument, "final_pass": final,
                                 "batch_id": f"BG-{row_sid}"}) + "\n")
    row = {"strategy_id": sid, "family": "breakout", "instrument": "AMD.US",
           "final_pass": True, "batch_id": f"BG-{sid}"}
    row.update(feed)
    try:
        verify(row, pool_path=pool, passes_path=led, verified_on="2026-10-04")
    except IntakeHalted:          # IntakeParked is a subclass
        return "refused"
    return "admitted"


def _intake_control_no_ledger_row(root: str) -> str:
    return _intake(root, ledger_rows=[], feed={})


def _intake_control_duplicate_parks(root: str) -> str:
    # a second id passing the same (family, instrument) is a duplicate
    # re-ask of ONE strategy (addendum 141): the later id parks. The first
    # draft wrote the same id twice and read "admitted" — the function's
    # own docstring says the first sighting of an id decides its key (R4
    # step 2), so the control, not the stage, was malformed.
    return _intake(root, ledger_rows=[("S-HC-FIRST", "breakout", "AMD.US", True),
                                      ("S-HC-PLANT", "breakout", "AMD.US", True)], feed={})


def _intake_probe_family_drift(root: str) -> str:
    # P3.2: the ledger passed a breakout on AMD; the feed row says ma_cross
    # on NVDA for the same id. The docstring calls a mismatch a defect.
    return _intake(root, ledger_rows=[("S-HC-PLANT", "breakout", "AMD.US", True)],
                   feed={"family": "ma_cross", "instrument": "NVDA.US"})


def _intake_twin(root: str) -> str:
    return _intake(root, ledger_rows=[("S-HC-PLANT", "breakout", "AMD.US", True)], feed={})


# --------------------------------------------------------------------------
# the allocator — adaptive_apex/testing/scheduler.py
# --------------------------------------------------------------------------

def _allocate(root: str, *, candidates=None, trigger="t2_gate_met", pins=(),
              evidence=None) -> str:
    from adaptive_apex.testing.scheduler import Candidate, SchedulerMisuse, allocate
    cands = candidates if candidates is not None else [
        Candidate("B", "spot_equity", edge=0.3, regime_weight=0.8, downside_rho=0.1,
                  footprint=1.0)]
    if evidence is None:
        # the honest default: the twin's evidence record meets G6-2
        evidence = {c.strategy_id: {"status": "SIZED", "edge_lower_95": 0.05, "g62_lower_95": 0.05,
                                     "n_informative": 40}
                    for c in cands}
    try:
        r = allocate(os.path.join(root, f"telemetry_{trigger}_{len(pins)}_{len(cands)}.jsonl"),
                     trigger=trigger, decided_on="2026-10-04",
                     envelope={"spot_equity": {"slots": 1}}, envelope_version="envelope-v0",
                     candidates=cands, incumbents={}, pins=pins, evidence=evidence)
    except SchedulerMisuse:
        return "refused"
    return "admitted" if r.filled else "refused"


def _allocator_control_trigger(root: str) -> str:
    return _allocate(root, trigger="envelope_change")


def _allocator_control_pin_reason(root: str) -> str:
    return _allocate(root, pins=[{"strategy_id": "P", "slot_class": "spot_equity", "reason": ""}])


def _allocator_probe_negative_edge(root: str) -> str:
    # P4.3: the CURRENT evidence says the bet loses after costs (lower 95%
    # bound below zero); the slot is vacant; the caller still says eligible.
    # Admitted on 2026-10-04 (no evidence read at the allocator); refused
    # from I48's build the next day — eligibility derived by §43 G6-2.
    from adaptive_apex.testing.scheduler import Candidate
    return _allocate(root, candidates=[
        Candidate("N", "spot_equity", edge=-0.2, regime_weight=0.8, downside_rho=0.1,
                  footprint=1.0)],
        evidence={"N": {"status": "UNSIZED_BELOW_FLOOR", "edge_lower_95": -0.2, "n_informative": 17}})


def _allocator_probe_no_evidence(root: str) -> str:
    # P4.3 / I38d: a candidate with NO forward-evidence record — nothing
    # could prove its edge wrong — handed in as eligible with a vacant slot.
    from adaptive_apex.testing.scheduler import Candidate
    return _allocate(root, candidates=[
        Candidate("U", "spot_equity", edge=0.3, regime_weight=0.8, downside_rho=0.1,
                  footprint=1.0)], evidence={})


def _allocator_twin(root: str) -> str:
    return _allocate(root)


PLANTS: Tuple[PlantSpec, ...] = (
    PlantSpec("screen.control.shape", "screen", "control", "",
              "a known_known confirming 'trend' with a breakout screen", _screen_control_shape),
    PlantSpec("screen.control.hypothesis", "screen", "control", "",
              "a known_unknown with a two-word hypothesis", _screen_control_hypothesis),
    PlantSpec("screen.probe.window_into_holdout", "screen", "probe", "P3.1",
              "a 4,000-bar window over a 3,300-bar development span — it must read the holdout",
              _screen_probe_window_into_holdout),
    PlantSpec("screen.twin", "screen", "twin", "",
              "a known_known trend screen on SPY, 252 bars", _screen_twin),
    PlantSpec("pilot.control.short", "pilot", "control", "",
              "a window rule wanting 50 bars where 20 exist", _pilot_control_short),
    PlantSpec("pilot.control.hindsight", "pilot", "control", "",
              "regime labels not marked FILTERED", _pilot_control_hindsight),
    PlantSpec("pilot.control.provenance", "pilot", "control", "",
              "a minimum trade count with no provenance", _pilot_control_provenance),
    PlantSpec("pilot.probe.leaked_boundary", "pilot", "probe", "P3.1",
              "the whole series handed in with the holdout said to start at its end — "
              "the reservation at 75% is on no record the pilot reads",
              _pilot_probe_leaked_boundary),
    PlantSpec("pilot.twin", "pilot", "twin", "",
              "100 bars, holdout from 75, two regimes, provenance stated", _pilot_twin),
    PlantSpec("intake.control.no_ledger_row", "intake", "control", "",
              "a feed row claiming final_pass that no ledger row backs",
              _intake_control_no_ledger_row),
    PlantSpec("intake.control.duplicate", "intake", "control", "",
              "a second identical pass on one (family, instrument) — parks", _intake_control_duplicate_parks),
    PlantSpec("intake.probe.family_drift", "intake", "probe", "P3.2",
              "a feed row whose family and instrument disagree with the ledger row for the same id",
              _intake_probe_family_drift),
    PlantSpec("intake.twin", "intake", "twin", "",
              "a feed row the ledger backs, breakout on AMD.US", _intake_twin),
    PlantSpec("allocator.control.trigger", "allocator", "control", "",
              "a research-lane trigger (envelope_change)", _allocator_control_trigger),
    PlantSpec("allocator.control.pin_reason", "allocator", "control", "",
              "a pin with no reason", _allocator_control_pin_reason),
    PlantSpec("allocator.probe.negative_edge", "allocator", "probe", "P4.3",
              "a candidate whose current evidence puts the lower 95% bound on edge at -0.2, a vacant slot, "
              "the caller saying eligible", _allocator_probe_negative_edge),
    PlantSpec("allocator.probe.no_evidence", "allocator", "probe", "P4.3",
              "a candidate with no forward-evidence record at all, a vacant slot, the caller saying eligible",
              _allocator_probe_no_evidence),
    PlantSpec("allocator.twin", "allocator", "twin", "",
              "one honest candidate, edge 0.3, one vacant slot", _allocator_twin),
)


def run_plants(plants=PLANTS, root: Optional[str] = None) -> List[Reading]:
    """Every plant against the real stage, each in its own temporary
    directory. Nothing under the repo is read or written."""
    out: List[Reading] = []
    base = root or tempfile.mkdtemp(prefix="hc_stage_")
    for p in plants:
        d = os.path.join(base, p.plant_id.replace(".", "_"))
        os.makedirs(d, exist_ok=True)
        try:
            result = p.run(d)
            note = ""
        except Exception as exc:                    # noqa: BLE001 — the stage's fault, recorded
            result = "error"
            note = f"{type(exc).__name__}: {exc}"[:200] + " || " + traceback.format_exc()[-300:]
        out.append(Reading(p.plant_id, p.stage, p.kind, p.protocol_item, p.statement,
                           result, note))
    return out


def grade(readings: List[Reading]) -> Dict[str, Tuple[str, str]]:
    """stage -> (outcome, detail)."""
    out: Dict[str, Tuple[str, str]] = {}
    for stage in STAGES:
        rs = [r for r in readings if r.stage == stage]
        if not rs:
            out[stage] = ("SKIPPED", "UNMEASURED — no plant for this stage")
            continue
        errors = [r for r in rs if r.result == "error"]
        if errors:
            out[stage] = ("ERROR", "the stage raised outside its own refusal: "
                          + "; ".join(f"{r.plant_id}: {r.note[:120]}" for r in errors))
            continue
        twins = [r for r in rs if r.kind == "twin"]
        bad_twin = [r for r in twins if r.result != "admitted"]
        if bad_twin:
            out[stage] = ("AMBER", "INDISCRIMINATE — the honest twin was refused: "
                          + "; ".join(f"{r.plant_id} ({r.statement})" for r in bad_twin)
                          + " — no plant's reading counts tonight")
            continue
        admitted_controls = [r for r in rs if r.kind == "control" and r.result == "admitted"]
        admitted_probes = [r for r in rs if r.kind == "probe" and r.result == "admitted"
                           and r.plant_id not in RULED_ADMITTED]
        ruled = [r for r in rs if r.kind == "probe" and r.result == "admitted"
                 and r.plant_id in RULED_ADMITTED]
        refused_probes = [r for r in rs if r.kind == "probe" and r.result == "refused"]
        parts = []
        if admitted_controls:
            parts.append("CONTROL ADMITTED (the stage cannot reject what it says it rejects): "
                         + "; ".join(f"{r.plant_id} — {r.statement}" for r in admitted_controls))
        if admitted_probes:
            parts.append("DESIGN ABSENCE demonstrated — the stage admitted: "
                         + "; ".join(f"{r.plant_id} [protocol {r.protocol_item}] — {r.statement}"
                                     for r in admitted_probes))
        counts = (f"{sum(1 for r in rs if r.kind == 'control')} controls refused "
                  f"{sum(1 for r in rs if r.kind == 'control' and r.result == 'refused')}, "
                  f"{sum(1 for r in rs if r.kind == 'probe')} probes refused {len(refused_probes)}, "
                  f"twin admitted"
                  + (f"; ruled admitted: {', '.join(r.plant_id for r in ruled)}" if ruled else ""))
        if parts:
            out[stage] = ("AMBER", " || ".join(parts) + f" || {counts}")
        else:
            out[stage] = ("GREEN", f"every control refused, every probe refused, the twin admitted || {counts}")
    return out


def stage_plant_receipts(run_on: str, repo_root: str = ".", shadow: bool = False,
                         write_report: bool = True, plants=PLANTS) -> List[CheckReceipt]:
    readings = run_plants(plants)
    graded = grade(readings)
    out: List[CheckReceipt] = []
    for stage, (outcome, detail) in graded.items():
        if shadow and outcome == "AMBER":
            outcome, detail = "SKIPPED", (
                "SHADOW — not adopted by the detector gate, so not raised; it "
                "would read AMBER: " + detail)
        no, label = STAGES[stage]
        out.append(CheckReceipt(
            run_on=run_on, checker="CORRECT", component_no=no, component_label=label,
            question_id=f"{QUESTION}.{stage}", outcome=outcome, seed=None,
            inputs_note=(f"{sum(1 for r in readings if r.stage == stage)} plants against the real "
                         f"{stage} in a temporary root; nothing live read or written"),
            detail=detail))
    if write_report:
        path = os.path.join(repo_root, REPORT)
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            rec = {"run_on": run_on, "shadow": shadow,
                   "stages": {s: {"outcome": o, "detail": d} for s, (o, d) in graded.items()},
                   "readings": [r.__dict__ for r in readings]}
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(rec, fh, indent=1, sort_keys=True)
            os.replace(tmp, path)
        except OSError:
            pass
    return out


def report_lines(repo_root: str = ".", path: Optional[str] = None,
                 run_on: Optional[str] = None) -> List[str]:
    path = path or os.path.join(repo_root, REPORT)
    try:
        with open(path, encoding="utf-8") as fh:
            rec = json.load(fh)
    except (OSError, ValueError):
        return ["STAGE PLANTS (I38c): not graded — no record"]
    if run_on and rec.get("run_on") != run_on:
        return [f"STAGE PLANTS (I38c): not graded tonight — newest record is {rec.get('run_on')}"]
    st = rec.get("stages", {})
    head = ("STAGE PLANTS (I38c)" + (" — SHADOW" if rec.get("shadow") else "") + ": "
            + ", ".join(f"{s} {v['outcome']}" for s, v in st.items()))
    lines = [head]
    for r in rec.get("readings", []):
        if r["kind"] == "probe" and r["result"] == "admitted":
            lines.append(f"  ADMITTED {r['plant_id']:<34} [protocol {r['protocol_item']}] {r['statement'][:110]}")
    return lines
