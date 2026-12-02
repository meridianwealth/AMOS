"""DOUBLE_LOOP — goal clarity with the owner. Build step 13.

Argyris & Schön (grade A/B): single-loop learning corrects actions;
double-loop revises the governing variables. Without it a system optimises
ever better toward a goal nobody re-examined.

THE MECHANISM IS BUILT; ITS CONTENT IS BLOCKED, VISIBLY. The goal contract
is a versioned, ratified object changed only by Hussain's ruling. The
milestones named in the spec (£100k; first real fill; living book;
multi-user) are carried as PROVISIONAL v0 content with their done-measures
UNRATIFIED — the estate's rule is that ambiguous one-liners are questions
about the record, not rulings, so v0 cannot score attribution as ratified
truth. The day-one work order (fix class I) asking for the ratified
formulation is emitted by ``blocking_work_order_stub``.

Attribution rule: every act cites the goal line it serves; unattributable
work is a VISION GAP — flagged, counted, never absorbed. Compounding: an
accepted change must move >= 1 milestone forward and none backward.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Sequence, Tuple

from .. import HEALTH_DATA_DIR
from ..ledger import CheckReceipt

CONTRACT_BASENAME = "goal_contract.json"

#: Ambiguity floor for asking the owner: if a weighted-sum goal's ambiguity
#: exceeds 0.10 the checker refuses to optimise and asks. CHOSEN A PRIORI by
#: the health checker v8 build (9836fa79, 2026-09-09); no ruling sets it. The
#: H19 block measured an ambiguity of 0.20 for weighted sums and states no
#: threshold (CL-106, R-CL106-1, provisional).
AMBIGUITY_FLOOR = 0.10


@dataclass(frozen=True)
class GoalLine:
    line_id: str
    text: str
    done_measure: str      #: "" == UNRATIFIED — a blank bracket, visible.
    ratified: bool


@dataclass
class GoalContract:
    version: int
    version_date: str
    ratified_by: Optional[str]     #: None for provisional versions.
    lines: List[GoalLine]

    @property
    def provisional(self) -> bool:
        return self.ratified_by is None or any(
            not l.ratified for l in self.lines)

    def persist(self, root: str = HEALTH_DATA_DIR) -> None:
        os.makedirs(root, exist_ok=True)
        path = os.path.join(root, CONTRACT_BASENAME)
        payload = {"version": self.version, "version_date": self.version_date,
                   "ratified_by": self.ratified_by,
                   "provisional": self.provisional,
                   "lines": [asdict(l) for l in self.lines]}
        # Versioned object: each version appended to a history list, never
        # overwritten — the contract's own history is part of the contract.
        history = []
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                history = json.load(fh)
        history.append(payload)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(history, fh, indent=1, sort_keys=True)


def provisional_v0(version_date: str) -> GoalContract:
    """The spec's milestone names as PROVISIONAL content. Done-measures
    deliberately blank: writing invented ones would be the invented-
    deadline mistake applied to the goal itself."""
    return GoalContract(
        version=0, version_date=version_date, ratified_by=None,
        lines=[
            GoalLine("M1", "£100k under management", "", False),
            GoalLine("M2", "first real fill", "", False),
            GoalLine("M3", "living book", "", False),
            GoalLine("M4", "multi-user", "", False),
        ])


def blocking_work_order_stub(run_on: str) -> Dict[str, str]:
    """The day-one fix-class-I ask (build order step 13): the ratified
    milestone formulation with done-measures. Surfaced as one plain
    question on the desk with a recommendation."""
    return {
        "fix_class": "I",
        "symptom": "goal contract v0 is provisional: milestones named, "
                   "done-measures unratified",
        "ask": "One plain question: ratify the four milestone lines with "
               "one done-measure each (what, measured how, by which "
               "record). Recommendation: £100k = matured NET capital under "
               "management per the ledger; first real fill = a filled "
               "order with venue evidence beyond the GBP10 proofs; living "
               "book = N strategies live past their maturation horizon; "
               "multi-user = a second authorised operator in the "
               "authority record. The answer becomes goal contract v1.",
        "run_on": run_on,
    }


# --------------------------------------------------------------------------
# Attribution and vision gaps.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class WorkItem:
    item_id: str
    description: str
    goal_line_id: Optional[str]    #: None == unattributable.


def attribution_receipt(run_on: str, items: Sequence[WorkItem],
                        contract: GoalContract,
                        ruled_gap_share: float = 0.0) -> CheckReceipt:
    """Vision gaps: flagged, counted, never absorbed. The ruled share of
    permissible unattributable work defaults to zero until ruled
    otherwise (conservative option; unknown basis -> most conservative)."""
    known = {l.line_id for l in contract.lines}
    gaps = [i for i in items
            if i.goal_line_id is None or i.goal_line_id not in known]
    share = len(gaps) / len(items) if items else 0.0
    over = share > ruled_gap_share
    return CheckReceipt(
        run_on=run_on, checker="DOUBLE_LOOP", component_no=49,
        component_label="Two-lane cadence", question_id="SYS.attribution",
        outcome="GREEN" if not over else "AMBER", seed=None,
        inputs_note=f"items={len(items)} gaps={len(gaps)}",
        detail=(f"vision gaps: {len(gaps)} of {len(items)} "
                f"({share:.0%}) vs ruled share {ruled_gap_share:.0%}"
                + ("" if not over else " — ask the owner")))


def compounding_check(milestones_forward: int,
                      milestones_backward: int) -> Tuple[bool, str]:
    """An accepted change must move >= 1 milestone forward and none
    backward; ratified capabilities cannot regress."""
    if milestones_backward > 0:
        return False, (f"non-compounding: {milestones_backward} "
                       "milestone(s) would move backward")
    if milestones_forward < 1:
        return False, "non-compounding: no milestone moves forward"
    return True, "compounds"


def owner_ask_triggers(*, ambiguity_score: float, vision_gap_share: float,
                       ruled_gap_share: float,
                       transition_stalled_full_phase: bool) -> List[str]:
    triggers = []
    if ambiguity_score > AMBIGUITY_FLOOR:
        triggers.append(
            f"goal-ambiguity {ambiguity_score:.2f} over floor "
            f"{AMBIGUITY_FLOOR:.2f}")
    if vision_gap_share > ruled_gap_share:
        triggers.append("vision gaps over the ruled share")
    if transition_stalled_full_phase:
        triggers.append("a transition stalled a full phase")
    return triggers


# --------------------------------------------------------------------------
# v10b (2026-09-11, addendum 254) — done-measure governance, Goodhart-
# hardened (the ratified four-property template; b-revision, grade A
# bases carried in the v10 master's goal_contract_governance block).
# --------------------------------------------------------------------------

#: Milestone line ids the template binds (M*-prefixed; priority and
#: transition lines carry their own ruled measures).
def _is_milestone(line_id: str) -> bool:
    return line_id.startswith("M")


def done_measure_findings(version_payload: dict) -> List[str]:
    """The template validator over one contract version (raw dict, as
    persisted). Four properties per milestone line: PLURAL (>= 2
    measures), NEGATIVE CLAUSE (what must NOT have been gamed, non-
    blank), FIREWALLED (the flag, and the pin below proves no learner
    reads it), A-PRIORI (measures on an unratified version are visible
    as provisional — ratification is the governance route). Plain-words
    findings, empty when conformant."""
    out: List[str] = []
    for line in version_payload.get("lines", []):
        lid = str(line.get("line_id", ""))
        if not _is_milestone(lid):
            continue
        if line.get("scope") == "horizon":
            # s40 (v4, addendum 261): horizon outcomes' milestone plans
            # are drafted at their stage's transition - an undrafted
            # plan is their LAWFUL state, not a template violation; the
            # attached measures are pre-registered candidates.
            continue
        if line.get("completed") is True:
            # a milestone completed before the template existed is
            # historical: the a-priori property binds measures BEFORE
            # scoring begins; marked explicitly, never retro-measured.
            continue
        measures = line.get("done_measures") or []
        if len(measures) < 2:
            out.append(f"{lid}: PLURAL violated — a milestone resting on "
                       f"{len(measures)} measure(s) is a single proxy "
                       "(Goodhart; the template requires >= 2)")
        if not str(line.get("negative_clause", "")).strip():
            out.append(f"{lid}: NEGATIVE CLAUSE missing — the measure "
                       "never names what must NOT have been gamed")
        if line.get("firewalled") is not True:
            out.append(f"{lid}: FIREWALLED flag absent — a done-measure "
                       "outside the claim/measurement firewall is a "
                       "reward surface waiting to be optimised")
    return out
