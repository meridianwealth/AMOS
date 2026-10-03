"""I09 HC-READ-ATTEST — a receipt over a capped read says what it read.

THE GAP, NAMED BEFORE THE BUILD (R3). `MonitorContext.jsonl` reads at most
20,000 rows (60,000 for the kc4 pool) from the HEAD of a store and
`truncated()` recorded that it had — and nothing read the record. The
fabric ledger stood at 52,663 rows: eight monitors judged whole-population
invariants ("no entry is back-dated", "every LOOK carries a finding")
over its oldest 20,000 and printed "no back-dated entries in 20000" as if
that were the ledger. The kc4 pool, 161,168 rows, the same under its
60,000 cap. And the harness ledger, 18,643 rows growing ~940 a night, was
two nights from a head read handing `_last_drill_outcome` September's
drill for ever.

WHAT THIS DOES. `monitors.py` now streams the whole store for a whole-
population check (`rows_where`, uncapped, the filtered subset in memory),
reads the TAIL where a reader wants the newest rows (`jsonl(tail=True)`),
and stamps every monitor receipt that read through the cap with rows read
against rows available (`run_all`). This module turns the run's read
record into one receipt, `HC.read_attest`: AMBER when any monitor judged
over a head-truncated read (its verdict is about the oldest rows), GREEN
with the capped reads listed otherwise, UNMEASURED when no capped read was
taken.

New rule: none. The persistence rule R-12 governs (AMBER only).
"""

from __future__ import annotations

from typing import Dict

from .ledger import CheckReceipt

QUESTION_ID = "HC.read_attest"


def read_attest_receipt(run_on: str, attestation: Dict[str, dict]) -> CheckReceipt:
    if not attestation:
        outcome, detail = "SKIPPED", "UNMEASURED — no capped read was taken this run"
    else:
        bad = sorted(rel for rel, a in attestation.items()
                     if a["truncated"] and a["mode"] == "head")
        lines = []
        for rel, a in sorted(attestation.items()):
            avail = f"{a['available']:,}" if a["available"] is not None else "?"
            lines.append(f"{rel.rsplit('/', 1)[-1]} {a['read']:,} of {avail} "
                         f"({a['mode']}{', TRUNCATED' if a['truncated'] else ''})")
        if bad:
            outcome = "AMBER"
            detail = (f"{len(bad)} store(s) judged over a head-truncated read — "
                      f"the verdict is about the OLDEST rows: {', '.join(bad)} || "
                      + "; ".join(lines))
        else:
            outcome = "GREEN"
            detail = (f"{len(attestation)} capped read(s), none truncated at the "
                      f"head || " + "; ".join(lines))
    return CheckReceipt(
        run_on=run_on, checker="GROUNDED", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note="MonitorContext's read record against each store's streamed count",
        detail=detail)
