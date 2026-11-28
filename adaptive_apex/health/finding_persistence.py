r"""On how many distinct run days has this defect been seen?

`HC-39a`'s second half. The first half is the id: stop keying a finding on
the day it was noticed. **That alone is not enough**, and the reason is worth
stating because it nearly shipped that way.

`full_assurance.py` persists a finding only when its id is not already
`known`. With a date in the key every night's finding was new, so 692 rows
accumulated for 64 defects. **With the date removed and nothing else changed,
the opposite failure appears:** the defect is filed on the first night and
silently skipped on every night after, with no record that it recurred at
all. One bug would have been traded for its mirror image.

So recurrence must be COUNTED, and the pin says so in as many words — *"the
same defect on two different run days resolves to ONE id and ONE work order
whose persistence count is 2."*

THE SIGHTINGS RECORD ALREADY EXISTS
=====================================
No new store. `data/health/harness_ledger.jsonl` already carries a receipt
per check per night, and a receipt already carries the `finding_id` it
raised — 1,130 such rows on 536 distinct ids when this was written.
**Persistence is a GROUP-BY over a ledger the estate already keeps.**

What made it unreadable was the key, not the data. Measured 2026-09-25,
before the fix: **not one finding id had ever been seen on two different run
days, 0 of 536**, and the id's date equalled the run date on 536 of 536
sightings. Those two numbers together are the whole defect — the ledger was
recording recurrence faithfully into a key that could not express it.

A NUMBER, NOT A SENTENCE
==========================
`receipt_findings.finding_from_receipts` already computed this count and
spent it inside a prose string — *"AMBER persisted N run day(s)"*. `39b`'s
escalation reads persistence to decide a rung, and reading it from that
string means parsing English, which is the language judgement `REG-35e`'s
break-test refuted. `Finding.persistence` is an integer field, and `None`
means UNCOUNTED — never silently 1.

WHAT IT DOES THAT THE PIN DOES NOT REQUIRE
============================================
  1. **`None` is a distinct answer.** A finding whose id never appears on
     the ledger has not been seen zero times; it has not been MEASURED, and
     a checker that reported 0 would be asserting a defect is gone when it
     may simply never have emitted a receipt.
  2. **It returns the DAYS, not just the count**, so a reader can see the
     gap pattern — five consecutive nights and five nights spread over a
     month are different conditions with the same count.
  3. **It reports ids whose key still carries a date**, so the sixth
     construction site is visible the day it is written rather than after a
     month of re-filing.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Dict, Iterable, List, Optional, Sequence

from .finding import DATE_IN_ID, Finding
from .ledger import CheckReceipt


def sightings(receipts: Iterable[CheckReceipt]) -> Dict[str, List[str]]:
    """finding_id -> the distinct run days it was seen on, oldest first.

    Distinct days, not receipt count: one defect can raise several receipts
    in one night under different question ids — measured, fourteen in one
    case — and counting receipts would read a single night as a fortnight.
    """
    out: Dict[str, set] = {}
    for receipt in receipts:
        fid = getattr(receipt, "finding_id", None)
        if fid:
            out.setdefault(fid, set()).add(receipt.run_on)
    return {fid: sorted(days) for fid, days in out.items()}


def persistence_of(finding_id: str,
                   receipts: Iterable[CheckReceipt]) -> Optional[int]:
    """Distinct run days, or None when the ledger has never seen this id.

    None is not zero. An id absent from the ledger is UNMEASURED, and
    reporting 0 would assert the defect is gone.
    """
    days = sightings(receipts).get(finding_id)
    return len(days) if days else None


def with_persistence(findings: Sequence[Finding],
                     receipts: Iterable[CheckReceipt]) -> List[Finding]:
    """The same findings, each carrying its counted persistence.

    A finding that already carries a count keeps it — `receipt_findings`
    computes its own from the receipts it grouped, which is a better source
    than this one for that path because it has the defect key rather than
    only the id.
    """
    seen = sightings(receipts)
    out: List[Finding] = []
    for f in findings:
        if f.persistence is not None:
            out.append(f)
            continue
        days = seen.get(f.finding_id)
        out.append(replace(f, persistence=len(days)) if days else f)
    return out


def dated_ids(findings: Iterable[Finding]) -> List[str]:
    """Ids still keyed on a day. The sixth construction site, made visible.

    Historical rows legitimately carry them and are not a defect — this is
    for findings being produced NOW, which is why callers pass tonight's
    findings and not the store.
    """
    return sorted({f.finding_id for f in findings
                   if DATE_IN_ID.search(f.finding_id)})
