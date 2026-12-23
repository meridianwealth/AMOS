r"""RECORD A RULING — once, from the ledger, everywhere it must be read (CL-307, addendum 773).

    py -3.14 tools/record_ruling.py --addendum 751 --rows CL-279 --assign prod-49 \
        --by amos-assistant --on 2026-10-17                 # dry run: prints the cells
    ... --write                                             # writes, commits, assigns

    --unassigned      in place of --assign: the ruling is recorded and the nightly
                      flags the row (no session named)
    --still-open TEXT a PART of the row is ruled (e.g. "links 2 and 4 still open"):
                      the cell carries the text, and the row must STAY queued
    --deferred-to TEXT (CL-703) the ruling holds the row's question to a named later
                      occasion ("once the first strategies reach T2"): the cell reads
                      DEFERRED, the row is neither asked nor handed, and it is listed
                      with its occasion by tools/rulings_tickets.py. Refused unless the
                      addendum's own RULINGS words defer the row. Nothing is assigned.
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

CL-313 (2026-10-19). A ruling may also be recorded by a DATED NOTE under an older
addendum (the 2026-10-09..14 sittings under 665): `--addendum 665 --rows CL-167`
reads the note in its structured shape and dates the cell by the NOTE. And a
ruling that names no row at all is listed by

    py -3.14 tools/record_ruling.py --anchors                   # RULED, OWNED BY NO ROW
    py -3.14 tools/record_ruling.py --addendum 717 --open-row draft.json [--cluster KEY]

which composes the door's draft for a new fault row; the door REFUSES it until a
session fills `where` / `owner_module` and the cluster (`tools/log_fault.py
--draft draft.json`). The door stays the only writer of a row.

The library, its steps and their provenance: `adaptive_apex/governance/ruling_record.py`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import ruling_record as RR  # noqa: E402


def _ledger(repo: str) -> str:
    with open(os.path.join(repo, "MILESTONE_LEDGER.md"), encoding="utf-8") as fh:
        return fh.read()


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--addendum", type=int)
    ap.add_argument("--rows", help="comma-separated fault ids, e.g. CL-279,CL-284")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--assign", metavar="SESSION")
    g.add_argument("--unassigned", action="store_true")
    ap.add_argument("--by", help="who records it (the assistant session)")
    ap.add_argument("--on", help="the ruling's date, YYYY-MM-DD (never read from a clock)")
    ap.add_argument("--still-open", default="")
    ap.add_argument("--deferred-to", default="", help="CL-703: the occasion his ruling holds the question to")
    from adaptive_apex.governance.vault_path import vault_root
    ap.add_argument("--vault", default=str(vault_root()))
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--anchors", action="store_true", help="list every ruling that names no owner (CL-313)")
    ap.add_argument("--open-row", metavar="DRAFT.json", help="compose the door's draft for an unanchored ruling")
    ap.add_argument("--anchor-id", help="with --open-row: which of the addendum's rulings (ADD-N, ADD-N.r2, ADD-N.note3)")
    ap.add_argument("--cluster", help="with --open-row: the cluster key to join (else the draft asks for one)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if a.anchors:
        rows = RR.unanchored(_ledger(a.repo))
        print(f"RULED, OWNED BY NO ROW ({len(rows)}):")
        for x in rows:
            tgt = f" [{', '.join(x.targets)}]" if x.targets else ""
            print(f"  {x.id:16s} {x.klass}{tgt}: {RR.clean_head(x.text, 150)}")
        return 0
    if a.open_row:
        if not (a.addendum and a.by and a.on):
            ap.error("--open-row needs --addendum, --by and --on")
        try:
            d = RR.draft_row(_ledger(a.repo), a.addendum, on=a.on, by=a.by, anchor_id=a.anchor_id, cluster=a.cluster,
                             assign_to={"session": a.assign, "handed_by": a.by} if a.assign else None)
        except RR.RulingRefused as e:
            print(f"REFUSED: {e}")
            return 2
        # through the census's own writer (CL-275): a draft is a fixture for the door, never a record
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(d, indent=1, ensure_ascii=False), a.open_row)
        fills = [k for k, v in d.items() if isinstance(v, str) and "<<FILL" in v]
        print(f"draft written to {a.open_row}; fill {fills} then run tools/log_fault.py --draft {a.open_row}"
              " (the door refuses it as it stands)")
        return 0
    if not (a.addendum and a.rows and a.by and a.on) or not (a.assign or a.unassigned):
        ap.error("--addendum, --rows, --by, --on and one of --assign / --unassigned")
    rows = [r.strip() for r in a.rows.split(",") if r.strip()]
    try:
        p = RR.plan(a.repo, a.vault, a.addendum, rows, on=a.on, by=a.by, still_open=a.still_open,
                    deferred_to=a.deferred_to)
    except RR.RulingRefused as e:
        print(f"REFUSED: {e}")
        return 2
    print(f"addendum {p.addendum}: \"{p.quote[:120]}\" (dated {p.on})")
    if len(set(p.quotes.values())) > 1:                     # CL-1066: each row is written with ITS own quote
        for r, q in p.quotes.items():
            print(f"  {r} binds \"{q[:120]}\"")
    for r, (before, after) in p.cells.items():
        head_lags = before == after and p.head_cells.get(r, after) != after
        print(f"  {r}: " + ("UNCHANGED (already carries it)" if before == after and not head_lags
                          else "HEAD LAGS the working copy: the commit lands it" if head_lags else "WILL WRITE"))
        if before != after:
            print(f"    after: {after[-260:]}")
    # F273 / CL-1045: the ACTS this ruling owes, named at the moment it is recorded, with the row's owner; a held
    # switch read UNAPPLIED here stays UNAPPLIED on `tools/ruled_acts.py` until its owner sets it.
    try:
        from adaptive_apex.governance import ruled_acts as RA
        owed = RA.owed_by_rows(p.rows, a.repo, _ledger(a.repo), owners=RA.board_owners(a.repo))
        if owed:
            print(f"ACTS THIS RULING OWES ({len(owed)}; tools/ruled_acts.py lists them until applied):")
            for x in owed:
                print(f"  {x.line()}")
    except Exception as e:                      # noqa: BLE001 - a reading, never a refusal of the record
        print(f"ACTS THIS RULING OWES: UNREADABLE ({type(e).__name__}: {e}); run tools/ruled_acts.py --rows "
              f"{','.join(p.rows)}")
    if not a.write:
        print("DRY RUN: nothing written. Re-run with --write.")
        return 0
    msg = (f"Register: {', '.join(p.rows)} recorded as RULED from ledger addendum {p.addendum} "
           f"(tools/record_ruling.py, by {a.by}) - the Needs-a-ruling cell written from the "
           f"addendum in the sitting's convention, lead preserved. HEAD-plus-mine blob through "
           f"the commit route; only those cells changed.\n")
    try:
        sha = RR.commit(a.vault, p, message=msg, session=a.by) if p.changed else p.head
    except RR.RulingRefused as e:
        print(f"REFUSED at the write: {e}")
        return 2
    print(f"vault commit {sha[:10]}" + (" (no change: already recorded)" if not p.changed else ""))
    if p.shared_index_note:
        print(f"  NOTE: {p.shared_index_note}")
    if getattr(p, "wc_note", ""):                  # CL-1571: landed, the working copy not written
        print(f"  NOTE: {p.wc_note}")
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
        if a.deferred_to:                    # CL-703: his hand was stood down; assigning would hand it
            print(f"  {r}: DEFERRED to an occasion ({a.deferred_to}); not asked, not handed, not assigned")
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
