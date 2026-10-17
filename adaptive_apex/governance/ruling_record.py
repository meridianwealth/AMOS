r"""Record a ruling ONCE, from the ledger, everywhere it must be read (CL-307, addendum 773).

THE GAP, NAMED BEFORE THE BUILD (R3)
=====================================
Hussain rules through his assistant session. The addendum lands in
`MILESTONE_LEDGER.md` within minutes, with a `RULINGS:` line reading
`one ruled by Hussain <date>, verbatim above (CL-nnn, ...)`. Two readers decide
whether that row still blocks a build:

- the rulings sitting, `adaptive_apex/alerts/rulings.py` `queue`;
- the cluster board, `tools/fold_clusters.py --status`, whose "blocked by" IS
  `queue`.

Both read ONLY the vault register's hand-written Needs-a-ruling cell. That cell
is free text and its reader `ruling_cell` is structural. On 2026-10-16:
- two cells had their `**YES** — ...` lead REPLACED by "RULED ... by Hussain"
  and read UNREADABLE (CL-279, CL-284);
- two were never written and read OWED (CL-143, CL-72).

Four ruled rows read as blockers for about 18 hours, and nothing handed any of
them to a session (fault CL-307; the dated note under addendum 773).

WHAT THIS DOES
===============
One call per ruling (`record`), driven by `tools/record_ruling.py`:

(a) READ THE RECORD. Addendum N is on disk. One of its `RULINGS:` segments
    (split on `;` OUTSIDE parentheses — addendum 724's line holds one inside
    them) reads "ruled|ratified by Hussain" and names each row EXACTLY
    (`CL-27` never matches `CL-279`). Its body quotes him (`*"..."*`). Else
    REFUSED.
(b) WRITE THE CELL FROM IT, in the sitting's convention:
    - the lead `**YES** — <clause>`, recovered from the cell's own `- was:`
      tail or from the newest vault commit whose row still starts `**YES**`;
    - then ` *Dated note <on> (Hussain, via <by>):* RULED (ledger addendum N):
      "<quote>"`. The addendum number goes BEFORE the quote: `ruling_cell`
      returns 200 characters of the clause, and the sitting's own ledger check
      reads the number from that clause.
    A cell already carrying a dated RULED note citing N is left unchanged.
(c) PROVE IT READS. On the candidate bytes, in a throwaway vault copy:
    - `ruling_cell` reads RULED (OWED with `still_open`);
    - `queue` no longer holds the row (still holds it, with `still_open`).
    Else REFUSED, nothing written.
(d) WRITE.
    - The working copy and a HEAD-plus-mine commit, through a private index
      read from HEAD, change ONLY column 7 of the named rows.
    - `register_shape.diagnose` reads SOUND on every version.
    - Every other line is byte-identical.
    - The ref moves by compare-and-swap.
    - Then `queue` is re-read on the real vault.
(e) HAND IT ON, through the F91 assignments ledger (prod-18's; never a second
    one) — see `assign`.

DETERMINISM: the date is threaded in; nothing reads a clock.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

OPEN_ITEMS_REL = os.path.join("05-build", "open-items.md")
OPEN_ITEMS_GIT = "05-build/open-items.md"
NEEDS_COL = 7                                   #: the fault log's `Needs a ruling` column
QUOTE_MAX = 200                                 #: `ruling_cell` returns clean(seg, 200)
HISTORY_DEPTH = 300                             #: vault commits walked to recover a lead

_ADDENDUM = re.compile(r"(?ms)^## Addendum (\d+)\b.*?(?=^## Addendum \d+\b|\Z)")
_RULED_BY = re.compile(r"\b(ruled|ratified)\s+by\s+Hussain\b", re.I)
_NONE_LEAD = re.compile(r"^\s*none\b", re.I)
_QUOTE = re.compile(r'\*"(.+?)"\*', re.S)
_CL_ID = re.compile(r"\bCL-(\d+)\b")
#: a segment that rules only PART of a row, or says part is still open, retires nothing
_PARTIAL = re.compile(
    r"self-resolved|\bprovisional\b|until his confirm"
    r"|(?:\b(?:rulings?|still|remains?))\s+(?:\S+\s+){0,2}?open\b|\bowed\b"
    r"|\b(?:link|part|leg)s?\s+\d", re.I)


class RulingRefused(Exception):
    """Nothing was written; the message says why."""


# ----------------------------------------------------------------- (a) the record
def addendum_block(ledger_text: str, n: int) -> Optional[str]:
    for m in _ADDENDUM.finditer(ledger_text):
        if int(m.group(1)) == int(n):
            return m.group(0)
    return None


def split_top(text: str, sep: str = ";") -> List[str]:
    """Split on `sep` at parenthesis depth 0 only."""
    out, depth, cur = [], 0, []
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            out.append("".join(cur)); cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


def ruled_segments(block: str) -> List[str]:
    """The `RULINGS:` segments of one addendum that say Hussain RULED something."""
    segs = []
    for line in block.split("\n"):
        if not line.startswith("RULINGS"):
            continue
        body = line.split(":", 1)[1] if ":" in line else ""
        for seg in split_top(body):
            if _RULED_BY.search(seg) and not _NONE_LEAD.match(seg):
                segs.append(seg.strip())
    return segs


_RULING_ID = re.compile(r"\bR-CL(\d+)-\d+\b")


def names_row(seg: str, row: str, *, ruling_ids: bool = False) -> bool:
    """`CL-279` exactly; with `ruling_ids`, also a ruling id OF the row (`R-CL48-1`),
    which rules a PART of it and so never retires it (only a still-open write takes it)."""
    want = row.upper().replace("CL-", "")
    if any(m.group(1) == want for m in _CL_ID.finditer(seg)):
        return True
    return ruling_ids and any(m.group(1) == want for m in _RULING_ID.finditer(seg))


def is_partial(seg: str) -> bool:
    return bool(_PARTIAL.search(seg))


def verbatim_quote(block: str) -> Optional[str]:
    m = _QUOTE.search(block)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else None


@dataclass
class LedgerRuling:
    addendum: int
    row: str
    segment: str
    quote: str


def ledger_rules(ledger_text: str, row: str, *, addendum: Optional[int] = None,
                 allow_partial: bool = False) -> List[LedgerRuling]:
    """Every addendum whose RULINGS line rules `row` WHOLE, with a verbatim quote."""
    out = []
    for m in _ADDENDUM.finditer(ledger_text):
        n = int(m.group(1))
        if addendum is not None and n != int(addendum):
            continue
        block = m.group(0)
        q = verbatim_quote(block)
        if not q:
            continue
        for seg in ruled_segments(block):
            if names_row(seg, row, ruling_ids=allow_partial) and (allow_partial or not is_partial(seg)):
                out.append(LedgerRuling(n, row.upper(), seg, q))
                break
    return out


def ruled_rows(ledger_text: str) -> Dict[str, LedgerRuling]:
    """Row id -> the NEWEST addendum ruling it whole. One pass, for the sitting."""
    out: Dict[str, LedgerRuling] = {}
    for m in _ADDENDUM.finditer(ledger_text):
        n, block = int(m.group(1)), m.group(0)
        segs = ruled_segments(block)
        if not segs:
            continue
        q = verbatim_quote(block)
        if not q:
            continue
        for seg in segs:
            if is_partial(seg):
                continue
            for cid in _CL_ID.finditer(seg):
                rid = f"CL-{cid.group(1)}"
                if rid not in out or out[rid].addendum < n:
                    out[rid] = LedgerRuling(n, rid, seg, q)
    return out


# ----------------------------------------------------------------- (b) the cell
def row_cells(line: str) -> List[str]:
    return line.split(" | ")


def find_row(text: str, row: str) -> Tuple[int, str]:
    prefix = f"| **{row.upper()}** |"
    hits = [(i, l) for i, l in enumerate(text.split("\n")) if l.startswith(prefix)]
    if len(hits) != 1:
        raise RulingRefused(f"{row}: {len(hits)} rows in the fault log, expected exactly one")
    return hits[0]


def _lead_ok(cell: str) -> bool:
    return bool(re.match(r"\*\*YES\*\*\s+[—-]\s+\S", cell.strip()))


def _cited(cell: str, n: int) -> bool:
    for seg in re.split(r"\bDated (?:disposition|note|correction)\b", cell)[1:]:
        if re.search(r"\bRULED\b", seg) and re.search(rf"\baddendum\s+{int(n)}\b", seg):
            return True
    return False


def recover_lead(cell: str, history: Callable[[], Sequence[str]]) -> str:
    """The original `**YES** — ...` cell: as it is, from its own `- was:` tail,
    or from the newest historical version (`history` yields cells, newest first)."""
    if _lead_ok(cell):
        return cell
    k = cell.find(" - was: ")
    if k >= 0 and _lead_ok(cell[k + len(" - was: "):]):
        return cell[k + len(" - was: "):]
    for old in history():
        if old and _lead_ok(old):
            return old
    raise RulingRefused("the cell's `**YES** — ...` lead is gone and neither its own "
                        "`- was:` tail nor the vault's history holds it")


def _short(q: str, n: int = QUOTE_MAX) -> str:
    q = q.replace("|", "/").replace("~~", "")
    if len(q) <= n:
        return q
    cut = q[: n - 1].rsplit(" ", 1)[0]
    return cut + "…"


def build_cell(cell: str, *, addendum: int, quote: str, on: str, by: str,
               still_open: str = "", history: Callable[[], Sequence[str]] = lambda: ()) -> str:
    if _cited(cell, addendum):
        return cell
    base = recover_lead(cell, history).rstrip()
    note = (f' *Dated note {on} (Hussain, via {by}):* RULED (ledger addendum {int(addendum)}): '
            f'"{_short(quote)}"')
    if still_open:
        note += f"; {still_open.strip().rstrip('.')}"
    cell = base + note + "."
    if "|" in note or "\n" in cell:
        raise RulingRefused("the note would break the row (a pipe or a newline)")
    return cell


def set_cell(line: str, value: str) -> str:
    c = row_cells(line)
    if len(c) != 10:
        raise RulingRefused(f"the row has {len(c)} cells, expected 10")
    c[NEEDS_COL] = value
    return " | ".join(c)


# ----------------------------------------------------------------- vault git
def _git(vault: str, *args, env=None, input_bytes: Optional[bytes] = None) -> bytes:
    r = subprocess.run(["git", "-C", vault, *args], capture_output=True, env=env,
                       input=input_bytes)
    if r.returncode != 0:
        raise RulingRefused(f"git {' '.join(args[:2])}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout


def head_text(vault: str) -> Tuple[str, str]:
    head = _git(vault, "rev-parse", "HEAD").decode().strip()
    return head, _git(vault, "show", f"{head}:{OPEN_ITEMS_GIT}").decode("utf-8")


def history_cells(vault: str, row: str, depth: int = HISTORY_DEPTH) -> Callable[[], List[str]]:
    def walk() -> List[str]:
        hs = _git(vault, "log", f"-n{depth}", "--format=%H", "--", OPEN_ITEMS_GIT).decode().split()
        out = []
        for h in hs:
            try:
                t = _git(vault, "show", f"{h}:{OPEN_ITEMS_GIT}").decode("utf-8")
                _, line = find_row(t, row)
                out.append(row_cells(line)[NEEDS_COL])
            except RulingRefused:
                continue
        return out
    return walk


# ----------------------------------------------------------------- (c) the proof
def queued_ids(repo: str, vault_text: str, queue_fn=None) -> set:
    """Row ids the sitting holds, read on `vault_text` in a throwaway vault."""
    if queue_fn is None:
        from adaptive_apex.alerts import rulings as RL
        queue_fn = RL.queue
    d = tempfile.mkdtemp(prefix="ruling_record_")
    try:
        p = os.path.join(d, OPEN_ITEMS_REL)
        os.makedirs(os.path.dirname(p))
        with open(p, "wb") as fh:
            fh.write(vault_text.encode("utf-8"))
        return {str(getattr(i, "id", "")) for i in queue_fn(repo, d)}
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ----------------------------------------------------------------- the plan
@dataclass
class Plan:
    addendum: int
    rows: List[str]
    quote: str
    cells: Dict[str, Tuple[str, str]] = field(default_factory=dict)   #: row -> (before, after) on the working copy
    head: str = ""
    head_after: str = ""
    wc_after: str = ""
    queued_after: set = field(default_factory=set)
    still_open: str = ""
    shared_index_note: str = ""
    wc_before: str = ""
    skip: frozenset = frozenset()

    @property
    def changed(self) -> List[str]:
        return [r for r, (a, b) in self.cells.items() if a != b]


def plan(repo: str, vault: str, addendum: int, rows: Sequence[str], *, on: str, by: str,
         still_open: str = "", queue_fn=None, wc_text: Optional[str] = None,
         ledger_text: Optional[str] = None, _skip=frozenset()) -> Plan:
    """Steps (a)-(c). Raises RulingRefused; writes nothing. `_skip` is for the gate's plants."""
    from adaptive_apex.alerts.rulings import OWED, RULED, ruling_cell
    from adaptive_apex.governance import register_shape as RS

    rows = [r.strip().upper() for r in rows if r.strip()]
    if not rows or any(not re.fullmatch(r"CL-\d+", r) for r in rows):
        raise RulingRefused(f"rows must be fault-log ids (CL-nnn): {rows}")
    if ledger_text is None:
        with open(os.path.join(repo, "MILESTONE_LEDGER.md"), encoding="utf-8") as fh:
            ledger_text = fh.read()
    block = addendum_block(ledger_text, addendum)
    if block is None:
        raise RulingRefused(f"addendum {addendum} is not in the ledger on disk")
    quote = verbatim_quote(block)
    if not quote:
        raise RulingRefused(f"addendum {addendum} quotes no ruling verbatim (*\"...\"*)")
    if "rulings_check" not in _skip:
        for r in rows:
            if not ledger_rules(ledger_text, r, addendum=addendum, allow_partial=bool(still_open)):
                raise RulingRefused(f"addendum {addendum}'s RULINGS line does not rule {r} "
                                    f"(segments: {ruled_segments(block) or 'none'})")
    head, htext = head_text(vault)
    if wc_text is None:
        with open(os.path.join(vault, OPEN_ITEMS_REL), "rb") as fh:
            wc_text = fh.read().decode("utf-8")
    for label, t in (("HEAD", htext), ("working copy", wc_text)):
        rep = RS.diagnose(t)
        if rep.verdict != RS.SOUND:
            raise RulingRefused(f"the register at {label} is {rep.verdict}: {rep.cause}")
    # the note is dated by the RULING (its RULINGS segment), never by the day it is recorded
    dated = on
    for seg in ruled_segments(block):
        m = re.search(r"\b(?:ruled|ratified)\s+by\s+Hussain\s+(?:in session\s+)?(\d{4}-\d{2}-\d{2})", seg, re.I)
        if m:
            dated = m.group(1)
            break
    on = dated
    p = Plan(addendum=int(addendum), rows=rows, quote=quote, head=head, still_open=still_open)
    wl, hl = wc_text.split("\n"), htext.split("\n")
    for r in rows:
        wi, wline = find_row(wc_text, r)
        hi, hline = find_row(htext, r)
        before = row_cells(wline)[NEEDS_COL]
        if "keep_lead" in _skip:
            after = before if _cited(before, addendum) else before + (
                f' *Dated note {on} (Hussain, via {by}):* RULED (ledger addendum {int(addendum)}): '
                f'"{_short(quote)}".')
        else:
            after = build_cell(before, addendum=addendum, quote=quote, on=on, by=by,
                               still_open=still_open, history=history_cells(vault, r))
        p.cells[r] = (before, after)
        wl[wi] = set_cell(wline, after)
        hl[hi] = set_cell(hline, after)
        cls, clause = ruling_cell(after)
        want = OWED if still_open else RULED
        if cls != want and "requeue_check" not in _skip:
            raise RulingRefused(f"{r}: the cell would read {cls}, not {want}: {clause}")
        if not still_open and not re.search(rf"\baddendum\s+{int(addendum)}\b", clause) \
                and "requeue_check" not in _skip:
            raise RulingRefused(f"{r}: the clause the sitting reads does not carry addendum {addendum}")
    if "whole_file" in _skip:                    # the plant: a split-and-rejoin rewrite of every row
        wl = [" | ".join(c.strip() for c in l.split("|")) if l.startswith("| **CL-") else l for l in wl]
        hl = [" | ".join(c.strip() for c in l.split("|")) if l.startswith("| **CL-") else l for l in hl]
    p.wc_before, p.skip = wc_text, frozenset(_skip)
    p.wc_after, p.head_after = "\n".join(wl), "\n".join(hl)
    for label, t in (("HEAD-plus-mine", p.head_after), ("working copy", p.wc_after)):
        rep = RS.diagnose(t)
        if rep.verdict != RS.SOUND:
            raise RulingRefused(f"the {label} after the edit would be {rep.verdict}: {rep.cause}")
    if "whole_file" not in _skip:
        _prove_only_rows(wc_text, p.wc_after, rows)
        _prove_only_rows(htext, p.head_after, rows)
    p.queued_after = queued_ids(repo, p.wc_after, queue_fn)
    if "requeue_check" not in _skip:
        for r in rows:
            held = r in p.queued_after
            if held and not still_open:
                raise RulingRefused(f"{r} would STILL be in the sitting's queue after the write")
            if still_open and not held:
                raise RulingRefused(f"{r} would LEAVE the queue though '{still_open}' says part is open")
    return p


