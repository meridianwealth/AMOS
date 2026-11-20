"""I26 HC-AUTHORITY — authority is consulted before a RED acts, and three
consecutive ambers on one condition become a RED candidate.

THE GAP, NAMED BEFORE THE BUILD (R3). `AuthorityLadder.estate_outcome` —
the H12 rule that only a suite with 100% planted recall and a false-alarm
rate under the floor may raise RED, and H31's storm suspension — had no
caller. A RED on any receipt filed a work order at once whatever the
suite's rung (`receipt_findings.IMMEDIATE`), so the ladder's whole purpose,
"a false red costs more than the bug", governed nothing: every suite was
AMBER_ONLY and every RED acted as RED. And `freeze_policy.amber` — "three
consecutive ambers on one metric = red" — was nowhere: an AMBER that
persisted filed an order on the third day and stayed AMBER forever.

WHAT THIS DOES. One pass over tonight's receipts after they are all in:

  RAW RED      stays RED only if its checker's drill suite stands at
               RED_TRIGGER and the estate is not in storm (H31: in storm a
               RED needs corroboration — a second checker RED on the same
               component tonight, or the same condition RED on the
               previous run day). Otherwise its EFFECTIVE outcome is AMBER
               and the reason names the suite and its eligibility.
  RAW AMBER    on a condition that read AMBER (or worse) on the two
               previous run days is ESCALATED to a RED candidate
               (freeze_policy.amber), then gated by the same rule.
  ERROR        is not a verdict; it passes through (a section that could
               not run files at once, as before).

The record is never changed: the receipt on the ledger keeps its raw word.
What changes is what ACTS on it — `receipt_findings` files at once only on
an EFFECTIVE RED (or ERROR); a downgraded RED files on persistence like any
AMBER. The pass is written to `effective_outcomes.json` for the freeze
board (I27) and summarised in one receipt, `HC.authority`.

Checkers with no drill suite (CAPABILITY, HARMONY, DOUBLE_LOOP, WATCH,
ARCHITECTURE) have no rung: AMBER-only, which is the ladder operating.

*Dated note, 2026-11-20 (R-CL114-1 option E, RATIFIED, ledger 6d451fde;
F201 / CL-114, session A14):* DOUBLE_LOOP and ARCHITECTURE now HAVE drill
suites (`double_loop.reask`, `architecture.append_only`), enrolled for the
count and the drills with their records carried in, and BARRED from RED by
`authority.NOT_ELIGIBLE_FOR_RED` until CL-914 is ruled. Their REDs read
AMBER here with that reason, checked before the rung. CAPABILITY, HARMONY
and WATCH still have no suite.

New rule: none. H12, H31 and freeze_policy.amber are the spec's; the
persistence figure is the estate's (AMBER_PERSISTENCE_DAYS, reused).
"""

from __future__ import annotations

import json
import os
from collections import defaultdict
from typing import Dict, Iterable, List, Optional, Sequence

from . import HEALTH_DATA_DIR
from .authority import RED_TRIGGER, AuthorityLadder, red_barred
from .false_alarms import SUITE_OF_CHECKER
from .ledger import CheckReceipt
from .receipt_findings import AMBER_PERSISTENCE_DAYS, defect_key

QUESTION_ID = "HC.authority"
STATE_BASENAME = "effective_outcomes.json"
BAD = ("RED", "AMBER", "ERROR")


def _days_bad(history: Iterable[CheckReceipt]) -> Dict[tuple, set]:
    out: Dict[tuple, set] = defaultdict(set)
    for r in history:
        if r.outcome in BAD and r.checker != "CAPABILITY":
            out[defect_key(r)].add(r.run_on)
    return out


def _run_days(history: Iterable[CheckReceipt]) -> List[str]:
    return sorted({r.run_on for r in history})


