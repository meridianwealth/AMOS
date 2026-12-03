"""Gate adaptability — measure everything, recommend only, change nothing.
Build step 22's H45 surface.

H45 STATUS: RATIFIED by Hussain 2026-09-09 (ledger addendum 222) — the
research resolution below was confirmed the same day it was made; the
provisional marker came off in that act. The research record stays here
verbatim because it is the ruling's basis (R1):

FOR the conservative default (decide-grade sources):
* ANSI/ISA-18.2 and IEC 62682 (standards in force — grade A): mature
  safety practice separates continuous automated DETECTION from setpoint
  CHANGE; an alarm setpoint changes only through rationalization against
  the philosophy document plus authorized management-of-change — never by
  the monitoring system that observes it.
* White 2000 (Reality Check) / Hansen 2005 (SPA) — grade A, already wired
  in this estate (research/hansen_spa.py): evaluation criteria adapted
  after seeing outcomes invalidate the inference; a gate that self-weakens
  on observed results is data snooping by construction.
* Estate rulings in force (binding): never-lower-a-floor;
  evidence-parameters-untouchable.

CONTRARY, read and graded (the instruction's own requirement):
* Gama et al. 2014, "A survey on concept drift adaptation", ACM Computing
  Surveys (peer-reviewed, heavily replicated — grade A): static thresholds
  genuinely fail under drift; adaptive detection is necessary in
  nonstationary streams.
* Parasuraman-Sheridan-Wickens 2000; Calhoun 2011 (grade A, on file from
  the H38 research pass): adaptive automation beats static allocation.

SYNTHESIS (what this module implements): the contrary literature justifies
ADAPTIVE MEASUREMENT — continuously measuring each gate's validity,
false negatives, false positives, and regime dependence, so drift in a
gate's operating characteristics is DETECTED — and does not justify the
measuring system applying its own threshold changes. Adaptivity lives in
detection and recommendation; authority lives in governance. Every
recommendation this module emits routes as FIX CLASS G (owner +
governance); evidence parameters stay outside every envelope; no floor is
ever lowered here or to make a result pass; no gate is weakened to
generate trades. There is deliberately no code path from a measurement to
a threshold.

WIRE, DO NOT DUPLICATE: false-negative measurement uses passed-over
counterfactuals of the same kind the allocator already writes (M-R7's
paper-counterfactual pattern) and the planted worlds the CORRECT checker
already owns; this module consumes their outcome records, it re-implements
neither.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

from .finding import Finding, REQUIRED_VERIFICATION, stable_finding_id
from .ledger import CheckReceipt

#: The recommendation vocabulary (H45's ruled list). RECOMMENDATIONS,
#: never actions — the route is fix class G for every one of them.
GATE_MODES = ("hard", "soft", "weighted", "hybrid", "regime-conditional",
              "shadow", "removed")


@dataclass(frozen=True)
class GateObservation:
    """One decided case with known ground truth — a planted-world case or
    a matured passed-over counterfactual. ``truth_positive`` is whether
    the candidate SHOULD have passed by the ground truth; ``gate_passed``
    what the gate did; ``regime`` the label in force."""
    gate: str
    truth_positive: bool
    gate_passed: bool
    regime: str
    source: str          #: "planted:<world>" or "counterfactual:<ledger>".


@dataclass(frozen=True)
class GateMeasurement:
    gate: str
    n: int
    false_negative_rate: Optional[float]   #: None below the floor.
    false_positive_rate: Optional[float]
    regime_dependence: Dict[str, float]    #: regime -> FN rate, where measurable.
    basis: str


#: Minimum decided cases per rate before a number is quoted — the estate's
#: matured-N floor (M-R2/M-R3's 20, nothing new chosen).
MEASUREMENT_FLOOR = 20


def measure_gate(gate: str,
                 observations: Sequence[GateObservation]) -> GateMeasurement:
    obs = [o for o in observations if o.gate == gate]
    positives = [o for o in obs if o.truth_positive]
    negatives = [o for o in obs if not o.truth_positive]
    fn = (sum(1 for o in positives if not o.gate_passed) / len(positives)
          if len(positives) >= MEASUREMENT_FLOOR else None)
    fp = (sum(1 for o in negatives if o.gate_passed) / len(negatives)
          if len(negatives) >= MEASUREMENT_FLOOR else None)
    regime_dep: Dict[str, float] = {}
    for regime in sorted({o.regime for o in obs}):
        rpos = [o for o in positives if o.regime == regime]
        if len(rpos) >= MEASUREMENT_FLOOR:
            regime_dep[regime] = (sum(1 for o in rpos if not o.gate_passed)
                                  / len(rpos))
    return GateMeasurement(
        gate=gate, n=len(obs), false_negative_rate=fn,
        false_positive_rate=fp, regime_dependence=regime_dep,
        basis=f"{len(positives)} truth-positives / {len(negatives)} "
              f"truth-negatives; floor {MEASUREMENT_FLOOR} per rate; "
              "sources: " + ", ".join(sorted({o.source for o in obs})))


def gate_receipt(run_on: str, m: GateMeasurement) -> CheckReceipt:
    if m.false_negative_rate is None and m.false_positive_rate is None:
        detail = (f"gate {m.gate}: unmeasured — {m.n} decided cases "
                  f"below the {MEASUREMENT_FLOOR}-per-rate floor")
        outcome = "SKIPPED"
    else:
        parts = []
        if m.false_negative_rate is not None:
            parts.append(f"FN={m.false_negative_rate:.2f}")
        if m.false_positive_rate is not None:
            parts.append(f"FP={m.false_positive_rate:.2f}")
        if len(m.regime_dependence) > 1:
            for r, v in m.regime_dependence.items():
                parts.append(f"FN[{r}]={v:.2f}")
        else:
            # one label is no breakdown: FN[only] would restate FN as if a
            # regime had been measured (F193 / CL-748: plants carry none)
            parts.append("regime dependence UNMEASURED (one regime label)")
        detail = f"gate {m.gate}: " + " ".join(parts)
        outcome = "GREEN"    # a measurement is information, not an alarm
    return CheckReceipt(
        run_on=run_on, checker="CAPABILITY", component_no=30,
        component_label="Judge gates 1–5", question_id=f"H45.{m.gate}",
        outcome=outcome, seed=None, inputs_note=m.basis, detail=detail)


def recommend(run_on: str, m: GateMeasurement, mode: str,
              reasoning: str) -> Finding:
    """A recommendation is a FINDING routed fix class G — the only thing
    this surface may produce beyond measurements. It cannot change a
    gate; it cannot be constructed without measured evidence; and the
    'removed'/'soft' directions carry the no-weakening do-nots
    explicitly."""
    if mode not in GATE_MODES:
        raise ValueError(f"mode {mode!r} is not one of {GATE_MODES}")
    if m.false_negative_rate is None and m.false_positive_rate is None:
        raise ValueError(
            "recommendation refused: the gate is unmeasured — a "
            "recommendation without measurement is an opinion (H45)")
    return Finding(
        finding_id=stable_finding_id("CAP", "gate", str(m.gate), mode),
        run_on=run_on, seed=None, component_no=30,
        component_label="Judge gates 1–5", loop="CREATION LOOP",
        lens="CAPABILITY",
        symptom=f"gate {m.gate}: measured operating characteristics "
                f"support considering mode {mode!r}",
        question_ids=[f"H45.{m.gate}"],
        evidence=[m.basis,
                  f"FN={m.false_negative_rate} FP={m.false_positive_rate} "
                  f"regime={m.regime_dependence}"],
        likely_cause=reasoning,
        fix_class="G",
        safe_change_envelope="NONE here — every gate change is fix class "
                             "G (owner + governance); evidence parameters "
                             "are outside every envelope",
        verification_required=sorted(REQUIRED_VERIFICATION),
        do_not=["no floor is lowered by the checker or to make a result "
                "pass", "no gate is weakened to generate trades (H45)"],
        gap_class="G11",
        decision={"choice": "escalate",
                  "what": f"a governance ruling on gate {m.gate} mode "
                          f"{mode!r}",
                  "why": reasoning,
                  "how": "owner + governance route (fix class G); the "
                         "measurement travels with the ask",
                  "next_test": "the ruling lands (either way) and the "
                               "gate's measured rates continue on chart"})


# --------------------------------------------------------------------------
# THE CALLER (F193 / CL-748, 2026-11-19) — H45 measured every night
# --------------------------------------------------------------------------
# THE GAP, NAMED BEFORE THE BUILD (R3). Everything above was built and
# ratified (addendum 222) and nothing called it: no loop, no nightly and no
# check imported this module, the harness ledger held no H45 receipt, and
# full_assurance listed it for coverage only. So the doors' false rejections
# were never measured, and H45's "a recommendation without measurement is
# an opinion" had nothing to stand on.
#
# WHERE THE TRUTH COMES FROM, AND WHERE IT DOES NOT. The ground truth this
# measurement needs is "should this candidate have passed". The sealed-plant
# harness (`plant_weekly`, I23) has it: it drives the REAL judge over
# synthetic instruments whose class was sealed before the judge looked.
#   * TREND is owed a pass, but only by the TREND families: the harness's own
#     author (scripts/plant_strategies.py) says TREND is "the edge the trend
#     families are FOR; reversal families should not own it".
#   * NULL is owed a fail by every family (no edge was planted).
#   * DRIFT and DECAY carry no per-candidate truth here, for the reasons
#     `plant_weekly.NOT_POWER` names; they are left out, never guessed.
# LIVE cells carry no truth at all: no rejected creation cell is followed
# forward to a matured outcome (0 ALLOC- batches, 0 paper_replay rows). That
# absence is a fault of its own, logged from this build; every receipt here
# says it measures the PLANTS, so no reader can take it for the live rate.
#
# THE WINDOW. The newest sound seeds, as FEW as reach the ruled
# MEASUREMENT_FLOOR on BOTH rates of the pipeline's final verdict — no new
# number. One seed holds 12 owed TREND cells, under the floor of 20, so the
# window is two seeds today; the seeds are named in every receipt's basis so
# a judge change between them is visible.
#
# WHAT IT DOES NOT DO. It changes no gate, recommends nothing on its own,
# and never alarms: a measurement is information (H45), so each gate's
# receipt is GREEN with its figures or SKIPPED below the floor.

#: The trend families of the harness (its DEFAULT_FAMILIES minus its two
#: reversion families); pinned against the script by a test.
#: R-F193-1 C' (2026-12-03, research/R-F193-readings-four-steps.md): this is no
#: longer what `_owed` reads. `_owed` reads the RATIFIED shape map through
#: `plant_weekly.owed_to`; this copy stays because tests and the CL-748 gate read
#: it, and tests/test_rf193_readings.py pins it EQUAL to the map's continuation
#: set over the harness's families, so it cannot drift unseen.
TREND_FAMILIES = ("breakout", "ts_momentum")

#: The seven G1 doors, copied from `research.robustness_gate.GATE_ONE_DOORS`
#: and pinned equal to it by a test (a health module stays import-light).
G1_DOORS = ("sample_sufficiency", "parameter_plateau", "regime_lag",
            "cost_speed_limit", "kc1_risk_gate", "kc2_return_floor",
            "kc3_fragility")

#: Every gate measured on the plants: the seven G1 doors, G1 as a whole,
#: KC4's SPA test, and the pipeline's final verdict.
PLANT_GATES = G1_DOORS + ("G1", "KC4", "final")

#: Every receipt states where its truth came from.
TRUTH_NOTE = ("ground truth: the SEALED PLANTS only (TREND owed a pass by the "
              "families the ratified shape map files as continuation, NULL owed a "
              "fail; a family the map does not know is left out); live cells carry "
              "no truth, so this is not the doors' live false-rejection rate")

#: The regime a plant row is measured under: the harness labels none.
PLANT_REGIME = "unlabelled"


def _owed(cls: str, family: str) -> Optional[bool]:
    """True when the planted truth owes this candidate a pass, False when it
    owes a fail, None when the truth says nothing about it.

    R-F193-1 C' (PROVISIONAL, research/R-F193-readings-four-steps.md section 3):
    the family's bias is read from the RATIFIED shape map (map version 2) through
    `plant_weekly.owed_to`, the reading the power line uses (F20 / CL-879), never
    from a list or a name. TREND is owed a pass by a continuation family; a
    reversion family's TREND cell carries NO truth (the plant says reversal
    families "should not own it", which is not a fail). A family the map does not
    know carries no truth in either class: it is left out, and
    `unknown_families` names it in every receipt."""
    from . import plant_weekly as PW
    trend = PW.owed_to("TREND", family)
    if trend is None:                         # the map does not know the family
        return None
    if cls == "NULL":
        return False
    if cls == "TREND":
        return True if trend else None
    return None


def unknown_families(rows: Sequence[dict]) -> List[str]:
    """The families among `rows` the ratified shape map does not know (R-F193-1
    C'): their cells are left out by `_owed`, and they are named, never guessed."""
    from . import plant_weekly as PW
    return sorted({str(r.get("family")) for r in rows
                   if r.get("family") is not None
                   and PW.owed_to("TREND", str(r.get("family"))) is None})


def window_age(seeds: Sequence[int], run_on: str) -> Optional[int]:
    """Days from the window's newest seed to the run day (R-F193-2 A'). A seed is
    its run day (`plant_weekly.fresh_seed`), so the age comes from the record and
    `run_on`, never a clock. None when either is not a day. No threshold reads it:
    it is stated, and a stale harness is HC.plants.harness's to alarm (CL-1028)."""
    import datetime as _dt
    try:
        s = str(max(seeds))
        newest = _dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))
        day = _dt.date.fromisoformat(str(run_on)[:10])
    except (ValueError, TypeError):
        return None
    return (day - newest).days


