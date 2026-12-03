r"""RULED, NOT APPLIED — the acts a recorded ruling owes, who owns each, and which are still undone (F273 / CL-1045).

THE GAP, NAMED BEFORE THE BUILD (R3; research/R-CL1045-ruled-not-applied.md).
A ruling's follow-up act has no owner once the ruling is recorded. `ruling_record.record` writes the register cell
and hands the ROW to a session; `alerts.rulings` lists rulings OWED and rulings that name no row
(`ruled_build_audit`). Nothing lists the ACTS a ruled option owes: the held switch it turns on, the literal it
sets, the build it names. So on 2026-12-03 four switches built PROVISIONAL and held for addendum 1542's twenty
ratifications still read their held value (accepted_reds.CLASS_RULING_ADDENDUM, release_gates.R_CL958_2_ADDENDUM,
t2_live_run.DECISION_PRICE_TIME, market_data.NON_US_ADJUSTED_DEFAULT), while every reader of the ledger and the
register read those rulings done, and closes were queued on three of the four rows' clusters.

WHAT THIS DOES.
  * `HELD_SWITCHES`: the declared registry. Each held switch names its file, its literal, the value it is held
    at, the value the ruling sets, the ruling id and the row, the test that pins the held value (retired with
    the act), and, where the ruling ratified a CONDITION rather than the flip, that condition in words.
  * `ruled_ids`: which ruling ids the ledger RULES or RATIFIES, read from the record's own two shapes: a
    `RULINGS:` segment that `ruling_record.is_ruled_segment` reads as ruled, and a numbered item of an addendum
    whose heading says RULED or RATIFIED by Hussain (addendum 1542's shape). An id the same addendum says is
    "not ruled" is dropped there.
  * `current_value`: the literal as the file holds it now, read by `ast` (never imported: a switch may sit in a
    script with side effects at import).
  * `census`: per declared switch, one state: APPLIED (the literal no longer reads its held value), UNAPPLIED
    (its ruling is on the ledger and the literal still reads held), ON_CONDITION (ruled, and the ruling waits
    on a named condition), HELD (no ruling yet: correct), MISSING (the literal is gone or moved: the
    registry is stale). Each carries the row's cluster and that cluster's hand (session, or none).
  * `undeclared`: the recall guard. A module-level UPPER literal held at None or False whose comment block
    cites a ruling id in a held form, and which is not declared, is listed: a new held switch cannot escape
    the census by not being written down.
  * `owed_by_rows`: the acts a ruling recorded on these rows owes, for `tools/record_ruling.py` to print at the
    moment it records, beside the session it hands the row to: ownership at record time.

WHAT IT DOES NOT DO. It flips nothing and refuses nothing: every state is a reading, and the act stays with the
row's owner (a live-path switch still reaches the standing loops only through an adopted release). It reads no
build or move that is not a literal: a ruled build has no single byte that says it is done, so those are listed
by the audit (the research note, section "Audit") and owned by their row's cluster, never inferred here.

DETERMINISM: no clock, no randomness; the ledger, the files and the board are passed in or read from `root`.
"""
from __future__ import annotations

import ast
import os
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.governance import ruling_record as RR

#: The value a switch is set to that is "the addendum that records its ruling" rather than a fixed literal.
ADDENDUM = "<the ruling's addendum>"


@dataclass(frozen=True)
class HeldSwitch:
    path: str                       #: repo-relative, forward slashes
    name: str                       #: the module-level literal
    held: object                    #: the value it is held at (None or False)
    ruled: object                   #: the value the ruling sets (True, a date, or ADDENDUM)
    ruling: str                     #: R-CLnnn-k
    row: str                        #: CL-nnn
    held_test: str = ""             #: the node that pins the held value; the act retires it
    condition: str = ""             #: non-empty: the ruling ratified THIS condition, not the flip
    act: str = ""                   #: what else the act carries, in words


