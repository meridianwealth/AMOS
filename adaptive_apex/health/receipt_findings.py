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
  would produce malformed findings by construction.
- **The runbook is cited, not invented.** Runbook entry 11 ("Harness red
  overnight") is the estate's own diagnosis for a mechanical RED; its
  fix classes are the ones written there. Vindication stays unmeasured
  until closures measure it (H15).
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Dict, Iterable, List, Sequence, Set, Tuple

from .finding import REQUIRED_VERIFICATION, Finding
from .ledger import CheckReceipt
from .question_bank import COMPONENTS

#: Chosen a priori — the same figure as watcher.STALL_DAYS, for the same
#: reason: one day is a pause, two a coincidence, three a condition.
AMBER_PERSISTENCE_DAYS = 3

#: Outcomes that file at once (the harness itself breaking is a RED).
IMMEDIATE = ("RED", "ERROR")

#: Runbook entry 11, verbatim from runbooks.RUNBOOK: "Harness red
#: overnight" — likely cause "Real break or flaky suite", fix "R
#: (quarantine) / C". Persistence across nights is what separates the
#: two; a first-night RED still files because RED is not an XmR point.
_RUNBOOK_11 = ("runbook 11 (Harness red overnight): real break or flaky "
               "suite — vindication unmeasured (H15)")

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
             "AMBER")
    if worst in IMMEDIATE:
        fix_class = "C"       # runbook 11: "/ C" — a break to investigate
        cause = (f"{_RUNBOOK_11}; {worst} on {n} run day(s) "
                 f"({days[0]} → {days[-1]})")
    else:
        fix_class = "R"       # runbook 11: "R (quarantine)" — a drift
        cause = (f"{_RUNBOOK_11}; AMBER persisted {n} run day(s) "
                 f"({days[0]} → {days[-1]}) ≥ {AMBER_PERSISTENCE_DAYS}, "
                 "so this is a condition, not a chart point")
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
    )


def mechanical_findings(tonight: Sequence[CheckReceipt],
                        history: Iterable[CheckReceipt],
                        persistence_days: int = AMBER_PERSISTENCE_DAYS,
                        ) -> Tuple[List[Finding], Dict[str, int]]:
    """Findings owed by tonight's receipts. ``history`` is every earlier
    receipt (the ledger); it supplies the persistence count for AMBER.
    Returns (findings, tally) where the tally says what was filed and
    what was deliberately withheld — a withheld AMBER is a decision, and
    the report prints it."""
    bad = ("RED", "AMBER", "ERROR")
    tonight = [r for r in tonight
               if r.checker != "CAPABILITY" and r.outcome in bad]
    bad_days: Dict[Tuple[str, str], Set[str]] = defaultdict(set)
    for r in history:
        if r.checker != "CAPABILITY" and r.outcome in bad:
            bad_days[defect_key(r)].add(r.run_on)
    groups: Dict[Tuple[str, str], List[CheckReceipt]] = defaultdict(list)
    for r in tonight:
        key = defect_key(r)
        bad_days[key].add(r.run_on)
        groups[key].append(r)

    tally = {"red_filed": 0, "amber_filed": 0, "amber_withheld": 0,
             "conditions": len(groups)}
    out: List[Finding] = []
    for key in sorted(groups):
        group = sorted(groups[key], key=lambda r: (r.component_no,
                                                   r.question_id))
        days = sorted(bad_days[key])
        immediate = any(r.outcome in IMMEDIATE for r in group)
        if immediate:
            tally["red_filed"] += 1
        elif len(days) >= persistence_days:
            tally["amber_filed"] += 1
        else:
            tally["amber_withheld"] += 1
            continue
        out.append(finding_from_receipts(group, days))
    return out, tally
