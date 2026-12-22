"""The registers' SHAPE, watched on its own account — F46 (CL-146, CL-161).

THE GAP THIS CLOSES (R3, named before the build). On 2026-10-08 the vault
register `05-build/open-items.md` was re-rendered twice (14:11 and 15:48:53)
and every reader of it failed at once with `RegisterShapeChanged`, naming no
cause; the obvious repair, a git checkout of the file, destroys whichever rows
are uncommitted; the second-obvious one, splitting rows on the pipe and
rejoining them, freezes the damage and leaves the file PARSING. Nothing in the
estate read the shape for its own sake, nothing held the uncommitted rows
anywhere else, and a re-render that still parses (a table already as wide as
its header) raised nothing at all.

THE WRITER, LOCATED FROM ITS OWN CODE (measured 2026-10-09, R4 step 5 then 7).
Obsidian 1.14.4's Live Preview table widget, `rebuildTable()` ->
`getTableString()` in its shipped `app.js`, rewrites the WHOLE table the
cursor is in: every cell as `"|" + " " + text + " ".repeat(colWidth -
text.length - 1)` with `colWidth = max(5, longest + 2)` measured in JavaScript
`.length` (UTF-16 code units), and every row completed with empty cells up to
the widest row. Replaying exactly that on the vault's committed pre-images
reproduces the 14:11 damage on 142 of 143 rows byte for byte (the 143rd is
CL-140, the owner's uncommitted edit) and the 15:48 damage as a 158/158 fixed
point; in both, ONLY the fault-log table changed. The VS Code extension the
record named is REFUTED by its own `formatTable`: it formats every table in
the file, keeps each row's own width and measures graphemes — the damaged
files show none of the three. Both writers honour `\\|`, which is why an
escaped pipe survives a re-render and a bare one does not.

WHAT THIS MODULE IS. Pure functions over text — no clock, no randomness, no
network; the one writer (`snapshot`) is told its stamp by its caller:

* `diagnose(text)`: per table, RE-RENDERED or not, by the fingerprint every
  aligning writer leaves (all lines one width, padding runs before pipes) and
  the completion count; plus whether the declared sites still parse. Verdict
  SOUND / RERENDERED / UNPARSEABLE, a cause in words and the safe route.
* `restore(damaged, baselines)`: undo a re-render ROW BY ROW with a proof per
  row — a row whose cells match a baseline row is restored to that baseline's
  BYTES (which recovers a bare pipe exactly); any other row is rebuilt from
  its own cells only if that is unambiguous; an over-wide row nothing matches
  is REFUSED, never guessed. Lines outside re-rendered tables are untouched.
* `snapshot(...)`: a last-known-good copy of each register, taken only while
  it is SOUND, so rows written since the last commit have a second source.

WHAT IT IS NOT. It never repairs inside a reader: readers stay fail-closed
(RFC 9413 §5.1, *"generate fatal errors … instead of attempting error
recovery"*), and the repair is an explicit act (`tools/register_shape.py`).
It does not escape a row's pipes — that is the fold's one-time apply, under
ruling R-F46-2, recorded in its addendum.

MIS-SHAPED ROWS (F46 / CL-1496, 2026-12-22). A table can be SOUND by every
fingerprint above and still hold a row its readers refuse: one with a cell
count unlike its header's (a bare pipe written inside a cell). On 2026-12-21
vault ae042223's register read SOUND here while `Issuance.cell` raised
`RowShapeUnknown` on CL-1131 and CL-1133. `misshaped_rows` asks the readers'
own parser (`shape_ok`, CL-107) on every declared table site of the register,
and a register that is otherwise SOUND reads MISSHAPED, naming each row by
line and id; the other verdicts carry the rows in `ShapeReport.misshaped`.
No repair is offered: which pipe was meant as a boundary is unprovable. The
rows `id_registry.MISSHAPED_ROWS` declares (retired-items.md's five, kept
declared by CL-161's ruling) are not reported; on the live vault the day it
was built every register reads SOUND. The alert rule pages MISSHAPED at P2.

Constants with their provenance:
  ALIGNED_MIN_LINES = 3 — chosen a priori: a header, its rule and one row is
    the smallest table a writer can align; below it "every line one width" is
    a coincidence, not a fingerprint. Measured on real data, not argued: over
    686 tables in 121 committed versions of the site registers, 0 false
    positives and 0 false negatives against a criterion that does not call the
    detector — and 86 TRUE detections, three committed re-renders this build
    found (`scripts/mc_f46_register_shape.py`, leg "history").
  ALIGNED_SHARE = 0.9 — chosen a priori: an aligning writer makes every line
    of a uniform table one width, and the VS Code writer leaves only its
    over-wide rows off that width; the house style is nowhere near — the
    highest modal-width share of any house-style table in history is 0.2
    (measured, the same leg).
  RESIDUE_SHARE = 0.5 — chosen a priori: a residue is a table where at least
    half the rows still carry a writer's padding run. Its margin is MEASURED,
    and the gate states it cannot be validated against history independently
    (the signal and the history leg's ground truth are the same criterion):
    the highest padded share among every unflagged committed table is
    reported beside it, and planted residue worlds test detection and repair.
  SNAPSHOT_KEEP = 50 — chosen a priori: the register took 12 commits in the
    eight hours before the incident and several uncommitted writes between
    each; fifty copies is days of history at that rate, and a copy is ~0.15
    MB compressed.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from adaptive_apex.governance.id_registry import (
    BUILD_DIR, DEFAULT_VAULT, ISSUANCE_SITES, RegisterShapeChanged, _cells,
    _is_rule_row, _parse_heading_site, _parse_table_site)
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

ALIGNED_MIN_LINES = 3
ALIGNED_SHARE = 0.9
RESIDUE_SHARE = 0.5
SNAPSHOT_KEEP = 50
_PAD = re.compile(r"\S  +\|")

SOUND, RERENDERED, MALFORMED, UNPARSEABLE, MISSHAPED = (
    "SOUND", "RERENDERED", "MALFORMED", "UNPARSEABLE", "MISSHAPED")
RESTORED, REBUILT, KEPT, REFUSED = "RESTORED", "REBUILT", "KEPT", "REFUSED"

#: The likely writer, in words, for the message a reader and the alarm carry.
#: Measured, not assumed: see the module docstring.
LIKELY_WRITER = ("an editor's table auto-format — Obsidian Live Preview's table "
                 "editor rewrites the whole table the cursor is in (located in "
                 "Obsidian 1.14.4's own code, 2026-10-09)")
SAFE_ROUTE = ("do NOT `git checkout` the file (every uncommitted row is lost) and "
              "do NOT split rows on `|` and rejoin them (that freezes the damage "
              "and leaves the file parsing); undo in the editor that did it "
              "(Ctrl+Z in that tab) or run `py -3.14 tools/register_shape.py "
              "--repair`, which restores row by row with a proof and refuses "
              "what it cannot prove")


def _w16(s: str) -> int:
    """Width the way JavaScript measures it — UTF-16 code units."""
    return len(s.encode("utf-16-le")) // 2


def site_registers() -> Tuple[str, ...]:
    """Every register file a declared issuance site reads — the files whose
    shape every reader depends on. Derived, never listed."""
    return tuple(sorted({s.register for s in ISSUANCE_SITES}))


# ------------------------------------------------------------------ tables --

@dataclass(frozen=True)
class Table:
    first: int              # 0-based index of the header line
    last: int               # inclusive
    lines: Tuple[str, ...]


def tables(text: str) -> List[Table]:
    """Every pipe table: a `|` line followed by a rule row, and the `|` lines
    after it. Lines are split on `\\n` and measured without a trailing `\\r`."""
    lines = [l.rstrip("\r") for l in text.split("\n")]
    out: List[Table] = []
    k = 0
    while k < len(lines):
        if (lines[k].lstrip().startswith("|") and k + 1 < len(lines)
                and _is_rule_row(lines[k + 1])):
            j = k + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                j += 1
            out.append(Table(k, j - 1, tuple(lines[k:j])))
            k = j
        else:
            k += 1
    return out


def _trailing_empty(cells: Sequence[str]) -> int:
    n = 0
    for c in reversed(cells):
        if c != "":
            break
        n += 1
    return n


def _key(line: str) -> Tuple[str, ...]:
    """A row's CONTENT: its cells as the one correct splitter reads them, with
    the empty cells a completing writer appends dropped. Whitespace a writer
    pads around a cell is not content; anything else is."""
    c = _cells(line.rstrip("\r"))
    return tuple(c[:len(c) - _trailing_empty(c)])


@dataclass(frozen=True)
class TableFinding:
    first: int
    last: int
    rows: int
    rerendered: bool
    completed_cells: int    # empty cells the writer appended to the header
    width: Optional[int]    # the one width every line shares, if aligned
    header: Tuple[str, ...]
    #: the delimiter row's cell count differs from the header's — GFM §4.10,
    #: example 203: *"If not, a table will not be recognized"*. Every reader
    #: here accepts it (`_is_rule_row` is a pattern), so none would say so.
    rule_cells: int = 0
    malformed: bool = False
    padded_share: float = 0.0   # rows carrying a padding run before a pipe
    residue_only: bool = False  # flagged by the residue signal alone


def _w_graphemes(s: str) -> int:
    """Width in user-perceived characters, near enough: combining marks add
    nothing (`δ̂` is two code points and one character). The VS Code
    extension measures this way."""
    return sum(1 for ch in s if not unicodedata.combining(ch))


_MEASURES = (_w16, len, _w_graphemes)


def _modal_share(lines: Sequence[str], measure) -> Tuple[float, int]:
    counts: Dict[int, int] = {}
    for l in lines:
        w = measure(l)
        counts[w] = counts.get(w, 0) + 1
    width, n = max(counts.items(), key=lambda kv: (kv[1], kv[0]))
    return n / len(lines), width


def inspect_table(t: Table) -> TableFinding:
    """Is this table the output of an aligning writer?

    The fingerprint is two-part and BOTH parts are required: the lines share
    one width — at least ALIGNED_SHARE of them, under any of three measures
    (UTF-16 units as a JavaScript writer counts, code points, or characters
    with combining marks free) — and at least one cell carries a padding run
    before its closing pipe. The house style writes `| a | b |` with single
    spaces, so its lines vary in width; a writer that aligns makes them equal.

    A SHARE, not "every line": break-testing the first draft against the
    second writer on this machine found it blind there. The VS Code extension
    pads each row to the column widths but keeps the row's OWN cell count, so
    a table holding one over-wide row comes out ragged, and it measures in
    characters, so a row carrying `δ̂` is one unit narrower in code points."""
    best, width = 0.0, None
    for m in _MEASURES:
        share, w = _modal_share(t.lines, m)
        if share > best:
            best, width = share, w
    aligned = len(t.lines) >= ALIGNED_MIN_LINES and best >= ALIGNED_SHARE
    rows = [l for k, l in enumerate(t.lines) if k != 1]
    n_pad = sum(1 for l in rows if _PAD.search(l))
    padded = n_pad > 0
    # THE RESIDUE: a re-rendered table that sessions then edited over. Every
    # edited row returns to the house style, so the widths stop agreeing —
    # the gate's history leg found three such spans COMMITTED to git, one of
    # them 72 versions long — but the rows nobody touched keep their padding.
    residue = len(t.lines) >= ALIGNED_MIN_LINES and n_pad >= len(rows) * RESIDUE_SHARE
    head = _cells(t.lines[0])
    done = _trailing_empty(head)
    rule = len(_cells(t.lines[1]))
    return TableFinding(
        t.first, t.last, len(t.lines) - 2, bool((aligned and padded) or residue), done,
        width, tuple(head[:len(head) - done]), rule, rule != len(head),
        round(n_pad / len(rows), 4), bool(residue and not (aligned and padded)))


# ---------------------------------------------------------------- diagnose --

@dataclass(frozen=True)
class ShapeReport:
    register: str
    verdict: str
    findings: Tuple[TableFinding, ...]
    parse_error: Optional[str]
    chars: int
    sha256: str
    cause: str
    route: str
    #: F46 / CL-1496: every row of a declared table site whose cell count is
    #: not its header's, as "line N (ID): k cells, header m". Read under any
    #: verdict; it alone decides MISSHAPED.
    misshaped: Tuple[str, ...] = ()

    @property
    def rerendered(self) -> Tuple[TableFinding, ...]:
        return tuple(f for f in self.findings if f.rerendered)


def _parse_error(text: str, register: str) -> Optional[str]:
    for site in ISSUANCE_SITES:
        if site.register != register:
            continue
        try:
            if site.kind == "table":
                _parse_table_site(text, site)
            else:
                _parse_heading_site(text, site)
        except RegisterShapeChanged as e:
            return str(e)
    return None


def misshaped_rows(text: str, register: str) -> Tuple[str, ...]:
    """Every row of a declared TABLE site of `register` that `Issuance.cell`
    would refuse (`shape_ok` False, CL-107), in file order (F46 / CL-1496).

    The readers' own parser decides it, so this names exactly the rows on which
    the hand-off check, the claim's ruling check and the dispatcher raise
    `RowShapeUnknown`. A site whose header is absent is `_parse_error`'s.

    A row DECLARED in `id_registry.MISSHAPED_ROWS` is not reported: the
    retired-items rows stay declared by F46's own ruling (CL-161, addendum
    669), and `tests/test_register_row_shape.py` holds that list equal to the
    files in both directions, so a declared row is a known reading, not new
    damage."""
    from adaptive_apex.governance.id_registry import MISSHAPED_ROWS
    out = []
    for site in ISSUANCE_SITES:
        if site.register != register or site.kind != "table":
            continue
        try:
            rows = _parse_table_site(text, site)
        except RegisterShapeChanged:
            continue
        out += [(i.line, f"line {i.line} ({i.qualified}): {len(i.cells)} cells, "
                         f"header {len(site.header)}") for i in rows
                if not i.shape_ok and i.qualified not in MISSHAPED_ROWS]
    return tuple(w for _, w in sorted(out))


#: The route for a mis-shaped row: by hand, because nothing can locate its cells.
MISSHAPED_ROUTE = ("by hand in the working copy: where a literal pipe was written inside "
                   "a cell, escape it as `\\|` (or write the word 'or'); where the row "
                   "carries ANOTHER table's schema under this header, it is a register "
                   "edit (which table the row belongs in), routed like one. Commit "
                   "through `tools/safe_commit.py --repo` on the vault, which refuses a "
                   "NEW mis-shaped row in open-items.md (CL-1496). "
                   "`tools/register_shape.py --repair` cannot do it: no reader can say "
                   "which pipe was meant as a cell boundary")


def diagnose(text: str, register: str = "open-items.md") -> ShapeReport:
    findings = tuple(inspect_table(t) for t in tables(text))
    err = _parse_error(text, register)
    mis = misshaped_rows(text, register)
    bad = [f for f in findings if f.rerendered]
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if bad:
        where = "; ".join(
            f"lines {f.first + 1}-{f.last + 1} ({f.rows} rows, "
            + (f"a RESIDUE: {f.padded_share:.0%} of rows still padded, the rest "
               f"edited back to the house style" if f.residue_only else
               f"every line {f.width} wide")
            + (f", {f.completed_cells} empty cell(s) appended to every row"
               if f.completed_cells else "")
            + ")" for f in bad)
        cause = (f"{register}: {len(bad)} of {len(findings)} table(s) "
                 f"RE-RENDERED by an aligning writer — {where}. Likely writer: "
                 f"{LIKELY_WRITER}." + (" The declared sites no longer parse "
                                        "(`parse_error` carries the reader's "
                                        "own words)." if err else
                                        " The sites still parse, so no reader "
                                        "would have said so."))
        return ShapeReport(register, RERENDERED, findings, err, len(text), sha,
                           cause, SAFE_ROUTE, mis)
    mal = [f for f in findings if f.malformed]
    if mal:
        where = "; ".join(f"line {f.first + 2}: a delimiter row of {f.rule_cells} "
                          f"cells under a header of {len(f.header) + f.completed_cells}"
                          for f in mal)
        return ShapeReport(
            register, MALFORMED, findings, err, len(text), sha,
            f"{register}: {len(mal)} table(s) MALFORMED — {where}. A markdown "
            f"renderer does not recognise such a table (GFM §4.10, example 203) "
            f"and shows it as text; the readers here accept it, so none would "
            f"say so. The residue a re-render repair leaves when it restores the "
            f"rows and not the delimiter row (2026-10-08).",
            "`py -3.14 tools/register_shape.py --repair` restores the delimiter "
            "row from its baseline and touches nothing else; " + SAFE_ROUTE.split(";")[0],
            mis)
    if err:
        # R4 clause (b): no fingerprint is not an explanation
        return ShapeReport(register, UNPARSEABLE, findings, err, len(text), sha,
                           f"{register}: a declared site does not parse and no "
                           f"table carries a re-render fingerprint — the cause is "
                           f"NOT located: {err}",
                           "read the file against its last commit by hand; "
                           + SAFE_ROUTE.split(";")[0], mis)
    if mis:
        shown = "; ".join(mis[:5]) + (f"; and {len(mis) - 5} more" if len(mis) > 5 else "")
        return ShapeReport(
            register, MISSHAPED, findings, None, len(text), sha,
            f"{register}: {len(mis)} row(s) MIS-SHAPED, each with a cell count unlike "
            f"its header's ({shown}). Every reader of such a row raises "
            f"RowShapeUnknown and cannot say which cell is which; one cause is "
            f"a literal pipe written inside a cell (CL-1496, vault ae042223).",
            MISSHAPED_ROUTE, mis)
    return ShapeReport(register, SOUND, findings, None, len(text), sha, "", "")


def explain(text: str, register: str) -> str:
    """One sentence for a reader's error: the cause and the safe route, or ''
    when the shape is not the problem. Never raises — it decorates a raise."""
    try:
        r = diagnose(text, register)
    except Exception as e:                                  # pragma: no cover
        return f"(shape diagnosis unavailable: {e!r})"
    if r.verdict == RERENDERED:
        return f"DIAGNOSIS: {r.cause} SAFE ROUTE: {r.route}."
    return ""


# ----------------------------------------------------------------- restore --

@dataclass(frozen=True)
class RowProof:
    line: int               # 1-based, in the damaged (and the restored) text
    kind: str               # RESTORED / REBUILT / REFUSED
    source: str             # the baseline name, or "own cells"
    row_id: str
    why: str = ""


@dataclass(frozen=True)
class Restoration:
    text: str
    proofs: Tuple[RowProof, ...]
    tables_restored: int

    @property
    def refused(self) -> Tuple[RowProof, ...]:
        return tuple(p for p in self.proofs if p.kind == REFUSED)

    def counts(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for p in self.proofs:
            out[p.kind] = out.get(p.kind, 0) + 1
        return out


def _escape(cell: str) -> str:
    return cell.replace("|", "\\|")


def _index_baselines(baselines: Sequence[Tuple[str, str]]) -> Dict[tuple, Tuple[str, str]]:
    """content key -> (baseline name, the line's exact bytes); the FIRST
    baseline given wins, so pass the newest first."""
    idx: Dict[tuple, Tuple[str, str]] = {}
    for name, text in baselines:
        # a row of a baseline table that ITSELF reads re-rendered is an
        # earlier re-render's residue (three such spans were committed):
        # restoring its bytes would put the damage back, so it is never a
        # source. A row of a SOUND table is trusted verbatim, quirks and all —
        # a first draft distrusted every padded row and rewrote a lone padded
        # header the oracle kept (the gate's WRONG rows, 2026-10-09).
        lines = [l.rstrip("\r") for l in text.split("\n")]
        tainted = set()
        for t in tables(text):
            if inspect_table(t).rerendered:
                tainted.update(range(t.first, t.last + 1))
        for i, s in enumerate(lines):
            if s.lstrip().startswith("|") and i not in tainted:
                idx.setdefault(_key(s), (name, s))
    return idx


def _rule_after(baselines: Sequence[Tuple[str, str]], header_bytes: str,
                width: Optional[int] = None) -> Optional[str]:
    """The delimiter row under these exact header bytes in the newest baseline
    that holds a WELL-FORMED one — a baseline taken while the residue stood
    holds the residue, and must be passed over, not trusted."""
    for _, text in baselines:
        lines = [l.rstrip("\r") for l in text.split("\n")]
        for k, l in enumerate(lines[:-1]):
            if l == header_bytes and _is_rule_row(lines[k + 1]) and (
                    width is None or len(_cells(lines[k + 1])) == width):
                return lines[k + 1]
    return None


def restore(damaged: str, baselines: Sequence[Tuple[str, str]]) -> Restoration:
    """Undo the re-render of every RE-RENDERED table, row by row.

    `baselines` are (name, text) pairs, NEWEST FIRST — the newest snapshot,
    then the last commit. Per row of a re-rendered table:

      RESTORED  its content key matches a baseline row: that row's BYTES are
                written back. This is the only route that recovers a bare
                pipe, whose original spacing no rebuild can know.
      REBUILT   no baseline holds it, and its cells fit the table's original
                width: written back as `| a | b |` from its own cells. Proven
                to carry the same content key; not proven byte-identical.
      REFUSED   wider than its table after the completion is removed — a bare
                pipe nothing can disambiguate. Nothing is guessed.

    The proof is checked here, not promised: every rewritten line re-reads to
    the content key of the damaged line it replaces, and every line outside a
    re-rendered table is the damaged file's own line, unchanged."""
    crlf = "\r\n" in damaged
    lines = [l.rstrip("\r") for l in damaged.split("\n")]
    out = list(lines)
    idx: Optional[Dict[tuple, Tuple[str, str]]] = None
    proofs: List[RowProof] = []
    n_tables = 0
    for t in tables(damaged):
        f = inspect_table(t)
        if not f.rerendered:
            if f.malformed:                 # only the delimiter row is wrong
                n_tables += 1
                width = len(_cells(t.lines[0]))
                rule = _rule_after(baselines, t.lines[0], width)
                ok = rule is not None
                out[t.first + 1] = rule if ok else "|" + "---|" * width
                proofs.append(RowProof(t.first + 2, RESTORED if ok else REBUILT,
                                       next(n for n, b in baselines if rule in b.split("\n"))
                                       if ok else "own cells", "(rule row)"))
            continue
        if idx is None:                     # only a damaged file pays for it
            idx = _index_baselines(baselines)
        n_tables += 1
        width = len(f.header)
        header_src = idx.get(_key(t.lines[0]))
        for k, line in enumerate(t.lines):
            at = t.first + k
            if k == 1:                                   # the rule row
                rule = _rule_after(baselines, header_src[1]) if header_src else None
                out[at] = rule if rule else "|" + "---|" * width
                proofs.append(RowProof(at + 1, RESTORED if rule else REBUILT,
                                       header_src[0] if rule else "own cells",
                                       "(rule row)"))
                continue
            key = _key(line)
            rid = key[0] if key else ""
            hit = idx.get(key)
            if (k > 1 and not _PAD.search(line)
                    and len(_cells(line)) == width and hit is None):
                # already the house style — a row edited after the re-render
                # (the residue case): nothing to undo, so nothing is touched
                proofs.append(RowProof(at + 1, KEPT, "own bytes", rid))
            elif hit is not None:
                out[at] = hit[1]
                proofs.append(RowProof(at + 1, RESTORED, hit[0], rid))
            elif len(key) <= width:
                cells = list(key) + [""] * (width - len(key))
                out[at] = "| " + " | ".join(_escape(c) for c in cells) + " |"
                proofs.append(RowProof(at + 1, REBUILT, "own cells", rid))
            else:
                proofs.append(RowProof(
                    at + 1, REFUSED, "", rid,
                    f"{len(key)} cells against a table of {width}: a bare pipe "
                    f"inside a cell, and no baseline holds this row — restore "
                    f"it by hand from its last committed or snapshot form"))
    # the proof, checked
    for p in proofs:
        if p.kind in (RESTORED, REBUILT) and p.row_id != "(rule row)":
            i = p.line - 1
            assert _key(out[i]) == _key(lines[i]), (p, out[i][:120])
    text = ("\r\n" if crlf else "\n").join(out)
    return Restoration(text, tuple(proofs), n_tables)


# ---------------------------------------------------------------- snapshot --

DEFAULT_STORE = os.path.join("data", "governance", "register_snapshots")


def _register_path(vault: Optional[Path], register: str) -> Path:
    return (vault or DEFAULT_VAULT).joinpath(*BUILD_DIR) / register


def snapshot(root: str, *, stamp: str, vault: Optional[Path] = None,
             registers: Optional[Sequence[str]] = None,
             keep: int = SNAPSHOT_KEEP) -> Dict[str, str]:
    """Copy each SOUND register into the store, once per distinct content.

    Returns {register: verdict-or-action}. A register that is not SOUND is
    never copied — a snapshot of the damage would be a baseline that agrees
    with it. `stamp` is the caller's (no clock is read here)."""
    store = Path(root) / DEFAULT_STORE
    out: Dict[str, str] = {}
    for reg in (registers or site_registers()):
        p = _register_path(vault, reg)
        if not p.is_file():
            out[reg] = "absent"
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        rep = diagnose(text, reg)
        if rep.verdict != SOUND:
            out[reg] = rep.verdict
            continue
        d = store / reg.replace(".md", "")
        d.mkdir(parents=True, exist_ok=True)
        name = f"{rep.sha256[:16]}.md.gz"
        index = d / "index.jsonl"
        rows = _read_index(index)
        if rows and rows[-1].get("file") == name:
            out[reg] = "unchanged"
            continue
        tmp = d / (name + f".{os.getpid()}.tmp")
        with gzip.open(tmp, "wb") as fh:
            fh.write(text.encode("utf-8"))
        os.replace(tmp, d / name)
        with open_append(index, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"stamp": stamp, "file": name,
                                 "sha256": rep.sha256, "chars": rep.chars}) + "\n")
        _prune(d, _read_index(index), keep)
        out[reg] = "snapshot"
    return out