#: THE REGISTRY (declared, grade D: each entry read from its file's own comment block on 2026-12-03).
HELD_SWITCHES: Tuple[HeldSwitch, ...] = (
    HeldSwitch("adaptive_apex/governance/accepted_reds.py", "CLASS_RULING_ADDENDUM", None, ADDENDUM,
               "R-CL958-1", "CL-958", act="class entries come into ACCEPTED"),
    HeldSwitch("adaptive_apex/governance/release_gates.py", "R_CL958_2_ADDENDUM", None, ADDENDUM,
               "R-CL958-2", "CL-958", act="move each gate into GATE_BUDGETS_S in its measured form"),
    HeldSwitch("scripts/t2_live_run.py", "DECISION_PRICE_TIME", False, True, "R-CL979-1", "CL-979",
               held_test="tests/test_cl979_price_from.py::test_the_live_act_is_held_until_the_ruling",
               act="reaches the live path only through an adopted release"),
    HeldSwitch("adaptive_apex/data_vendors/market_data.py", "NON_US_ADJUSTED_DEFAULT", False, True,
               "R-CL984-1", "CL-984",
               held_test="tests/test_cl984_c1_adjusted_default.py::test_the_live_act_is_held_until_the_ruling",
               act="(r2) re-check the three R-CL814-2 HOLDs on adjusted_close rides the same word"),
    HeldSwitch("scripts/run_specifications.py", "AUX_AVAILABILITY", False, True, "R-CL856-1", "CL-856",
               held_test="tests/test_cl856_aux_availability.py::test_the_live_act_is_held_until_the_ruling",
               condition="the switch is taken up again once the note's pre-registered run 2 reads (addendum 1554)"),
    HeldSwitch("adaptive_apex/governance/ask_readiness.py", "FEASIBILITY_FROM", None, "the day after the o4e build",
               "R-CL951-1", "CL-951"),
    HeldSwitch("adaptive_apex/health/forward_separation.py", "NIGHTLY_WRITES", False, True, "R-CL880-1", "CL-880"),
    HeldSwitch("adaptive_apex/health/disk_watch.py", "RESERVE_FLOOR", False, True, "R-CL742-1", "CL-742",
               act="adopting O4 is setting the five constants to REFINED"),
    HeldSwitch("adaptive_apex/research/forward_expectation.py", "WALK_FORWARD_READMITTED", False, True,
               "R-CL978-1", "CL-978", act="R-CL978-1 part 3: it changes the RULED estimator"),
)

#: Literals the recall guard reads as held but which are NOT held for a ruling, each with why (read by hand).
NOT_SWITCHES: Dict[Tuple[str, str], str] = {}

APPLIED, UNAPPLIED, ON_CONDITION, HELD, MISSING = "APPLIED", "UNAPPLIED", "ON_CONDITION", "HELD", "MISSING"
STATES = (UNAPPLIED, MISSING, ON_CONDITION, HELD, APPLIED)

RID = re.compile(r"\bR-(?:CL-?\d+|F\d+[a-z]?|[A-Z]{2,}\d*(?:-[A-Z0-9]+)*)-\d+\b")
_ADDENDUM_BLOCK = re.compile(r"(?ms)^## Addendum (\d+)\b.*?(?=^## Addendum \d+\b|\Z)")
_STRUCK = re.compile(r"~~.*?~~", re.S)
_HEAD_RULED = re.compile(r"\b(?:RATIFIED|RULED)\b[^\n]{0,80}\bby Hussain\b")
_ITEM = re.compile(r"(?m)^\s*\d+\.\s+(.*)$")
_NOT_RULED = re.compile(r"\bnot\s+ruled\b", re.I)
_SENT = re.compile(r"(?<=[.;])\s+")
_DATE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
#: A comment block that says the literal is HELD for a ruling, as the estate writes it (read on 2026-12-03 from
#: every literal the registry declares; "held at" a stage is not this, so `\bheld\b` alone is not used).
HELD_FORM = re.compile(r"\bHELD\b|(?i:\bheld (?:for|until|off)\b|\blive act\b|\bhis yes\b|"
                       r"until Hussain rules|Hussain's act|is set to (?:this|the) addendum|until the committed ledger)")
