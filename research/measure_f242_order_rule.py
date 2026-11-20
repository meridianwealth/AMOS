r"""F242 / CL-902, the ORDER RULE ask, step 1: each option broken alone on our stores.

    py -3.14 research/measure_f242_order_rule.py [--record PATH] [--history N]

READ-ONLY. It writes nothing but its own record when `--record` is given
(through `gate_report.write_record`, which never overwrites one). The
options are applied to an in-memory copy of `tools/register_order.py`'s two
rules (`ready` and `blockers_of`); the tool on disk is not touched, and the
vault is read from its working copy and through `git show`, never checked out.

THE OPTIONS, each stated as the rule it would put in the tool:

  T   today.  A row is ready when its cell opens with a not-blocked literal
      OR it names no live row. Every row id anywhere in the cell is a
      declared blocker.
  A   a named live row HOLDS, whatever the literal says.  ready = names no
      live row. Ids read anywhere in the cell, as today.
  B   the literal WINS.  A cell that opens with a not-blocked literal
      declares no blocker at all; ids in it are prose.
  C1  the FIRST SENTENCE declares.  Only ids in the cell's first sentence are
      declared blockers; everything after it is prose. ready as today.
  C2  an EXPLICIT MARKER declares.  Only ids that follow a marker word
      (`MARKERS`) inside the same sentence are declared blockers; any other
      id is a mention. ready = names no live declared row.
  C3  a FIXED TOKEN declares.  Only ids that follow the literal token
      `TOKEN` up to the next `;` or `.` are declared blockers. No cell
      carries the token today, so this option is measured as it would stand
      on the day it is adopted, before any cell is reworded.
      ready = names no live declared row.
  D   B AND C3 together (added 2026-11-20, broken here before any
      recommendation names it).  A cell that opens with a not-blocked
      literal declares no blocker by its prose; a cell that does not is read
      as today; and in EITHER kind of cell an id after `TOKEN` is a declared
      blocker. ready = names no live declared row.

WHAT IS MEASURED, per option:

  * on the live register: Order cells that move against T, rows held at the
    start, violations of the order test, declared cycles, the unblock counts
    that change, and the `frees` figure the rulings sitting shows Hussain
    (`adaptive_apex/alerts/rulings.py` `_register_items` reads `analyse`);
  * the plant with no cycle (one live row id appended to the first-ordered
    row's cell): is the row held, and does the order test fail;
  * the vault bytes of 2c59517e, on which the order test failed on
    2026-11-20 (L28 and L32 named each other);
  * the register's own HISTORY: every vault commit of the file since
    `--since`, newest `--history` of them: on how many did the order test
    fail, and on how many was a cycle declared;
  * every id a live cell names, with the words around it, so a reader can
    judge blocker or mention without trusting this script's reading.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import register_order as RO  # noqa: E402

REL = "05-build/open-items.md"
OPTIONS = ("T", "A", "B", "C1", "C2", "C3", "D")

#: C2's marker words. Chosen a priori from how this register's blocked cells
#: are worded today (read 2026-11-20), NOT fitted to make any count come out:
#: the measurement reports how many live cells carry one.
MARKERS = ("blocked on", "blocked by", "waits on", "waiting on", "held by",
           "needs", "after", "until", "depends on")
_MARKER_RE = re.compile(
    r"(?i)\b(?:" + "|".join(re.escape(m) for m in MARKERS) + r")\b([^.;]*)")
#: C3's token. Chosen a priori: a form no prose sentence produces by accident
#: (measured below: the count of live cells that carry it today).
TOKEN = "BLOCKED-BY:"
_TOKEN_RE = re.compile(re.escape(TOKEN) + r"([^.;]*)")
_FIRST_SENTENCE_RE = re.compile(r"^(.*?)(?:\.\s|\.$|$)", re.S)

#: T, FROZEN as the tool read before D was built (F242, 2026-11-20): the shipped tool now
#: applies D, so today's rule is the gate's frozen copy, not the module's.
from scripts.mc_f242_order_rule import _today_blockers as _ORIG_BLOCKERS  # noqa: E402
from scripts.mc_f242_order_rule import _today_ready as _ORIG_READY  # noqa: E402
_SHIPPED = (RO.blockers_of, RO.ready)


def _ids_in(text, row, by_seq, seq_of_id):
    fake = RO.Row(row)
    fake["Blocked on"] = text
    return _ORIG_BLOCKERS(fake, by_seq, seq_of_id)


def _blockers(option):
    def blockers_of(row, by_seq, seq_of_id):
        cell = row.get("Blocked on", "")
        if option in ("T", "A"):
            return _ORIG_BLOCKERS(row, by_seq, seq_of_id)
        if option == "D":
            out = set()
            for m in _TOKEN_RE.finditer(cell):
                out |= _ids_in(m.group(1), row, by_seq, seq_of_id)
            if not row.startable:
                out |= _ORIG_BLOCKERS(row, by_seq, seq_of_id)
            return out
        if option == "B":
            return set() if row.startable else _ORIG_BLOCKERS(
                row, by_seq, seq_of_id)
        if option == "C1":
            first = _FIRST_SENTENCE_RE.match(cell).group(1)
            return _ids_in(first, row, by_seq, seq_of_id)
        out = set()
        for m in (_TOKEN_RE if option == "C3" else _MARKER_RE).finditer(cell):
            out |= _ids_in(m.group(1), row, by_seq, seq_of_id)
        return out
    return blockers_of


def _ready(option):
    if option in ("A", "C2", "C3", "D"):
        return lambda row, live_blockers: not live_blockers.get(row.seq)
    return _ORIG_READY


@contextlib.contextmanager
def rule(option):
    """`tools.register_order` reading the register under `option`."""
    RO.blockers_of, RO.ready = _blockers(option), _ready(option)
    try:
        yield
    finally:
        RO.blockers_of, RO.ready = _SHIPPED


def rows_of(text):
    return RO._parse_lines([b for b, _e in RO.split_lines(text)])[2]


def reading(rows, option):
    """What one option makes of one register."""
    with rule(option):
        order, unblocks, live_blockers = RO.plan(rows)
        pos = {r.seq: i + 1 for i, r in enumerate(order)}
        violations = sorted(
            (r.seq, b) for r in order for b in live_blockers[r.seq]
            if b in pos and not pos[b] < pos[r.seq])
        held = sorted(r.seq for r in order
                      if not RO.ready(r, live_blockers))
        cycles = [c.path for c in RO.declared_cycles(rows)]
        edges = sum(len(v) for s, v in live_blockers.items() if s in pos)
    return {"pos": pos, "violations": violations, "held": held,
            "cycles": cycles, "live_edges": edges,
            "unblocks": {s: n for s, n in unblocks.items() if n}}


def _is_hussain_item(r):
    """The rows the rulings sitting shows, by its own test
    (`rulings._register_items`)."""
    return ("hussain" in r.get("Owner", "").lower()
            or re.search(r"\bruling\b|\bhussain\b", r.get("Blocked on", ""),
                         re.I) is not None)


def plant_one_name(text, option, words=" see {target}"):
    """Append one live row id to the first-ordered row's cell. No cycle: the
    named row is the LAST-ordered live row that names nothing live. `words`
    is how the id is written: as a mention (the default) or after `TOKEN`."""
    rows = rows_of(text)
    base = reading(rows, option)
    order = sorted(base["pos"], key=base["pos"].get)
    first = order[0]
    with rule(option):
        _by, _b, live_blockers, _u = RO.analyse(rows)
    free = [s for s in reversed(order)
            if s != first and not live_blockers[s]
            and RO._SEQ_RE.fullmatch(s)]
    target = free[0]
    pairs = RO.split_lines(text)
    lines = [b for b, _e in pairs]
    _start, header, prow, idx = RO._parse_lines(lines)
    at = header.index("Blocked on")
    (i, row), = [(i, r) for i, r in zip(idx, prow) if r.seq == first]
    lines[i] = RO._replace_cell(lines[i], at,
                                row["Blocked on"] + words.format(target=target))
    planted = rows_of("".join(b + e for b, (_o, e) in zip(lines, pairs)))
    got = reading(planted, option)
    return {"row": first, "names": target,
            "row_opens_not_blocked": row.startable,
            "declared": target in _declared(planted, option, first),
            "held": first in got["held"],
            "violations": got["violations"],
            "position": [base["pos"][first], got["pos"][first]]}


def _declared(rows, option, seq):
    with rule(option):
        _by, _b, live_blockers, _u = RO.analyse(rows)
    return live_blockers[seq]


def named_ids(rows):
    """Every row id a LIVE cell names, with the words around it."""
    by_seq = {r.seq: r for r in rows}
    seq_of_id = {r.get("id", ""): r.seq for r in rows if r.get("id")}
    out = []
    for r in rows:
        if r.settled:
            continue
        cell = r.get("Blocked on", "")
        for m in list(RO._SEQ_RE.finditer(cell)) + list(RO._ID_RE.finditer(cell)):
            target = m.group(1) if m.group(1) in by_seq else seq_of_id.get(
                m.group(1))
            if not target or target == r.seq:
                continue
            lo, hi = max(0, m.start() - 70), min(len(cell), m.end() + 50)
            first = _FIRST_SENTENCE_RE.match(cell).group(1)
            out.append({
                "row": r.seq, "names": target,
                "names_is_live": not by_seq[target].settled,
                "row_opens_not_blocked": r.startable,
                "in_first_sentence": m.start() < len(first),
                "after_a_marker": any(
                    mm.start(1) <= m.start() < mm.end(1)
                    for mm in _MARKER_RE.finditer(cell)),
                "words": cell[lo:hi].replace("\n", " "),
            })
    return out


def _git(repo, *args) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True).stdout


def history(vault, since, limit):
    """Per option, over the register's own past: commits on which the order
    test would have failed, and commits that declared a cycle."""
    shas = _git(vault, "log", f"--since={since}", "--format=%h", "--",
                REL).decode().split()[:limit]
    tally = {o: {"commits": 0, "order_test_fails": 0, "declares_a_cycle": 0,
                 "fails_with_no_cycle": 0, "first_failing": None,
                 "newest_failing": None, "distinct_cycles": {},
                 "distinct_violations": {}} for o in OPTIONS}
    for sha in shas:
        try:
            rows = rows_of(_git(vault, "show", f"{sha}:{REL}").decode("utf-8"))
        except (subprocess.CalledProcessError, SystemExit):
            continue
        for o in OPTIONS:
            got = reading(rows, o)
            t = tally[o]
            t["commits"] += 1
            if got["violations"]:
                t["order_test_fails"] += 1
                t["fails_with_no_cycle"] += not got["cycles"]
                t["first_failing"] = sha    # the oldest, as the walk is newest first
                t["newest_failing"] = t["newest_failing"] or sha
                for a, b in got["violations"]:
                    k = f"{a} before {b}"
                    t["distinct_violations"][k] = (
                        t["distinct_violations"].get(k, 0) + 1)
            t["declares_a_cycle"] += bool(got["cycles"])
            for c in got["cycles"]:
                k = " -> ".join(c + c[:1])
                t["distinct_cycles"][k] = t["distinct_cycles"].get(k, 0) + 1
    return {"since": since, "commits_read": len(shas), "per_option": tally}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--record")
    ap.add_argument("--history", type=int, default=400)
    ap.add_argument("--since", default="2026-10-20")
    args = ap.parse_args(argv)

    vault = RO.DEFAULT_REGISTER.parents[1]
    text = RO.DEFAULT_REGISTER.read_bytes().decode("utf-8")
    rows = rows_of(text)
    live = [r for r in rows if not r.settled]
    out = {
        "tree_head": _git(ROOT, "rev-parse", "--short", "HEAD").decode().strip(),
        "vault_head": _git(vault, "rev-parse", "--short", "HEAD").decode().strip(),
        "rows": len(rows), "live": len(live),
        "live_opening_not_blocked": sum(1 for r in live if r.startable),
        "markers": list(MARKERS), "token": TOKEN,
        "cells_carrying_the_token": sum(
            1 for r in rows if TOKEN in r.get("Blocked on", "")),
        "startable_by_register_py_but_held": {}, "options": {},
    }
    today = reading(rows, "T")
    hussain = sorted(r.seq for r in live if _is_hussain_item(r))
    old = rows_of(_git(vault, "show", f"2c59517e:{REL}").decode("utf-8"))
    for o in OPTIONS:
        got = reading(rows, o)
        moved = sorted(s for s in today["pos"] if today["pos"][s] != got["pos"][s])
        unb = {s: [today["unblocks"].get(s, 0), got["unblocks"].get(s, 0)]
               for s in sorted(set(today["unblocks"]) | set(got["unblocks"]))
               if today["unblocks"].get(s, 0) != got["unblocks"].get(s, 0)}
        past = reading(old, o)
        # `tools/register.py --startable` lists a row on its literal alone
        # (`_is_startable`): rows it would list that this option holds.
        out["startable_by_register_py_but_held"][o] = sorted(
            s for s in got["held"]
            if next(r for r in live if r.seq == s).startable)
        out["options"][o] = {
            "order_cells_moved": len(moved), "moved": moved,
            "held_at_start": got["held"],
            "live_edges": got["live_edges"],
            "violations": got["violations"], "cycles": got["cycles"],
            "unblock_counts_changed": unb,
            "sitting_frees_changed": {s: v for s, v in unb.items()
                                      if s in hussain},
            "plant_one_name": plant_one_name(text, o),
            "plant_with_token": plant_one_name(
                text, o, words=" " + TOKEN + " {target}."),
            "bytes_2c59517e": {"violations": past["violations"],
                               "cycles": past["cycles"]},
        }
    names = named_ids(rows)
    out["named_ids"] = names
    out["history"] = history(vault, args.since, args.history)

    print(f"tree {out['tree_head']}, vault {out['vault_head']}: {out['rows']} "
          f"rows, {out['live']} live, {out['live_opening_not_blocked']} open "
          f"with a not-blocked literal; the sitting shows {len(hussain)} rows")
    print(f"\n{'':4s}{'moved':>6s}{'held':>6s}{'edges':>6s}{'viol':>6s}"
          f"{'cycles':>7s}{'unblk':>6s}{'frees':>6s}   plant: declared/held/"
          f"test fails   2c59517e: viol/cycles   history: fails/cycles of N")
    for o in OPTIONS:
        d, h = out["options"][o], out["history"]["per_option"][o]
        p = d["plant_one_name"]
        print(f"{o:4s}{d['order_cells_moved']:6d}{len(d['held_at_start']):6d}"
              f"{d['live_edges']:6d}{len(d['violations']):6d}"
              f"{len(d['cycles']):7d}{len(d['unblock_counts_changed']):6d}"
              f"{len(d['sitting_frees_changed']):6d}   "
              f"{str(p['declared']):5s}/{str(p['held']):5s}/"
              f"{str(bool(p['violations'])):5s}            "
              f"{len(d['bytes_2c59517e']['violations'])}/"
              f"{len(d['bytes_2c59517e']['cycles'])}              "
              f"{h['order_test_fails']}/{h['declares_a_cycle']} of "
              f"{h['commits']}")
    p = out["options"]["T"]["plant_one_name"]
    print(f"\nthe plant: {p['row']} (opens not-blocked: "
          f"{p['row_opens_not_blocked']}) gains ' see {p['names']}'")
    for o in OPTIONS:
        d = out["options"][o]
        print(f"\n{o}: held at start {d['held_at_start']}")
        print(f"   sitting `frees` that change [today, option]: "
              f"{d['sitting_frees_changed']}")
    live_named = [n for n in names if n["names_is_live"]]
    print(f"\nIDS NAMED BY LIVE CELLS: {len(names)} ({len(live_named)} name a "
          f"LIVE row). Those {len(live_named)}, with their words:")
    for n in live_named:
        print(f"  {n['row']:5s} -> {n['names']:5s} opens-not-blocked="
              f"{str(n['row_opens_not_blocked']):5s} first-sentence="
              f"{str(n['in_first_sentence']):5s} after-marker="
              f"{str(n['after_a_marker']):5s} | ...{n['words']}...")
    print("\nHISTORY, per option (commits of the register since "
          f"{args.since}, newest {args.history}):")
    for o in OPTIONS:
        h = out["history"]["per_option"][o]
        print(f"  {o:3s} order test fails on {h['order_test_fails']} of "
              f"{h['commits']} ({h['fails_with_no_cycle']} with no cycle "
              f"declared), oldest {h['first_failing']}, newest "
              f"{h['newest_failing']}; cycles {h['distinct_cycles']}; "
              f"violations {h['distinct_violations']}")
    print(f"\ncells carrying the token {TOKEN!r} today: "
          f"{out['cells_carrying_the_token']}; rows `tools/register.py "
          f"--startable` lists and the option HOLDS: "
          f"{out['startable_by_register_py_but_held']}")
    blocked = [r for r in live if not r.startable]
    print(f"\nLIVE ROWS THAT DO NOT OPEN WITH A NOT-BLOCKED LITERAL: "
          f"{len(blocked)}; ids they name: "
          f"{sorted((n['row'], n['names'], 'live' if n['names_is_live'] else 'settled') for n in names if not n['row_opens_not_blocked'])}")
    out["live_blocked_rows"] = sorted(r.seq for r in blocked)
    if args.record:
        # The estate's one record writer: created exclusively, and an
        # existing record that says something else is LEFT (CL-232).
        from adaptive_apex.governance import gate_report
        kept = gate_report.write_record(
            json.dumps(out, indent=1, sort_keys=True) + "\n", args.record)
        print(f"\nrecord: {kept}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