def _prove_only_rows(before: str, after: str, rows: Sequence[str]) -> None:
    a, b = before.split("\n"), after.split("\n")
    if len(a) != len(b):
        raise RulingRefused("the line count changed")
    allowed = {f"| **{r}** |" for r in rows}
    for x, y in zip(a, b):
        if x != y and not any(x.startswith(p) for p in allowed):
            raise RulingRefused(f"a line other than the named rows would change: {x[:80]}")
        if x != y:
            cx, cy = row_cells(x), row_cells(y)
            if [c for i, c in enumerate(cx) if i != NEEDS_COL] != [c for i, c in enumerate(cy) if i != NEEDS_COL]:
                raise RulingRefused(f"a cell other than Needs-a-ruling would change: {x[:80]}")


# ----------------------------------------------------------------- (d) the write
def write_working_copy(vault: str, p: Plan) -> None:
    """The named cells onto the working copy AS IT IS NOW (a peer may have written
    since the plan), built whole before the open, replaced durably."""
    from adaptive_apex.runtime.durable_replace import replace
    path = os.path.join(vault, OPEN_ITEMS_REL)
    with open(path, "rb") as fh:
        now = fh.read().decode("utf-8")
    if now == p.wc_before:
        built = p.wc_after                      # nothing moved since the plan: the planned bytes
    else:                                       # a peer wrote since: the named cells onto THEIR bytes
        lines = now.split("\n")
        for r in p.rows:
            i, line = find_row(now, r)
            lines[i] = set_cell(line, p.cells[r][1])
        built = "\n".join(lines)
    if built == now:
        return
    if "whole_file" not in p.skip:
        _prove_only_rows(now, built, p.rows)
    from adaptive_apex.governance import register_shape as RS
    rep = RS.diagnose(built)
    if rep.verdict != RS.SOUND:
        raise RulingRefused(f"the working copy after the edit would be {rep.verdict}: {rep.cause}")
    tmp = path + ".ruling_record.tmp"
    with open(tmp, "wb") as fh:
        fh.write(built.encode("utf-8"))
    replace(tmp, path)


