r"""WHICH OPEN FAULT ROWS SIT ON THE SAME SITE — the door's shared-locus screen (F27 / CL-1228, session A10,
2026-12-10). Research note `research/R-CL1262-external-intake-four-steps.md` (four steps READY; gate
`scripts/mc_cl1262_intake.py`, pre-registered at 3b6a7ed5, results 7739a5df: every plant RED, every twin GREEN on
three seeds, the CL-1228 pair flagged, leave-one-out fire rate 0.31 over 304 OPEN rows).

THE GAP, NAMED (R3). The fault door admitted a second OPEN row for a defect an OPEN row already carried:
CL-1188 and CL-1180 both rest on `scripts/loop_bars.py` line 207, neither names the other, and the door proposed
a cluster by module overlap and checked nothing else. Three more such pairs were found by readers after landing
(CL-1343/1361, CL-1338/716-1168, CL-1356/1226). What the door did in its absence: logged both, silently.

WHAT THIS DOES. `loci` reads the keys a row or a draft cites: (file, line SPAN) in the three forms the register
uses (`x.py:207`, `x.py:205-211`, and `x.py` followed within 40 characters by "line N" or "lines N-M"), backticked
code quotes of 25+ characters, and qualified external finding ids (`<REPORT>:<ID>`, `external_intake`).
`shared` names every OPEN row citing a key the draft cites, line spans matching when they overlap in one file.
The door then asks for a RELATION per shared row and writes it into the new row (`relation_text`), so the
cross-reference lands in a cell every reader parses.

WHAT THE CHECK DOES NOT REQUIRE, and this does: CL-1228's pair needs one range citation read; this reads every
citation form the register carries (measured 2026-12-10: 360 `x.py:N`, 268 "line N" after a path, 125 ranges),
the code-quote and the external-id legs, and records the relation in the row rather than refusing.

WHY RELATE, NOT REFUSE (graded, the note's section 2). No source read supports refusal at intake; detection is
partial (Borg et al. 2014, a replication: about 40% of true duplicates found in industry; Rakha et al. 2018:
published recall overstated); Bettenburg et al. 2008 measured that duplicates ADD information and argue to merge.
On our register most shared-site pairs are distinct defects at one site (the four S1-6 rows on one line).

LIMITS, stated. It sees shared TEXT, not shared mechanisms: CL-1338 and CL-1168 share none and pass unflagged. A
relation of 20 characters can be boilerplate; the length rule cannot judge substance. No clock is read.

Numbers, each with its basis (R1): `MAX_SPAN` 30 lines, chosen a priori as a function-sized span (105 of the
register's 125 ranges span 30 or fewer, median 9); `QUOTE_MIN` 25 characters, chosen a priori (shorter quotes are
identifiers, which recur across unrelated rows); `MIN_RELATION` 20, the door's `NOT_JOINED_MIN_CHARS`
(2026-10-08, chosen a priori). This module imports nothing from the door (HC-39d).
"""
from __future__ import annotations

import re
from typing import Dict, List, Mapping, Optional, Sequence, Set, Tuple

#: a (file, line) citation in the forms the register uses: `x.py:207`, `x.py:205-211`, and `x.py` followed
#: within 40 characters (no second .py, no cell break) by "line 207" or "lines 205-211" (CL-1188's form)
_LINE = re.compile(r"([\w./\\-]+\.py)(?::(\d+)(?:\s*[-–]\s*(\d+))?"
                   r"|`?(?:(?!\.py)[^|]){0,40}?\blines?\s+(\d+)(?:\s*[-–]\s*(\d+))?)")
MAX_SPAN = 30
_TICK = re.compile(r"`([^`]+)`")
_EXT = re.compile(r"\.(?:py|md|json|jsonl|yaml|csv)\b")
#: a qualified external finding id: `<REPORT>:<ID>`, the report key carrying at least one hyphen
QUAL_ID = re.compile(r"\b([A-Z][A-Z0-9]*(?:-[A-Za-z0-9]+)+:[A-Z]{1,3}\d{2}(?:\.\d{2})?)\b")
QUOTE_MIN = 25
MIN_RELATION = 20

Key = Tuple[str, str]


def loci(text: str, *, quotes: bool = True) -> Set[Key]:
    """The keys a row or draft cites: ("line", "<basename>:<lo>-<hi>"), ("quote", <code>), ("source", <qualified id>)."""
    out: Set[Key] = set()
    for m in _LINE.finditer(text or ""):
        lo = m.group(2) or m.group(4)
        if lo is None:
            continue
        hi = int(m.group(3) or m.group(5) or lo)
        lo = int(lo)
        if 0 <= hi - lo <= MAX_SPAN:
            base = m.group(1).replace(chr(92), "/").rsplit("/", 1)[-1]
            out.add(("line", f"{base}:{lo}-{hi}"))
    if quotes:
        for m in _TICK.finditer(text or ""):
            s = re.sub(r"\s+", " ", m.group(1)).strip()
            if len(s) >= QUOTE_MIN and not _EXT.search(s) and not QUAL_ID.fullmatch(s):
                out.add(("quote", s))
    for m in QUAL_ID.finditer(text or ""):
        out.add(("source", m.group(1)))
    return out


