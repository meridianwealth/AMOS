"""Parked cells, and the ONE open item per distinct missing input they wait on.

F03 (CL-39 sub-ruling 7; CL-41 (i); ledger addendum 665). Hussain, on FX
volume: *"waiting on data is good but the wiring has to be done properly so it
comes into the fault log as a data issue or the capability register as a
missing item so we can see what the opportunity cost it and fix it"*, ruled
binding *"on the CL-39 build and on every WAITING ON DATA state the gate
writes"*; and on the sufficiency door: *"a data-sufficiency failure enters
open-items through the existing door as ONE item per distinct missing input
(never one per strategy), stating (1) what data is missing, by kind ... (2)
where it would come from ... (3) what it unblocks: which strategies and
instruments and how close each came, ranked by milestone value; (4) how the
re-judgement runs once the data arrives (fresh data only, every look
counted)."*

THE GAP, NAMED (R3). A cell the gate refused left one free-text progress row
(`gate: 39435 bars < 48384 ...`) and nothing else: no record of what it waits
on, no count of how many cells wait on the same thing, and no open item, so a
missing input could cost a thousand cells and read as nothing. This module
keeps two things:

* **the park store**, `data/loop_state/bg_parked.jsonl`, append-only: one row
  when a cell is PARKED and one when it is UNPARKED (the gate passes it again),
  never a row per sweep; and
* **the gap fold**, `data/loop_state/bg_data_gap_state.json`: per distinct
  missing input, the four things the ruling names, refreshed every sweep from
  the park store and the judge's own sufficiency failures, and the OPEN ITEM
  that owns it (`config/data_gap_items.yaml`). A kind with parked cells and no
  open item reads OPEN ITEM OWED, and `tools/data_gaps.py --draft` writes the
  door draft for it — the loop never writes the vault or a source file itself,
  because a daemon editing `FAULT_CLASS` under concurrent sessions is the
  collision the door's lock exists to prevent.

THE KINDS ARE A CLOSED SET. A distinct missing input is one of `KINDS`, each
mapped from the gate's gap class; a new kind is a code change, so an item can
be filed for each kind once and the opportunity cost then refreshes under it
automatically.

DETERMINISM. No clock: every row carries the run's own date. No randomness.
"""

from __future__ import annotations

import json
import os
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional

from adaptive_apex.research import remedy_routes as rr
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

PARK_STORE = os.path.join("data", "loop_state", "bg_parked.jsonl")
GAP_STATE = os.path.join("data", "loop_state", "bg_data_gap_state.json")
ITEMS = os.path.join("config", "data_gap_items.yaml")

PARKED = "PARKED"
UNPARKED = "UNPARKED"
#: CL-215 (F22, 2026-10-13): a row that was never an observation — a planted
#: harness's synthetic cell that reached the live store. Appended, never a
#: rewrite; the fold reads PARKED only, so a VOID cell leaves its open item.
VOID = "VOID"

MORE_HISTORY = "MORE_HISTORY"
CLEAN_SERIES = "CLEAN_SERIES"
FIELD_VOLUME = "FIELD_VOLUME"
FIELD_OHLC = "FIELD_OHLC"
#: F04 (CL-11, ruled 2026-10-12): "a stale feed waits by CL-41's
#: data-requirement route with the data it needs written down". A new kind,
#: by this module's own rule (a code change), because the missing input is
#: not the instrument's series but a NON-PRICE series its rule reads.
AUX_FEED = "AUX_FEED"
KINDS = {
    MORE_HISTORY: ("more calendar history for the instrument (or a deeper "
                   "vendor history that extends DEVELOPMENT only)"),
    CLEAN_SERIES: ("a clean series: a refetch, or a dated record that "
                   "repairs the defect the gate found"),
    FIELD_VOLUME: "a volume field the family's rule reads",
    FIELD_OHLC: "open/high/low fields the family's rule reads",
    AUX_FEED: ("a current non-price series the family's rule reads (hash "
               "rate, NYSE TRIN, the VIX, a leader's price, own volume)"),
}
WHERE_FROM = {
    MORE_HISTORY: ("the calendar passing (the knock-again is new bars), or a "
                   "deeper vendor history, whose extension goes to "
                   "development only with the holdout boundary fixed by date"),
    CLEAN_SERIES: ("a refetch from the vendor (route 5), or a dated split / "
                   "swap / redenomination record in config/series_records.yaml "
                   "that the data confirm"),
    FIELD_VOLUME: ("a vendor that reports volume for the instrument (spot FX "
                   "has no central volume: no source exists today)"),
    FIELD_OHLC: "a vendor series carrying the field (the Binance companion file)",
    AUX_FEED: ("a producer that refreshes the feed on a schedule (each park "
               "names the feed, its file, its last date and its producer, "
               "or that it has none)"),
}
REJUDGEMENT = (
    "the WHOLE judge re-runs only on data that did not select the cell: a "
    "new-calendar block sized at the registered Sharpe 1.0 (2.71 years), or a "
    "frozen pre-sample block with the configuration fixed and the boundary "
    "fixed by date; every look is a counted trial (CL-41 (i), addendum 665)")


