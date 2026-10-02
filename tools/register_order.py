r"""THE COMPOUNDING BUILD ORDER over the one register — DERIVED, never hand-set.

    py -3.14 tools/register_order.py              # the plan, newest first
    py -3.14 tools/register_order.py --write      # write the Order column
    py -3.14 tools/register_order.py --check      # does the written column match?
    py -3.14 tools/register_order.py --freed      # rows blocked on finished work

WHY A SECOND COLUMN AND NOT A RENUMBERED `Seq`
===============================================
`Seq` is the row's IDENTITY, not just its position. `G09` is cited **37 times in
`MILESTONE_LEDGER.md` and across 27 files** under `adaptive_apex/`, `scripts/`
and `tests/`; `X18`, `Y03` and the rest carry the same weight. Renumbering it to
re-order the work would orphan every one of those citations — the exact
id-collision defect addendum 430 paid for and `tools/id_namespace.py` exists to
answer. **So `Seq` never moves, and the ORDER is a separate, derived column.**

WHY `Order` CARRIES DONE-NESS INSTEAD OF A SEPARATE `Done` COLUMN
=================================================================
`Status` already says a row is finished, and `tools/register.py`'s `_is_settled`
already derives it from `SETTLED_STATUS`, pinned by its own test. **A stored
`Done` column would be a second source for a fact the register already holds**,
free to disagree with `Status` the first time one is edited and not the other —
R-002's shape, in the file whose whole purpose is to be the one register. So
`Order` reads `DONE` for a settled row and an integer for a live one, computed
from `Status` and therefore unable to contradict it.

WHAT "COMPOUNDING" MEANS HERE, CONCRETELY
==========================================
Four rules, applied in this precedence:

  1. **UNBLOCK FIRST.** A row that other rows declare as their blocker comes
     before them, and among the ready rows the one freeing the most work goes
     first. Finishing `G09` freed `G20` and `G23` outright; that is the shape
     worth repeating.
  2. **LOWER TIER FIRST**, tier 1 being the estate's own priority marker.
  3. **STAY IN ONE PLACE.** Among rows of equal claim, prefer the one in the
     SAME workstream as the row just emitted. Consecutive work in one code area
     shares its context, its tests and its break-test harness; hopping
     workstreams pays that cost again every time.
  4. **ASK ONCE, AT THE RIGHT MOMENT.** A row owned by Hussain is placed where
     it first blocks engineering work, so it surfaces as an ask with its
     dependents visible rather than as an isolated question.

Ties break on `Seq` so the order is DETERMINISTIC: the same register always
yields the same plan, which is what makes `--check` meaningful.

WHAT THIS TOOL IS *NOT*
========================
**It is not a gate chain.** `vault 05-build/open-items.md` says so of `Seq` and
it is just as true here: *"a row that cannot start is a re-ordering, not a halt
— record the undeclared dependency in the row and take the next startable
one."* The order is an OPTIMAL ROUTE over what the register declares, and the
register's declarations are the row's own word, not a proof.

**It reads only DECLARED blockers.** A blocker named in prose that matches no
row id is invisible to this tool, and `--freed` reports how many live rows are
blocked by something they never name — 20 of 61 when this was written. Those
are undeclared dependencies, and the honest position is that the order cannot
see them.
"""
from __future__ import annotations

import argparse
import collections
import os
import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:                             # pragma: no cover
    sys.path.insert(0, str(REPO_ROOT))

from tools.register import (                                    # noqa: E402
    SETTLED_STATUS, _is_startable,
)

DEFAULT_REGISTER = pathlib.Path(os.path.expanduser(
    "~/Documents/AMOS-vault/05-build/open-items.md"))

ORDER_COL = "Order"
DONE = "DONE"

#: A Seq handle (`G09`, `I21`, `X18`) or a qualified id (`CP-FABRIC-COST`).
_SEQ_RE = re.compile(r"\b([A-Z]{1,3}\d{2,3}[a-z]?)\b")
_ID_RE = re.compile(r"\b([A-Z]{2,}-[A-Z0-9\-]+)\b")


class Row(dict):
    """One register row, by column name."""

    @property
    def seq(self) -> str:
        return self.get("Seq", "").strip()

    @property
    def settled(self) -> bool:
        head = self.get("Status", "").strip().lstrip("*~ ").upper()
        return head.startswith(SETTLED_STATUS)

    @property
    def tier(self) -> int:
        raw = self.get("Tier", "").strip()
        return int(raw) if raw.isdigit() else 9

    @property
    def startable(self) -> bool:
        return _is_startable(self.get("Blocked on", ""))


