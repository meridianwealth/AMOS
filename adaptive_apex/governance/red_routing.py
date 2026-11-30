"""Who owns a standing promotion red, and what kind of red it is (F74 / CL-958).

THE GAP (R3), named before the build. A failed promotion records its failing nodes and, under ARCH-06 §28.D, the
CHANGED MODULES each one reaches (`promotion.attribute`). It never names a row. On the record (seq 15 to 23,
2026-11-21 to 2026-11-29), each node reached 42 to 137 changed modules, so §28.D's key could not pick one owner.
56 reds stood red across seq 15, 16 and 17, and 27 of them had no owner by any key. Each stood until a human read the
log by hand (CL-855, CL-956, CL-957, CL-958 itself). `research/R-CL958-promotion-reds-owners.md`.

WHAT THIS DOES. For each failing node of a promotion record it reads:

  OWNER, the first DECLARED key that holds, in this order:
    CARRIED   the node is in the record's carried set, with its fault id (28.B);
    ACCEPTED  the gate has an accepted-red entry with its ruling (CL-474);
    DECLARED  an OPEN fault row names the node's exact path in its `Where` or `Fault` cell;
    OWN ROW   a fault id the gate's own FILE NAME carries (`mc_cl594_cl605_...` names CL-594 and CL-605), or that its
              docstring's FIRST line carries, is an OPEN row;
    UNOWNED   none of these.
  Declared keys only. A name stem matched in prose is never an owner: measured on the register, a stem match missed
  three gates that CL-956 names by suffix and found one only through the row that reported it. Every practitioner
  source read keys on a declared owner first (Meta, Atlassian, Microsoft; the note's Research section).

  KIND, read from the run's own record, fail-closed:
    TIMEOUT   no exit within its budget;
    REFUSED   exit 2 with a REFUSED line: the gate declined to run, so there is no verdict on code;
    BLOB_PIN  the tail says its blob pins moved: the gate pins module bytes and reds whenever they change;
    CRASH     a Python traceback in the tail: the gate's own harness broke;
    RED       anything else, including a pre-registered step-4 result that reads RED as its scored outcome. That
              distinction is not readable from words (Q1 in the note asks for a declared one), so it is not guessed.

  AGE: how many consecutive failed attempts, newest first, carried the node as a new failure. An owned red that ages
  is itself a finding: 14 of 15 owned reds persisted six nights on the record.

WHAT IT DOES NOT DO. It changes no verdict, excuses nothing and carries nothing. It never runs a gate. PURE: the
caller hands in the open rows (`open_rows_from_index`) and the gate sources.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

GATE_PREFIX = "gate:"
CARRIED, ACCEPTED, DECLARED, OWN_ROW, UNOWNED = "CARRIED", "ACCEPTED", "DECLARED", "OWN ROW", "UNOWNED"
TIMEOUT, REFUSED, BLOB_PIN, CRASH, RED = "TIMEOUT", "REFUSED", "BLOB_PIN", "CRASH", "RED"
#: The register cells a row DECLARES its subject in (the fault log's header, `id_registry` site open-items.md).
DECLARING_CELLS = ("Where", "Fault")

_CL = re.compile(r"\bCL-(\d+)\b")
_FILE_IDS = re.compile(r"(?:^|_)cl(\d+)(?=_|$)")
_BLOB = re.compile(r"blob pins?\b", re.I)
_TRACEBACK = "Traceback (most recent call last)"


@dataclass(frozen=True)
class Route:
    node: str
    owner: str          # CL-n, R-x, or "" when UNOWNED
    key: str            # CARRIED, ACCEPTED, DECLARED, OWN ROW or UNOWNED
    kind: str           # TIMEOUT, REFUSED, BLOB_PIN, CRASH or RED
    age: int            # consecutive failed attempts carrying it, this one included

    def line(self) -> str:
        who = f"{self.owner} ({self.key})" if self.owner else UNOWNED
        return f"{self.node} [{self.kind}, {self.age} night(s)] -> {who}"


def node_path(node: str) -> str:
    """`gate:scripts/x.py` -> `scripts/x.py`; `tests/t.py::name` -> `tests/t.py`."""
    p = node[len(GATE_PREFIX):] if node.startswith(GATE_PREFIX) else node
    return p.split("::", 1)[0]


def kind_of(run: Optional[Mapping]) -> str:
    """The kind of red, from the run's own verdict, exit code and tail. No run on record reads RED."""
    if not run:
        return RED
    verdict = str(run.get("verdict") or "")
    tail = str(run.get("tail") or "")
    if verdict == "TIMEOUT" or run.get("rc", 0) is None and "TIMEOUT" in tail:
        return TIMEOUT
    if run.get("rc") == 2 and "REFUSED" in tail:
        return REFUSED
    if _BLOB.search(tail):
        return BLOB_PIN
    if _TRACEBACK in tail:
        return CRASH
    return RED


def own_ids(path: str, source: str = "") -> List[str]:
    """The fault ids a gate names AS ITS OWN: those in its file name, then those on its docstring's first line."""
    stem = path.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    ids = [f"CL-{n}" for n in _FILE_IDS.findall(stem)]
    first = ""
    for ln in source.splitlines():
        s = ln.strip().lstrip("rRbBuU").strip('"\'').strip()
        if s:
            first = s
            break
    for n in _CL.findall(first):
        if f"CL-{n}" not in ids:
            ids.append(f"CL-{n}")
    return ids


