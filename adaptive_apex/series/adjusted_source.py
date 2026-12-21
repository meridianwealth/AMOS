r"""Which cached file a reader stands on when it asks for an ADJUSTED series —
the newest source that is adjusted, never a raw one while an adjusted one
exists, and always saying which (F13, fault CL-259, 2026-10-15).

THE GAP, NAMED BEFORE THE BUILD (R3)
=====================================
Fault CL-259: *"The breadth record's reference-series reader prefers each
series' one-off adjusted file, and for AMD and BTC that file stopped on
2026-09-01 / 09-02 and nothing refreshes it, so the yearly record measures
them on a frozen window while their daily files are current."*

**What the estate did in the gap's absence.** Three readers carry the same
preference as a hard file order — `<stem>_ohlcv.csv` whenever it exists, else
`<stem>_daily.csv` — `scripts/mc_family_collinearity.py` `_cached_series`,
`research/held_book.py` `load_adjusted_series` and
`scripts/measure_strategy_metrics.py` `_series`; `series/cache_provenance.py`
pins the order as `PREFERRED_SUFFIXES`. The `_ohlcv` files are a one-off fetch
(`market_data.get_daily_ohlcv`, called with `refresh=True` by nothing the
loops run; 116 of 131 paired files end 2026-09-01), while the `_daily` files
are refetched by the creation loop (117 of 131 end 2026-10-14, measured
2026-10-15). So the preference picked the frozen file over the live one, on
every instrument that has both, and said nothing.

**The premise the preference rested on was false when it was written** (R4
step 3, provenance AND ITS SCOPE; clause (a): a contradiction between two
owners IS the finding). `measure_strategy_metrics._series` carries the basis:
*"R-A1 (2026-09-16): PREFER adjusted_close (split-corrected) from the ohlcv
file — the daily `value` column is RAW and turns a split into a fake return."*
But `market_data.get_daily` has defaulted every `.US` symbol to
`adjusted_close` since the data layer was built (commit 6b34c94, 2026-08-28;
`default_field` today), and a `.CC` / `.FOREX` close has no corporate action
to adjust for. Measured over this tree's 131 paired files: **0** `.US` daily
files carry a raw `value`; the two files agree on every log return to 1e-3
on 111 of 131, and the 20 that differ do so on a handful of bars by the
vendor's own retroactive dividend re-adjustment (EODHD: *"prices get adjusted
back in time from the date when an affecting event occurred"*) or on a frozen
file's last, still-open bar (CL-62's shape). The `_ohlcv` file bought the
breadth record nothing but a six-week-old vintage. R-A1 is an engineering
design item (ledger addendum 286, "A1 net-metric"), not a ruling; its PURPOSE
— a split-corrected series — is kept here; its file order is replaced by a
rule that reads the record beside each file.

WHAT THIS MODULE DOES THAT THE CHECK DOES NOT REQUIRE
======================================================
The row's check is "AMD and BTC read current". This module answers, for ANY
stem, *which file is the newest ADJUSTED source, and why*:

* **Adjustedness is read from each file's own record**, never assumed from
  its name: an `_ohlcv` file is adjusted by its `adjusted_close` column; a
  `_daily` file is adjusted when its sidecar's `field` is `adjusted_close`,
  or when the asset class has no corporate actions (`split_records.applies_to`
  is False — forex, crypto, indices, commodities — where raw IS adjusted, an
  identity, measured: every non-equity `_ohlcv` file in this cache carries
  `adjusted_close == close` on every bar). A `.US` daily whose sidecar says
  `close`, or whose sidecar cannot be read, is NOT adjusted and is never
  chosen while an adjusted file exists — the row's own remedy: *"never
  silently to an unadjusted one."*
* **Among adjusted candidates the NEWEST wins** (last bar date); on a tie the
  `_ohlcv` file, so the choice on a tie is byte-identical to the old order.
* **A raw-only stem is returned RAW and SAYS SO** (`state == RAW_ONLY`): the
  old fallback, kept, and named instead of silent. Nothing here refuses — a
  record records (`hypothesis_registry`'s principle); the caller that wants a
  refusal reads `adjusted`.
* **Every read names the file it stood on, the file it superseded, each
  file's last bar and the vintage it was fetched on** (`fetched_on`), so a
  record can be reproduced from the file it names rather than from whichever
  file wins today (Croushore & Stark 2001: a result depends on the vintage it
  was computed on).

WHAT IT DOES NOT DO, STATED. It does not refetch anything (the data layer
owns fetches; a frozen file stays frozen and simply stops winning). It does
not change `held_book.load_adjusted_series` or `measure_strategy_metrics.
_series`: both carry the same defect on the MONEY PATH (g4's held book and
T2's published metrics replay AMD through 2026-09-01 and BTC through
2026-09-02 today, measured), and moving them moves numbers in a decision
path — a HALT class of the drill's step 6, logged as its own fault through
the door rather than ridden along here.
*(Dated note 2026-10-17: that fault, CL-279, was RULED by Hussain — "switch
to option a", ledger addendum 751 — and BUILT under addendum 777: both
money-path readers now call `resolve`, and `cache_provenance.data_file_for`
asks it too, with the before/after on the record first
(`artifacts/cl279_money_path_source_2026-10-17/before_after.json`). The
paragraph above is kept as what this module did not do when it was built.)*

DETERMINISM: no clock, no randomness; dates are read from the files.
"""
from __future__ import annotations