def _read_index(index: Path) -> List[dict]:
    if not index.is_file():
        return []
    rows = []
    for line in _jsonl_rows.lines(index.read_text(encoding="utf-8").splitlines()):
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def _prune(d: Path, rows: List[dict], keep: int) -> None:
    live = {r["file"] for r in rows[-keep:]}
    for r in rows[:-keep]:
        if r["file"] not in live:
            try:
                (d / r["file"]).unlink()
            except OSError:
                pass


def snapshots(root: str, register: str = "open-items.md") -> List[Tuple[str, str]]:
    """(name, text) for every kept snapshot of `register`, NEWEST FIRST — the
    order `restore` wants its baselines in."""
    d = Path(root) / DEFAULT_STORE / register.replace(".md", "")
    out = []
    for r in reversed(_read_index(d / "index.jsonl")):
        f = d / r["file"]
        if f.is_file():
            with gzip.open(f, "rb") as fh:
                out.append((f"snapshot {r['stamp']} ({r['file']})",
                            fh.read().decode("utf-8")))
    return out


def watch(vault: Optional[Path] = None) -> Tuple[List[ShapeReport], List[str]]:
    """Every site register's report, plus diagnostics for what could not be
    read. The reader the alarm and the nightly use; it writes nothing."""
    reps, diags = [], []
    for reg in site_registers():
        p = _register_path(vault, reg)
        if not p.is_file():
            diags.append(f"register not mounted: {p}")
            continue
        reps.append(diagnose(p.read_text(encoding="utf-8", errors="replace"), reg))
    return reps, diags