def parse(path: pathlib.Path = DEFAULT_REGISTER):
    """`(lines, header, rows, table_start)` for the register's `Seq` table."""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith("| Seq ")),
                 None)
    if start is None:
        raise SystemExit(f"no `| Seq ` table in {path}")
    header = [c.strip() for c in lines[start].strip().strip("|").split(" | ")]
    rows, idx = [], []
    for i in range(start + 2, len(lines)):
        if not lines[i].startswith("|"):
            break
        cells = [c.strip() for c in lines[i].strip().strip("|").split(" | ")]
        cells += [""] * (len(header) - len(cells))
        rows.append(Row(zip(header, cells)))
        idx.append(i)
    return lines, header, rows, idx


def blockers_of(row: Row, by_seq, seq_of_id) -> set:
    """The rows this row DECLARES as holding it. Declared, not inferred."""
    out = set()
    cell = row.get("Blocked on", "")
    for tok in _SEQ_RE.findall(cell):
        if tok in by_seq and tok != row.seq:
            out.add(tok)
    for tok in _ID_RE.findall(cell):
        s = seq_of_id.get(tok)
        if s and s != row.seq:
            out.add(s)
    return out


def analyse(rows):
    """Per-row blockers, live blockers, and how much each row unblocks."""
    by_seq = {r.seq: r for r in rows}
    seq_of_id = {r.get("id", ""): r.seq for r in rows if r.get("id")}
    blockers, unblocks = {}, collections.Counter()
    for r in rows:
        b = blockers_of(r, by_seq, seq_of_id)
        blockers[r.seq] = b
        if not r.settled:
            for s in b:
                unblocks[s] += 1
    live_blockers = {
        seq: {s for s in b if not by_seq[s].settled}
        for seq, b in blockers.items()
    }
    return by_seq, blockers, live_blockers, unblocks


def ready(row: Row, live_blockers) -> bool:
    """Can this row start? Its own declaration, or every named blocker settled.

    The second clause is the one that earns this tool its place: a row blocked
    on work that has since FINISHED still reads BLOCKED, and nothing tells
    anybody otherwise. Six of 61 live rows were in that state when this was
    written.
    """
    return row.startable or not live_blockers.get(row.seq)


def plan(rows):
    """The compounding order over the LIVE rows. Deterministic."""
    by_seq, _blockers, live_blockers, unblocks = analyse(rows)
    remaining = [r for r in rows if not r.settled]
    emitted, order, last_ws = set(), [], None

    while remaining:
        frontier = [r for r in remaining
                    if ready(r, live_blockers)
                    or not (live_blockers[r.seq] - emitted)]
        if not frontier:
            # Everything left is held by something outside the declared graph.
            # Emitting them in Seq order is honest: the tool cannot see what
            # holds them, and pretending to an order would be a false claim.
            frontier = sorted(remaining, key=lambda r: r.seq)[:1]

        def key(r):
            return (
                -unblocks[r.seq],                 # free the most work first
                r.tier,                           # the estate's own priority
                0 if r.get("Workstream") == last_ws else 1,   # stay in place
                0 if r.get("Owner") == "engineering" else 1,  # mine before asks
                r.seq,                            # deterministic
            )

        pick = min(frontier, key=key)
        order.append(pick)
        emitted.add(pick.seq)
        remaining.remove(pick)
        last_ws = pick.get("Workstream")

    return order, unblocks, live_blockers


def _orders(rows):
    """`Seq -> the cell value for the Order column`."""
    order, _u, _lb = plan(rows)
    out = {r.seq: DONE for r in rows if r.settled}
    for i, r in enumerate(order, start=1):
        out[r.seq] = str(i)
    return out


def write_column(path: pathlib.Path = DEFAULT_REGISTER) -> int:
    """Insert or refresh the `Order` column, immediately after `Seq`."""
    lines, header, rows, idx = parse(path)
    values = _orders(rows)
    at = 1 if ORDER_COL not in header else header.index(ORDER_COL)
    start = next(i for i, l in enumerate(lines) if l.startswith("| Seq "))

    def rebuild(cells, value):
        cells = list(cells)
        if ORDER_COL in header:
            cells[at] = value
        else:
            cells.insert(at, value)
        return "| " + " | ".join(cells) + " |"

    # header and its rule
    hcells = [c.strip() for c in lines[start].strip().strip("|").split(" | ")]
    lines[start] = rebuild(hcells, ORDER_COL)
    rcells = [c.strip() for c in lines[start + 1].strip().strip("|").split(" | ")]
    lines[start + 1] = rebuild(rcells, "-" * max(len(ORDER_COL), 5))

    for i, row in zip(idx, rows):
        cells = [c.strip() for c in lines[i].strip().strip("|").split(" | ")]
        cells += [""] * (len(header) - len(cells))
        lines[i] = rebuild(cells, values[row.seq])

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    live = sum(1 for v in values.values() if v != DONE)
    print(f"Order column written: {live} live rows ordered, "
          f"{len(values) - live} marked {DONE}")
    return 0