def parse_rows(text: str) -> Dict[int, List[str]]:
    """{n: cells} for every `| **CL-n** |` row, read by the table's own parser."""
    from adaptive_apex.governance.id_registry import _cells
    rows: Dict[int, List[str]] = {}
    for line in (text or "").splitlines():
        if line.startswith("| **CL-"):
            c = _cells(line)
            m = re.match(r"\*\*CL-(\d+)\*\*", c[0])
            if m:
                rows[int(m.group(1))] = c
    return rows


def is_open(cells: Sequence[str]) -> bool:
    return len(cells) > 9 and re.match(r"\s*OPEN\b", cells[9]) is not None


def row_text(cells: Sequence[str]) -> str:
    """Fault, Where, Today, Evidence: the cells a locus is cited in."""
    return " ".join(cells[1:5])


def _span(v: str) -> Tuple[str, int, int]:
    base, rng = v.rsplit(":", 1)
    lo, hi = rng.split("-")
    return base, int(lo), int(hi)


def _overlap(mine: Set[Key], theirs: Set[Key]) -> Set[Key]:
    """Line keys of `mine` whose span overlaps a span `theirs` cites in the same file."""
    out = set()
    tl = [_span(v) for k, v in theirs if k == "line"]
    for k, v in mine:
        if k == "line":
            b, lo, hi = _span(v)
            if any(b == b2 and lo <= hi2 and lo2 <= hi for b2, lo2, hi2 in tl):
                out.add((k, v))
    return out


def shared(draft_text: str, rows: Mapping[int, Sequence[str]], *, quotes: bool = True,
           exclude: Optional[int] = None) -> Dict[str, List[str]]:
    """{CL-n: [keys]} for every OPEN row citing a key the draft cites."""
    mine = loci(draft_text, quotes=quotes)
    hits: Dict[str, List[str]] = {}
    for n, c in rows.items():
        if n == exclude or not is_open(c):
            continue
        theirs = loci(row_text(c), quotes=quotes)
        both = {k for k in mine & theirs if k[0] != "line"} | _overlap(mine, theirs)
        if both:
            hits[f"CL-{n}"] = sorted(f"{k}:{v}" for k, v in both)
    return hits


def relation_problems(hits: Mapping[str, List[str]], related: Mapping[str, str]) -> List[str]:
    """The shared rows the draft gives no relation of `MIN_RELATION`+ characters."""
    return [cl for cl in sorted(hits) if len(str(related.get(cl, "")).strip()) < MIN_RELATION]


#: CL-1420: what a PREVIEW row shows where a shared row's relation is still owed.
RELATION_OWED = "(relation owed: give `related` for this row)"


class RelationOwed(ValueError):
    """A row cannot LAND with a shared row's relation missing (CL-1420); `rows` names them."""

    def __init__(self, rows: List[str]):
        self.rows = rows
        super().__init__(f"no relation of {MIN_RELATION}+ chars for {', '.join(rows)}")


def relation_text(hits: Mapping[str, List[str]], related: Mapping[str, str], *, preview: bool = False) -> str:
    """The sentence the door appends to the Today cell, so the cross-reference lands in the row.

    CL-1420: a shared row whose relation is owed (`relation_problems`) is MARKED in a preview, so a refused
    dry run still prints its row and its REFUSED line; for a landing row it raises `RelationOwed`, never a
    bare KeyError, because a row must not land without the relation the screen asks for."""
    if not hits:
        return ""
    owed = relation_problems(hits, related)
    if owed and not preview:
        raise RelationOwed(owed)
    parts = [f"{cl} (shares {', '.join(hits[cl])}): "
             + (RELATION_OWED if cl in owed else str(related[cl]).strip()) for cl in sorted(hits)]
    return " Related OPEN rows at the door: " + "; ".join(parts) + "."


def leave_one_out(rows: Mapping[int, Sequence[str]], *, quotes: bool = True) -> Tuple[float, Dict[str, List[str]]]:
    """Each OPEN row read as if it arrived now: the share that would be asked for a relation, and by whom."""
    open_rows = [n for n, c in rows.items() if is_open(c)]
    fired = {}
    for n in open_rows:
        h = shared(row_text(rows[n]), rows, quotes=quotes, exclude=n)
        if h:
            fired[f"CL-{n}"] = sorted(h)
    return len(fired) / max(1, len(open_rows)), fired
