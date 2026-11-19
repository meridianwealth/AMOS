"""Known-opportunity replay — real market moves as ground truth. Build
step 16 (H37).

THE GAP, NAMED (R3): every existing checker asks whether the machinery is
healthy; nothing asks whether the machinery would have CAUGHT a move the
estate believes it should catch. A pipeline can be green on all eight
lenses and still drop every real opportunity at the same stage — this
surface is the only one that would notice.

THE TEN STAGES (H37's ruled text; the v2.1 s57 original is not held —
addendum 219 — so the ruled enumeration in the v8 YAML governs):
universe -> data -> detection -> regime -> family -> creation ->
registration -> backtest -> qualification -> paper.

THE FIRST-LOST RULE: the replay names the FIRST stage at which the
opportunity was lost, with a quantified state per transition, and
G-classifies it (runbook 19). Naming a later stage would blame a station
for input it never received.

GATES ARE NOT DEFECTS (H45's posture, applied here): a move lost at
``backtest`` or ``qualification`` because a gate HELD classifies G0 —
"no gap; gate held; counterfactual recorded" — never as a reason to
weaken the gate. Evidence parameters stay outside every envelope; if the
gates are systematically miscalibrated, the H45 measurement surface
(gate_measurement.py) is where that shows, through fix class G.

THE LIST IS FIX CLASS I (H37): the qualifying-move definition and the
seed list come from Hussain — this module reads a ruled list file and
REFUSES to scrape moves in by itself (there is deliberately no code path
from market data to the list). Until the file exists the surface reports
"unmeasured — awaiting ruled opportunity list" and, on the first run of
this step, surfaces THE BLOCK ITSELF as a work order (the step-13
precedent), which is the step-16 day-one obligation.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .capability import capability_receipt
from .finding import Finding, REQUIRED_VERIFICATION, stable_finding_id
from .ledger import CheckReceipt
from adaptive_apex.governance.locked_append import open_append

OPPORTUNITY_LIST_BASENAME = "opportunity_list.json"
TRACE_BASENAME = "opportunity_traces.jsonl"

#: The ten stages, in pipeline order (H37 ruled text).
STAGES = ("universe", "data", "detection", "regime", "family", "creation",
          "registration", "backtest", "qualification", "paper")

#: Default gap class per first-lost stage (runbook 19: "cause classes by
#: stage"). CHOSEN A PRIORI, stated: universe/data losses are data-reach
#: (G2); detection/regime losses are sufficiency of an existing capability
#: (G7); family losses mean no family covers the shape (G8); creation and
#: registration losses are orchestration (G6); backtest/qualification
#: losses where the gate HELD are G0 (see module docstring — a gate doing
#: its job is not a gap); paper losses are implementation (G4).
#: Provisional under H16's pattern: re-ruled once replay history exists.
STAGE_GAP_CLASS = {
    "universe": "G2", "data": "G2",
    "detection": "G7", "regime": "G7",
    "family": "G8",
    "creation": "G6", "registration": "G6",
    "backtest": "G0", "qualification": "G0",
    "paper": "G4",
}


@dataclass(frozen=True)
class Opportunity:
    """One qualifying move from the RULED list. Every field is Hussain's
    (fix class I); nothing here is derived from market data by this
    module."""
    opportunity_id: str
    date: str
    asset: str
    move_type: str          #: e.g. "breakout", "carry", from the ruling.
    size_bps: float
    duration_days: float


@dataclass(frozen=True)
class StageState:
    """The quantified state of one stage transition for one opportunity.
    ``passed`` is the transition verdict; ``quantity`` and ``basis`` make
    it checkable (R1) — a bare pass/fail would be a claim.

    ``passed=None`` means UNMEASURED: no prober is wired for this stage
    yet. The trace stops there honestly — an unwired probe must never
    return a pass (2026-09-09: added the day the first real list landed,
    because the placeholder probe would otherwise have reported every
    ruled opportunity as 'carried through all ten stages', a false green
    on the surface's very first real input)."""
    stage: str
    passed: Optional[bool]
    quantity: str           #: e.g. "asset in universe: yes (row u-2026-09-04)".
    basis: str              #: The record consulted.

    def __post_init__(self) -> None:
        if self.stage not in STAGES:
            raise ValueError(f"stage {self.stage!r} is not one of {STAGES}")


@dataclass(frozen=True)
class Trace:
    opportunity_id: str
    states: List[StageState]
    first_lost: Optional[str]     #: None = carried through OR unmeasured.
    gap_class: Optional[str]
    unmeasured_from: Optional[str] = None  #: First stage with no wired prober.


#: A stage prober answers: for this opportunity, did stage X pass, with
#: what quantity, on what basis. The real probers read the estate's own
#: stores; planted worlds inject their own.
StageProber = Callable[[Opportunity, str], StageState]


def trace_opportunity(opp: Opportunity, probe: StageProber) -> Trace:
    """Walk the ten stages IN ORDER; stop at the first loss. Stages after
    the first loss are not probed — they never received the input, and
    blaming them would misclassify the gap."""
    states: List[StageState] = []
    for stage in STAGES:
        st = probe(opp, stage)
        if st.stage != stage:
            raise ValueError(
                f"prober answered for {st.stage!r} when asked about "
                f"{stage!r} — a misattributed state corrupts first-lost")
        states.append(st)
        if st.passed is None:
            return Trace(opp.opportunity_id, states, None, None,
                         unmeasured_from=stage)
        if not st.passed:
            return Trace(opp.opportunity_id, states, stage,
                         STAGE_GAP_CLASS[stage])
    return Trace(opp.opportunity_id, states, None, None)


def coverage_table(traces: Sequence[Trace],
                   opportunities: Sequence[Opportunity]) -> Dict[str, int]:
    """H37's s36 coverage line: types known vs detected vs covered vs
    generatable vs testable vs qualifiable — counted from the traces.
    'Known' is the ruled list's type census; the rest count types whose
    traces survived to the named stage."""
    by_type: Dict[str, List[Trace]] = {}
    tmap = {t.opportunity_id: t for t in traces}
    for o in opportunities:
        if o.opportunity_id in tmap:
            by_type.setdefault(o.move_type, []).append(tmap[o.opportunity_id])

    def survived_past(trace: Trace, stage: str) -> bool:
        if trace.unmeasured_from is not None:
            # Unmeasured is not survival: the trace vouches only for the
            # stages it measured (all of which passed, by construction —
            # the walk stops at the first fail or the first None).
            return STAGES.index(stage) < STAGES.index(trace.unmeasured_from)
        if trace.first_lost is None:
            return True
        return STAGES.index(trace.first_lost) > STAGES.index(stage)

    return {
        "types_known": len({o.move_type for o in opportunities}),
        "types_detected": sum(1 for t, ts in by_type.items()
                              if any(survived_past(x, "detection") for x in ts)),
        "types_covered": sum(1 for t, ts in by_type.items()
                             if any(survived_past(x, "family") for x in ts)),
        "types_generatable": sum(1 for t, ts in by_type.items()
                                 if any(survived_past(x, "creation") for x in ts)),
        "types_testable": sum(1 for t, ts in by_type.items()
                              if any(survived_past(x, "backtest") for x in ts)),
        "types_qualifiable": sum(1 for t, ts in by_type.items()
                                 if any(survived_past(x, "qualification")
                                        for x in ts)),
    }


class OpportunityReplay:
    """The weekly replay over the RULED list. No list file -> unmeasured,
    plus the day-one block work order (surfaced once, tracked by a marker
    receipt in the traces file's directory)."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root
        self.list_path = os.path.join(root, OPPORTUNITY_LIST_BASENAME)
        self.trace_path = os.path.join(root, TRACE_BASENAME)

    def ruled_list(self) -> Optional[List[Opportunity]]:
        if not os.path.exists(self.list_path):
            return None
        with open(self.list_path, encoding="utf-8") as fh:
            raw = json.load(fh)
        return [Opportunity(**r) for r in raw.get("opportunities", [])]

    def block_finding(self, run_on: str) -> Finding:
        """The day-one work order: the I-class input is owed. Fix class I
        — only Hussain can provide the qualifying-move definition and the
        seed list (H37; s7.1 of the fold-in)."""
        return Finding(
            finding_id=stable_finding_id("CAP", "opportunity-list-owed"),
            run_on=run_on, seed=None, component_no=50,
            component_label="Harness itself", loop="CROSS-CUTTING",
            lens="CAPABILITY",
            symptom="known-opportunity replay is blocked: no ruled "
                    "opportunity list on disk",
            question_ids=["CAP.replay.blocked"],
            evidence=[f"missing file: {self.list_path}"],
            likely_cause="the qualifying-move definition and seed list "
                         "are fix class I and have not been provided",
            fix_class="I",
            safe_change_envelope="none — the list is never self-scraped",
            verification_required=sorted(REQUIRED_VERIFICATION),
            do_not=["do not scrape moves in from market data — list "
                    "entries are I-class inputs only (H37)"],
            gap_class="G2",
            decision={"choice": "connect",
                      "what": "the ruled qualifying-move definition "
                              "(asset class, size bps, duration, "
                              "liquidity floor) and dated seed list",
                      "why": "replay without ruled ground truth would "
                             "grade the pipeline against moves nobody "
                             "ruled it should catch",
                      "how": "Hussain writes data/health/"
                             "opportunity_list.json; format in this "
                             "module's Opportunity dataclass",
                      "next_test": "run() returns traces instead of the "
                                   "unmeasured receipt"})

    def moves_and_bottleneck(self, run_on: str,
                             by_night: Optional[Dict[str, List[dict]]] = None
                             ) -> Tuple[List[CheckReceipt], List[Finding]]:
        """THE RE-READ, MADE NIGHTLY (F54 / CL-157). Two receipts over the
        trace history, tonight's rows included:

        * ``REPLAY.moves`` — every opportunity whose stop changed, by name
          and direction. GREEN while it only lists; AMBER on the one night
          a BACKWARD move settles (held ``SETTLE_NIGHTS``), so lost ground
          is read once, not nightly and not never.
        * ``REPLAY.bottleneck`` — G03's conclusion re-established from
          tonight's stops. A different leader (or a tie) files a work order:
          the register row's conclusion no longer holds.

        Before this, the only reader was a test pinning 15/6/1, which the
        nightly churn at the targeting table's margin failed on 22 of 29
        nights; it was listed as a known failure and the real move went
        unread.
        """
        from .opportunity_disposition import (
            G03_BOTTLENECK, SETTLE_NIGHTS, _read_rows, bottleneck, lost_at,
            moves_line, nights, settled_backward, stage_moves)
        if by_night is None:
            by_night = nights(_read_rows(self.trace_path))
        if not by_night:
            return [], []
        moves = stage_moves(by_night)
        settled = settled_backward(moves)
        receipts = [capability_receipt(
            run_on, "REPLAY.moves", "AMBER" if settled else "GREEN",
            (f"lost ground SETTLED ({SETTLE_NIGHTS} nights): "
             + moves_line(settled) + ". All moves: " if settled else
             "moves: ") + moves_line(moves),
            inputs_note=f"{len(by_night)} replay nights in {self.trace_path}")]
        stages = lost_at(by_night[max(by_night)])
        leader = bottleneck(stages)
        where = ", ".join(f"{k} {v}" for k, v in sorted(stages.items()))
        if leader == G03_BOTTLENECK:
            receipts.append(capability_receipt(
                run_on, "REPLAY.bottleneck", "GREEN",
                f"G03's conclusion stands: {leader} is the sole leading "
                f"loss stage ({where})", inputs_note=self.trace_path))
            return receipts, []
        if not any(not k.startswith("unmeasured:") and k != "carried"
                   for k in stages):
            receipts.append(capability_receipt(
                run_on, "REPLAY.bottleneck", "AMBER",
                f"G03's conclusion cannot be re-read tonight: no measured "
                f"loss ({where}) — unmeasured is not agreement",
                inputs_note=self.trace_path))
            return receipts, []
        # Small N, one night: a single night's lead change at the margin
        # is churn until it has held as long as a move must to settle.
        against = 0
        for d in sorted(by_night, reverse=True):
            if bottleneck(lost_at(by_night[d])) == G03_BOTTLENECK:
                break
            against += 1
        detail = (f"G03's conclusion — {G03_BOTTLENECK} is the bottleneck "
                  f"— does not hold tonight: the leading loss stage is "
                  f"{leader or 'a tie'} ({where}); {against} of "
                  f"{SETTLE_NIGHTS} nights to settle")
        if against < SETTLE_NIGHTS:
            receipts.append(capability_receipt(
                run_on, "REPLAY.bottleneck", "AMBER", detail,
                inputs_note=self.trace_path))
            return receipts, []
        fid = stable_finding_id("CAP", "replay-bottleneck")
        receipts.append(capability_receipt(
            run_on, "REPLAY.bottleneck", "AMBER", detail,
            inputs_note=self.trace_path, finding_id=fid))
        return receipts, [Finding(
            finding_id=fid, run_on=run_on, seed=None, component_no=50,
            component_label="Harness itself", loop="CROSS-CUTTING",
            lens="CAPABILITY", symptom=detail,
            question_ids=["REPLAY.bottleneck"],
            evidence=[f"stops tonight: {where}", moves_line(moves)],
            likely_cause="the stage losing most ruled opportunities moved",
            fix_class="C",
            safe_change_envelope="register row G03's conclusion and the "
                                 "G03_BOTTLENECK constant only",
            verification_required=sorted(REQUIRED_VERIFICATION),
            do_not=["do not re-pin a count to make this quiet"],
            gap_class="G7",
            decision={"choice": "fix",
                      "what": "re-read and re-state G03's bottleneck",
                      "why": detail,
                      "how": "read REPLAY.moves for which opportunities "
                             "moved and the moved stage's own record",
                      "next_test": "REPLAY.bottleneck GREEN against the "
                                   "re-stated conclusion"})]

    def run(self, run_on: str, probe: StageProber,
            ) -> Tuple[List[CheckReceipt], List[Finding], List[Trace]]:
        opps = self.ruled_list()
        if opps is None:
            return ([capability_receipt(
                run_on, "CAP.replay", "AMBER",
                "unmeasured — awaiting ruled opportunity list (fix class "
                "I; surfaced as a work order)",
                inputs_note=f"missing: {self.list_path}",
                finding_id=stable_finding_id(
                    "CAP", "opportunity-list-owed"))],
                [self.block_finding(run_on)], [])
        receipts: List[CheckReceipt] = []
        findings: List[Finding] = []
        traces = [trace_opportunity(o, probe) for o in opps]
        os.makedirs(self.root, exist_ok=True)
        with open_append(self.trace_path, "a", encoding="utf-8") as fh:
            for t in traces:
                fh.write(json.dumps(
                    {"run_on": run_on, **asdict(t)}, sort_keys=True) + "\n")
                fh.flush()  # F98 / CL-336: one write call per record
        for o, t in zip(opps, traces):
            if t.unmeasured_from is not None:
                measured = [s for s in t.states if s.passed is not None]
                receipts.append(capability_receipt(
                    run_on, f"REPLAY.{o.opportunity_id}", "AMBER",
                    f"{o.opportunity_id}: measured through "
                    f"{len(measured)}/{len(STAGES)} stages "
                    f"({', '.join(s.stage for s in measured) or 'none'}, "
                    "all passed); UNMEASURED from "
                    f"{t.unmeasured_from}: {t.states[-1].quantity} "
                    "(never reported as carried-through)",
                    inputs_note=f"list={self.list_path}"))
                continue
            if t.first_lost is None:
                receipts.append(capability_receipt(
                    run_on, f"REPLAY.{o.opportunity_id}", "GREEN",
                    f"{o.opportunity_id} carried through all ten stages",
                    inputs_note=f"list={self.list_path}"))
                continue
            if t.gap_class == "G0":
                detail = (f"{o.opportunity_id} stopped at {t.first_lost}: "
                          "gate held — G0, no gap; counterfactual "
                          "recorded, gate never weakened to admit it")
                receipts.append(capability_receipt(
                    run_on, f"REPLAY.{o.opportunity_id}", "GREEN", detail,
                    inputs_note=t.states[-1].basis))
                continue
            detail = (f"{o.opportunity_id} first lost at {t.first_lost} "
                      f"({t.gap_class}: {t.states[-1].quantity})")
            f = Finding(
                finding_id=stable_finding_id(
                    "CAP", "replay", str(o.opportunity_id)),
                run_on=run_on, seed=None, component_no=50,
                component_label="Harness itself", loop="CROSS-CUTTING",
                lens="CAPABILITY", symptom=detail,
                question_ids=[f"REPLAY.{t.first_lost}"],
                evidence=[f"{s.stage}: {s.quantity} ({s.basis})"
                          for s in t.states],
                likely_cause=f"runbook 19 by stage: {t.gap_class} "
                             f"({t.first_lost})",
                fix_class={"G2": "D", "G7": "R", "G8": "G", "G6": "C",
                           "G4": "C"}.get(t.gap_class, "G"),
                safe_change_envelope="the first-lost stage only; later "
                                     "stages never saw the input",
                verification_required=sorted(REQUIRED_VERIFICATION),
                do_not=["do not lower a gate to admit the move (H45)"],
                gap_class=t.gap_class,
                decision={"choice": "fix",
                          "what": f"the {t.first_lost} stage's handling "
                                  f"of {o.move_type} moves",
                          "why": f"a ruled qualifying move was lost there "
                                 f"first: {t.states[-1].quantity}",
                          "how": "per the stage's own runbook checks; "
                                 "evidence lines above",
                          "next_test": "re-trace names a later stage or "
                                       "carries through"})
            findings.append(f)
            receipts.append(capability_receipt(
                run_on, f"REPLAY.{o.opportunity_id}", "AMBER", detail,
                inputs_note=t.states[-1].basis, finding_id=f.finding_id))
        moved_r, moved_f = self.moves_and_bottleneck(run_on)
        receipts.extend(moved_r)
        findings.extend(moved_f)
        cov = coverage_table(traces, opps)
        receipts.append(capability_receipt(
            run_on, "REPLAY.coverage", "GREEN",
            "coverage: " + ", ".join(f"{k}={v}" for k, v in cov.items()),
            inputs_note=f"traces={len(traces)}"))
        return receipts, findings, traces