def kind_for(gap: str, *, field: Optional[str] = None) -> str:
    if gap in (rr.HISTORY, rr.DEPTH, rr.VARIANT_CAP, rr.TRADE_COUNT):
        return MORE_HISTORY
    if gap in (rr.DEFECT_REPAIRABLE, rr.DEFECT_REFETCH):
        return CLEAN_SERIES
    if gap == rr.FIELD:
        return FIELD_VOLUME if (field or "") == "volume" else FIELD_OHLC
    raise ValueError(f"unknown gap class {gap!r}")


@dataclass(frozen=True)
class Park:
    cell: str
    instrument: str
    interval: str
    family: Optional[str]
    check: str
    gap: str
    kind: str
    measured: str
    shortfall: Optional[float]     # in the kind's own unit (years / bars)
    shortfall_unit: str
    route: Mapping
    run_on: str

    def row(self, state: str = PARKED) -> dict:
        return {"run_on": self.run_on, "state": state, "cell": self.cell,
                "instrument": self.instrument, "interval": self.interval,
                "family": self.family, "check": self.check, "gap": self.gap,
                "kind": self.kind, "measured": self.measured,
                "shortfall": self.shortfall, "shortfall_unit": self.shortfall_unit,
                "route": dict(self.route)}


def _read(path: str) -> Iterable[dict]:
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue


def current(path: str = PARK_STORE) -> Dict[tuple, dict]:
    """The newest row per (cell, check): what is parked NOW."""
    out: Dict[tuple, dict] = {}
    for r in _read(path):
        out[(r.get("cell"), r.get("check"))] = r
    return out


class Ledger:
    """The park store for one sweep: append on a CHANGE of state only."""

    def __init__(self, path: str = PARK_STORE):
        self.path = path
        self.state = current(path)
        self.touched: set = set()

    def _append(self, row: dict) -> None:
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        from adaptive_apex.governance.locked_append import append_line
        append_line(self.path, json.dumps(row, sort_keys=True))
        self.state[(row["cell"], row["check"])] = row

    def park(self, p: Park) -> bool:
        key = (p.cell, p.check)
        self.touched.add(key)
        prev = self.state.get(key)
        if prev and prev.get("state") == PARKED and prev.get("kind") == p.kind \
                and prev.get("measured") == p.measured:
            return False
        self._append(p.row(PARKED))
        return True

    def clear(self, *, cell: str, check: str, run_on: str) -> bool:
        """The gate passed a cell it had parked: one UNPARKED row."""
        key = (cell, check)
        prev = self.state.get(key)
        if not prev or prev.get("state") != PARKED:
            return False
        row = dict(prev, state=UNPARKED, run_on=run_on)
        self._append(row)
        return True

    def void(self, *, cell: str, check: str, run_on: str, reason: str) -> bool:
        """CL-215: retract a row that was never observed (a planted harness
        wrote it). One VOID row through the store's own lock, carrying the
        reason; the PARKED row it retracts stays where it is. A key that is
        absent or already VOID writes nothing. The reason is required: a
        retraction nobody can read the grounds of is a silent delete."""
        if not str(reason or "").strip():
            raise ValueError("a VOID row must carry its reason")
        key = (cell, check)
        prev = self.state.get(key)
        if not prev or prev.get("state") == VOID:
            return False
        row = dict(prev, state=VOID, run_on=run_on, void_reason=reason)
        self._append(row)
        return True


def load_items(root: str = ".") -> Dict[str, dict]:
    p = os.path.join(root, ITEMS)
    if not os.path.exists(p):
        return {}
    import yaml
    doc = yaml.safe_load(open(p, encoding="utf-8")) or {}
    return dict(doc.get("items") or {})