def commit(vault: str, p: Plan, *, message: str, author_env: Optional[dict] = None) -> str:
    """The working copy first, then the HEAD-plus-mine blob through a private index read
    from HEAD; the ref moves by compare-and-swap, so a moved HEAD refuses."""
    write_working_copy(vault, p)
    head_now = _git(vault, "rev-parse", "HEAD").decode().strip()
    if head_now != p.head:
        raise RulingRefused(f"vault HEAD moved ({p.head[:8]} -> {head_now[:8]}): re-plan")
    branch = _git(vault, "symbolic-ref", "-q", "HEAD").decode().strip()
    mode = _git(vault, "ls-tree", p.head, OPEN_ITEMS_GIT).decode().split()[0]
    old_blob = _git(vault, "rev-parse", f"{p.head}:{OPEN_ITEMS_GIT}").decode().strip()
    fd, idx = tempfile.mkstemp(prefix="ruling_record_idx_")
    os.close(fd); os.unlink(idx)
    env = dict(os.environ, **(author_env or {}))
    env["GIT_INDEX_FILE"] = idx
    try:
        _git(vault, "read-tree", p.head, env=env)
        blob = _git(vault, "hash-object", "-w", "--stdin", env=env,
                    input_bytes=p.head_after.encode("utf-8")).decode().strip()
        _git(vault, "update-index", "--cacheinfo", f"{mode},{blob},{OPEN_ITEMS_GIT}", env=env)
        tree = _git(vault, "write-tree", env=env).decode().strip()
        new = _git(vault, "commit-tree", tree, "-p", p.head, env=env,
                   input_bytes=message.encode("utf-8")).decode().strip()
        _git(vault, "update-ref", branch, new, p.head)
    finally:
        if os.path.exists(idx):
            os.unlink(idx)
    # the shared index: a stale entry would revert these rows on the next plain commit
    staged = _git(vault, "ls-files", "-s", "--", OPEN_ITEMS_GIT).decode().split()
    p.shared_index_note = ""
    if staged and staged[1] == old_blob:
        _git(vault, "update-index", "--cacheinfo", f"{mode},{blob},{OPEN_ITEMS_GIT}")
    elif staged:
        p.shared_index_note = ("the shared index holds a STAGED version of the register that is "
                               "neither HEAD nor this commit; a plain commit from it would revert "
                               "these rows — left untouched, said here")
    return new


