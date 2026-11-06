"""The rule programme: which rules are designed for which horizon and market, and what is owed (F142 / CL-577).

**THE GAP (R3).** CL-577, RULED by Hussain (ledger addendum 1091, R-CL577-1): rule settings and which rule
enters a family are engineering's, through the method, and *"there have to be multiple rules"*. Today nothing
says which (bar size, market) holds how many rules DESIGNED for it, as against older rules merely run there;
candidates were argued away in a note and that note is the only memory of why; and nothing tells a building
session what to pick up next. In the absence of all that, the estate held one designed rule on daily equities,
one on 15m, and none on 1h, 4h, 8h, crypto or FX swing, and no reader said so.

**WHAT IT IS.** `config/rule_programme.yaml` is the one register: every candidate with its state and evidence,
every closed cell with what reopens it. `coverage` derives the (interval, market) table from that register and
from who is actually hunted; `owed` turns the table into the work a building session can start;
`duplicates_refused` stops a refused structure coming back unchanged, which is how Double 7s returned in the
2026-11-06 note as "index short-lag reversal" and had to be argued down a second time.

**WHAT IT DOES THAT THE ROW'S CHECK DOES NOT REQUIRE.** A closed cell carries the fact that reopens it, so a
new permission or a measured spread turns into owed work with no one remembering. A refusal must name what
would change it, so it can be revisited on new grounds and never on none.

**WHAT IT NEVER DOES.** It admits nothing by itself. The families a loop may run are still
`config/family_admissions.yaml`, `config/theme_variants.yaml` and `family_scope`; `wiring_gaps` reads them and
names what is missing. No bar here gates a strategy.

"DESIGNED" IS DECLARED, NOT INFERRED. A rule counts for a cell only where its candidate entry names that cell,
because the coverage note measured that older families trade at day length on hourly bars by accident of their
bar-count settings, and that is not the same as a rule built for the horizon.

R1. `target_designed_per_cell` is read from the file; its basis is written there. DETERMINISM: file reads and
pure folds. No clock: every date arrives in the file or as a parameter.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

REGISTER = os.path.join("config", "rule_programme.yaml")
INTERVALS = ("15m", "1h", "4h", "8h", "1d")
MARKETS = ("equity", "crypto", "fx")
#: A candidate's life. ADMITTED and REFUSED are settled; OPEN and BLOCKED are the work.
OPEN, BLOCKED, ADMITTED, REFUSED = "OPEN", "BLOCKED", "ADMITTED", "REFUSED"
STATES = (OPEN, BLOCKED, ADMITTED, REFUSED)


class ProgrammeMisuse(Exception):
    """A register entry the programme cannot honestly read."""


@dataclass(frozen=True)
class Candidate:
    id: str
    structure: str
    state: str
    dated: str
    markets: Tuple[str, ...]
    intervals: Tuple[str, ...]
    family: str = ""
    theme: str = ""
    reason: str = ""
    evidence: str = ""
    reopen_when: str = ""
    blocked_on: str = ""


@dataclass(frozen=True)
class ClosedCell:
    market: str
    intervals: Tuple[str, ...]
    reason: str
    reopen_when: str
    dated: str


@dataclass(frozen=True)
class Programme:
    version: str
    ruling: str
    target: int
    target_basis: str
    candidates: Tuple[Candidate, ...]
    closed: Tuple[ClosedCell, ...]

    def by_id(self) -> Dict[str, Candidate]:
        return {c.id: c for c in self.candidates}


def _strs(raw, name, owner) -> Tuple[str, ...]:
    if isinstance(raw, str):
        raw = [raw]
    if not raw:
        raise ProgrammeMisuse(f"{owner}: {name} is empty")
    return tuple(str(x) for x in raw)


def _date(value, owner) -> str:
    text = str(value or "")
    if len(text) != 10 or text[4] != "-" or text[7] != "-":
        raise ProgrammeMisuse(f"{owner}: {text!r} is not a date")
    return text


def _candidate(raw: Mapping) -> Candidate:
    cid = str(raw.get("id") or "").strip()
    if not cid:
        raise ProgrammeMisuse(f"a candidate with no id: {raw!r}")
    structure = str(raw.get("structure") or "").strip()
    state = str(raw.get("state") or "")
    if state not in STATES:
        raise ProgrammeMisuse(f"{cid}: state {state!r} is not one of {STATES}")
    if not structure:
        raise ProgrammeMisuse(f"{cid}: no structure, so a re-proposal could not be recognised")
    c = Candidate(
        id=cid, structure=structure, state=state, dated=_date(raw.get("dated"), cid),
        markets=_strs(raw.get("markets"), "markets", cid),
        intervals=_strs(raw.get("intervals"), "intervals", cid),
        family=str(raw.get("family") or ""), theme=str(raw.get("theme") or ""),
        reason=str(raw.get("reason") or ""), evidence=str(raw.get("evidence") or ""),
        reopen_when=str(raw.get("reopen_when") or ""), blocked_on=str(raw.get("blocked_on") or ""))
    for m in c.markets:
        if m not in MARKETS:
            raise ProgrammeMisuse(f"{cid}: market {m!r} is not one of {MARKETS}")
    for iv in c.intervals:
        if iv not in INTERVALS:
            raise ProgrammeMisuse(f"{cid}: interval {iv!r} is not one of {INTERVALS}")
    if state == REFUSED and not (c.reason and c.evidence and c.reopen_when):
        raise ProgrammeMisuse(f"{cid}: a refusal carries its reason, its evidence and what would reopen it")
    if state == ADMITTED and not (c.family and c.evidence):
        raise ProgrammeMisuse(f"{cid}: an admission names its family and its evidence")
    if state == BLOCKED and not c.blocked_on:
        raise ProgrammeMisuse(f"{cid}: BLOCKED on nothing named")
    return c


def programme_from(doc: Mapping) -> Programme:
    """Validate the register. Refuses, never repairs."""
    target = doc.get("target_designed_per_cell")
    if not isinstance(target, int) or target < 1:
        raise ProgrammeMisuse(f"target_designed_per_cell {target!r} is not a positive whole number")
    if not str(doc.get("target_basis") or "").strip():
        raise ProgrammeMisuse("the target carries no basis (R1)")
    cands = tuple(_candidate(r) for r in doc.get("candidates") or ())
    seen, shapes = set(), {}
    for c in cands:
        if c.id in seen:
            raise ProgrammeMisuse(f"{c.id} is listed twice")
        seen.add(c.id)
        shapes.setdefault(c.structure, []).append(c)
    for structure, rows in shapes.items():
        refused = [r for r in rows if r.state == REFUSED]
        live = [r for r in rows if r.state != REFUSED]
        for r in live:
            scope = set(r.markets) & {m for x in refused for m in x.markets}
            ivs = set(r.intervals) & {i for x in refused for i in x.intervals}
            if scope and ivs:
                raise ProgrammeMisuse(
                    f"{r.id} re-proposes {structure!r} on {sorted(scope)} {sorted(ivs)}, refused as "
                    f"{[x.id for x in refused]}; change the refusal's own entry, on its reopen_when, or "
                    "name a different structure")
    closed = []
    for raw in doc.get("closed_cells") or ():
        owner = f"closed cell {raw.get('market')}"
        if raw.get("market") not in MARKETS:
            raise ProgrammeMisuse(f"{owner}: not a market")
        if not raw.get("reason") or not raw.get("reopen_when"):
            raise ProgrammeMisuse(f"{owner}: a closed cell carries its reason and what reopens it")
        closed.append(ClosedCell(market=raw["market"], intervals=_strs(raw.get("intervals"), "intervals", owner),
                                 reason=str(raw["reason"]), reopen_when=str(raw["reopen_when"]),
                                 dated=_date(raw.get("dated"), owner)))
    return Programme(version=str(doc.get("version") or ""), ruling=str(doc.get("ruling") or ""),
                     target=target, target_basis=str(doc["target_basis"]), candidates=cands,
                     closed=tuple(closed))


def load(root: str = ".") -> Programme:
    import yaml
    with open(os.path.join(root, REGISTER), encoding="utf-8") as fh:
        return programme_from(yaml.safe_load(fh) or {})


# --------------------------------------------------------------------------------- the coverage
FULL, THIN, EMPTY, CLOSED = "FULL", "THIN", "EMPTY", "CLOSED"


@dataclass(frozen=True)
class Cell:
    interval: str
    market: str
    state: str
    designed: Tuple[str, ...]
    open_candidates: Tuple[str, ...]
    blocked_candidates: Tuple[str, ...]
    refused: Tuple[str, ...]
    closed_reason: str = ""
    reopen_when: str = ""

    def as_dict(self) -> dict:
        return {"interval": self.interval, "market": self.market, "state": self.state,
                "designed": list(self.designed), "open": list(self.open_candidates),
                "blocked": list(self.blocked_candidates), "refused": list(self.refused),
                "closed_reason": self.closed_reason, "reopen_when": self.reopen_when}


def _closed_for(prog: Programme, interval: str, market: str) -> Optional[ClosedCell]:
    for c in prog.closed:
        if c.market == market and interval in c.intervals:
            return c
    return None


def coverage(prog: Programme) -> Tuple[Cell, ...]:
    """One row per (interval, market). A cell is CLOSED only by a dated entry naming what reopens it; a closed
    cell holding an admitted rule still reads what it holds."""
    out = []
    for iv in INTERVALS:
        for m in MARKETS:
            here = [c for c in prog.candidates if iv in c.intervals and m in c.markets]
            designed = tuple(sorted(c.family or c.id for c in here if c.state == ADMITTED))
            closed = _closed_for(prog, iv, m)
            if len(designed) >= prog.target:
                state = FULL
            elif closed is not None:
                state = CLOSED
            else:
                state = THIN if designed else EMPTY
            out.append(Cell(interval=iv, market=m, state=state, designed=designed,
                            open_candidates=tuple(sorted(c.id for c in here if c.state == OPEN)),
                            blocked_candidates=tuple(sorted(c.id for c in here if c.state == BLOCKED)),
                            refused=tuple(sorted(c.id for c in here if c.state == REFUSED)),
                            closed_reason=closed.reason if closed else "",
                            reopen_when=closed.reopen_when if closed else ""))
    return tuple(out)


@dataclass(frozen=True)
class Owed:
    act: str            # BENCH: measure a named candidate; RESEARCH: name candidates for an empty cell
    interval: str
    market: str
    detail: str


def owed(prog: Programme) -> Tuple[Owed, ...]:
    """What a building session can start. A short cell with an OPEN candidate owes the bench; a short cell with
    none owes research, and it says so rather than reading as finished. A closed cell owes nothing until the fact
    named in its `reopen_when` is true, and a person or the nightly reads that, not this."""
    out = []
    for cell in coverage(prog):
        if cell.state not in (THIN, EMPTY):
            continue
        short = prog.target - len(cell.designed)
        if cell.open_candidates:
            out.append(Owed("BENCH", cell.interval, cell.market,
                            f"short by {short}; bench {', '.join(cell.open_candidates)}"))
        else:
            tried = f"; refused so far: {', '.join(cell.refused)}" if cell.refused else ""
            held = (f"; blocked: {', '.join(cell.blocked_candidates)}"
                    if cell.blocked_candidates else "")
            out.append(Owed("RESEARCH", cell.interval, cell.market,
                            f"short by {short}; no open candidate{held}{tried}"))
    return tuple(out)


def summary_line(prog: Programme) -> str:
    """The nightly's one line: the table's counts in words, never a score."""
    cells = coverage(prog)
    word = {s: [c for c in cells if c.state == s] for s in (FULL, THIN, EMPTY, CLOSED)}
    work = owed(prog)
    bench = sum(1 for o in work if o.act == "BENCH")
    research = sum(1 for o in work if o.act == "RESEARCH")
    return (f"{len(word[FULL])} cells at the target of {prog.target}, {len(word[THIN])} thin, "
            f"{len(word[EMPTY])} empty, {len(word[CLOSED])} closed with a reason; owed: {bench} bench, "
            f"{research} research")


# -------------------------------------------------------------------------------- the wiring read
def wiring_gaps(family: str, root: str = ".") -> List[str]:
    """Every owner an admitted family must appear in, and which it is missing from. Rule entry is one decision
    spread over several tables; the build order for it is this list, so nothing rests on memory."""
    from adaptive_apex.research import breadth_admission as ba
    from adaptive_apex.research import family_mechanism as fm
    from adaptive_apex.research import family_scope as fs
    from adaptive_apex.research import shape_family_map as sfm
    from adaptive_apex.research import theme_variants as tv
    import scripts.loop_background as lb
    import scripts.run_specifications as rs
    gaps = []
    if family not in rs.SINGLE:
        gaps.append("run_specifications.SINGLE (through rule_library)")
    if family not in rs.GRIDS:
        gaps.append("run_specifications.GRIDS (through rule_library)")
    if family not in [f for _e, f in lb.EFFECTS]:
        gaps.append("loop_background.EFFECTS")
    if family not in lb.KU_HYPS:
        gaps.append("loop_background.KU_HYPS")
    if family not in lb.TURNOVER:
        gaps.append("loop_background.TURNOVER")
    if family not in lb.E_FIELDS:
        gaps.append("loop_background.E_FIELDS")
    if family not in lb.FORM_BASIS:
        gaps.append("loop_background.FORM_BASIS")
    if family not in sfm.FAMILY_SHAPE:
        gaps.append("shape_family_map.FAMILY_SHAPE")
    if family not in sfm.FAMILY_THEME:
        gaps.append("shape_family_map.FAMILY_THEME")
    if family not in fm.FAMILY_MECHANISM:
        gaps.append("family_mechanism.FAMILY_MECHANISM")
    if family not in fs.F04_FAMILIES:
        gaps.append("family_scope (its scope, through a *_FAMILIES tuple)")
    if family not in ba.load_admissions(root):
        gaps.append("config/family_admissions.yaml")
    plan = tv.load(root)
    if not plan.allowed(family).allowed:
        gaps.append("config/theme_variants.yaml (a dated admission naming what it tests)")
    return gaps


__all__ = ["ADMITTED", "BLOCKED", "OPEN", "REFUSED", "Candidate", "Cell", "Owed", "Programme",
           "ProgrammeMisuse", "coverage", "load", "owed", "programme_from", "summary_line", "wiring_gaps"]