def check_column(path: pathlib.Path = DEFAULT_REGISTER) -> int:
    """Does the stored column still match what the register implies?"""
    _lines, header, rows, _idx = parse(path)
    if ORDER_COL not in header:
        print(f"ABSENT: no `{ORDER_COL}` column — run --write")
        return 1
    want = _orders(rows)
    bad = [(r.seq, r.get(ORDER_COL, ""), want[r.seq])
           for r in rows if r.get(ORDER_COL, "").strip() != want[r.seq]]
    if bad:
        print(f"STALE: {len(bad)} row(s) disagree with the computed order")
        for seq, got, exp in bad[:12]:
            print(f"   {seq:6s} written {got!r}  computed {exp!r}")
        print("\nThe column is GENERATED. Re-run --write; never hand-edit it.")
        return 1
    print(f"OK: all {len(rows)} rows match the computed order")
    return 0


def report_freed(path: pathlib.Path = DEFAULT_REGISTER) -> int:
    """Live rows whose every DECLARED blocker is already settled."""
    _l, _h, rows, _i = parse(path)
    by_seq, blockers, live_blockers, _u = analyse(rows)
    freed = [r for r in rows
             if not r.settled and not r.startable
             and blockers[r.seq] and not live_blockers[r.seq]]
    print("ROWS BLOCKED ON WORK THAT IS ALREADY FINISHED")
    print("=" * 72)
    if not freed:
        print("  none — every blocked row is held by something still live")
    for r in freed:
        names = ", ".join(
            f"{s} ({by_seq[s].get('Status', '').split()[0]})"
            for s in sorted(blockers[r.seq]))
        print(f"\n  {r.seq:6s} {r.get('id', ''):18s} "
              f"[{r.get('Owner')}/tier {r.get('Tier')}/{r.get('Workstream')}]")
        print(f"         blocked on {names}")
        print(f"         {r.get('Item', '')[:86]}")
    undeclared = [r for r in rows if not r.settled and not r.startable
                  and not blockers[r.seq]]
    print(f"\n{'=' * 72}")
    print(f"  {len(freed)} startable now and not advertised as such")
    print(f"  {len(undeclared)} blocked by something they NEVER NAME — the "
          "order cannot see these")
    return 0


def report_plan(path: pathlib.Path = DEFAULT_REGISTER, limit=25) -> int:
    _l, _h, rows, _i = parse(path)
    order, unblocks, live_blockers = plan(rows)
    done = sum(1 for r in rows if r.settled)
    print(f"THE COMPOUNDING ORDER — {len(order)} live, {done} done, "
          f"{len(rows)} total")
    print("=" * 72)
    last = None
    for i, r in enumerate(order[:limit], start=1):
        if r.get("Workstream") != last:
            print(f"\n  -- {r.get('Workstream')} --")
            last = r.get("Workstream")
        frees = unblocks[r.seq]
        waits = sorted(live_blockers[r.seq])
        tags = []
        if frees:
            tags.append(f"frees {frees}")
        if waits:
            tags.append("waits on " + ",".join(waits))
        if r.get("Owner") != "engineering":
            tags.append(f"ASK {r.get('Owner')}")
        print(f"  {i:3d}. {r.seq:6s} {r.get('id', ''):18s} t{r.get('Tier')}"
              f"  {'; '.join(tags)}")
        print(f"       {r.get('Item', '')[:84]}")
    if len(order) > limit:
        print(f"\n  ... {len(order) - limit} more")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--register", default=str(DEFAULT_REGISTER))
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--freed", action="store_true")
    ap.add_argument("--limit", type=int, default=25)
    args = ap.parse_args(argv)
    path = pathlib.Path(args.register)
    if args.write:
        return write_column(path)
    if args.check:
        return check_column(path)
    if args.freed:
        return report_freed(path)
    return report_plan(path, limit=args.limit)


if __name__ == "__main__":
    raise SystemExit(main())
