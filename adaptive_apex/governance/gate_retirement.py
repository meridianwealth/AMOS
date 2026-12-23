"""F118 / CL-1218 — the gate estate's CENSUS and its governed RETIREMENT route.

Session A4, 2026-12-23. `research/R-CL1218-gate-retirement-route.md`.

THE GAP (R3), named before the build. A `scripts/mc_*.py` gate, once written, entered `release_gates.gate_index`
and was selected by every close and release build whose change reached its closure until someone deleted the file
by hand. Nothing took a gate out of selection, nothing recorded on whose authority, and nothing measured the estate
as a whole. On the live verdict store (2026-11-06 to 2026-12-23, head side) 190 gates never gave a verdict and 92
never read GREEN, 238.4 of 3,544.2 gate-hours; and the two R-CL616-7 tracker gates Hussain RULED retired
(R-CL1153-1, addendum 1863: *"retire the old checks"*) still ran every night, carried as accepted REDs.

WHAT THIS DOES.
  RETIRED       ONE list. `release_gates.gate_index` drops every entry, so the release build, the nightly promotion,
                the close, the batch close and the red-cause probe (all four call it) stop selecting it at once.
                The gate's FILE STAYS: a four-step note's gate leg, its committed record and its history still read.
  refusals()    an entry is refused unless:
                  * its gate file exists (retirement keeps the file; a deleted gate needs no entry);
                  * its authority is EITHER a ruling id RULED (or RATIFIED) by Hussain in the RULINGS seam of the
                    addendum it names, read by `ruling_record` — OR a register row id (CL-n), which is admitted
                    ONLY for a gate whose source cites no ruling id and no pre-registration. The register row
                    CL-1218 says it: *"retiring any gate that stands on a ruled pre-registration stays Hussain's
                    per gate, through that route"*;
                  * its reason is one of REASONS;
                  * its successor, when named, exists and is not itself retired;
                  * the gate is not ALSO in `accepted_reds.ACCEPTED` (one list must not accept what another
                    retires).
  census()      per gate, from the verdict store's head rows: NEVER_VERDICT (only NO_SIGNAL / NEEDS_ARGS),
                NEVER_GREEN (failing, never GREEN), ALWAYS_GREEN, MIXED, UNSEEN (on disk, no head row), RETIRED;
                runs, gate-hours, last day; and the modules whose ONLY covering gates are retired. It NAMES; it
                retires nothing.

LIMITS, stated so they are not read as covered:
  * the close builds its index from the HEAD tree's files but imports this list from the running code, as it
    does `accepted_reds`: a retirement applies from the commit whose code carries it;
  * the census reads a store that begins 2026-11-06: a gate older than that may have read GREEN before it, and a
    gate only ever run on the base side reads UNSEEN.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Set

#: why a gate stops being selected
REASONS = frozenset({
    "SUPERSEDED",   # a successor gate carries the same question
    "ANSWERED",     # a research gate whose question is answered on a committed record
    "NO_VERDICT",   # it cannot give a verdict as selected, and no repair is owed
})


@dataclass(frozen=True)
class Retirement:
    authority: str            #: a ruling id RULED in `addendum`, or a register row id (CL-n) for an unruled gate
    addendum: int             #: the ledger addendum that records the authority
    declared: str             #: the date the entry was declared
    reason: str               #: one of REASONS
    successor: Optional[str]  #: the gate that carries the question on, or None


#: THE LIST. An entry is added only with its authority; `refusals` reads every one.
RETIRED: Dict[str, Retirement] = {
    # R-CL1153-1 (F149 / CL-1153), RULED by Hussain 2026-12-22, addendum 1863: *"retire the old checks"* (option D;
    # A' meanwhile). Both superseded by the third tracker, which reads GREEN on the record.
    "scripts/mc_rcl616_7_tracker.py": Retirement("R-CL1153-1", 1863, "2026-12-23", "SUPERSEDED",
                                                 "scripts/mc_rcl616_7_tracker_v3.py"),
    "scripts/mc_rcl616_7_tracker_v2.py": Retirement("R-CL1153-1", 1863, "2026-12-23", "SUPERSEDED",
                                                    "scripts/mc_rcl616_7_tracker_v3.py"),
}

_RULING_ID = re.compile(r"^R-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d+$")
_ROW_ID = re.compile(r"^CL-\d+$")
#: what makes a gate "stand on a ruling or a pre-registration", read from its own source
_CITES_RULING = re.compile(r"\bR-CL\d+-\d+\b|\bpre-?regist", re.IGNORECASE)


def retire(index: Mapping[str, Set[str]], retired: Mapping[str, Retirement] = None) -> Dict[str, Set[str]]:
    """The gate index without its retired gates. Pure."""
    out = RETIRED if retired is None else retired
    return {g: reach for g, reach in index.items() if g not in out}


def _ruled_in(ledger_text: str, ruling: str, addendum: int) -> bool:
    from adaptive_apex.governance import ruling_record as RR
    block = RR.addendum_block(ledger_text, addendum)
    if not block:
        return False
    said = re.compile(re.escape(ruling) + r"\s*(?:\([^)]*\))?\s*\W{0,4}\s*(?:RULED|RATIFIED) by Hussain")
    return any(said.search(seg) for seg in RR.ruled_segments(block))


def refusals(root: Path, ledger_text: str, retired: Mapping[str, Retirement] = None,
             accepted: Iterable[str] = None) -> List[str]:
    """Every reason an entry of the list does not stand. Empty means the list stands."""
    root = Path(root)
    entries = RETIRED if retired is None else retired
    if accepted is None:
        from adaptive_apex.governance import accepted_reds as AR
        accepted = AR.ACCEPTED
    accepted = set(accepted)
    out: List[str] = []
    for gate, e in sorted(entries.items()):
        path = root / gate
        if not (gate.startswith("scripts/mc_") and gate.endswith(".py")):
            out.append(f"{gate}: not a scripts/mc_*.py gate")
            continue
        if not path.is_file():
            out.append(f"{gate}: no such file (retirement keeps the file; a deleted gate needs no entry)")
            continue
        if e.reason not in REASONS:
            out.append(f"{gate}: reason {e.reason!r} is not one of {sorted(REASONS)}")
        src = path.read_text(encoding="utf-8", errors="replace")
        if _RULING_ID.match(e.authority):
            if not _ruled_in(ledger_text, e.authority, e.addendum):
                out.append(f"{gate}: {e.authority} is not RULED by Hussain in the RULINGS seam of addendum {e.addendum}")
        elif _ROW_ID.match(e.authority):
            m = _CITES_RULING.search(src)
            if m:
                out.append(f"{gate}: cites {m.group(0)!r}, so its retirement is Hussain's per gate (CL-1218): "
                           f"the authority must be a ruling id, not the row {e.authority}")
        else:
            out.append(f"{gate}: authority {e.authority!r} is neither a ruling id nor a register row id")
        if e.successor is not None:
            if not (root / e.successor).is_file():
                out.append(f"{gate}: successor {e.successor} does not exist")
            elif e.successor in entries:
                out.append(f"{gate}: successor {e.successor} is itself retired")
        if gate in accepted:
            out.append(f"{gate}: also in accepted_reds.ACCEPTED: one list may not accept what another retires")
    return out


NEVER_VERDICT, NEVER_GREEN, ALWAYS_GREEN, MIXED, UNSEEN, RETIRED_CLASS = (
    "NEVER_VERDICT", "NEVER_GREEN", "ALWAYS_GREEN", "MIXED", "UNSEEN", "RETIRED")
_NO_VERDICT = frozenset({"NO_SIGNAL", "NEEDS_ARGS"})


def classify(verdicts: Mapping[str, int]) -> str:
    """One gate's class from its head verdict counts."""
    seen = {v for v, n in verdicts.items() if n}
    if not seen:
        return UNSEEN
    if "GREEN" not in seen:
        return NEVER_VERDICT if seen <= _NO_VERDICT else NEVER_GREEN
    return ALWAYS_GREEN if seen == {"GREEN"} else MIXED


