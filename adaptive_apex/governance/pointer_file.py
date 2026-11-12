"""CLAUDE.md's POINTER ROWS and the dated notes that correct them, read as one
record (F164 / CL-679, Hussain's direction in the ledger note of 6f7f115b).

WHAT A POINTER ROW IS: a data row of a table whose header line is
`| Question | Where the answer lives |`. Each row is dated by the nearest
preceding dated line (`*Dated addition, YYYY-MM-DD ...`, or a dated note,
correction or clarification); the opening map table predates them all and
carries `MAP_DATE`.

WHY A ROW NEVER TRAVELS ALONE. This file corrects a pointer by a LATER dated
note, never by editing the row: "the pointer above ... is superseded", the
F49 note that moves `PANEL-I1` to `PANEL-I2`, the struck re-arm advice. A row
served without the notes that correct it is a stale pointer served as
current. So `notes_for` returns, with every row, each later dated note that
names one of the row's own artefacts or one of its cluster or fault ids, in
file order. That link is mechanical and can over-include; it never
under-includes a note that names the row's files, which is the direction
that matters.

`search` answers "where does X live?": rows ranked by how many of the query's
words occur in the row (the question weighted double), each returned
VERBATIM with its line, its date and its correcting notes. Determinism: a
pure function of the text; no clock is read.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

HEADER = "| Question | Where the answer lives |"
MAP_DATE = "2026-08-05"
DATED = re.compile(
    r"^\*Dated (?:addition|note|correction|clarification)[^0-9]*(\d{4}-\d{2}-\d{2})")
CODE_SUFFIX = re.compile(r"\.(py|md|json|jsonl|yaml|yml|txt|js|csv|ps1)$")
#: Ids that tie a note to a row: a fault (CL-123), a cluster (F49), an addendum
#: number is deliberately NOT one (dozens of notes cite the same addendum).
ROW_IDS = re.compile(r"\b(CL-\d+|F\d{1,3})\b")
STOP = frozenset(
    "a an and are as at be by can do does for from how i in is it its my of on "
    "or the this to was what when where which who why with x where's whats "
    "live lives right now".split())


@dataclass(frozen=True)
class Row:
    line: int
    table: int
    date: str
    question: str
    text: str                       # the row verbatim
    artefacts: Tuple[str, ...]
    ids: Tuple[str, ...]            # CL- and F- ids from the row and its lead-in


@dataclass(frozen=True)
class Note:
    line: int
    date: str
    text: str                       # the dated paragraph verbatim


@dataclass
class Hit:
    row: Row
    score: int
    notes: List[Note] = field(default_factory=list)


def artefacts_of(text: str) -> Tuple[str, ...]:
    out = set()
    for span in re.findall(r"`([^`]+)`", text):
        for tok in span.split():
            tok = tok.strip(".,;:()")
            if not tok or tok.startswith("-"):
                continue
            if "/" in tok or CODE_SUFFIX.search(tok):
                out.add(tok.replace("\\", "/").rstrip("/"))
    return tuple(sorted(out))


def _paragraphs(lines: Sequence[str]) -> List[Tuple[int, List[str]]]:
    """(first line number, lines) for each blank-line-separated block."""
    out, cur, start = [], [], 0
    for i, ln in enumerate(lines, 1):
        if ln.strip():
            if not cur:
                start = i
            cur.append(ln)
        elif cur:
            out.append((start, cur))
            cur = []
    if cur:
        out.append((start, cur))
    return out


def parse(text: str) -> Tuple[List[Row], List[Note]]:
    lines = text.split("\n")
    rows: List[Row] = []
    notes: List[Note] = []
    date, table, lead = MAP_DATE, 0, ""
    for start, block in _paragraphs(lines):
        first = block[0]
        m = DATED.match(first)
        if m:
            date = m.group(1)
        if first.startswith(HEADER):
            table += 1
            for off, ln in enumerate(block):
                if off == 0 or ln.startswith("|---") or not ln.startswith("|"):
                    continue
                q = re.sub(r"\*\*", "", ln.strip().strip("|").split("|", 1)[0].strip())
                ids = tuple(sorted(set(ROW_IDS.findall(ln)) | set(ROW_IDS.findall(lead))))
                rows.append(Row(start + off, table, date, q, ln, artefacts_of(ln), ids))
            continue
        para = "\n".join(block)
        if m:
            notes.append(Note(start, date, para))
        lead = para
    return rows, notes


#: A note that corrects "the pointer above" names no file or id the row
#: carries; it is linked by POSITION instead: it lies after the row and before
#: the next pointer table. Found by the F164 experiment (a reader messaged a
#: stale session name the next note had corrected).
ABOVE = re.compile(r"\b(the|this) (pointer|row|table) above\b|\bthe pointer above\b", re.I)


def notes_for(row: Row, notes: Sequence[Note], next_table_line: Optional[int] = None) -> List[Note]:
    """Every dated note AFTER the row that names one of its artefacts or ids,
    and every note between the row and the next table that corrects 'the
    pointer above'."""
    keys = [a for a in row.artefacts if CODE_SUFFIX.search(a)] + list(row.ids)
    out = []
    for n in notes:
        if n.line <= row.line:
            continue
        flat = n.text.replace("\\", "/")
        named = any(re.search(r"(?<![\w-])" + re.escape(k) + r"(?![\w])", flat) for k in keys)
        adjacent = (next_table_line is None or n.line < next_table_line) and bool(ABOVE.search(flat))
        if named or adjacent:
            out.append(n)
    return out


