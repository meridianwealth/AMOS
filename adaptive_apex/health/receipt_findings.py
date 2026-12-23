"""Receipts from the mechanical checkers become findings (R-HC-VIS, fix 2).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The only finding factory in the
package was `capability.capability_finding`, lens hard-coded CAPABILITY.
CORRECT / ALIVE / GROUNDED / PRODUCTIVE / ARCHITECTURE / HARMONY /
DOUBLE_LOOP produced receipts only. So a CORRECT RED that fired every
night from 2026-09-13 ("4/43 parity rows not PARITY_OK") was re-measured
nightly and never became a work order: 259/259 findings on disk were
CAPABILITY.

**What the estate did in its absence:** measured, appended, forgot.

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
=============================================
- **Ids are keyed on the DEFECT, not the day.** A standing RED files ONE
  finding and ONE order, however many nights it fires; the CAPABILITY
  path's date-stamped ids would cut a new order every night.
- **One condition is one finding.** The same XmR station is wired to
  several components (`telemetry_rows` sits under four component numbers,
  `fabric_looks` under four). Grouping by the station's metric name turns
  four identical excursions into one finding that lists all four question
  ids — measured 2026-09-17: 22 per-component AMBERs collapse to 11
  conditions.
- **AMBER needs persistence.** An XmR excursion on one night is, by the
  chart's own definition, a point to WATCH. It files only after
  `AMBER_PERSISTENCE_DAYS` distinct run days (= the watcher's STALL_DAYS,
  chosen a priori: one day is a pause, two a coincidence). RED and ERROR
  file at once. Without this rule one night's AMBERs would bury the RED.
- **CAPABILITY is excluded here** — it has its own inlet with gap classes
  and decisions the record layer demands; routing it through this path
  would produce malformed findings by construction. *(F246 / CL-1382,
  2026-12-11: the `CAP.` gap-class receipts stay excluded; an `HC.`
  question riding the same checker and reading RED/AMBER/ERROR is not a
  gap-class receipt and files here, with the H35 class and H43 choice
  registered in `HC_CAPABILITY_CLASSES`.)*
- **The runbook is cited, not invented.** Runbook entry 11 ("Harness red
  overnight") is the estate's own diagnosis for a mechanical RED; its
  fix classes are the ones written there. Vindication stays unmeasured
  until closures measure it (H15).
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .finding import GAP_CLASSES, REQUIRED_VERIFICATION, Finding
from .ledger import CheckReceipt
from .question_bank import COMPONENTS

#: Chosen a priori — the same figure as watcher.STALL_DAYS, for the same
#: reason: one day is a pause, two a coincidence, three a condition.
AMBER_PERSISTENCE_DAYS = 3

#: Outcomes that file at once (the harness itself breaking is a RED).
IMMEDIATE = ("RED", "ERROR")

#: Item 14 part 1b (build order line 10, 2026-09-18): SKIPPED must be able
#: to file. This module's own docstring named the defect ("measured,
#: appended, forgot") and fixed it for two of five outcomes; a lens that
#: cannot grade itself for this many distinct run days files, the same
#: persistence figure as AMBER and for the same reason. A SILENT lens — a
#: checker with receipts on record and NONE on the last SILENT_LENS_DAYS
#: run days — files too: DOUBLE_LOOP wrote 26 receipts, none after
#: 2026-09-13, and the report read "not graded" five nights running with
#: no consequence.
SKIP_PERSISTENCE_DAYS = AMBER_PERSISTENCE_DAYS
SILENT_LENS_DAYS = AMBER_PERSISTENCE_DAYS
_RUNBOOK_SKIP = ("a lens that cannot measure is not a pass — the input it "
                 "waits on is named in its own detail; supply it or retire "
                 "the question (H27: an unmeasured question is a work order, "
                 "not a silence)")
#: F246 / CL-1055 (2026-12-04, session A15): a SKIPPED receipt the detector gate CAPPED is not a lens that
#: cannot measure. It measured, and would have alarmed; the gate holds it in shadow (H68). Filing it under
#: `_RUNBOOK_SKIP` sent its reader to supply an input that exists, while the open act (judge the would-be
#: alarm, which adopts or keeps the question) was named nowhere: eight orders OPEN so on 2026-12-03.
_SHADOW_HEAD = "SHADOW"
_RUNBOOK_SHADOW = ("in SHADOW, not unmeasured: the lens measured and would have alarmed, and the detector gate "
                   "holds it (H68, adaptive_apex/health/detector_changes.py); the open act is the shadow exit "
                   "(R-CL920-1, addendum 1591; CL-1054): a would-be alarm on an unseen instance raises a line, "
                   "answered at py -3.14 tools/shadow_exit.py answer - caught adopts the question, false keeps "
                   "it in shadow and is counted - or the question is retired")

#: Runbook entry 11, verbatim from runbooks.RUNBOOK: "Harness red
#: overnight" — likely cause "Real break or flaky suite", fix "R
#: (quarantine) / C". Persistence across nights is what separates the
#: two; a first-night RED still files because RED is not an XmR point.
_RUNBOOK_11 = ("runbook 11 (Harness red overnight): real break or flaky "
               "suite — vindication unmeasured (H15)")

#: F246 / CL-1382 (2026-12-11, session A15): the H35 gap class and the H43
#: decision choice of an `HC.` question that rides the CAPABILITY checker,
#: by question-id prefix (longest match wins). finding.py refuses a
#: CAPABILITY finding without both, so the inlet cannot file these receipts
#: without a class, and H35 rules the class is named BEFORE the order is cut.
#: Every class here is CHOSEN A PRIORI from what the question measures (its
#: writer module named), on the precedent of the emitters that name their
#: class at the site (`spec_scope` G11/G2/G8/G12, `interface_questions` G3).
#: `tests/test_cl1382_capability_inlet.py` P2 holds every HC question a
#: health module stamps CAPABILITY to an entry here.
#: A FAMILY is written `HC.x.*`, never as a quoted prefix ending in a dot: a quoted
#: `HC.` literal is what `detector_changes.unclaimed_questions` reads as an
#: ASKED question, and a family is not a question (F246 S1, 2026-12-11: the
#: dotted form put eight unclaimed "questions" on the census). An entry
#: without `.*` is a real question id and matches it and its subtree.
HC_CAPABILITY_CLASSES: Tuple[Tuple[str, str, str, str], ...] = (
    # prefix, gap class, decision choice, what the question measures
    ("HC.reach", "G6", "connect",
     "built code no reached file runs (reach.py): wiring into the run graph is missing"),
    ("HC.field_reach", "G3", "connect",
     "a field written and read by nothing (field_reach.py): the consumer side of an interface is missing"),
    ("HC.fixloop.untaken", "G5", "fix",
     "a handed engineering row nobody took (fix_loop.py): no owner acted on it"),
    ("HC.fixloop.*", "G11", "fix", "the fix loop's checks on its own judgement (fix_loop.py, fix_judgement.py, "
                                  "order_retirement.py)"),
    ("HC.release.environment", "G1", "fix",
     "the release's interpreter or package pins moved (environment_pins.py)"),
    ("HC.release.promotion", "G6", "fix", "the nightly promotion chain did not promote (release_promotion.py)"),
    ("HC.nightly.*", "G6", "fix", "the scheduled nightly task's own result (nightly_task.py)"),
    ("HC.release.*", "G11", "fix", "release authority recorded against the record (release_authority.py)"),
    ("HC.governance.*", "G11", "fix", "a governance control checked against its record (commit_route.py, "
                                     "governance_interval.py, lens_record.py, release_promotion.py)"),
    ("HC.protocol", "G11", "fix", "the build protocol's steps checked on the record (protocol_lens.py)"),
    ("HC.components.*", "G11", "fix", "component vetting on the record (component_vetting.py)"),
    ("HC.breadth.*", "G11", "fix", "the breadth schedule's record (breadth_schedule.py)"),
    ("HC.gates.*", "G11", "fix", "a gate's run budget (gate_budgets.py)"),
    ("HC.authority", "G11", "fix", "the authority gate's own pass (authority_gate.py)"),
    ("HC.section.*", "G11", "fix", "a full-assurance section that ran (full_assurance.py)"),
    # F28 hand, 2026-12-22 (session A9): registered for the question F193 / CL-1139 added (4fef6345) without
    # one; P2 (tests/test_cl1382_capability_inlet.py) caught it in the closure set.
    ("HC.creation.f08_2_reopen", "G11", "escalate", "a ruled decision's re-open condition read every night "
                                                   "(f08_reopen.py): MET means a person re-decides R-F08-2"),
    # F120 hand, 2026-12-22 (session A6): registered for the question F120 / CL-1476 added (936ab9b7) without
    # one; P2 (tests/test_cl1382_capability_inlet.py) caught it. G11 "fix" as HC.gates.* (a run budget).
    ("HC.command.headroom", "G11", "fix", "a run-room command's duration read against its own timeout_s "
                                          "(command_headroom.py)"),
    # F236 hand, 2026-12-23 (session A6): registered for the question F236 / CL-1551 added (CL-1518 build)
    # without one; P2 (tests/test_cl1382_capability_inlet.py) caught it at the F236 close. G11 "fix" as
    # HC.governance.*: a governance control (a declared landing exception must END) read against the record.
    ("HC.research.declared_exceptions", "G11", "fix", "a research note's declared landing exception read "
                                                      "against its age (declared_exceptions.py)"),
)

#: The class an HC question with no entry above files under: the finding is
#: still filed (silence is the defect CL-1382 closes), as G11 with choice
#: "escalate", and says the H35 class is owed. P2 keeps it unreached.
_HC_UNCLASSED = ("G11", "escalate", "no H35 class is registered for this question at the inlet; classify it "
                                    "(receipt_findings.HC_CAPABILITY_CLASSES)")

#: The spec's fix class by gap class (amos_health_checker_v10.yaml, runbook
#: entry 19: "fix_class: by gap class (G1 R / G2 D / G3-G4 C / G5-G12 G or I)").
_FIX_CLASS_OF_GAP = {"G1": "R", "G2": "D", "G3": "C", "G4": "C"}


def hc_capability_class(question_id: str) -> Optional[Tuple[str, str, str]]:
    """(gap class, decision choice, what it measures) for an `HC.` question on
    the CAPABILITY checker, by the longest registered prefix; None if none."""
    q = str(question_id)
    best = None
    for prefix, gap, choice, what in HC_CAPABILITY_CLASSES:
        root = prefix[:-2] if prefix.endswith(".*") else prefix
        if q == root or q.startswith(root + "."):
            if best is None or len(root) > len(best[0]):
                best = (root, gap, choice, what)
    return None if best is None else best[1:]


#: F246 / CL-1421 (2026-12-11): the class of an H41 escalation whose id names no H35 class. The writer
#: (`learning_health.escalation_receipts`) puts the escalation's finding class in the id, and for a component
#: recurrence that is `component:<n>`; read as a gap class it raised FindingMalformed and the nightly lost
#: every mechanical finding on 8 run days (2026-10-11..2026-12-06). The class then follows the LEVEL, by the
#: names the inlet already gives them (order_freshness: "L3 architectural review, L4 meta-capability").
_H41_LEVEL_CLASS = {"L3": "G10", "L4": "G12"}


def _h41_gap_class(question_id: str) -> str:
    _, level, what = str(question_id).split(".", 2)
    return what if what in GAP_CLASSES else _H41_LEVEL_CLASS.get(level, "G10")


def _is_hc_capability(receipt: CheckReceipt) -> bool:
    return receipt.checker == "CAPABILITY" and str(receipt.question_id).startswith("HC.")


_ID_SAFE = re.compile(r"[^A-Za-z0-9._-]+")
#: A productive chart detail opens "cNN.<metric>: ..." (monitors.chart_point).
_STATION = re.compile(r"^c\d{2}\.([A-Za-z0-9_]+):")


def defect_key(receipt: CheckReceipt) -> Tuple[str, str]:
    """What a receipt is ABOUT. For an XmR station the metric name (so the
    same series under several component numbers is one condition); for
    everything else the question id."""
    m = _STATION.match(receipt.detail or "")
    if receipt.checker == "PRODUCTIVE" and m:
        return receipt.checker, f"station.{m.group(1)}"
    return receipt.checker, receipt.question_id


def finding_id_for(receipt: CheckReceipt) -> str:
    checker, what = defect_key(receipt)
    return f"F-MECH-{checker}-{_ID_SAFE.sub('_', what)[:60]}"


def _loop_of(component_no: int) -> str:
    entry = COMPONENTS.get(component_no)
    return entry[1] if entry else "CROSS-CUTTING"


def finding_from_receipts(group: Sequence[CheckReceipt], days: Sequence[str]
                          ) -> Finding:
    """One finding for one standing defect. ``group`` is tonight's
    receipts sharing a defect key (lowest component first); ``days`` are
    the distinct run days on which the key was RED/AMBER/ERROR, oldest
    first — they are the evidence, and their count is the persistence."""
    lead = group[0]
    n = len(days)
    worst = ("RED" if any(r.outcome == "RED" for r in group) else
             "ERROR" if any(r.outcome == "ERROR" for r in group) else
             "AMBER" if any(r.outcome == "AMBER" for r in group) else
             "SKIPPED")
    if worst in IMMEDIATE:
        fix_class = "C"       # runbook 11: "/ C" — a break to investigate
        cause = (f"{_RUNBOOK_11}; {worst} on {n} run day(s) "
                 f"({days[0]} → {days[-1]})")
    else:
        fix_class = "R"       # runbook 11: "R (quarantine)" — a drift
        cause = (f"{_RUNBOOK_11}; AMBER persisted {n} run day(s) "
                 f"({days[0]} → {days[-1]}) ≥ {AMBER_PERSISTENCE_DAYS}, "
                 "so this is a condition, not a chart point")
    if worst == "SKIPPED" and all((r.detail or "").startswith(_SHADOW_HEAD) for r in group):
        fix_class = "G"       # CL-1055: a gate decision is owed, not data
        cause = (f"{_RUNBOOK_SHADOW}; SKIPPED in shadow on {n} run day(s) "
                 f"({days[0]} → {days[-1]}) ≥ {SKIP_PERSISTENCE_DAYS}")
    elif worst == "SKIPPED":
        fix_class = "D"       # the DATA the question waits on is what is owed
        cause = (f"{_RUNBOOK_SKIP}; SKIPPED on {n} run day(s) "
                 f"({days[0]} → {days[-1]}) ≥ {SKIP_PERSISTENCE_DAYS}")
    hc_gap = hc_decision = None
    if _is_hc_capability(lead):
        # F246 / CL-1382: an adopted HC question on the CAPABILITY checker.
        # finding.py demands a gap class and a decision for this lens (H35,
        # H43); both come from the inlet's registered class, never invented.
        gap, choice, what = hc_capability_class(lead.question_id) or _HC_UNCLASSED
        fix_class = _FIX_CLASS_OF_GAP.get(gap, "G")
        cause = f"{gap}: {GAP_CLASSES[gap]} - {what}; {worst} on {n} run day(s) ({days[0]} → {days[-1]})"
        hc_gap = gap
        hc_decision = {"choice": choice, "what": lead.detail[:200],
                       "why": (f"adopted question {lead.question_id} read {worst} on {n} run day(s); "
                               "a CAPABILITY finding is a work order (H34)"),
                       "how": what,
                       "next_test": f"{lead.question_id} reads GREEN on the nightly"}
    qids = sorted({r.question_id for r in group})
    evidence = [f"harness_ledger {d} {lead.checker} {'/'.join(qids)}"
                for d in days]
    evidence.append(f"latest: {lead.run_on} {worst} — {lead.inputs_note}")
    symptom = lead.detail[:300]
    if len(group) > 1:
        symptom += (f" (same condition under {len(group)} components: "
                    f"{', '.join(qids)})")
    return Finding(
        finding_id=finding_id_for(lead),
        #: HC-39a: the count this function already computed, now a FIELD.
        #: It was spent inside `likely_cause`'s prose and nowhere else, so
        #: 39b's escalation would have had to parse English to read it.
        persistence=n,
        run_on=days[0],
        seed=lead.seed,
        component_no=lead.component_no,
        component_label=lead.component_label,
        loop=_loop_of(lead.component_no),
        lens=lead.checker,
        symptom=symptom,
        question_ids=qids,
        evidence=evidence,
        likely_cause=cause,
        fix_class=fix_class,
        safe_change_envelope=("the component named; never the check, the "
                              "threshold or the scenario (R3)"),
        verification_required=sorted(REQUIRED_VERIFICATION),
        do_not=["do not change the check to accommodate the build (R3)",
                "do not treat a green re-run as closure without the "
                "full verification set (H28)"],
        # I24: an H41 escalation rides the CAPABILITY lens and names its
        # gap class in the question id (H41.L3.G7) — H35's class, read
        # from the receipt, never defaulted.
        gap_class=(hc_gap if hc_gap is not None else
                   _h41_gap_class(lead.question_id)
                   if lead.checker == "CAPABILITY"
                   and lead.question_id.startswith("H41.")
                   and lead.question_id.count(".") >= 2 else None),
        # and its H43 decision is the one the receipt IS: escalate — the
        # what/why/how are the receipt's own words, the next test that the
        # class stops recurring. Nothing invented here.
        decision=({"choice": "escalate",
                   "what": lead.detail[:200],
                   "why": f"the class recurred past the limit ({lead.inputs_note[:120]})",
                   "how": f"open the review the level names ({lead.question_id})",
                   "next_test": "no H41 receipt on this class within the recurrence window"}
                  if lead.checker == "CAPABILITY" and lead.question_id.startswith("H41.")
                  else hc_decision),
    )


def mechanical_findings(tonight: Sequence[CheckReceipt],
                        history: Iterable[CheckReceipt],
                        persistence_days: int = AMBER_PERSISTENCE_DAYS,
                        effective: Optional[Dict[str, dict]] = None,
                        ) -> Tuple[List[Finding], Dict[str, int]]:
    """Findings owed by tonight's receipts. ``history`` is every earlier
    receipt (the ledger); it supplies the persistence count for AMBER.
    Returns (findings, tally) where the tally says what was filed and
    what was deliberately withheld — a withheld AMBER is a decision, and
    the report prints it.

    I26 HC-AUTHORITY (2026-10-03): ``effective`` is the authority gate's
    pass (`authority_gate.effective_outcomes`), question id -> the word
    that ACTS. With it, a RED files at once only when its effective word
    is RED — a RED from a suite that has not earned RED_TRIGGER files on
    persistence like any AMBER, and an AMBER escalated on three
    consecutive run days files as a RED would. Without it (callers that
    predate the gate, and the tests that plant receipts directly) the raw
    word acts, as before. ERROR is not a verdict and always files at
    once."""
    bad = ("RED", "AMBER", "ERROR")
    history = list(history)
    # I24 HC-WORK-ORDERS (2026-10-03): CAPABILITY receipts are excluded
    # (the 700-finding disclaimer storm), EXCEPT the H41 escalations that
    # ride that lens — "a review is a work order", and seven L3/L4
    # receipts had never become one.
    from .order_freshness import mechanical_receipt_keeps
    tonight_all = [r for r in tonight if mechanical_receipt_keeps(r)]
    tonight = [r for r in tonight_all if r.outcome in bad]
    skipped = [r for r in tonight_all if r.outcome == "SKIPPED"]
    bad_days: Dict[Tuple[str, str], Set[str]] = defaultdict(set)
    skip_days: Dict[Tuple[str, str], Set[str]] = defaultdict(set)
    for r in history:
        if not mechanical_receipt_keeps(r):
            continue
        if r.outcome in bad:
            bad_days[defect_key(r)].add(r.run_on)
        elif r.outcome == "SKIPPED":
            skip_days[defect_key(r)].add(r.run_on)
    groups: Dict[Tuple[str, str], List[CheckReceipt]] = defaultdict(list)
    for r in tonight:
        key = defect_key(r)
        bad_days[key].add(r.run_on)
        groups[key].append(r)
    skip_groups: Dict[Tuple[str, str], List[CheckReceipt]] = defaultdict(list)
    for r in skipped:
        key = defect_key(r)
        if key in groups:          # graded RED/AMBER under another component tonight
            continue
        skip_days[key].add(r.run_on)
        skip_groups[key].append(r)

    tally = {"red_filed": 0, "amber_filed": 0, "amber_withheld": 0,
             "skipped_filed": 0, "skipped_withheld": 0, "silent_filed": 0,
             "conditions": len(groups) + len(skip_groups)}
    out: List[Finding] = []
    for key in sorted(groups):
        group = sorted(groups[key], key=lambda r: (r.component_no,
                                                   r.question_id))
        days = sorted(bad_days[key])
        if effective is None:
            immediate = any(r.outcome in IMMEDIATE for r in group)
        else:
            immediate = any(
                r.outcome == "ERROR"
                or effective.get(r.question_id, {}).get("effective") == "RED"
                for r in group)
            if any(r.outcome == "RED" for r in group) and not immediate:
                tally["red_downgraded"] = tally.get("red_downgraded", 0) + 1
        if immediate:
            tally["red_filed"] += 1
        elif len(days) >= persistence_days:
            tally["amber_filed"] += 1
        else:
            tally["amber_withheld"] += 1
            continue
        out.append(finding_from_receipts(group, days))
    # Part 1b: a question SKIPPED for SKIP_PERSISTENCE_DAYS distinct run
    # days is a work order — the input it waits on is owed.
    for key in sorted(skip_groups):
        group = sorted(skip_groups[key], key=lambda r: (r.component_no,
                                                        r.question_id))
        days = sorted(skip_days[key])
        if len(days) >= SKIP_PERSISTENCE_DAYS:
            tally["skipped_filed"] += 1
            out.append(finding_from_receipts(group, days))
        else:
            tally["skipped_withheld"] += 1
    # Part 1b: a SILENT lens. A checker with receipts on record and none
    # on the last SILENT_LENS_DAYS run days (tonight included) files —
    # "not graded" for a week is a condition, not a silence.
    run_days = sorted({r.run_on for r in history} | {r.run_on for r in tonight_all})
    if tonight_all:
        run_days = sorted(set(run_days) | {tonight_all[0].run_on})
    seen_by: Dict[str, Set[str]] = defaultdict(set)
    for r in history:
        seen_by[r.checker].add(r.run_on)
    for r in tonight_all:
        seen_by[r.checker].add(r.run_on)
    recent = run_days[-SILENT_LENS_DAYS:]
    if len(recent) >= SILENT_LENS_DAYS:
        for checker in sorted(seen_by):
            if checker == "CAPABILITY":
                continue
            missing = [d for d in recent if d not in seen_by[checker]]
            if len(missing) == len(recent):
                last = max(seen_by[checker])
                tally["silent_filed"] += 1
                out.append(silent_lens_finding(checker, last_seen=last,
                                               missing_days=missing))
    return out, tally


def silent_lens_finding(checker: str, *, last_seen: str,
                        missing_days: Sequence[str]) -> Finding:
    """One finding per silent lens, keyed on the lens (idempotent across
    nights); the evidence is the run days it wrote nothing on."""
    return Finding(
        finding_id=f"F-MECH-{checker}-lens.silent",
        run_on=missing_days[0],
        seed=None,
        component_no=50,
        component_label="Harness itself",
        loop="CROSS-CUTTING",
        lens=checker,
        symptom=(f"the {checker} lens wrote NO receipt on the last "
                 f"{len(missing_days)} run day(s) ({missing_days[0]} → "
                 f"{missing_days[-1]}); last receipt {last_seen}. The report's "
                 "'not graded' here means nothing ran for it — and nothing filed"),
        question_ids=[f"{checker}.lens"],
        evidence=[f"harness_ledger: no {checker} receipt on {d}" for d in missing_days]
        + [f"harness_ledger: last {checker} receipt {last_seen}"],
        likely_cause=("the lens runs in a tier the nightly does not reach (the "
                      "Sunday heavy tier), or its runner raised inside a guard; "
                      "either way the estate is ungraded on this lens"),
        fix_class="C",
        safe_change_envelope=("the runner tier or the guard; never the lens's "
                              "own questions (R3)"),
        verification_required=sorted(REQUIRED_VERIFICATION),
        do_not=["do not mark the lens GREEN to silence this — a receipt "
                "with a measurement is the only closure"],
    )