def _sufficiency_failures(failure_rows: Iterable[Mapping]) -> List[dict]:
    """Judged cells whose sample-sufficiency door read SHORT: the data
    suitability failures the CL-41 (i) routing condition names."""
    from adaptive_apex.research import required_depth as rd
    from adaptive_apex.research.sufficiency_attribution import SHORT, read_row
    # ONE verdict of record per cell, the FIRST row (addendum 642's rule, the
    # tiered-park break-test's `cells`), and no void evidence (CL-41 (i):
    # "the milestone order counts no void evidence"). Counting every re-read
    # row read 1,218 "cells" on 2026-10-12, found by running it.
    from adaptive_apex.testing.forward_holds import voided
    try:
        void = voided(".")
    except Exception:
        void = set()
    first: dict = {}
    for r in failure_rows:
        key = (r.get("instrument"), r.get("family"), r.get("interval") or "1d")
        if key not in first and r.get("strategy_id") not in void:
            first[key] = r
    out = []
    for r in first.values():
        try:
            reading = read_row(dict(r, g1_doors=rd._doors(r)))
        except Exception:
            continue
        if reading.reading != SHORT:
            continue
        out.append({"instrument": r.get("instrument"), "family": r.get("family"),
                    "interval": r.get("interval") or "1d",
                    "strategy_id": r.get("strategy_id"),
                    "calendar_multiple": reading.calendar_multiple,
                    "near_miss": rd.near_miss(r) is not None})
    return out


def fold(*, parks: Mapping[tuple, dict], failure_rows: Iterable[Mapping] = (),
         items: Mapping[str, Mapping], as_of: str,
         screening: Optional[Mapping[str, str]] = None,
         pool_n: Optional[Mapping[str, int]] = None) -> dict:
    """The gap state: one entry per kind with cells waiting on it."""
    from adaptive_apex.research import required_depth as rd
    screening = screening or {}
    pool_n = pool_n or {}
    by_kind: Dict[str, dict] = defaultdict(lambda: {
        "cells_parked": 0, "instruments": defaultdict(int),
        "families": defaultdict(int), "checks": defaultdict(int),
        "shortfall": [], "judged_short": []})
    for (_cell, _check), r in parks.items():
        if r.get("state") != PARKED:
            continue
        k = by_kind[r["kind"]]
        k["cells_parked"] += 1
        k["instruments"][r["instrument"]] += 1
        if r.get("family"):
            k["families"][r["family"]] += 1
        k["checks"][r["check"]] += 1
        if r.get("shortfall") is not None:
            k["shortfall"].append((r["shortfall"], r.get("shortfall_unit", "")))
    for f in _sufficiency_failures(failure_rows):
        k = by_kind[MORE_HISTORY]
        st = screening.get(str(f["instrument"]), "")
        f["tier"] = rd.TIER_2 if st == "FAIL" else (
            rd.TIER_1 if f["near_miss"] else rd.TIER_2)
        f["pool_n"] = pool_n.get(f"{f['family']}|{f['instrument']}", 0)
        k["judged_short"].append(f)
    out = {}
    for kind, k in sorted(by_kind.items()):
        js = sorted(k["judged_short"], key=lambda f: (
            f["tier"] != rd.TIER_1, -(f["pool_n"] or 0),
            f["calendar_multiple"] if f["calendar_multiple"] is not None else 1e9))
        item = items.get(kind) or {}
        units = sorted({u for _, u in k["shortfall"]})
        out[kind] = {
            "missing": KINDS[kind],
            "where_from": WHERE_FROM[kind],
            "rejudgement": REJUDGEMENT,
            "open_item": item.get("open_item") or "OPEN ITEM OWED",
            "cells_parked": k["cells_parked"],
            "instruments_parked": len(k["instruments"]),
            "top_instruments": sorted(k["instruments"].items(),
                                      key=lambda t: (-t[1], t[0]))[:12],
            "families": dict(sorted(k["families"].items())),
            "checks": dict(sorted(k["checks"].items())),
            "shortfall_median": (
                {u: sorted(v for v, uu in k["shortfall"] if uu == u)[
                    len([1 for _, uu in k["shortfall"] if uu == u]) // 2]
                 for u in units} if k["shortfall"] else {}),
            "judged_short": len(js),
            "tier_1": sum(1 for f in js if f["tier"] == rd.TIER_1),
            "unblocks_ranked": js[:15],
            "ranking": ("tier 1 (own near-miss, never FAIL-screened) first, "
                        "then the paper pool's n, then how close it came; the "
                        "milestone readout is not read and no void evidence "
                        "counts (CL-41 (i))"),
        }
    return {"as_of": as_of, "kinds": out,
            "owed": sorted(k for k, v in out.items()
                           if v["open_item"] == "OPEN ITEM OWED"
                           and (v["cells_parked"] or v["judged_short"])),
            "basis": "F03: CL-39 sub-ruling 7 and CL-41 (i), addendum 665"}


def write_state(state: Mapping, path: str = GAP_STATE) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    from adaptive_apex.runtime.durable_replace import write_json
    write_json(path, json.loads(json.dumps(state, default=str)), indent=1)