def _next_table_line(row: Row, rows: Sequence[Row]) -> Optional[int]:
    later = [r.line for r in rows if r.table > row.table]
    return min(later) if later else None


def _words(text: str) -> List[str]:
    return [w for w in re.findall(r"[a-z0-9_]+", text.lower())
            if w not in STOP and len(w) > 1]


def search(text: str, query: str, *, limit: int = 5) -> List[Hit]:
    rows, notes = parse(text)
    q = query.replace("\\", "/")
    paths = [t for t in q.split() if "/" in t or CODE_SUFFIX.search(t)]
    words = set(_words(q))
    hits = []
    for r in rows:
        qw, aw = set(_words(r.question)), set(_words(r.text))
        score = 2 * len(words & qw) + len(words & aw)
        score += 10 * sum(1 for p in paths if p.rstrip("/") in r.text.replace("\\", "/"))
        if score:
            hits.append(Hit(r, score))
    hits.sort(key=lambda h: (-h.score, h.row.line))
    hits = hits[:limit]
    for h in hits:
        h.notes = notes_for(h.row, notes, _next_table_line(h.row, rows))
    return hits


def search_notes(text: str, query: str, *, limit: int = 3,
                 carried: Sequence[Hit] = ()) -> List[Note]:
    """The dated notes that best match the query ON THEIR OWN, excluding any
    note a returned row already carries.

    Found by the F164 reader test (research/R-F164-pointer-use.md section 15):
    a correction with no table of its own (the F106 count re-spelled in place)
    was reachable only through a row the query matched, and a question about
    the correction itself matched no row. A note needs at least two of the
    query's words, so a one-word overlap cannot flood the answer."""
    _, notes = parse(text)
    have = {n.line for h in carried for n in h.notes}
    words = set(_words(query))
    scored = []
    for n in notes:
        if n.line in have:
            continue
        k = len(words & set(_words(n.text)))
        if k >= 2:
            scored.append((-k, n.line, n))
    scored.sort()
    return [n for _, _, n in scored[:limit]]


def render(hits: Sequence[Hit], *, source: str, notes: Sequence[Note] = ()) -> str:
    if not hits and not notes:
        return (f"NO POINTER ROW in {source} matches. That is not evidence the "
                "thing is absent: run tools/capability_inventory.py --check <term> "
                "and a newest-mtime Glob before saying so.")
    out = []
    for h in hits:
        out.append(f"--- {source}:{h.row.line}  (dated {h.row.date}, score {h.score})")
        out.append(h.row.text)
        for n in h.notes:
            out.append(f"    LATER NOTE {source}:{n.line} ({n.date}) names this row's "
                       "files or ids; read it before trusting the row:")
            out.append("    " + n.text.replace("\n", "\n    "))
    for n in notes:
        out.append(f"--- DATED NOTE {source}:{n.line} ({n.date}), matched on its own words:")
        out.append(n.text)
    return "\n".join(out)
