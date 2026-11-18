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

HOW `--write` TOUCHES THE SHARED REGISTER (CL-151, addendum of 2026-10-08)
==========================================================================
The register is written by several sessions at once, so `--write` changes the
BYTES of exactly the `Order` cells whose value moved, and nothing else:

  * **Each line keeps its OWN ending.** The first writer here used
    `write_text`, which translates every `\n` to `os.linesep`, so on Windows one
    run turned all 920 lines CRLF while 0 content lines changed — and under this
    machine's `core.autocrlf=true` `git diff` then shows NOTHING, so the
    rewrite was invisible to the very audit the fold protocol requires. Forcing
    LF (`newline=""`, the row's one-argument remedy) is wrong the other way:
    `git checkout` writes this file CRLF here (measured, 920 of 920), and the
    door's own comment records the working copy CRLF on 2026-10-07. The file's
    ending is a fact about the file, not about the tool.
  * **Only the changed cell's text moves**, padding kept; header and rule are
    untouched when the column exists; a run with nothing to change writes
    nothing at all.
  * **Proved before it is written**: every other line byte-identical, every
    changed line re-parsing to the same cells but `Order`. A failed proof
    REFUSES.
  * **Under the fault door's lock, then validated**: the bytes are re-read
    just before the write and a register that moved is REFUSED, never
    overwritten — the lock orders this tool against the door, the re-read
    catches a writer that takes no lock (Kung & Robinson 1981's validation
    phase). Stated limit: the write itself is in place, not rename-based,
    because `os.replace` fails here while a reader holds the file (CL-61,
    1,302 of 1,315 writes); a crash mid-write can tear it.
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

from adaptive_apex.governance.vault_path import vault_file  # noqa: E402
DEFAULT_REGISTER = vault_file("05-build", "open-items.md")   # F100: the one resolver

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


class WriteRefused(Exception):
    """`--write` declined to touch the register; nothing was written."""


_LINE_RE = re.compile(r"[^\n]*\n|[^\n]+\Z")


def split_lines(text: str):
    """`[(body, ending)]` split on `\\n` ONLY, each line keeping its own ending.

    Not `str.splitlines`: that also breaks on U+2028, `\\x0c`, `\\x85` and five
    others, so a cell carrying one would shift every later index between the
    read and the write. `"".join(b + e for b, e in ...)` is the text, exactly.
    """
    out = []
    for line in _LINE_RE.findall(text):
        if line.endswith("\r\n"):
            out.append((line[:-2], "\r\n"))
        elif line.endswith("\n"):
            out.append((line[:-1], "\n"))
        else:
            out.append((line, ""))
    return out


def _cells(body: str):
    return [c.strip() for c in body.strip().strip("|").split(" | ")]


def _parse_lines(lines, where="the register"):
    start = next((i for i, l in enumerate(lines) if l.startswith("| Seq ")),
                 None)
    if start is None:
        raise SystemExit(f"no `| Seq ` table in {where}")
    header = _cells(lines[start])
    rows, idx = [], []
    for i in range(start + 2, len(lines)):
        if not lines[i].startswith("|"):
            break
        cells = _cells(lines[i])
        cells += [""] * (len(header) - len(cells))
        rows.append(Row(zip(header, cells)))
        idx.append(i)
    return start, header, rows, idx


def parse(path: pathlib.Path = DEFAULT_REGISTER):
    """`(lines, header, rows, table_start)` for the register's `Seq` table."""
    text = path.read_bytes().decode("utf-8")
    lines = [b for b, _e in split_lines(text)]
    _start, header, rows, idx = _parse_lines(lines, path)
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


def _separators(body: str):
    """Start offsets of every ` | ` cell separator, in the same sense `_cells`
    splits on, so a span found here is the cell `_cells` returns."""
    first = body.index("|") + 1
    out, pos = [], first
    while True:
        j = body.find(" | ", pos)
        if j < 0:
            return first, out
        out.append(j)
        pos = j + 3


def _replace_cell(body: str, k: int, value: str) -> str:
    """`body` with cell `k`'s text set to `value`, its padding kept."""
    first, seps = _separators(body)
    if k < 1 or k > len(seps) - 1:
        raise WriteRefused(f"no closed cell {k} in {body[:40]!r}")
    lo, hi = seps[k - 1] + 3, seps[k]
    content = body[lo:hi]
    lead = len(content) - len(content.lstrip())
    trail = len(content) - len(content.rstrip())
    return (body[:lo] + content[:lead] + value
            + content[len(content) - trail:] + body[hi:])


def _insert_cell(body: str, value: str) -> str:
    """`body` with a new cell holding `value` inserted after cell 0."""
    _first, seps = _separators(body)
    if not seps:
        raise WriteRefused(f"no cell boundary in {body[:40]!r}")
    return body[:seps[0]] + " | " + value + body[seps[0]:]


def _insert_rule_cell(body: str) -> str:
    """The delimiter row with a rule cell inserted after cell 0. A rule row
    cannot carry a literal pipe, so the compact `|---|---|` form is split on
    the bare pipe rather than refused."""
    if " | " in body:
        return _insert_cell(body, "-" * 5)
    first = body.index("|")
    second = body.index("|", first + 1)
    return body[:second] + "|-----" + body[second:]


def plan_write(text: str):
    """`(new_text, changed_seqs)` — the register with only the `Order` cells
    that MOVE rewritten, every line keeping its own ending. Raises
    `WriteRefused` unless the result is PROVED to differ from `text` only in
    those cells; when nothing moves, `new_text` is `text` itself."""
    pairs = split_lines(text)
    lines = [b for b, _e in pairs]
    start, header, rows, idx = _parse_lines(lines)
    values = _orders(rows)
    new = list(lines)
    touched = set()
    if ORDER_COL in header:
        at = header.index(ORDER_COL)
        changed = []
        for i, row in zip(idx, rows):
            if row.get(ORDER_COL, "") == values[row.seq]:
                continue
            new[i] = _replace_cell(lines[i], at, values[row.seq])
            touched.add(i)
            changed.append(row.seq)
    else:
        at = 1
        new[start] = _insert_cell(lines[start], ORDER_COL)
        new[start + 1] = _insert_rule_cell(lines[start + 1])
        touched |= {start, start + 1}
        for i, row in zip(idx, rows):
            new[i] = _insert_cell(lines[i], values[row.seq])
            touched.add(i)
        changed = [r.seq for r in rows]

    # THE PROOF, before anything is written.
    for i, (old, cur) in enumerate(zip(lines, new)):
        if i not in touched:
            if cur != old:
                raise WriteRefused(f"line {i + 1} would change and is not an "
                                   f"Order cell")
            continue
        want = _cells(old)
        if ORDER_COL in header:
            want[at] = values.get(rows[idx.index(i)].seq, want[at])
        elif i == start:
            want.insert(at, ORDER_COL)
        elif i == start + 1:
            want = [c.strip() for c in old.strip().strip("|").split("|")]
            want.insert(at, "-" * 5)
            if [c.strip() for c in cur.strip().strip("|").split("|")] != want:
                raise WriteRefused(f"line {i + 1}: the rule row did not take "
                                   f"exactly one rule cell")
            continue
        else:
            want.insert(at, values[rows[idx.index(i)].seq])
        if _cells(cur) != want:
            raise WriteRefused(f"line {i + 1}: the rewritten row does not "
                               f"re-parse to its own cells with only "
                               f"{ORDER_COL} moved")
    out = "".join(b + e for b, (_o, e) in zip(new, pairs))
    if not changed:
        return text, []
    return out, changed


def write_column(path: pathlib.Path = DEFAULT_REGISTER, *,
                 lock: pathlib.Path = None, _between=None) -> int:
    """Insert or refresh the `Order` column, immediately after `Seq`.

    0 written or already current; 2 REFUSED with nothing written. `_between`
    is a test seam called after the plan and before the validation re-read.
    """
    from adaptive_apex.governance.fault_intake import DOOR_LOCK, door_lock
    from adaptive_apex.governance.locked_append import AppendLockTimeout
    try:
        with door_lock(lock or DOOR_LOCK):
            raw = path.read_bytes()
            text = raw.decode("utf-8")
            new_text, changed = plan_write(text)
            if not changed:
                print("Order column current: nothing written")
                return 0
            body = new_text.encode("utf-8")
            if _between is not None:
                _between()
            if path.read_bytes() != raw:
                raise WriteRefused("the register changed between the read and "
                                   "the write — a writer outside the lock; "
                                   "re-run")
            path.write_bytes(body)
    except (WriteRefused, AppendLockTimeout) as exc:
        print(f"REFUSED: {exc}; nothing written")
        return 2
    eols = collections.Counter(e for _b, e in split_lines(new_text))
    same = sum(1 for a, b in zip(split_lines(text), split_lines(new_text))
               if a == b)
    print(f"Order column written: {len(changed)} cell(s) changed "
          f"({', '.join(changed[:12])}{' ...' if len(changed) > 12 else ''}); "
          f"{same} of {len(split_lines(text))} lines byte-identical; endings "
          f"kept (CRLF {eols['\r\n']}, LF {eols['\n']})")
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
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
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
