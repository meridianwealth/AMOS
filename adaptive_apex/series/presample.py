"""The PRE-SAMPLE block: the vendor's history BEFORE the series the loop holds,
kept apart from it — the data a judged SHORT cell's re-judgement may run on.

F70 `DATA-GAP-OPEN-ITEMS` (CL-212; CL-41 (i), ledger addendum 665, Hussain
"yes", 2026-10-12): *"the re-judgement runs the whole judge, only on data that
did not select the cell: a new-calendar block sized at the registered Sharpe
1.0 (2.71 years), or a FROZEN PRE-SAMPLE BLOCK with the configuration fixed and
the boundary fixed by date; every look is a counted trial."*

THE GAP, NAMED (R3). The fold sent every MORE_HISTORY gap to route 2, "source
deeper history", OWED — and nothing could take it. For daily cells it read as
impossible: `market_data.DEFAULT_START` is 1990-01-01, commented *"Earlier than
anything the estate trades has existed"*, so the cache began at 1990 for every
long-listed equity. That comment is false: the vendor serves CTAS from
1983-08-19 (1,616 bars before 1990), FUJIY from 1980-03-17 (2,453), SKFRY from
1985-10-25 (944) and COHR from 1987-10-02 (575) — four of the nine tier-1
near-misses (`research/R-F70-data-gap-acts.md` §3). Those bars selected no
cell: no sweep, pilot or judge has ever read them.

WHY A SEPARATE STORE, AND NOT AN EARLIER `DEFAULT_START`. The judge's holdout is
the last 25% of the dated series (`research/holdout.boundary_for_dated`).
Prepending history to the series the loop reads moves that boundary EARLIER,
into bars that were development data and selected cells — a reused holdout,
which the ruling forbids (*"the holdout boundary fixed by date"*) and the
module's own `holdout_discipline` refuses. So the block lives in its own
folder, `data/cache/presample/`, which `get_daily` never opens, and carries its
BOUNDARY — the first date of the series the loop held when the block was taken
— on its sidecar. Every bar in it is strictly before that date.

WHAT IT DOES THAT A CHECK DOES NOT REQUIRE. It makes route 2 TAKEABLE for the
daily cells it can serve, and says per instrument whether it can: a block at
least `required_depth.FRESH_BLOCK_YEARS` long is ELIGIBLE for the ruled
re-judgement; a shorter one is recorded with its span; an instrument the
vendor holds nothing earlier for reads EXHAUSTED, so the fold stops calling a
calendar-only gap a data act someone owes.

THE BLOCK IS THE SAME QUANTITY as the series it precedes. ~~The field is
`market_data.default_field` (adjusted for `.US`), and the vendor's adjusted
series is continuous across the boundary by construction (one adjustment
basis, fetched at one time)~~ *(struck 2026-10-16, CL-285: the field is read
from the LOOP SERIES' OWN SIDECAR — the universe entry names `adjusted_close`
for RO.SW and six more non-US names, and a block cut on the suffix's `close`
was another quantity, caught as BASIS_MISMATCH on the day; and nothing is
continuous "by construction" once the series is refetched — the seam is
RE-READ, below.)* The block is fetched with the loop's own first bar INCLUDED
and that bar's vendor value kept as `boundary_value`, so the basis can be
re-read against the series the loop holds NOW without a vendor call.

THE SEAM (CL-285, 2026-10-16; `research/R-CL285-presample-seam.md`). The
series the loop reads is refetched daily under `--continuous`, and the vendor
restates it: every new dividend re-scales the whole history behind it (a
constant factor), a fetch can PREPEND history (TELWY.US: its first bar moved
from 2010-01-05 to 2009-01-21, so the block's last year sat inside the loop's
series) or DROP it, and a universe entry can name another field. The block's
sidecar therefore records what it was CUT AGAINST (the loop series' file,
content digest, first and last bar, field, fetched_on and first value), and
`seam_for` puts that record against the series as it is NOW:

* INTACT            same first bar, same field, boundary value within the
                    rounding tolerance — or a healthy daily EXTENSION (the
                    digest moved, nothing else did: never a trigger);
* REBASED           same first bar and field, boundary value moved by more
                    than the tolerance: the factor is RECORDED and the block
                    stays judgeable — measured on the loop's 22 rules, its
                    labeller and its trip count, a constant factor moves no
                    position except float ties on <= 0.2% of bars (note §8.1);
* RESPANNED_EARLIER the series now begins BEFORE the block's boundary: the
                    overlapping bars are bars the loop can read, so the block
                    is REFUSED by name and re-cut at the new boundary;
* RESPANNED_LATER   the series LOST its first bars: those were development
                    data and never enter the block — the block's boundary
                    stands (fixed by date), the block stays judgeable;
* FIELD_CHANGED     the series' sidecar names another field than the block
                    was cut on: another quantity, refused and re-cut;
* NO_LOOP_SERIES    nothing to compare against.

The effective boundary is the EARLIER of the block's own and the series'
first bar now (`effective_boundary`, R-CL285-1): the split can only tighten,
never float outward with the vendor (Hansen & Timmermann 2012: a split that
is a choice variable rather than fixed ex ante inflates size). The basis
tolerance is `max(BASIS_TOL, half a unit in the stored text's last place /
value)` (R-CL285-2): CNQ.TO's first bar 0.0312 is printed to four decimals,
so a rounding alone can move it 1.6e-3, sixteen times `BASIS_TOL`. A block
cut before this record existed reads `basis: unrecorded` — its span and
field are still checked — and `act` re-cuts it once.

`read_block` applies the loop's on-read split adjustment
(`market_data._split_adjusted`), so a `close`-field block is the quantity
`get_daily` serves the loop (0 cached split records fall inside any block's
span today — measured — so this moves nothing now; it is built for parity).

NOT BUILT HERE, AND NAMED. (1) The intraday pre-sample (EODHD serves US 1m
since 2004 and FX 1m from about 2012, where 5m and 1h start October 2020): the
US half needs the split records this cluster fetches and costs about 250 API
calls a symbol; the FX half is a DIFFERENT FEED from the native 1h (median
3 bp apart in every overlapping hour; the native FX 1h bar is one print,
O=H=L=C), so it can never be spliced onto the series it would precede.
(2) The re-judgement itself is `research/presample_rejudge.py`. (3) The seam
reader claims nothing about the block's INTERIOR: a dividend corrected inside
the block's span is F29's restatement question, not a seam.

DETERMINISM. No clock: `fetched_on` is the caller's.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.research import required_depth as rd

PRESAMPLE = "presample"
EARLIEST = "1900-01-01"
#: The block must be fetched on the loop series' basis: the vendor's value on
#: the boundary bar, read with the block, must equal the loop's first bar to
#: within this relative tolerance. R1 — chosen a priori: a quote rounded to six
#: significant figures differs by < 1e-6; one split or dividend re-basing moves
#: it by percent. 1e-4 sits between. Since CL-285 it is the FLOOR of the
#: tolerance: `rounding_tolerance` raises it to half a unit in the stored
#: text's last place where the series is printed coarsely (R-CL285-2).
BASIS_TOL = 1e-4
#: Plant hook for the gate (`scripts/mc_f70_data_acts.py --plant overlap_block`).
CUT_AT_BOUNDARY = True

ELIGIBLE = "ELIGIBLE"          # >= FRESH_BLOCK_YEARS: the ruled re-judgement may run
SHORT_BLOCK = "SHORT_BLOCK"    # a block exists but is under the ruled size
EXHAUSTED = "EXHAUSTED"        # the vendor holds nothing before the boundary
BASIS_MISMATCH = "BASIS_MISMATCH"
STATES = (ELIGIBLE, SHORT_BLOCK, EXHAUSTED, BASIS_MISMATCH)

# ---- the seam (CL-285) ------------------------------------------------------
SEAM_INTACT = "INTACT"
SEAM_REBASED = "REBASED"
SEAM_RESPANNED_EARLIER = "RESPANNED_EARLIER"
SEAM_RESPANNED_LATER = "RESPANNED_LATER"
SEAM_FIELD_CHANGED = "FIELD_CHANGED"
SEAM_NO_LOOP_SERIES = "NO_LOOP_SERIES"
SEAM_DIGEST_MOVED = "DIGEST_MOVED"      # only under the `DIGEST_REFUSES` plant
SEAM_VERDICTS = (SEAM_INTACT, SEAM_REBASED, SEAM_RESPANNED_EARLIER,
                 SEAM_RESPANNED_LATER, SEAM_FIELD_CHANGED, SEAM_NO_LOOP_SERIES)
#: A block may be judged only on these seams: every bar of it is strictly
#: before every bar the loop can read, and it is the quantity the loop holds.
MAY_JUDGE_SEAMS = (SEAM_INTACT, SEAM_REBASED, SEAM_RESPANNED_LATER)
#: The act re-cuts on these (and on a block without the record).
RECUT_SEAMS = (SEAM_RESPANNED_EARLIER, SEAM_FIELD_CHANGED)
BASIS_MEASURED = "measured"
BASIS_UNRECORDED = "unrecorded"

#: Plant hooks for `scripts/mc_cl285_presample_seam.py`. Each is the shipped
#: value; the gate flips one at a time and must go RED.
BOUNDARY_RULE = "min"          # "block" -> overlap_allowed (I1); "max" -> boundary_max (I7)
FIELD_SOURCE = "sidecar"       # "suffix" -> field_from_suffix (I3)
DIGEST_REFUSES = False         # True -> digest_refuses (I5, liveness)
ROUNDING_AWARE_TOL = True      # False -> fixed_tol (I2 on rounded worlds)
SPLIT_ADJUST_ON_READ = True

FIELD_FROM_SIDECAR = "loop sidecar"
FIELD_FROM_DEFAULT = "default_field"


@dataclass(frozen=True)
class Block:
    symbol: str
    boundary: str                  # the loop series' first date when taken
    series: List[Tuple[str, float]]
    fetched_on: str
    field: str
    state: str
    years: float
    basis_check: Optional[float]   # relative gap on the boundary bar, at the cut
    #: CL-285: the vendor's value ON the boundary bar as served with the block
    #: (None where the vendor did not serve that bar, or on a pre-fold block).
    boundary_value: Optional[float] = None
    #: CL-285: the loop series' identity the block was cut against —
    #: {file, digest, first, last, fetched_on, field, first_value}; None on a
    #: pre-fold block.
    cut_against: Optional[dict] = None
    #: CL-285: where `field` came from — `FIELD_FROM_SIDECAR` or
    #: `FIELD_FROM_DEFAULT` (no sidecar named one).
    field_basis: Optional[str] = None
    #: CL-285: True when `read_block` applied `market_data._split_adjusted`.
    split_adjusted_on_read: bool = False

    @property
    def first(self) -> Optional[str]:
        return self.series[0][0] if self.series else None

    @property
    def last(self) -> Optional[str]:
        return self.series[-1][0] if self.series else None

    def as_dict(self) -> dict:
        return {"symbol": self.symbol, "boundary": self.boundary,
                "first": self.first, "last": self.last, "bars": len(self.series),
                "years": round(self.years, 3), "state": self.state,
                "field": self.field, "fetched_on": self.fetched_on,
                "basis_check": self.basis_check,
                "boundary_value": self.boundary_value,
                "field_basis": self.field_basis,
                "cut_against": self.cut_against,
                "split_adjusted_on_read": self.split_adjusted_on_read}


@dataclass(frozen=True)
class Seam:
    """The block against the loop series as it is NOW. Records; `may_judge`
    and `needs_recut` are the two readings the decision and the act take."""

    verdict: str
    reason: str
    block_boundary: str
    series_first: Optional[str]
    effective_boundary: Optional[str]
    overlap_bars: int
    block_field: Optional[str]
    series_field: Optional[str]
    basis: str                          # BASIS_MEASURED | BASIS_UNRECORDED
    rebase_factor: Optional[float]
    tolerance: Optional[float]
    digest_then: Optional[str]
    digest_now: Optional[str]
    digest_moved: Optional[bool]
    recorded: bool                      # the block carries `cut_against`

    @property
    def may_judge(self) -> bool:
        return self.verdict in MAY_JUDGE_SEAMS

    @property
    def needs_recut(self) -> bool:
        return self.verdict in RECUT_SEAMS or (
            not self.recorded and self.verdict != SEAM_NO_LOOP_SERIES)

    def as_dict(self) -> dict:
        return {"verdict": self.verdict, "reason": self.reason,
                "block_boundary": self.block_boundary, "series_first": self.series_first,
                "effective_boundary": self.effective_boundary,
                "overlap_bars": self.overlap_bars, "block_field": self.block_field,
                "series_field": self.series_field, "basis": self.basis,
                "rebase_factor": self.rebase_factor, "tolerance": self.tolerance,
                "digest_then": self.digest_then, "digest_now": self.digest_now,
                "digest_moved": self.digest_moved, "recorded": self.recorded,
                "may_judge": self.may_judge, "needs_recut": self.needs_recut,
                "rule": "CL-285 (R-CL285-1 effective boundary = min; R-CL285-2 "
                        "rounding-aware tolerance), research/R-CL285-presample-seam.md"}


def _dir(cache=None) -> pathlib.Path:
    return pathlib.Path(cache or md.CACHE) / PRESAMPLE


def path_for(symbol: str, cache=None) -> pathlib.Path:
    safe = symbol.replace("/", "-").replace(".", "_")
    return _dir(cache) / f"{safe}_daily.csv"


def loop_path(symbol: str, cache=None) -> pathlib.Path:
    """The daily series file the loop reads for `symbol` — the same spelling
    `market_data.cache_path(symbol, "1d")` gives, under `cache`."""
    safe = symbol.replace("/", "-").replace(".", "_")
    return pathlib.Path(cache or md.CACHE) / f"{safe}_daily.csv"


def loop_boundary(symbol: str, cache=None) -> Optional[str]:
    """The first date of the daily series the loop reads — read from its file,
    never from a constant, so a block is cut where THAT series begins."""
    p = loop_path(symbol, cache)
    if not p.exists():
        return None
    rows = md._read_cached(p, lambda rows: rows[:1])
    return str(rows[0]["date"])[:10] if rows else None


def series_record(symbol: str, cache=None) -> Optional[dict]:
    """The loop series' identity NOW: its file, F29 content digest, first and
    last bar, field, fetched_on, and the first bar's value with the TEXT it
    is stored as (the rounding tolerance is read from the text). None where
    the loop holds no series."""
    p = loop_path(symbol, cache)
    if not p.exists():
        return None
    rows = md._read_cached(p, lambda rows: rows[:1])
    if not rows:
        return None
    side = md.read_sidecar(p) or {}
    text = str(rows[0].get("value") if rows[0].get("value") is not None else "")
    try:
        value = float(text)
    except ValueError:
        value = None
    return {"file": p.name, "digest": side.get("content_digest"),
            "first": str(rows[0]["date"])[:10], "last": side.get("last"),
            "fetched_on": side.get("fetched_on"), "field": side.get("field"),
            "first_value": value, "first_text": text}


def series_field(symbol: str, cache=None) -> Tuple[str, str]:
    """The field the LOOP SERIES is on, from its own sidecar — the quantity
    the block must be. `default_field` only where no sidecar names one."""
    if FIELD_SOURCE == "sidecar":
        side = md.read_sidecar(loop_path(symbol, cache)) or {}
        f = side.get("field")
        if f:
            return str(f), FIELD_FROM_SIDECAR
    return md.default_field(symbol), FIELD_FROM_DEFAULT


def rounding_tolerance(value_text: Optional[str], value: Optional[float]) -> float:
    """R-CL285-2: the largest relative gap a rounding alone can make — half a
    unit in the stored text's last decimal place over the value — floored at
    `BASIS_TOL`. Derived from the stored text of the bar compared."""
    if not ROUNDING_AWARE_TOL or not value or not value_text:
        return BASIS_TOL
    s = value_text.strip()
    if "e" in s.lower():
        return BASIS_TOL
    decimals = len(s.split(".", 1)[1]) if "." in s else 0
    return max(BASIS_TOL, 0.5 * 10.0 ** (-decimals) / abs(value))


def effective_boundary(block_boundary: str, series_first: Optional[str]) -> str:
    """R-CL285-1: the EARLIER of the block's own boundary and the series'
    first bar now. A series that gained history pulls the boundary back (the
    gained bars are bars the loop reads); a series that lost history leaves
    it where it was (the lost bars were development data)."""
    if not series_first:
        return block_boundary
    if BOUNDARY_RULE == "block":
        return block_boundary
    if BOUNDARY_RULE == "max":
        return max(block_boundary, series_first)
    return min(block_boundary, series_first)


def seam_for(block: Block, cache=None) -> Seam:
    """The seam between `block` and the loop series as it is NOW. Records;
    refuses only through `may_judge`."""
    rec = series_record(block.symbol, cache)
    then = block.cut_against or {}
    recorded = bool(block.cut_against)
    if rec is None:
        return Seam(SEAM_NO_LOOP_SERIES, "the loop holds no daily series for this symbol",
                    block.boundary, None, block.boundary, 0, block.field, None,
                    BASIS_UNRECORDED, None, None, then.get("digest"), None, None, recorded)
    series_first = rec["first"]
    eff = effective_boundary(block.boundary, series_first)
    overlap = sum(1 for d, _ in block.series if d >= series_first)
    series_fld = rec.get("field") or md.default_field(block.symbol)
    digest_moved = (None if not then.get("digest") or not rec.get("digest")
                    else then["digest"] != rec["digest"])
    basis = BASIS_UNRECORDED
    factor = None
    tol = None
    common = dict(block_boundary=block.boundary, series_first=series_first,
                  effective_boundary=eff, overlap_bars=overlap,
                  block_field=block.field, series_field=series_fld,
                  digest_then=then.get("digest"), digest_now=rec.get("digest"),
                  digest_moved=digest_moved, recorded=recorded)
    if block.field and series_fld and block.field != series_fld:
        return Seam(SEAM_FIELD_CHANGED,
                    f"the block was cut on `{block.field}`; the loop series' sidecar "
                    f"names `{series_fld}` — another quantity",
                    basis=basis, rebase_factor=None, tolerance=None, **common)
    if series_first < block.boundary:
        return Seam(SEAM_RESPANNED_EARLIER,
                    f"the loop series now begins {series_first}, before the block's "
                    f"boundary {block.boundary}: {overlap} block bar(s) are bars the "
                    f"loop can read",
                    basis=basis, rebase_factor=None, tolerance=None, **common)
    if DIGEST_REFUSES and digest_moved:
        return Seam(SEAM_DIGEST_MOVED, "plant: the series' content digest moved",
                    basis=basis, rebase_factor=None, tolerance=None, **common)
    if series_first > block.boundary:
        return Seam(SEAM_RESPANNED_LATER,
                    f"the loop series lost its first bars (now begins {series_first}, "
                    f"the block's boundary {block.boundary} stands, fixed by date)",
                    basis=basis, rebase_factor=None, tolerance=None, **common)
    # same first bar, same field: the basis
    if block.boundary_value and rec.get("first_value"):
        basis = BASIS_MEASURED
        tol = rounding_tolerance(rec.get("first_text"), rec["first_value"])
        gap = abs(rec["first_value"] / block.boundary_value - 1.0)
        if gap > tol:
            factor = rec["first_value"] / block.boundary_value
            return Seam(SEAM_REBASED,
                        f"the series' first bar moved by a factor {factor:.6g} since the "
                        f"cut (gap {gap:.3g} > tolerance {tol:.3g}): a re-basing, recorded",
                        basis=basis, rebase_factor=factor, tolerance=tol, **common)
    return Seam(SEAM_INTACT,
                ("same first bar, same field, boundary value within tolerance"
                 if basis == BASIS_MEASURED else
                 "same first bar, same field; the block carries no boundary value, "
                 "so the basis is unrecorded")
                + (" (the series has new bars)" if digest_moved else ""),
                basis=basis, rebase_factor=None, tolerance=tol, **common)


def fetch_block(symbol: str, *, boundary: str, fetched_on: str, cache=None,
                fetch: Optional[Callable[[str, str, str], list]] = None,
                loop_first_value: Optional[float] = None,
                field: Optional[str] = None) -> Block:
    """THE DATA ACT for one instrument: the vendor's bars before `boundary`,
    published to the pre-sample folder with the boundary, the field the loop
    series is on, the boundary bar's value and the series' identity on its
    sidecar."""
    if field is None:
        field, field_basis = series_field(symbol, cache)
    else:
        field_basis = "caller"
    rec = series_record(symbol, cache)
    if loop_first_value is None and rec:
        loop_first_value = rec.get("first_value")
    rows = (fetch or md.eod_rows)(symbol, EARLIEST, boundary)
    vals = []
    on_boundary = None
    for r in rows:
        d = str(r.get("date") or "")[:10]
        v = r.get(field) or r.get("close")
        if not d or not v:
            continue
        if d == boundary:
            on_boundary = float(v)
        if CUT_AT_BOUNDARY and d >= boundary:
            continue
        vals.append((d, float(v)))
    vals.sort()
    basis = None
    tol = BASIS_TOL
    if on_boundary is not None and loop_first_value:
        basis = abs(on_boundary / loop_first_value - 1.0)
        tol = rounding_tolerance((rec or {}).get("first_text"), loop_first_value)
    years = rd.span_years([d for d, _ in vals]) or 0.0
    if not vals:
        state = EXHAUSTED
    elif basis is not None and basis > tol and field_basis != FIELD_FROM_SIDECAR:
        # The field could not be matched by record and the boundary bar
        # disagrees: another quantity, refused rather than spliced. With the
        # field matched by the series' own sidecar a gap is a RE-BASING
        # between the loop's fetch and this one, recorded and not refused.
        state = BASIS_MISMATCH
    elif years >= rd.FRESH_BLOCK_YEARS:
        state = ELIGIBLE
    else:
        state = SHORT_BLOCK
    cut_against = None
    if rec:
        cut_against = {k: rec.get(k) for k in
                       ("file", "digest", "first", "last", "fetched_on", "field", "first_value")}
    blk = Block(symbol, boundary, vals, fetched_on, field, state, years, basis,
                boundary_value=on_boundary, cut_against=cut_against,
                field_basis=field_basis)
    _dir(cache).mkdir(parents=True, exist_ok=True)
    md._publish(path_for(symbol, cache),
                "date,value\n" + "\n".join(f"{d},{v}" for d, v in vals), {
                    "symbol": symbol, "vendor": "EODHD", "field": field,
                    "field_basis": field_basis,
                    "interval": "1d", "role": "PRE-SAMPLE block (F70, CL-212)",
                    "boundary": boundary, "fetched_on": fetched_on,
                    "bars": len(vals), "first": blk.first, "last": blk.last,
                    "years": round(years, 3), "state": state,
                    "basis_check": basis, "basis_tolerance": tol,
                    "boundary_value": on_boundary,
                    "rebased_at_cut": (basis is not None and basis > tol
                                       and state != BASIS_MISMATCH),
                    "cut_against": cut_against,
                    "fresh_block_years": rd.FRESH_BLOCK_YEARS,
                    "note": "never read by market_data.get_daily; every bar is "
                            "strictly before the boundary, which is the date "
                            "the loop's series began when this was taken; "
                            "`cut_against` is that series' identity (CL-285), "
                            "re-read by `seam_for` against the series now"},
                indent=1)
    return blk


def read_block(symbol: str, cache=None) -> Optional[Block]:
    p = path_for(symbol, cache)
    if not p.exists():
        return None
    side = json.loads(p.with_suffix(".provenance.json").read_text(encoding="utf-8"))
    series = md._read_cached(p, lambda rows: [(r["date"], float(r["value"]))
                                              for r in rows if r.get("value")])
    adjusted = False
    if SPLIT_ADJUST_ON_READ and series:
        try:
            series = md._split_adjusted(symbol, series)
            adjusted = True
        except Exception:                                   # noqa: BLE001
            adjusted = False
    return Block(symbol, side["boundary"], series, side.get("fetched_on", ""),
                 side.get("field", ""), side.get("state", ""),
                 float(side.get("years") or 0.0), side.get("basis_check"),
                 boundary_value=side.get("boundary_value"),
                 cut_against=side.get("cut_against"),
                 field_basis=side.get("field_basis"),
                 split_adjusted_on_read=adjusted)


def _loop_first_value(symbol: str, cache=None) -> Optional[float]:
    rec = series_record(symbol, cache)
    return rec.get("first_value") if rec else None


def wanted(root: str = ".") -> List[dict]:
    """The daily instruments judged SHORT cells wait on, tier 1 first — the
    fold's own ranking (`data_gaps._sufficiency_failures`)."""
    import os
    from adaptive_apex.research import data_gaps as gaps
    fails = list(rd.read_jsonl(os.path.join(root, "data", "loop_state",
                                            "bg_failures.jsonl")))
    by: dict = {}
    for f in gaps._sufficiency_failures(fails):
        if f["interval"] != "1d":
            continue
        e = by.setdefault(f["instrument"], {"instrument": f["instrument"],
                                            "cells": 0, "near_miss": 0,
                                            "min_multiple": None})
        e["cells"] += 1
        e["near_miss"] += int(bool(f["near_miss"]))
        m = f["calendar_multiple"]
        if m is not None and (e["min_multiple"] is None or m < e["min_multiple"]):
            e["min_multiple"] = m
    return sorted(by.values(), key=lambda e: (-e["near_miss"], -e["cells"],
                                              e["instrument"]))


