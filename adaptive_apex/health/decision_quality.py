"""H71 — decision quality apart from outcome (v10 step 32).

THE GAP, NAMED BEFORE THE BUILD (R3): the estate scored OUTCOMES
(verdict maturation, vindication rates) but never the DECISION as made
under point-in-time information — so a wrong call rescued by luck was
never flagged (the sim's B3 class: 51 damage-days of defects that bite
later), and a right call punished by variance looked like failure.
Symmetrically, a no-trade had no vocabulary: a Sharia veto, an empty
opportunity set, and a suppressed signal all collapsed into "nothing
happened". What this mechanism does that the planted checks do not
require: the quadrant and no-action classifications are importable
vocabulary wiring the EXISTING gate ledger and allocator
counterfactuals (H71's own no-new-machinery clause), and correct
no-trades are preserved as positive evidence rows, not absences.

Determinism: pure functions over caller-supplied records.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional, Tuple

from .finding import FindingMalformed
from .vocabulary import NonEvent, classify_non_event

#: The two-axis quadrants (H71). Luck is a finding; unlucky-right is not.
QUADRANTS = (
    "CORRECT_DECISION_GOOD_OUTCOME",
    "WRONG_DECISION_GOOD_OUTCOME",      # luck — still a finding
    "CORRECT_DECISION_ADVERSE_OUTCOME", # variance — not a failure
    "WRONG_DECISION_ADVERSE_OUTCOME",
)

#: The ten no-action classes (H71's ruled list).
NO_ACTION_CLASSES = (
    "no_opportunity", "ineligible", "correctly_rejected", "suppressed",
    "unobservable", "no_coverage", "edge_insufficient_after_costs",
    "risk_limited", "capital", "execution",
)


@dataclass(frozen=True)
class DecisionRecord:
    """A material decision as it was MADE: the point-in-time information
    context is mandatory — judging a decision on information that
    arrived later is hindsight, the exact defect H71 forbids."""
    decision_id: str
    what_was_decided: str
    pit_information: str          #: what was knowable at decision time
    decision_correct_under_pit: bool
    basis: str

    def __post_init__(self):
        if not self.pit_information.strip():
            raise FindingMalformed(
                "a decision judged without its point-in-time information "
                "context is judged by hindsight (H71)")
        if not self.basis.strip():
            raise FindingMalformed("R1: basis never blank")


def classify_outcome(decision: DecisionRecord,
                     outcome_good: bool) -> Tuple[str, Optional[str]]:
    """(quadrant, finding_line). Outcome-only attribution is forbidden:
    the quadrant needs BOTH axes, and two quadrants carry lines the
    outcome alone would never produce — luck is a finding, and
    unlucky-but-right is explicitly not a failure."""
    if decision.decision_correct_under_pit and outcome_good:
        return ("CORRECT_DECISION_GOOD_OUTCOME", None)
    if not decision.decision_correct_under_pit and outcome_good:
        return ("WRONG_DECISION_GOOD_OUTCOME",
                f"LUCK, STILL A FINDING (H71): {decision.decision_id} was "
                f"wrong under its point-in-time information "
                f"({decision.basis}) — the good outcome hides a defect "
                "that bites later; a finding is cut at the decision's "
                "class, not at the outcome's")
    if decision.decision_correct_under_pit and not outcome_good:
        return ("CORRECT_DECISION_ADVERSE_OUTCOME",
                f"NOT A FAILURE (H71): {decision.decision_id} was correct "
                "under point-in-time information; the adverse outcome is "
                "variance and must not demote the decision process")
    return ("WRONG_DECISION_ADVERSE_OUTCOME",
            f"wrong decision, adverse outcome: {decision.decision_id} — "
            "the ordinary finding route applies")


@dataclass(frozen=True)
class NoActionRecord:
    """A classified no-action. A Sharia-prohibited non-trade routes to
    H48's WASNT_ALLOWED and is NEVER a missed opportunity; a CORRECT
    no-trade is preserved as evidence of correct operation — a row, not
    an absence."""
    instance_id: str
    classification: str
    basis: str
    sharia_veto: bool = False

    def __post_init__(self):
        if self.classification not in NO_ACTION_CLASSES:
            raise FindingMalformed(
                f"no-action class {self.classification!r} not in the "
                f"ruled ten (H71): {NO_ACTION_CLASSES}")
        if not self.basis.strip():
            raise FindingMalformed("R1: basis never blank")


def classify_no_action(instance_id: str, classification: str, basis: str,
                       sharia_veto: bool = False,
                       ) -> Tuple[NoActionRecord, Optional[NonEvent],
                                  Optional[str]]:
    """(record, non_event, evidence_line). The Sharia veto ALWAYS wins
    the classification (H48's veto-first order) and produces the
    WASNT_ALLOWED non-event — never a missed opportunity. A
    correctly_rejected no-trade returns a positive evidence line for
    preservation."""
    if sharia_veto:
        record = NoActionRecord(instance_id=instance_id,
                                classification="correctly_rejected",
                                basis=basis, sharia_veto=True)
        return (record,
                NonEvent(what=f"no-trade {instance_id}",
                         classification=classify_non_event(
                             had_capability=True, was_authorised=False,
                             was_vetoed=True),
                         basis=f"Sharia veto: {basis} — never a missed "
                               "opportunity (H71)"),
                f"CORRECT OPERATION EVIDENCE: {instance_id} vetoed by "
                "the screen exactly as ruled")
    record = NoActionRecord(instance_id=instance_id,
                            classification=classification, basis=basis)
    if classification == "correctly_rejected":
        return (record, None,
                f"CORRECT OPERATION EVIDENCE: {instance_id} correctly "
                f"rejected ({basis}) — preserved as evidence, not "
                "flagged (H71)")
    return (record, None, None)


# --------------------------------------------------------------------- the caller (F193 / CL-1210)
#
# R-CL1210-1, BUILT PROVISIONAL (F193 hand 4, session A9, 2026-12-21; research/R-CL1139-1-R-CL1210-1-
# four-steps.md section 3.2): H71 read over the records the estate keeps, no new store.
#   * a creation refusal is classed by its FIRST refusing door, in judge order (K3 for MinTRL);
#   * a decision to trade is correct under point-in-time information when a creation pass of record
#     was judged on or before the strategy's first forward period (Q2: never hindsight);
#   * an outcome is GOOD or ADVERSE only where the forward Sharpe's own 95% interval clears zero
#     (section 43 G6-2's 95%), otherwise UNDETERMINED and given no quadrant (O-b; M-R1).
# LIMITS, stated: the refusals' outcome axis needs the forward record of judged cells
# (`forward_separation.RECORD_DIR`), which is written only once R-CL880-1 is ruled, so it is UNMEASURED
# and named; the Sharia veto acts before the judge, so its no-trades are not in these stores and are
# named as not read.

#: The judge's G1 doors, in its own order (`gate_measurement.G1_DOORS`).
G1_ORDER = ("sample_sufficiency", "parameter_plateau", "regime_lag", "cost_speed_limit",
            "kc1_risk_gate", "kc2_return_floor", "kc3_fragility")

#: R-CL1210-1 (a), PROVISIONAL: the class of a refusal by its first refusing door (note section 1.4).
DOOR_CLASS = {
    "kc1_risk_gate": "risk_limited",
    "parameter_plateau": "correctly_rejected",
    "regime_lag": "correctly_rejected",
    "cost_speed_limit": "edge_insufficient_after_costs",
    "kc2_return_floor": "edge_insufficient_after_costs",
    "kc3_fragility": "correctly_rejected",
    "kc4_own_grid": "correctly_rejected",
    "kc4_cross_rule": "correctly_rejected",
    "g4": "risk_limited",
    "g1_cannot_evaluate": "unobservable",
}

#: Section 43 G6-2's 95%, two-sided (cited, as in forward_separation.Z_95).
Z_95 = 1.96


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float("inf")


def refusal_class(row) -> Tuple[Optional[str], str, str]:
    """(class or None, door, basis) for one creation refusal. A door this table does not know is
    named and given no class: it is counted, never guessed."""
    doors = row.get("g1_doors") or {}
    for d in G1_ORDER:
        if doors.get(d) not in (None, "PASSED"):
            if d != "sample_sufficiency":
                return DOOR_CLASS[d], d, f"G1 door {d} {doors.get(d)}"
            v = (row.get("g1_door_values") or {}).get(d)
            if not isinstance(v, dict):
                return ("unobservable", d, "MinTRL refused; no door values on the row, so absent edge "
                                           "and short history cannot be told apart")
            if not _finite(v.get("threshold")):
                return ("edge_insufficient_after_costs", d,
                        "MinTRL refused with no finite track-record length: no positive net Sharpe to establish")
            return ("unobservable", d, f"MinTRL refused: {v.get('value')} observations against a "
                                       f"required {round(float(v['threshold']))}")
    for d, s in doors.items():
        if d not in G1_ORDER and s not in (None, "PASSED"):
            return None, d, f"G1 door {d} {s}, not in H71's door table"
    st = row.get("g1_state")
    if st == "CANNOT_EVALUATE":
        return DOOR_CLASS["g1_cannot_evaluate"], "g1_cannot_evaluate", "G1 could not evaluate"
    if st not in (None, "PASSED"):
        return None, f"g1_state:{st}", f"G1 state {st} with no failing door named"
    if row.get("kc4_pass") is False:
        return DOOR_CLASS["kc4_own_grid"], "kc4_own_grid", "own-grid KC4 refused"
    xr = row.get("kc4_cross_rule")
    if isinstance(xr, dict) and xr.get("state") == "FAILED":
        return DOOR_CLASS["kc4_cross_rule"], "kc4_cross_rule", f"cross-rule door refused ({xr.get('policy')})"
    if row.get("g4_reason"):
        return DOOR_CLASS["g4"], "g4", "gate 4 refused on book correlation"
    return None, "unattributed", "no refusing door on the row"


def pit_correct(first_period: Optional[str], pass_row) -> Tuple[bool, str]:
    """R-CL1210-1 (b), PROVISIONAL: correct under point-in-time information when a creation pass of
    record was judged on or before the first forward period. A pass judged later is hindsight."""
    if pass_row is None:
        return False, "no creation pass of record: decided outside the gates"
    on = pass_row.get("judged_on") or pass_row.get("run_on")
    if not on:
        return False, "the pass of record carries no date"
    if first_period is None or str(on)[:10] <= str(first_period)[:10]:
        return True, f"creation pass of record judged {str(on)[:10]}, before its first forward period"
    return False, (f"the pass of record was judged {str(on)[:10]}, after the first forward period "
                   f"{first_period}: hindsight")


def outcome_state(score, se) -> str:
    """R-CL1210-1 (c), PROVISIONAL: GOOD or ADVERSE only where the 95% interval clears zero."""
    if not _finite(score) or not _finite(se):
        return "UNDETERMINED"
    if score - Z_95 * se > 0:
        return "GOOD"
    if score + Z_95 * se < 0:
        return "ADVERSE"
    return "UNDETERMINED"


def census(judged_rows, telemetry_rows) -> dict:
    """H71 over the stores: every refusal classed, every forward strategy on both axes, luck named."""
    classes: dict = {}
    unclassed: dict = {}
    passes: dict = {}
    for r in judged_rows:
        if not isinstance(r, dict):
            continue
        if r.get("final_pass") is True:
            sid = r.get("strategy_id")
            on = str(r.get("judged_on") or r.get("run_on") or "")
            prev = passes.get(sid)
            if prev is None or on < str(prev.get("judged_on") or prev.get("run_on") or ""):
                passes[sid] = r
        elif r.get("final_pass") is False:
            cls, door, _ = refusal_class(r)
            if cls is None:
                unclassed[door] = unclassed.get(door, 0) + 1
            else:
                classes[cls] = classes.get(cls, 0) + 1
    periods: dict = {}
    for r in telemetry_rows:
        if isinstance(r, dict) and r.get("shape") == "period" and r.get("strategy_id"):
            periods.setdefault(r["strategy_id"], []).append(r)
    decisions, findings = [], []
    for sid in sorted(periods):
        ps = sorted(periods[sid], key=lambda x: str(x.get("period_end") or ""))
        first, last = ps[0].get("period_end"), ps[-1]
        pit, pit_basis = pit_correct(first, passes.get(sid))
        se = (last.get("running_score_basis") or {}).get("se")
        state = outcome_state(last.get("running_score"), se)
        quad = line = None
        if state != "UNDETERMINED":
            rec = DecisionRecord(decision_id=sid, what_was_decided="trade forward (paper)",
                                 pit_information=f"the creation record as of {first}",
                                 decision_correct_under_pit=pit, basis=pit_basis)
            quad, line = classify_outcome(rec, state == "GOOD")
            if quad == "WRONG_DECISION_GOOD_OUTCOME":
                findings.append(sid)
        decisions.append({"strategy_id": sid, "pit": pit, "pit_basis": pit_basis, "outcome": state,
                          "score": last.get("running_score"), "se": se, "quadrant": quad, "line": line})
    return {"classes": classes, "unclassed": unclassed,
            "evidence": classes.get("correctly_rejected", 0),
            "refusals": sum(classes.values()) + sum(unclassed.values()),
            "decisions": decisions, "findings": findings}


#: The nightly question (born in SHADOW, H68) and its stores.
QUESTION = "H71"
#: F117 / CL-1507: one joined path, as CL-855 did for forward_expectation's verdict store. The loop-stage
#: census (`health/loop_stages.path_literals`) reads a joined chain and places the store by directory;
#: the tuple form it read as a bare `telemetry.jsonl`, ambiguous between data/forward and data/tester.
TELEMETRY = os.path.join("data", "tester", "telemetry.jsonl")
FORWARD_RECORD = ("data", "health", "forward_follow")


def _jsonl(path):
    import json
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    out.append(r)
    except FileNotFoundError:
        pass
    return out


def receipt_line(c: dict, forward_record: bool) -> str:
    cls = ", ".join(f"{k} {v}" for k, v in sorted(c["classes"].items(), key=lambda kv: -kv[1]))
    unk = ", ".join(f"{k} {v}" for k, v in sorted(c["unclassed"].items())) or "none"
    quads: dict = {}
    for d in c["decisions"]:
        key = d["quadrant"] or f"UNDETERMINED ({d['outcome']})"
        quads[key] = quads.get(key, 0) + 1
    q = ", ".join(f"{k} {v}" for k, v in sorted(quads.items()))
    wrong = [d["strategy_id"] for d in c["decisions"] if not d["pit"]]
    return (f"H71: {c['refusals']} creation refusals classed by first refusing door ({cls}); unclassed "
            f"doors {unk}; correct no-trades kept as evidence {c['evidence']}; refusal outcomes "
            + ("read from the forward record" if forward_record else
               "UNMEASURED - no forward record of judged cells (data/health/forward_follow, R-CL880-1)")
            + f"; {len(c['decisions'])} forward strategies on two axes: {q or 'none'}; decided outside "
            f"the gates or by hindsight: {', '.join(wrong) or 'none'}; luck findings: "
            f"{', '.join(c['findings']) or 'none'}; Sharia-vetoed no-trades act before the judge and are "
            f"not in these stores (not read)")


def h71_receipt(run_on: str, repo_root: str = ".", shadow: bool = False):
    import os
    from .ledger import CheckReceipt

    def rc(outcome, detail):
        return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=30,
                            component_label="Judge gates 1–5", question_id=QUESTION, outcome=outcome,
                            seed=None, inputs_note="judged-row stores and the forward judge's telemetry; "
                            "decision_quality.census (R-CL1210-1, PROVISIONAL)", detail=detail)
    try:
        from .f08_reopen import judged_rows
        judged = judged_rows(repo_root)
        tel = _jsonl(os.path.join(repo_root, TELEMETRY))
        if not judged and not tel:
            return rc("SKIPPED", "UNMEASURED - no judged rows and no forward telemetry")
        c = census(judged, tel)
        line = receipt_line(c, os.path.isdir(os.path.join(repo_root, *FORWARD_RECORD)))
        if not c["findings"]:
            return rc("GREEN", line)
        if shadow:
            return rc("SKIPPED", "SHADOW - not adopted by the detector gate, so not raised; it would "
                                 "read AMBER: " + line)
        return rc("AMBER", line)
    except Exception as exc:                          # a question never takes the nightly down
        return rc("ERROR", f"{type(exc).__name__}: {str(exc)[:200]}")