def effective_outcomes(tonight: Sequence[CheckReceipt],
                       history: Sequence[CheckReceipt],
                       ladder: AuthorityLadder, run_on: str,
                       persistence_days: int = AMBER_PERSISTENCE_DAYS,
                       ) -> Dict[str, dict]:
    """question_id -> {raw, effective, reason, suite, escalated}."""
    history = [r for r in history if r.run_on != run_on]
    bad_days = _days_bad(history)
    days = _run_days(history)
    prev = [d for d in days if d < run_on][-(persistence_days - 1):] if persistence_days > 1 else []
    red_components_tonight: Dict[int, set] = defaultdict(set)
    for r in tonight:
        if r.outcome == "RED":
            red_components_tonight[r.component_no].add(r.checker)
    out: Dict[str, dict] = {}
    for r in tonight:
        if r.checker == "CAPABILITY" or r.outcome not in ("RED", "AMBER"):
            continue
        key = defect_key(r)
        suite = SUITE_OF_CHECKER.get(r.checker)
        escalated = False
        candidate = r.outcome
        if r.outcome == "AMBER":
            if len(prev) == persistence_days - 1 and all(d in bad_days[key] for d in prev):
                escalated, candidate = True, "RED"
        if candidate != "RED":
            continue
        corroborated = (len(red_components_tonight[r.component_no]) > 1
                        or (prev and prev[-1] in bad_days[key]
                            and any(h.outcome == "RED" and defect_key(h) == key
                                    and h.run_on == prev[-1] for h in history)))
        if suite is None:
            effective, reason = "AMBER", (f"{r.checker} has no drill suite: no "
                                          "authority to raise RED (H12)")
        elif red_barred(suite):
            # R-CL114-1 option E (2026-11-20): enrolled for the count and the
            # drills, never for RED, whatever rung the ladder file holds.
            effective, reason = "AMBER", f"{suite}: {red_barred(suite)} (H12)"
        else:
            rec = ladder.suite(suite)
            if rec.rung != RED_TRIGGER:
                ok, why = rec.eligible_for_red()
                effective, reason = "AMBER", f"{suite} is {rec.rung}: {why} (H12)"
            elif ladder.storm and not corroborated:
                effective, reason = "AMBER", ("storm mode: over the weekly false-alarm "
                                              "budget and no corroboration (H31)")
            else:
                effective, reason = "RED", (f"{suite} holds RED_TRIGGER"
                                            + ("; corroborated" if corroborated else ""))
        if escalated:
            reason = (f"three consecutive run days AMBER on this condition "
                      f"({', '.join(prev)}, {run_on}) escalate to RED "
                      f"(freeze_policy.amber); " + reason)
        out[r.question_id] = {"raw": r.outcome, "effective": effective, "reason": reason,
                              "suite": suite, "escalated": escalated,
                              "component_no": r.component_no, "checker": r.checker}
    return out


def write_state(run_on: str, rows: Dict[str, dict],
                health_root: str = HEALTH_DATA_DIR) -> str:
    path = os.path.join(health_root, STATE_BASENAME)
    os.makedirs(health_root, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(path, json.dumps({"run_on": run_on, "basis": "H12 authority ladder, H31 storm, "
                   "freeze_policy.amber; raw words stay on the ledger",
                   "outcomes": rows}, indent=1, sort_keys=True), encoding="utf-8")
    return path


def authority_receipt(run_on: str, rows: Dict[str, dict],
                      ladder: AuthorityLadder) -> CheckReceipt:
    reds = sorted(q for q, v in rows.items() if v["effective"] == "RED")
    down = sorted(q for q, v in rows.items() if v["raw"] == "RED" and v["effective"] != "RED")
    esc = sorted(q for q, v in rows.items() if v["escalated"])
    rungs = "; ".join(f"{n} {rec.rung}" for n, rec in sorted(ladder.suites.items()))
    parts = [f"effective RED {len(reds)}" + (f" ({', '.join(reds)})" if reds else ""),
             f"RED downgraded to AMBER by authority {len(down)}"
             + (f" ({', '.join(down[:6])}{'…' if len(down) > 6 else ''})" if down else ""),
             f"AMBER escalated on three consecutive run days {len(esc)}"
             + (f" ({', '.join(esc[:6])}{'…' if len(esc) > 6 else ''})" if esc else ""),
             "STORM" if ladder.storm else "no storm",
             f"ladder: {rungs or 'no suites'}"]
    if esc or reds:
        outcome = "AMBER"
        head = ("a condition has persisted three run days or a RED stands with "
                "authority — ")
    else:
        outcome, head = "GREEN", "no condition escalated and no RED stands — "
    return CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note="tonight's receipts against the ledger's previous run days "
                    "and the authority ladder",
        detail=head + " || ".join(parts))