def _gate_passed(row: dict, gate: str) -> Optional[bool]:
    if gate == "G1":
        state = row.get("g1_state")
        return None if state is None else state == "PASSED"
    if gate in ("KC4", "final"):
        v = row.get("kc4_pass" if gate == "KC4" else "final")
        return None if v is None else bool(v)
    state = (row.get("g1_doors") or {}).get(gate)
    # CANNOT_EVALUATE refuses the candidate exactly as FAILED does
    return None if state is None else state == "PASSED"


def plant_observations(rows: Sequence[dict], by_symbol: Dict[str, dict],
                       seed: int) -> List[GateObservation]:
    """One observation per (honest judged row with a truth, gate)."""
    out: List[GateObservation] = []
    for r in rows:
        if r.get("trap", "none") != "none":
            continue
        if str(r.get("judgement", "")).startswith("RAISED"):
            continue
        t = by_symbol.get(r.get("symbol"))
        if t is None:
            continue
        owed = _owed(str(t.get("class")), str(r.get("family")))
        if owed is None:
            continue
        for gate in PLANT_GATES:
            passed = _gate_passed(r, gate)
            if passed is None:
                continue
            out.append(GateObservation(gate=gate, truth_positive=owed,
                                       gate_passed=passed, regime=PLANT_REGIME,
                                       source=f"planted:{seed}"))
    return out