SCAN_ROOTS = ("adaptive_apex", "scripts", "tools")
COMMENT_LINES = 10


@dataclass(frozen=True)
class Ruled:
    ruling: str
    addendum: int
    day: str
    text: str


def ruled_ids(ledger_text: str, *, start: int = 500) -> Dict[str, Ruled]:
    """Each ruling id the ledger rules, at the NEWEST addendum that rules it (addenda `start` on)."""
    out: Dict[str, Ruled] = {}
    for m in _ADDENDUM_BLOCK.finditer(ledger_text):
        n = int(m.group(1))
        if n < start:
            continue
        block = _STRUCK.sub("", m.group(0))
        head = block.splitlines()[0]
        dates = _DATE.findall(head)
        excluded = set()
        for s in _SENT.split(block):
            if _NOT_RULED.search(s):
                excluded |= set(RID.findall(s))
        found: Dict[str, str] = {}
        for line in block.splitlines():
            if line.startswith("RULINGS"):
                for seg in RR.split_top(RR.rulings_body(line)):
                    if RR.is_ruled_segment(seg):
                        for rid in RID.findall(seg):
                            found.setdefault(rid, seg)
        if _HEAD_RULED.search(head):
            for item in _ITEM.findall(block):
                for rid in RID.findall(item[:200]):
                    found.setdefault(rid, item)
        for rid, text in found.items():
            if rid in excluded and not re.search(re.escape(rid) + r"[^;.]{0,120}\b(?:RATIFIED|RULED)\b", text):
                continue
            out[rid] = Ruled(rid, n, dates[-1] if dates else "", " ".join(text.split())[:300])
    return out


_MISSING = object()


def _module_literals(src: str) -> Dict[str, Tuple[int, object]]:
    out: Dict[str, Tuple[int, object]] = {}
    for node in ast.parse(src).body:
        tgt = val = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            tgt, val = node.targets[0].id, node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            tgt, val = node.target.id, node.value
        if tgt is None:
            continue
        try:
            out[tgt] = (node.lineno, ast.literal_eval(val))
        except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
            out[tgt] = (node.lineno, "<not a literal>")
    return out


def current_value(root: str, path: str, name: str) -> object:
    """The literal as the file holds it now, or `_MISSING` (file or name gone)."""
    try:
        src = open(os.path.join(root, path), encoding="utf-8").read()
        return _module_literals(src).get(name, (0, _MISSING))[1]
    except (OSError, SyntaxError, UnicodeDecodeError):
        return _MISSING


@dataclass
class Reading:
    switch: HeldSwitch
    state: str
    value: object
    addendum: Optional[int] = None
    day: str = ""
    cluster: str = ""
    owner: Optional[str] = None     #: the cluster's OPEN hand's session, or None
    close_queued: bool = False

    def line(self) -> str:
        s = self.switch
        val = "<missing>" if self.value is _MISSING else repr(self.value)
        where = f"{s.path}::{s.name}"
        ruled = f" ruled at addendum {self.addendum} ({self.day})" if self.addendum else ""
        owner = (f"; owner {self.cluster} / {self.owner}" if self.owner else
                 f"; owner {self.cluster or '?'} / NO OPEN HAND") + ("; CLOSE QUEUED" if self.close_queued else "")
        extra = f"; on condition: {s.condition}" if self.state == ON_CONDITION else ""
        act = ""
        if self.state == UNAPPLIED:
            act = f"; ACT OWED: set {s.name} = {s.ruled!r}" + (f", retire {s.held_test}" if s.held_test else "") + \
                  (f"; {s.act}" if s.act else "")
        return f"{self.state:<12} {where} = {val} [{s.ruling}, {s.row}]{ruled}{extra}{act}{owner}"


Owners = Callable[[str], Tuple[str, Optional[str], bool]]