def declared_by(path: str, open_rows: Mapping[str, str]) -> List[str]:
    """The OPEN rows whose declaring cells name `path` as an exact token (never a stem, never a substring)."""
    # a full stop ending a sentence ends the path; one followed by a word character (`.py.bak`) does not
    pat = re.compile(r"(?<![\w/.-])" + re.escape(path) + r"(?![\w/-]|\.\w)")
    return sorted((r for r, text in open_rows.items() if pat.search(text)), key=lambda r: int(r[3:]))


def age_of(node: str, failed_attempts: Sequence[Iterable[str]]) -> int:
    """Consecutive attempts, NEWEST FIRST, whose new failures hold `node`."""
    n = 0
    for nf in failed_attempts:
        if node not in set(nf):
            break
        n += 1
    return n


def route(failing: Iterable[str], record: Mapping, *, open_rows: Mapping[str, str],
          source_of: Callable[[str], str] = lambda p: "",
          failed_attempts: Sequence[Iterable[str]] = ()) -> List[Route]:
    """One Route per failing node, in the order given.

    `record` is a promotion's gate record (`carried`, `mc.accepted_entries`, `mc.runs`); `open_rows` is
    {"CL-n": the row's declaring cells, joined} for OPEN rows only; `source_of(path)` returns a gate's source text;
    `failed_attempts` is each failed attempt's new failures, newest first (this one included)."""
    carried = {c.get("node"): c.get("fault") for c in (record.get("carried") or [])}
    mc = record.get("mc") or {}
    accepted = dict(mc.get("accepted_entries") or {})
    for a in mc.get("accepted") or []:
        accepted.setdefault(a.get("gate"), a.get("ruling"))
    runs = mc.get("runs") or {}
    out = []
    for node in failing:
        path = node_path(node)
        is_gate = node.startswith(GATE_PREFIX)
        owner, key = "", UNOWNED
        if node in carried:
            owner, key = str(carried[node]), CARRIED
        elif is_gate and path in accepted:
            owner, key = str(accepted[path]), ACCEPTED
        else:
            rows = declared_by(path, open_rows)
            if rows:
                owner, key = ", ".join(rows), DECLARED
            else:
                mine = [r for r in own_ids(path, source_of(path) if is_gate else "") if r in open_rows]
                if mine:
                    owner, key = ", ".join(mine), OWN_ROW
        kind = kind_of(runs.get(path)) if is_gate else RED
        out.append(Route(node, owner, key, kind, max(1, age_of(node, failed_attempts))))
    return out


_STRUCK_SPAN = re.compile(r"~~.*?~~", re.S)


def row_reads_open(issuance) -> bool:
    """A row's Status cell, struck text removed, reads OPEN; a row whose Status cannot be read reads OPEN.

    The same reading as `tools/fold_clusters.py` `status_reads_open` (CL-770), carried here so the nightly does not
    import a tool; `tests/test_cl958_red_routing.py` pins the two as agreeing."""
    try:
        cell = issuance.cell("Status")
    except Exception:                                   # noqa: BLE001 - unreadable is not proven finished
        return True
    return _STRUCK_SPAN.sub("", cell or "").strip().lstrip("*_ ").upper().startswith("OPEN")


def open_rows_from_index(index, is_open: Callable = row_reads_open) -> Dict[str, str]:
    """{"CL-n": its declaring cells joined} for every CL row of the fault log that `is_open` reads OPEN."""
    rows: Dict[str, str] = {}
    for i in index.issuances:
        if i.prefix != "CL" or not is_open(i):
            continue
        parts = []
        for col in DECLARING_CELLS:
            try:
                parts.append(i.cell(col) or "")
            except Exception:                           # noqa: BLE001 - a row of unknown shape declares nothing
                parts = []
                break
        if parts:
            rows[f"CL-{i.local}"] = rows.get(f"CL-{i.local}", "") + " | " + " | ".join(parts)
    return rows


def summary(routes: Sequence[Route], shown: int = 8) -> Tuple[str, List[str]]:
    """(one line for the receipt, one finding per UNOWNED node)."""
    unowned = [r for r in routes if not r.owner]
    owned = [r for r in routes if r.owner]
    kinds: Dict[str, int] = {}
    for r in routes:
        kinds[r.kind] = kinds.get(r.kind, 0) + 1
    oldest = max(owned, key=lambda r: r.age, default=None)
    head = (f"ROUTED (CL-958): {len(owned)} owned, {len(unowned)} UNOWNED of {len(routes)}; kinds "
            + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items()))
            + (f"; oldest owned {oldest.line()}" if oldest else ""))
    findings = [f"UNOWNED red: {r.node} [{r.kind}, {r.age} night(s)]: no carried, accepted, declaring or own OPEN "
                "row (log it through tools/log_fault.py, or name its path in an OPEN row's Where cell)"
                for r in unowned[:shown]]
    if len(unowned) > shown:
        findings.append(f"UNOWNED red: {len(unowned) - shown} more not shown")
    return head, findings


def as_dicts(routes: Sequence[Route]) -> List[dict]:
    return [asdict(r) for r in routes]