import csv
import json
import pathlib
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import provenance as pv
from .cache_provenance import CANDIDATE_SUFFIXES as _CANDIDATES

#: The two files the estate's adjusted-series readers know, in the OLD order
#: (read from `cache_provenance`, so there is one spelling). Here it is the
#: CANDIDATE SET and the tie-break, not a preference — since CL-279 (addendum
#: 751) it is that in `cache_provenance` too.
CANDIDATE_SUFFIXES = _CANDIDATES

ADJUSTED_NEWEST = "ADJUSTED_NEWEST"   # an adjusted file was chosen, the newest
RAW_ONLY = "RAW_ONLY"                 # no adjusted file: the raw one, named
ABSENT = "ABSENT"                     # no candidate file at all
STATES = (ADJUSTED_NEWEST, RAW_ONLY, ABSENT)

#: Why a candidate counts as adjusted (or not). Each is a reading of the
#: file's own record, so a report can print the reason beside the choice.
VENDOR_ADJUSTED_COLUMN = "adjusted_close column (vendor ohlcv+adj)"
SIDECAR_FIELD_ADJUSTED = "sidecar field=adjusted_close (vendor adjusted close)"
NO_CORPORATE_ACTIONS = ("asset class carries no corporate actions "
                        "(split_records.applies_to is False): raw is adjusted")
SIDECAR_FIELD_RAW = "sidecar field is a raw close on an equity"
SIDECAR_UNREADABLE = "sidecar absent, ambiguous or malformed: adjustedness unknown"
ROWS_UNREADABLE = "no parseable (date, value) rows"


@dataclass(frozen=True)
class Candidate:
    """One cached file that could answer `stem`, read from its own record."""
    suffix: str
    path: str
    column: str
    adjusted: Optional[bool]       # None: unknown — treated as NOT adjusted
    adjusted_basis: str
    bars: int
    data_through: Optional[str]    # the last bar's date, ISO, or None
    fetched_on: Optional[str]      # the sidecar's vintage, or None
    symbol: Optional[str]          # the sidecar's symbol, or None

    @property
    def eligible(self) -> bool:
        return self.adjusted is True and self.bars > 0

    def as_dict(self) -> dict:
        return {"suffix": self.suffix, "file": pathlib.Path(self.path).name,
                "column": self.column, "adjusted": self.adjusted,
                "adjusted_basis": self.adjusted_basis, "bars": self.bars,
                "data_through": self.data_through, "fetched_on": self.fetched_on,
                "symbol": self.symbol}


