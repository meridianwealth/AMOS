r"""The register, filtered — one surface for the five questions it answers.

    py -3.14 tools/register.py                       # everything outstanding
    py -3.14 tools/register.py --owner engineering   # what is mine
    py -3.14 tools/register.py --startable           # what I can start NOW
    py -3.14 tools/register.py --workstream data-quality
    py -3.14 tools/register.py --milestone M14
    py -3.14 tools/register.py --tier 1

`REG-37`. The build order states the item as five questions and one answer
each:

      what is outstanding?            the register
      what is not mine to decide?     filter OWNER
      what can I start right now?     filter READINESS
      what belongs to this track?     filter WORKSTREAM
      to what Definition of Done?     filter MILESTONE

**Every one of them is a filter over columns the register already has.** The
item's remaining work was never the schema — it was that nothing could ASK.

RENDERS, NOT RETIREMENT
-------------------------
Addendum 408 blessed finishing this *"either way; whether the other two files
become RENDERS or are retired is engineering's choice."* **Renders is
chosen, and the reason is that retirement is the irreversible option and
buys nothing this does not.** All three other files already declare
themselves subordinate in their own words — the build order says *"THIS FILE
IS A VIEW. THE LEDGER IS THE RECORD"*, the M14 file is struck as
*"SUPERSEDED ON THE DAY IT WAS CREATED"*, and the retired file is *"closed,
and moved out"*. `tests/test_one_register.py` pins those declarations so a
future edit cannot quietly turn one back into a parallel register.

**It absorbs 37a.** Two `CLAUDE.md` pointers both answered *"what is
blocking"* and named different files. That was never a routing bug to be
split into two questions; it was the symptom of there being two registers.
One register, one command, and the collision has nowhere to recur.

WHAT `--startable` MEANS, AND WHAT IT DOES NOT
------------------------------------------------
A row is startable when its `Blocked on` cell says nothing is holding it.
**That is the row's own declaration and nothing more.** Addendum 412's
warning stands: a mechanically-verified order still had three wrong
positions, so if a row cannot be started when you reach it, record the
undeclared dependency in the row, re-position it, and take the next startable
row. Only a ruling blocks.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:                             # pragma: no cover
    sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.governance.id_registry import (              # noqa: E402
    DEFAULT_VAULT, ISSUANCE_SITES, build_index,
)

#: What a `Blocked on` cell says when nothing holds the row. Read as a set of
#: literals rather than by sentiment: the cell is prose, and deciding
#: "is this blocked?" from prose is the language judgement REG-35e's
#: break-test refuted.
NOT_BLOCKED = ("none", "nothing", "-", "—", "")


#: Status words that mean the row is NO LONGER OUTSTANDING.
#:
#: **Measured 2026-10-01: this filter read `"BUILT" not in Status` and nothing
#: else, so a row settled by any of the other eight declared words stayed in
#: the outstanding listing forever.** `G21 CP-RESCORE` is the case that found
#: it: it was CLOSED 2026-09-30 and kept appearing under `--startable`, which
#: is the register advertising work that is finished — the exact failure the one
#: register exists to prevent, inside the tool that answers for it.
#:
#: Not every word in the declared vocabulary belongs here. OPEN,
#: OPEN-NOT-BLOCKING, BLOCKED and DEFERRED are all still outstanding: a
#: deferred row is waiting, not done. The vocabulary itself is held by
#: `tests/test_register_schema_conformance.py`, which is a test and cannot be
#: imported from a tool, so this is the SETTLED SUBSET restated with its reason
#: and pinned there by `test_the_status_column_is_a_claim_from_a_declared_vocabulary`.
SETTLED_STATUS = ("BUILT", "CLOSED", "RESOLVED", "STRUCK", "WITHDRAWN",
                  "RETIRED", "SUPERSEDED")


def _is_settled(cell: str) -> bool:
    """Is this row done? Leading word only, so prose cannot settle a row."""
    head = cell.strip().lstrip("*~ ").strip().upper()
    return head.startswith(SETTLED_STATUS)


def _is_startable(cell: str) -> bool:
    head = cell.strip().lstrip("*").strip().rstrip(".").lower()
    if head in NOT_BLOCKED:
        return True
    # "nothing — the handler fix landed", "none. AND IT IS WHAT MAKES ..."
    for token in NOT_BLOCKED:
        if token and head.startswith(token + " ") or head.startswith(
                token + "."):
            return True
    return False


def main(argv=None) -> int:
    # The register carries U+2212 and em-dashes; a cp1252 console would
    # crash MID-LISTING and the operator would read a partial register as
    # the whole one. Same defect, same fix, as `tools/id_namespace.py`.
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):      # a captured non-tty stream
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--owner")
    ap.add_argument("--workstream")
    ap.add_argument("--milestone")
    ap.add_argument("--tier")
    ap.add_argument("--startable", action="store_true")
    ap.add_argument("--include-built", action="store_true",
                    help="outstanding means not-BUILT; this shows those too")
    ap.add_argument("--vault", type=Path, default=DEFAULT_VAULT)
    args = ap.parse_args(argv)

    key = ISSUANCE_SITES[0].key
    rows = [i for i in build_index(args.vault).issuances if i.site_key == key]
    total = len(rows)

    if not args.include_built:
        rows = [i for i in rows if not _is_settled(i.cell("Status"))]
    for field, want in (("Owner", args.owner),
                        ("Workstream", args.workstream),
                        ("Milestone", args.milestone),
                        ("Tier", args.tier)):
        if want:
            rows = [i for i in rows
                    if want.lower() in i.cell(field).lower()]
    if args.startable:
        rows = [i for i in rows if _is_startable(i.cell("Blocked on"))]

    print(f"THE REGISTER — {len(rows)} of {total} rows\n" + "=" * 72)
    for i in sorted(rows, key=lambda i: i.cells[0]):
        print(f"\n  {i.cells[0]}  {i.qualified}   "
              f"[{i.cell('Owner')} / tier {i.cell('Tier')} / "
              f"{i.cell('Workstream')} / {i.cell('Milestone')}]")
        print(f"      {i.cell('Item')[:150]}")
        blocked = i.cell("Blocked on")
        if not _is_startable(blocked):
            print(f"      BLOCKED ON: {blocked[:130]}")
        print(f"      done when:  {i.cell('Pinned by')[:130]}")
    print("\n" + "=" * 72)
    print("Seq is the build ORDER and it is an optimal order, not a gate")
    print("chain. A row that cannot start is a re-ordering, not a halt:")
    print("record the undeclared dependency in the row and take the next")
    print("startable one. Only a ruling blocks.")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