def board_owners(root: Optional[str] = None) -> Owners:
    """row -> (cluster, open hand's session or None, a close queued for that cluster). Reads the board; a row in no
    single cluster reads ('', None, False)."""
    from adaptive_apex.governance import assignments as A
    state = A.load(root)
    try:
        jobs = A.close_jobs(root)
    except A.AssignmentRefused:
        jobs = {}
    queued = {j.cluster for j in jobs.values() if getattr(j, "state", "") in ("QUEUED", "RUNNING")}

    def owners(row: str) -> Tuple[str, Optional[str], bool]:
        try:
            cluster = RR.cluster_of(row)
        except Exception:                                   # noqa: BLE001 - an unplaced row has no owner
            return "", None, False
        return cluster, A.open_owner(cluster, state=state), cluster in queued
    return owners


def read_switch(s: HeldSwitch, *, root: str, ruled: Dict[str, Ruled],
                owners: Optional[Owners] = None) -> Reading:
    value = current_value(root, s.path, s.name)
    r = ruled.get(s.ruling)
    if value is _MISSING:
        state = MISSING
    elif value != s.held or type(value) is not type(s.held):
        state = APPLIED
    elif r is None:
        state = HELD
    elif s.condition:
        state = ON_CONDITION
    else:
        state = UNAPPLIED
    out = Reading(s, state, value, r.addendum if r else None, r.day if r else "")
    if owners is not None:
        out.cluster, out.owner, out.close_queued = owners(s.row)
    return out


def census(root: str, ledger_text: str, *, switches: Sequence[HeldSwitch] = HELD_SWITCHES,
           owners: Optional[Owners] = None) -> List[Reading]:
    ruled = ruled_ids(ledger_text)
    rows = [read_switch(s, root=root, ruled=ruled, owners=owners) for s in switches]
    return sorted(rows, key=lambda x: (STATES.index(x.state), x.switch.path, x.switch.name))


def undeclared(root: str, *, switches: Sequence[HeldSwitch] = HELD_SWITCHES,
               not_switches: Optional[Dict[Tuple[str, str], str]] = None,
               roots: Iterable[str] = SCAN_ROOTS) -> List[dict]:
    """Module-level UPPER literals held at None/False whose comment block cites a ruling id in a held form and
    that neither the registry nor `NOT_SWITCHES` names."""
    known = {(s.path, s.name) for s in switches} | set((not_switches if not_switches is not None else NOT_SWITCHES))
    out = []
    for r in roots:
        for dp, dn, fn in os.walk(os.path.join(root, r)):
            dn[:] = sorted(d for d in dn if d != "__pycache__")
            for f in sorted(fn):
                if not f.endswith(".py"):
                    continue
                p = os.path.join(dp, f)
                rel = os.path.relpath(p, root).replace("\\", "/")
                try:
                    src = open(p, encoding="utf-8").read()
                    lits = _module_literals(src)
                except (OSError, SyntaxError, UnicodeDecodeError, ValueError):
                    continue
                lines = src.splitlines()
                for name, (lineno, value) in lits.items():
                    if not name.lstrip("_").isupper() or not (value is None or value is False):
                        continue
                    if (rel, name) in known:
                        continue
                    block = "\n".join(lines[max(0, lineno - 1 - COMMENT_LINES):lineno - 1])
                    ids = sorted(set(RID.findall(block)))
                    if ids and HELD_FORM.search(block):
                        out.append({"path": rel, "line": lineno, "name": name, "value": value, "ids": ids})
    return out


def owed_by_rows(rows: Iterable[str], root: str, ledger_text: str, *,
                 switches: Sequence[HeldSwitch] = HELD_SWITCHES,
                 owners: Optional[Owners] = None) -> List[Reading]:
    """The declared switches on these rows, read now: what `record_ruling` prints at the moment it records."""
    want = {r.upper() for r in rows}
    return census(root, ledger_text, switches=[s for s in switches if s.row.upper() in want], owners=owners)