def plant_window(plants_dir: str):
    """(seeds, observations, broken): the newest sound seeds, as few as reach
    the floor on both of `final`'s rates, or every sound seed when even all
    of them do not. A seed whose seal is broken is skipped and named."""
    from . import plant_weekly as PW
    seeds: List[int] = []
    broken: List[str] = []
    obs: List[GateObservation] = []
    for seed in PW.complete_seeds(plants_dir, sound=True):
        try:
            by_symbol = PW.sealed_truth(seed, plants_dir)
            rows = PW.verdict_rows(seed, plants_dir)
        except (OSError, ValueError, KeyError) as exc:
            broken.append(f"{seed}: {type(exc).__name__}: {str(exc)[:80]}")
            continue
        seeds.append(seed)
        obs.extend(plant_observations(rows, by_symbol, seed))
        fin = [o for o in obs if o.gate == "final"]
        if (sum(1 for o in fin if o.truth_positive) >= MEASUREMENT_FLOOR
                and sum(1 for o in fin if not o.truth_positive) >= MEASUREMENT_FLOOR):
            break
    return seeds, obs, broken


def _plain(run_on: str, outcome: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=30,
                        component_label="Judge gates 1–5", question_id="H45.plants",
                        outcome=outcome, seed=None, inputs_note=TRUTH_NOTE,
                        detail=detail)


