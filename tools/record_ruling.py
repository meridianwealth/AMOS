r"""RECORD A RULING — once, from the ledger, everywhere it must be read (CL-307, addendum 773).

    py -3.14 tools/record_ruling.py --addendum 751 --rows CL-279 --assign prod-49 \
        --by amos-assistant --on 2026-10-17                 # dry run: prints the cells
    ... --write                                             # writes, commits, assigns

    --unassigned      in place of --assign: the ruling is recorded and the nightly
                      flags the row (no session named)
    --still-open TEXT a PART of the row is ruled (e.g. "links 2 and 4 still open"):
                      the cell carries the text, and the row must STAY queued
    --vault PATH      default: AMOS_VAULT or ~/Documents/AMOS-vault

The assistant runs it in the same turn Hussain rules, after the addendum is on disk.
It REFUSES, and exits 2 with nothing written, when:
- the addendum's RULINGS line does not rule the row;
- the cell's original lead cannot be recovered;
- the written cell would not read as ruled to the sitting;
- the register's shape is not SOUND;
- anything other than the named cells would change.

After the write it re-reads the real sitting. A row still queued exits 3 and is
not assigned. The board (`tools/fold_clusters.py --status`) then shows the row
gone, with the owning session beside its cluster.

The library, its steps and their provenance: `adaptive_apex/governance/ruling_record.py`.
"""
from __future__ import annotations

import argparse
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import ruling_record as RR  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--addendum", type=int, required=True)
    ap.add_argument("--rows", required=True, help="comma-separated fault ids, e.g. CL-279,CL-284")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--assign", metavar="SESSION")
    g.add_argument("--unassigned", action="store_true")
    ap.add_argument("--by", required=True, help="who records it (the assistant session)")
    ap.add_argument("--on", required=True, help="the ruling's date, YYYY-MM-DD (never read from a clock)")
    ap.add_argument("--still-open", default="")
    ap.add_argument("--vault", default=os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    rows = [r.strip() for r in a.rows.split(",") if r.strip()]
    try:
        p = RR.plan(a.repo, a.vault, a.addendum, rows, on=a.on, by=a.by, still_open=a.still_open)
    except RR.RulingRefused as e:
        print(f"REFUSED: {e}")
        return 2
    print(f"addendum {p.addendum}: \"{p.quote[:120]}\"")
    for r, (before, after) in p.cells.items():
        print(f"  {r}: {'UNCHANGED (already carries it)' if before == after else 'WILL WRITE'}")
        if before != after:
            print(f"    after: {after[-260:]}")
    if not a.write:
        print("DRY RUN: nothing written. Re-run with --write.")
        return 0
    msg = (f"Register: {', '.join(p.rows)} recorded as RULED from ledger addendum {p.addendum} "
           f"(tools/record_ruling.py, by {a.by}) - the Needs-a-ruling cell written from the "
           f"addendum in the sitting's convention, lead preserved. HEAD-plus-mine blob through "
           f"a private index; only those cells changed.\n")
    try:
        sha = RR.commit(a.vault, p, message=msg) if p.changed else p.head
    except RR.RulingRefused as e:
        print(f"REFUSED at the write: {e}")
        return 2
    print(f"vault commit {sha[:10]}" + (" (no change: already recorded)" if not p.changed else ""))
    if p.shared_index_note:
        print(f"  NOTE: {p.shared_index_note}")
    with open(os.path.join(a.vault, RR.OPEN_ITEMS_REL), "rb") as fh:
        live = RR.queued_ids(a.repo, fh.read().decode("utf-8"))
    bad = [r for r in p.rows if (r in live) != bool(a.still_open)]
    if bad:
        print(f"FAILED: the sitting does not read {bad} as recorded; nothing assigned")
        return 3
    for r in p.rows:
        if a.still_open:
            print(f"  {r}: stays queued ({a.still_open}); not assigned")
            continue
        try:
            res = RR.assign(r, addendum=p.addendum, by=a.by, on=a.on,
                            session=None if a.unassigned else a.assign)
        except RR.RulingRefused as e:
            print(f"  {r}: ASSIGNMENT REFUSED: {e}")
            return 4
        print(f"  {r}: left the queue; {res.state} {res.cluster}" + (f" -> {res.session}" if res.session else f" ({res.note})"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