def census(rows: Iterable[Mapping], gates: Iterable[str], index: Mapping[str, Set[str]] = None,
           retired: Mapping[str, Retirement] = None) -> dict:
    """The estate, per gate and in total, from the verdict store's HEAD rows. `gates` is what is on disk; a row
    for a gate no longer on disk is counted under `gone`. Pure."""
    out_ret = RETIRED if retired is None else retired
    on_disk = set(gates)
    per: Dict[str, dict] = {g: {"verdicts": {}, "runs": 0, "seconds": 0.0, "last": None} for g in on_disk}
    gone: Set[str] = set()
    for r in rows:
        if r.get("side") != "head":
            continue
        g = r.get("gate")
        if g not in per:
            gone.add(g)
            continue
        p = per[g]
        v = r.get("verdict")
        p["verdicts"][v] = p["verdicts"].get(v, 0) + 1
        p["runs"] += 1
        p["seconds"] += float(r.get("seconds") or 0.0)
        day = r.get("on") or r.get("date")
        if day and (p["last"] is None or day > p["last"]):
            p["last"] = day
    totals: Dict[str, dict] = {}
    for g, p in per.items():
        p["class"] = RETIRED_CLASS if g in out_ret else classify(p["verdicts"])
        t = totals.setdefault(p["class"], {"gates": 0, "hours": 0.0})
        t["gates"] += 1
        t["hours"] += p["seconds"] / 3600.0
    orphaned: List[str] = []
    if index is not None:
        live = [reach for g, reach in index.items() if g not in out_ret]
        covered = set().union(*live) if live else set()
        dead = [reach for g, reach in index.items() if g in out_ret]
        orphaned = sorted(m for m in (set().union(*dead) if dead else set())
                          if m not in covered and not m.startswith("scripts/mc_"))
    for t in totals.values():
        t["hours"] = round(t["hours"], 1)
    return {"gates": dict(sorted(per.items())), "totals": dict(sorted(totals.items())),
            "gone": sorted(gone), "orphaned_by_retirement": orphaned,
            "hours": round(sum(p["seconds"] for p in per.values()) / 3600.0, 1)}