def measurement_receipts(run_on: str, repo_root: str = ".") -> List[CheckReceipt]:
    """H45's nightly reading: one receipt per gate in PLANT_GATES, each GREEN
    with its rates or SKIPPED below the floor; one SKIPPED `H45.plants`
    receipt when no sound seed exists. Never raises into the nightly."""
    import os
    plants = os.path.join(repo_root, "data", "plants")
    try:
        seeds, obs, broken = plant_window(plants)
    except Exception as exc:                       # noqa: BLE001
        return [_plain(run_on, "ERROR",
                       f"could not read the plants: {type(exc).__name__}: {exc}")]
    if not seeds:
        return [_plain(run_on, "SKIPPED",
                       "UNMEASURED — no sound sealed-plant run exists"
                       + (f"; seal broken: {'; '.join(broken)}" if broken else ""))]
    window = (f"seeds {', '.join(str(s) for s in seeds)} (the newest sound seeds, "
              f"as few as reach the floor of {MEASUREMENT_FLOOR})"
              + (f"; skipped, seal broken: {'; '.join(broken)}" if broken else ""))
    # R-F193-2 A' (PROVISIONAL): the window states its age and whether it blends weeks
    age = window_age(seeds, run_on)
    if age is not None:
        window += (f"; window age {age} days (newest seed {max(seeds)} against run day "
                   f"{str(run_on)[:10]}; {len(seeds)} seed(s)"
                   + (", a blend of weeks" if len(seeds) > 1 else "") + ")")
    # R-F193-1 C' (PROVISIONAL): a family the shape map does not know is left out, and named
    from . import plant_weekly as PW
    unknown: List[str] = []
    for s in seeds:
        try:
            unknown += unknown_families(PW.verdict_rows(s, plants))
        except (OSError, ValueError):
            continue
    if unknown:
        window += ("; families the shape map does not know, left out: "
                   + ", ".join(sorted(set(unknown))))
    out: List[CheckReceipt] = []
    for gate in PLANT_GATES:
        r = gate_receipt(run_on, measure_gate(gate, obs))
        out.append(CheckReceipt(
            run_on=r.run_on, checker=r.checker, component_no=r.component_no,
            component_label=r.component_label, question_id=r.question_id,
            outcome=r.outcome, seed=None,
            inputs_note=f"{TRUTH_NOTE}; {window}; {r.inputs_note}",
            detail=r.detail))
    return out