@dataclass(frozen=True)
class AdjustedSource:
    """What a reader stood on, and what it passed over."""
    stem: str
    state: str
    chosen: Optional[Candidate]
    rows: List[Tuple[str, float]]
    superseded: Tuple[Candidate, ...] = ()
    ineligible: Tuple[Candidate, ...] = ()
    reason: str = ""
    #: F03 / CL-1026: what `vendor_non_trading.drop` did to an `_ohlcv`
    #: file's rows (None where the `_daily` file was chosen: the rule does
    #: not run there, the daily product already omits those dates).
    non_trading: Optional[dict] = None
    #: F70 / CL-1442 (PROVISIONAL, R-CL1442-1 (a)): the chosen adjusted
    #: equity series read at its own split records
    #: (`series/adjusted_breaks`), where a break was found; None where the
    #: reading did not run or found none.
    breaks: Optional[dict] = None

    @property
    def adjusted(self) -> bool:
        return self.state == ADJUSTED_NEWEST

    @property
    def data_through(self) -> Optional[str]:
        return self.chosen.data_through if self.chosen else None

    def as_record(self) -> dict:
        """The block a record carries so it can be reproduced from the file
        it names (never from whichever file wins at read time)."""
        rec = {"state": self.state, "reason": self.reason,
               "chosen": self.chosen.as_dict() if self.chosen else None,
               "superseded": [c.as_dict() for c in self.superseded],
               "ineligible": [c.as_dict() for c in self.ineligible]}
        if self.non_trading is not None:      # CL-1026: only where the rule ran
            rec["non_trading"] = self.non_trading
        if self.breaks is not None:           # CL-1442: only where a break was read
            rec["breaks"] = self.breaks
        return rec


def symbol_from_stem(stem: str) -> str:
    """The vendor symbol a cache stem was written from — the inverse of the
    writer's `symbol.replace("/", "-").replace(".", "_")` where the last `_`
    was the dot (`AMD_US` -> `AMD.US`, `BTC-USD_CC` -> `BTC-USD.CC`). Used
    only where a sidecar does not say; a sidecar's `symbol` is preferred."""
    head, sep, tail = stem.rpartition("_")
    return f"{head}.{tail}" if sep else stem


