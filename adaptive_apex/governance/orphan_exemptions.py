"""Ruling ids whose ABSENCE from the register is itself a recorded decision.

F25 / CL-115 (2026-10-07).

WHY THIS IS A FILE AND NOT A CONSTANT IN THE CHECKER
=====================================================
It began as a constant inside `health/checkers/architecture.py`, next to the
scan that reads it, and that was wrong in a way only running the suite
showed. An exemption entry must QUOTE the record that makes the absence
deliberate, so the entry contains the ruling id as a literal — and
`architecture.py` sits inside the health-package glob that the nightly
`ARCH.orphans` receipt and `tests/test_f21_governance_tooling.py::
test_the_nightly_orphan_receipt_scope_reads_no_orphan` both scan. The
checker's own suppression list therefore read as an orphan citation and
took that test red. **A suppression that trips the check it suppresses is
not a near miss; it is the list being in the wrong layer.**

`governance/` is the right layer and the register says so in its own words:
not `contracts/` (definitions without state) and not `runtime/` (stateful
services and ledgers) — R-PS-2 draws that line, and the record of which
rulings are deliberately unregistered is a governance record exactly as
`ruling_register.py` is. It is also outside every health glob, so the data
cannot collide with the checks that read it.

WHAT AN ENTRY MEANS, AND WHAT IT DOES NOT
==========================================
An entry says: *this id is cited by code, is absent from
`ruling_register.py`, and that absence is a decision somebody recorded.* It
does NOT say the citation is unimportant, and it does not hide the id — the
nightly receipt NAMES every exempted id and the files citing it, every
night.

**THE RESEARCH THAT SHAPED THE SHAPE**, because a suppression list is the
part of a check that rots:

* Sadowski et al., *"Tricorder: Building a Program Analysis Ecosystem"*
  (ICSE 2015), grade A, from source: *"We define an effective false positive
  as any report from the tool where a user chooses not to take action to
  resolve the report."* and *"A rate >= 10% puts the analyzer on probation
  ... If the rate goes above 25%, we may decide to turn the analyzer off
  immediately"*. Widening the orphan scan estate-wide leaves exactly one
  standing finding that nobody will ever act on. Without an exemption the
  check runs at a 100% effective false-positive rate and gets muted, which
  is strictly worse than not widening it.
* Hu, Wang, Rubin & Pradel, *"An Empirical Study of Suppressed Static
  Analysis Warnings"* (Proc. ACM Softw. Eng. 2, FSE, Article FSE014, 2025),
  grade A, from source and arguing the other way: *"the number of
  suppressions in a project tends to continuously increase over time"*,
  *"50.8% of all suppressions do not affect any warning and hence are
  practically useless"*, *"some suppressions, including useless ones, may
  unintentionally hide future warnings"*.

Reconciled rather than ranked: the first says the exemption must exist, the
second says a plain list will rot. So an entry is **self-retiring** —
`health.checkers.architecture.stale_exemptions` fails it the moment it stops
being earned, on either limb (the id got registered, or nothing cites it any
more), and refuses an entry carrying no basis. That check is the mechanism
the FSE finding asks for and that a stock suppression list does not have.

ADDING AN ENTRY IS A GOVERNANCE ACT. Each one suppresses a question about
whether a ruling binding this estate's code can be found. Quote the record;
do not summarise it.
"""
from __future__ import annotations

from typing import Dict

#: The file holding this data, excluded from the scan that reads it — a
#: definition is not a citation. The estate's own idiom:
#: `health/cited_values.py`'s `scan_misnamed` skips `ruling_register.py` and
#: itself, *"the register defines the ids and this lens quotes the case it
#: was built on: neither is a citation"*.
SCAN_SELF = "adaptive_apex/governance/orphan_exemptions.py"

#: id -> the record that makes its absence from the register deliberate.
EXEMPT_ORPHANS: Dict[str, str] = {
    "R-RGM-4": (
        "MILESTONE_LEDGER.md addendum 244 (2026-09-10), in terms: "
        "\"R-RGM-4 CLOSED AS NO-DEFECT, better than the register knew: the "
        "ids' absence from ruling_register.py is DELIBERATE AND RECORDED - "
        "two guards refused the draft (ledger-first sequencing, "
        "test_every_ruling_in_force_appears_in_the_ledger and the "
        "non-exhaustiveness guard), the reasoning recorded at the "
        "apex_harness_m11.py table\". Cited by "
        "adaptive_apex/scenarios/apex_harness_m11.py and "
        "register_ceremony.py, measured 2026-10-07."
    ),
}