def act(as_of: str, *, fetch: bool, root: str = ".", sleep: float = 0.1,
        cache=None) -> dict:
    """The data act over every wanted instrument. A block is (re-)cut when it
    is absent or its SEAM needs it — a respan earlier, a field change, or no
    seam record — never because the series' digest moved (a healthy daily
    extension). Each row carries the seam as read before any re-cut and, for
    a re-cut block, the seam after it."""
    import time
    out = []
    seam_counts: dict = {}
    for w in wanted(root):
        sym = w["instrument"]
        b = loop_boundary(sym, cache)
        if b is None:
            out.append(dict(w, state="NO_LOOP_SERIES"))
            continue
        blk = read_block(sym, cache)
        seam = seam_for(blk, cache) if blk is not None else None
        recut = fetch and (blk is None or seam.needs_recut)
        if recut:
            new_boundary = (effective_boundary(blk.boundary, b) if blk is not None else b)
            try:
                blk = fetch_block(sym, boundary=new_boundary, fetched_on=as_of, cache=cache,
                                  loop_first_value=_loop_first_value(sym, cache))
            except Exception as exc:                   # noqa: BLE001
                out.append(dict(w, state=f"ERROR {type(exc).__name__}",
                                boundary=new_boundary,
                                seam=seam.as_dict() if seam else None))
                continue
            if sleep:
                time.sleep(sleep)
            seam_after = seam_for(blk, cache)
            row = dict(w, **blk.as_dict(), seam=seam_after.as_dict(),
                       seam_before_recut=seam.as_dict() if seam else None, recut=True)
        else:
            row = dict(w, **(blk.as_dict() if blk else
                             {"state": "NOT_FETCHED", "boundary": b}),
                       seam=seam.as_dict() if seam else None, recut=False)
        out.append(row)
    states: dict = {}
    for r in out:
        states[r["state"]] = states.get(r["state"], 0) + 1
        s = r.get("seam")
        if s:
            seam_counts[s["verdict"]] = seam_counts.get(s["verdict"], 0) + 1
    return {"as_of": as_of, "act": "presample", "instruments": len(out),
            "states": dict(sorted(states.items())),
            "seams": dict(sorted(seam_counts.items())),
            "recut": sum(1 for r in out if r.get("recut")),
            "eligible_cells": sum(r["cells"] for r in out if r["state"] == ELIGIBLE),
            "eligible_near_miss": sum(r["near_miss"] for r in out if r["state"] == ELIGIBLE),
            "judgeable_cells": sum(r["cells"] for r in out
                                   if r["state"] == ELIGIBLE and (r.get("seam") or {}).get("may_judge")),
            "fresh_block_years": rd.FRESH_BLOCK_YEARS, "rows": out}


def line(rep: dict) -> str:
    return (f"presample {rep['as_of']}: {rep['instruments']} daily instruments "
            f"with judged SHORT cells; states {rep['states']}; seams {rep.get('seams')}; "
            f"recut {rep.get('recut', 0)}; ELIGIBLE serves "
            f"{rep['eligible_cells']} cell(s), {rep['eligible_near_miss']} tier-1 "
            f"near-miss(es), {rep.get('judgeable_cells', '?')} judgeable on the seam; "
            f"block >= {rep['fresh_block_years']:.2f} years")