def _read_sidecar(path: pathlib.Path) -> Tuple[Optional[dict], str]:
    try:
        side, _spelling = pv.resolve_sidecar(path)
    except (pv.ProvenanceAbsent, pv.ProvenanceAmbiguous) as exc:
        return None, f"{type(exc).__name__}"
    try:
        # CL-807 (a): share-delete, as every cache reader (CL-351); a plain
        # open here held the sidecar against a publish's rename, unseen by
        # the census until it read sidecar targets.
        from adaptive_apex.runtime.durable_replace import read_shared_text
        rec = json.loads(read_shared_text(side, encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, f"{type(exc).__name__}"
    if not isinstance(rec, dict):
        return None, "sidecar is not a JSON object"
    return rec, "ok"


def _rows(path: pathlib.Path, column: str) -> List[Tuple[str, float]]:
    out: List[Tuple[str, float]] = []
    try:
        with path.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                value = r.get(column)
                if column == "adjusted_close" and value in (None, "", "None"):
                    value = r.get("close")          # the old readers' fallback
                try:
                    out.append((str(r["date"])[:10], float(value)))
                except (KeyError, TypeError, ValueError):
                    continue
    except OSError:
        return []
    return sorted(out)


def _no_actions(symbol: Optional[str], stem: str) -> bool:
    from ..data_vendors import split_records as sr
    return not sr.applies_to(symbol or symbol_from_stem(stem))


def candidates(stem: str, cache_dir) -> List[Candidate]:
    """Every candidate file for `stem` in the OLD order, each read from its
    own record. Absent files are not listed."""
    cache = pathlib.Path(cache_dir)
    out: List[Candidate] = []
    for suffix in CANDIDATE_SUFFIXES:
        path = cache / f"{stem}{suffix}"
        if not path.exists():
            continue
        side, side_state = _read_sidecar(path)
        symbol = (side or {}).get("symbol") if side else None
        fetched_on = (side or {}).get("fetched_on") if side else None
        if suffix == "_ohlcv.csv":
            column, adjusted, basis = "adjusted_close", True, VENDOR_ADJUSTED_COLUMN
        else:
            column = "value"
            if side is None:
                if _no_actions(None, stem):
                    adjusted, basis = True, NO_CORPORATE_ACTIONS + f" ({side_state})"
                else:
                    adjusted, basis = None, SIDECAR_UNREADABLE + f" ({side_state})"
            elif side.get("field") == "adjusted_close":
                adjusted, basis = True, SIDECAR_FIELD_ADJUSTED
            elif _no_actions(symbol, stem):
                adjusted, basis = True, NO_CORPORATE_ACTIONS
            else:
                adjusted, basis = False, SIDECAR_FIELD_RAW + f" (field={side.get('field')!r})"
        rows = _rows(path, column)
        if not rows:
            adjusted, basis = (adjusted if adjusted is False else None), ROWS_UNREADABLE
        out.append(Candidate(suffix, str(path), column, adjusted, basis, len(rows),
                             rows[-1][0] if rows else None, fetched_on, symbol))
    return out


def resolve(stem: str, cache_dir) -> AdjustedSource:
    """The newest ADJUSTED source for `stem`, with everything it passed over.

    Rule, fixed before measuring (R1: chosen a priori, the row's own remedy):
    among candidates whose own record says they are adjusted, the one whose
    last bar is newest; on a tie the `_ohlcv` file (the old order, so a tie
    reads exactly as before). A raw file is never chosen while an adjusted
    one exists, however much newer. With no adjusted candidate the raw one is
    returned as `RAW_ONLY` — the old fallback, named.
    """
    cands = candidates(stem, cache_dir)
    if not cands:
        return AdjustedSource(stem, ABSENT, None, [], reason="no candidate file")
    eligible = [c for c in cands if c.eligible]
    if eligible:
        # newest last bar; tie -> the earlier suffix in the old order
        order = {s: i for i, s in enumerate(CANDIDATE_SUFFIXES)}
        chosen = max(eligible, key=lambda c: (c.data_through or "", -order[c.suffix]))
        superseded = tuple(c for c in eligible if c is not chosen)
        ineligible = tuple(c for c in cands if not c.eligible)
        why = (f"newest adjusted source: {pathlib.Path(chosen.path).name} through "
               f"{chosen.data_through}")
        if superseded:
            why += "; superseded " + ", ".join(
                f"{pathlib.Path(c.path).name} through {c.data_through}" for c in superseded)
        if ineligible:
            why += "; not eligible " + ", ".join(
                f"{pathlib.Path(c.path).name} ({c.adjusted_basis})" for c in ineligible)
        rows, nt = _rows(pathlib.Path(chosen.path), chosen.column), None
        if chosen.suffix == "_ohlcv.csv":
            # F03 / CL-1026: a bar the vendor's own two records agree was no
            # trading day (zero volume here, absent from its daily product)
            # is dropped and recorded. NOVO-B.CO's 55 holiday bars, 48 at 2x,
            # reached this reader whenever the tie took `_ohlcv`.
            from . import vendor_non_trading as _vnt
            sib = next((c for c in cands if c.suffix != "_ohlcv.csv" and c.bars > 0), None)
            rows, nt = _vnt.drop(
                rows, _vnt.read_volumes(chosen.path),
                [d for d, _ in _rows(pathlib.Path(sib.path), sib.column)] if sib else None,
                sibling=pathlib.Path(sib.path).name if sib else "")
            if nt["state"] == _vnt.DROPPED:
                why += (f"; {len(nt['dropped'])} vendor non-trading day(s) dropped "
                        f"(zero volume, absent from {nt['sibling']}; CL-1026)")
        rows, br = _read_breaks(stem, chosen, rows, cache_dir)
        if br is not None:
            if br["state"] != "CUT":
                why += "; split break(s) read, none cut (CL-1442)"
            elif br["served_cut"]:
                why += (f"; {br['withheld']} bar(s) before {br['served_from']} withheld "
                        "at a split break (CL-1442)")
            else:
                why += (f"; split break at {br['served_from']} DECLARED, served whole "
                        "(CL-1442 cut switch off)")
        return AdjustedSource(stem, ADJUSTED_NEWEST, chosen, rows,
                              superseded, ineligible, why, nt, br)
    raw = [c for c in cands if c.bars > 0]
    if raw:
        chosen = raw[-1]      # the daily file: the only raw candidate the order knows
        return AdjustedSource(
            stem, RAW_ONLY, chosen, _rows(pathlib.Path(chosen.path), chosen.column),
            (), tuple(c for c in cands if c is not chosen),
            f"RAW ONLY: {pathlib.Path(chosen.path).name} ({chosen.adjusted_basis}); "
            "no adjusted source exists for this stem")
    return AdjustedSource(stem, ABSENT, None, [], (), tuple(cands),
                          "every candidate file is unreadable")


def _read_breaks(stem: str, chosen: Candidate, rows, cache_dir):
    """F70 / CL-1442 (PROVISIONAL, R-CL1442-1 (a)): (rows as served, the
    reading's record or None). An adjusted EQUITY series is read at its own
    split records and cut at its newest break no second reference refutes
    (`series/adjusted_breaks`); a non-equity, a clean series or an unreadable
    reading is returned as read, with None."""
    symbol = chosen.symbol or symbol_from_stem(stem)
    if _no_actions(symbol, stem) or not rows:
        return rows, None
    from ..data_vendors import split_records as sr
    from . import adjusted_breaks as ab
    kind = "ohlcv" if chosen.suffix == "_ohlcv.csv" else "daily"
    try:
        reading = sr.adjusted_break_reading(symbol, rows, kind=kind, cache=cache_dir)
    except Exception:                                  # noqa: BLE001
        return rows, None
    if reading is None or not reading.breaks:
        return rows, None
    rec = dict(reading.as_record(), served_cut=bool(ab.CUT_SERVED))
    return (ab.cut(rows, reading) if ab.CUT_SERVED else rows), rec


def load(stem: str, cache_dir) -> List[Tuple[str, float]]:
    """`(date, close)` rows from the newest adjusted source — the drop-in for
    the old readers, which returned rows without saying which file."""
    return resolve(stem, cache_dir).rows


def legacy_load(stem: str, cache_dir) -> List[Tuple[str, float]]:
    """The OLD rule, kept callable so a gate can measure the two side by
    side: `_ohlcv` whenever it has rows, else `_daily`. Never a reader's
    choice — the plant's."""
    cache = pathlib.Path(cache_dir)
    rows = _rows(cache / f"{stem}_ohlcv.csv", "adjusted_close")
    if rows:
        return rows
    return _rows(cache / f"{stem}_daily.csv", "value")


def summary_lines(reads: Dict[str, AdjustedSource]) -> List[str]:
    """One line per label for a report."""
    out = []
    for label in sorted(reads):
        r = reads[label]
        if r.chosen is None:
            out.append(f"{label:8s} {r.state}: {r.reason}")
            continue
        out.append(f"{label:8s} {r.state} {pathlib.Path(r.chosen.path).name} "
                   f"through {r.data_through} (fetched {r.chosen.fetched_on}); "
                   + ("superseded " + ", ".join(
                       f"{pathlib.Path(c.path).name}@{c.data_through}" for c in r.superseded)
                      if r.superseded else "no other adjusted source"))
    return out