# ----------------------------------------------------------------- (e) hand it on
@dataclass
class Assignment:
    state: str                 #: ADDED | HANDED | UNASSIGNED
    cluster: str
    session: str = ""
    note: str = ""


def cluster_of(row: str) -> str:
    """The fold_clusters cluster whose rows hold this id."""
    import importlib.util
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import sys
    fc = sys.modules.get("_fold_clusters_rr")
    if fc is None:
        spec = importlib.util.spec_from_file_location("_fold_clusters_rr", os.path.join(here, "tools", "fold_clusters.py"))
        fc = importlib.util.module_from_spec(spec)
        sys.modules["_fold_clusters_rr"] = fc           # its dataclasses resolve through sys.modules
        spec.loader.exec_module(fc)
    num = row.upper().replace("CL-", "")
    hits = [c.key for c in fc.CLUSTERS if num in c.rows]
    if len(hits) != 1:
        raise RulingRefused(f"{row} is in {len(hits)} clusters ({hits}); expected exactly one")
    return hits[0]


def assign(row: str, *, addendum: int, by: str, on: str, session: Optional[str],
           root=None, cluster: Optional[str] = None) -> Assignment:
    from adaptive_apex.governance import assignments as A
    cluster = cluster or cluster_of(row)
    ruled = getattr(A, "ruled", None)
    if callable(ruled):
        ruled(cluster, row, addendum=int(addendum), by=by, on=on, root=root)
    if not session:
        return Assignment("UNASSIGNED", cluster, note="no session named: the nightly flags it")
    owner = A.open_owner(cluster, root)
    if owner == session:
        A.add_row(cluster, row, by=by, on=on, root=root)
        return Assignment("ADDED", cluster, session)
    if owner is not None:
        raise RulingRefused(f"{cluster} is OPEN to {owner}; the row inherits that owner — "
                            f"close it first to hand it to {session}")
    A.hand(cluster, session, by=by, on=on, rows=[row], root=root,
           why=f"ruled, ledger addendum {int(addendum)}")
    return Assignment("HANDED", cluster, session)
