r"""Data we HAVE against data we NEED, one row per (instrument, interval).

`HC-DQ-6` (register D06, ledger addendum 428). The pin, verbatim: **"One
table, one row per (instrument, interval): HAVE from the profile, NEED from
a declared requirement, and SHORTFALL derived — never a reading with no
requirement beside it, and a requirement nobody declared is NAMED, never
defaulted to zero."**

Addendum 428's load-bearing clause is the last one. Defaulting an
undeclared requirement to zero *"would render every instrument adequate,
which is the same silent-pass shape `HC-DQ-3` refuses for staleness and
`G02` refuses for a missing profile"*. So `UNDECLARED` is a state here, not
an absence, and it is NAMED.

WHY THE HAVE SIDE IS NOT `data_profile`
=======================================
Addendum 428 names `prospecting/data_profile.py` as the HAVE side, and that
is right about the readings and wrong about the key.
`data_profile.load_sidecars` is keyed on **symbol alone** and deliberately
collapses intervals — its own docstring says *"a symbol has one sidecar per
interval and the question here is what the estate holds, not what one
interval holds"*. It therefore cannot produce the row this pin asks for, and
it is left alone rather than widened.

The sidecars themselves carry the interval, so this module reads them at
`(symbol, interval)` granularity, the same granularity
`data_vendors/freshness.py` already uses.

THE INTERVAL IS NOT ALWAYS READABLE, AND IS NEVER DEFAULTED
============================================================
Measured over `data/cache/` on 2026-09-30, 3,087 sidecars:

      1,894   carry an explicit `interval` field (946 at 15m, 948 at 1h)
      1,059   carry none, and the FILENAME suffix is `daily`
        134   carry none, and the filename suffix is `ohlcv` — which is a
              content type and not an interval at all

So the interval resolves from the sidecar, else from a filename suffix that
is a **recognised interval token**, else it is `INTERVAL_UNREADABLE` and the
pair is NAMED. Those 134 are not readable as anything and are not read as
daily.

**This differs deliberately from `freshness.assess`**, which does
`interval = str(sidecar.get("interval") or "1d")` and so treats all 1,193 as
daily. That is defensible there — freshness asks how far behind a series is,
and a wrong interval makes the span wrong but still computes something. It
is not defensible here, because the interval is what SELECTS the
requirement, and picking the daily requirement for a series that may be
intraday is the silent pass the pin forbids. `freshness` is not changed:
that is a different row's business.

THE LITERALS ARE REFERENCED, NEVER COPIED
==========================================
Every figure in `DECLARED_NEEDS` is IMPORTED from the module that owns it. A
second copy of 504 in this file would be R-002's shape — two sources for one
number, drifting apart silently — which is the defect this whole programme
exists to fix. `tests/test_data_need.py` additionally pins that the bare
inline `504` in `scripts/loop_background.py` still equals
`data_gate.MIN_HISTORY_BARS`, so the day someone edits one and not the
other, a test says so.

WHAT THIS MECHANISM DOES THAT THE PIN DOES NOT ASK FOR
=======================================================
R3 requires stating it. The pin asks for HAVE, NEED, SHORTFALL and a NAMED
undeclared requirement. This module also reports **whether a declared
requirement's basis belongs to the interval it is being applied at**, and
that is the defect the census actually exposed:

`research/data_gate.py`'s `MIN_HISTORY_BARS = 504` is derived, in its own
words, as *"one trading year plus the estate's standard warm-up (252 +
252)"* — a **daily-bar** derivation. `scripts/loop_background.py:1065`
applies the same 504 as a bare literal to whatever series a cell holds, at
whatever interval it hunts. 504 daily bars is two years. 504 fifteen-minute
bars is about five trading days. The figure is identical and the requirement
it expresses is not, so a row governed by an interval-blind requirement is
flagged `interval_blind` rather than presented as a clean NEED.

Nothing is repriced by this and no gate changes. The flag is a reading.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.data_vendors.freshness import INTERVAL_SECONDS
from adaptive_apex.health.ledger import CheckReceipt
from adaptive_apex.research.data_gate import MIN_HISTORY_BARS
from adaptive_apex.prospecting.sentinel import MIN_BARS as SENTINEL_MIN_BARS

#: Where the table lands. Basename declared here, joined by the caller, so
#: a test can point it somewhere else without writing into `data/health/`.
REPORT_BASENAME = "data_need.json"

#: Interval tokens a filename may legitimately carry. Derived from
#: `freshness.INTERVAL_SECONDS` rather than restated: that mapping is the
#: estate's only per-interval declaration and this must not become a second
#: one.
INTERVAL_TOKENS = tuple(sorted(INTERVAL_SECONDS))

#: The two spellings of one trading day that both appear on disk. Declared
#: because `freshness.INTERVAL_SECONDS` carries both and a requirement that
#: governs one must govern the other.
DAILY_SPELLINGS = ("1d", "daily")

SATISFIED = "SATISFIED"
SHORT = "SHORT"
UNDECLARED = "UNDECLARED"
INTERVAL_UNREADABLE = "INTERVAL_UNREADABLE"
HAVE_UNREADABLE = "HAVE_UNREADABLE"

NEED_STATES = (SATISFIED, SHORT, UNDECLARED, INTERVAL_UNREADABLE,
               HAVE_UNREADABLE)


class DataNeedMisuse(Exception):
    """A need table was asked for in a way that cannot produce a real answer."""


@dataclass(frozen=True)
class Need:
    """One declared data requirement, its owner, and what it rests on.

    `consumer` is the module that IMPOSES the floor — the thing that refuses
    when it is not met. `constant` names where the figure lives, so a reader
    can go and check it. `basis` is R1's provenance, carried verbatim from
    the owner's own comment rather than paraphrased.

    `basis_interval` is the interval the figure was DERIVED at.
    `intervals` is where it is APPLIED. Where those differ, the requirement
    is interval-blind at that interval — see the module note.
    """
    name: str
    consumer: str
    constant: str
    bars: int
    basis: str
    basis_interval: str
    intervals: Tuple[str, ...]

    def governs(self, interval: str) -> bool:
        return interval in self.intervals

    def blind_at(self, interval: str) -> bool:
        """Is this figure being applied at an interval it was not derived at?"""
        if interval == self.basis_interval:
            return False
        if (interval in DAILY_SPELLINGS
                and self.basis_interval in DAILY_SPELLINGS):
            return False
        return True


#: Every declared data requirement in this estate, with its owner.
#:
#: There are three, and that is the finding as much as the table is: a repo
#: with dozens of minimum-observation literals declares exactly three floors
#: on HISTORY DEPTH per (instrument, interval), and one of them is a bare
#: inline literal with no constant behind it.
DECLARED_NEEDS: Tuple[Need, ...] = (
    Need(
        name="sentinel volatility floor",
        consumer="adaptive_apex/prospecting/sentinel.py",
        constant="prospecting.sentinel.MIN_BARS",
        bars=SENTINEL_MIN_BARS,
        basis="chosen a priori, one trading year of daily bars; the owner "
              "marks it provisional until the router measures what sentinel "
              "coverage actually needs",
        basis_interval="daily",
        intervals=DAILY_SPELLINGS,
    ),
    Need(
        name="data gate history floor",
        consumer="adaptive_apex/research/data_gate.py",
        constant="research.data_gate.MIN_HISTORY_BARS",
        bars=MIN_HISTORY_BARS,
        basis="chosen a priori at one trading year plus the estate's "
              "standard warm-up (252 + 252)",
        basis_interval="daily",
        intervals=DAILY_SPELLINGS,
    ),
    Need(
        name="creation hunt gate",
        consumer="scripts/loop_background.py (the bare inline `< 504` at the "
                 "per-interval series check)",
        constant="research.data_gate.MIN_HISTORY_BARS, IMPORTED as "
                 "scripts.loop_background.HUNT_FLOOR_DAILY_BARS and "
                 "expressed per interval by hunt_floor_bars() "
                 "(2026-10-02, X18/R7, ledger addendum 494). It was a "
                 "BARE LITERAL until then, and the first attempt to "
                 "fix the interval-blindness replaced it with a THIRD "
                 "copy of 504; tests/test_data_need.py caught that, so "
                 "the floor is now derived from the owner",
        bars=MIN_HISTORY_BARS,
        basis="the data gate's 252 + 252 daily derivation, carried to each "
              "interval as the SAME SPAN rather than the same bar count "
              "(X18/R7, 2026-10-02): 504 days at every interval, so 15m "
              "asks 48,384 bars where the bare literal asked 504 — 5.25 "
              "days. It WAS interval-blind away from daily, which is what "
              "addendum 378 measured as 98.1% of intraday cells dying on "
              "DATA with none ever reaching a gate",
        basis_interval="daily",
        intervals=("15m", "1h", "4h", "8h") + DAILY_SPELLINGS,
    ),
)


@dataclass(frozen=True)
class Row:
    """One (instrument, interval): what is held, what is required, the gap.

    `shortfall` is `None` wherever it could not be DERIVED — an undeclared
    requirement, an unreadable interval, an unreadable bar count. It is
    never 0 in those cases, because 0 reads as "nothing missing".
    """
    symbol: str
    interval: str
    have_bars: Optional[int]
    need_bars: Optional[int]
    need_name: str
    need_consumer: str
    shortfall: Optional[int]
    state: str
    interval_blind: bool
    reason: str

    @property
    def satisfied(self) -> bool:
        """True only on a row that was MEASURED against a declared need.

        Deliberately not `state != SHORT`: three of the five states are
        neither satisfied nor short, and collapsing them is the silent pass.
        """
        return self.state == SATISFIED


def interval_of(sidecar: dict, filename: str = "") -> Tuple[str, bool]:
    """The interval, and whether it was READABLE.

    Sidecar field first, then a filename suffix that is a recognised
    interval token. Anything else is unreadable and says so — never
    defaulted. `data/cache/<SYM>_ohlcv.provenance.json` is the live case:
    `ohlcv` is a content type, and 134 sidecars carry it.
    """
    declared = sidecar.get("interval")
    if declared is not None and str(declared).strip():
        token = str(declared).strip()
        return token, token in INTERVAL_SECONDS

    stem = os.path.basename(str(filename))
    for suffix in (".provenance.json", ".json"):
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
            break
    if "_" in stem:
        token = stem.rsplit("_", 1)[-1]
        return token, token in INTERVAL_SECONDS
    return "", False


def needs_for(interval: str,
              needs: Sequence[Need] = DECLARED_NEEDS) -> List[Need]:
    """Every declared requirement that governs this interval."""
    return [n for n in needs if n.governs(interval)]


def governing(interval: str,
              needs: Sequence[Need] = DECLARED_NEEDS) -> Optional[Need]:
    """The requirement a row is measured against: the STRICTEST that governs.

    Strictest rather than first-declared, and the reason is that a row
    satisfying the loosest of several live floors is not ready — the
    stricter consumer still refuses it. Ties break on the name so the choice
    is deterministic, per the determinism rule.
    """
    live = needs_for(interval, needs)
    if not live:
        return None
    return sorted(live, key=lambda n: (-n.bars, n.name))[0]


def assess(sidecar: dict, filename: str = "",
           needs: Sequence[Need] = DECLARED_NEEDS) -> Row:
    """One sidecar to one row. Reads; decides nothing beyond the states."""
    symbol = str(sidecar.get("symbol", "?"))
    interval, readable = interval_of(sidecar, filename)

    raw_bars = sidecar.get("bars")
    try:
        have = int(raw_bars) if raw_bars is not None else None
    except (TypeError, ValueError):
        have = None

    if not readable:
        shown = interval or "?"
        return Row(symbol, shown, have, None, "", "", None,
                   INTERVAL_UNREADABLE, False,
                   f"{shown!r} is not a recognised interval token and the "
                   "sidecar declares none — the interval SELECTS the "
                   "requirement, so this pair is NAMED rather than read as "
                   "daily")

    need = governing(interval, needs)
    if need is None:
        return Row(symbol, interval, have, None, "", "", None, UNDECLARED,
                   False,
                   f"no declared requirement governs {interval} — NAMED, "
                   "never defaulted to zero (addendum 428's clause)")

    blind = need.blind_at(interval)
    if have is None:
        return Row(symbol, interval, None, need.bars, need.name,
                   need.consumer, None, HAVE_UNREADABLE, blind,
                   "the sidecar carries no readable bar count, so the "
                   "shortfall cannot be derived — never zero")

    gap = need.bars - have
    if gap > 0:
        return Row(symbol, interval, have, need.bars, need.name,
                   need.consumer, gap, SHORT, blind,
                   f"{have} bar(s) against {need.bars} required by "
                   f"{need.name}; short by {gap}")
    return Row(symbol, interval, have, need.bars, need.name, need.consumer,
               0, SATISFIED, blind,
               f"{have} bar(s) against {need.bars} required by {need.name}")


def scan(cache_dir: str = "data/cache",
         needs: Sequence[Need] = DECLARED_NEEDS) -> List[Row]:
    """Every sidecar on disk to a row. Reads; writes nothing."""
    out: List[Row] = []
    root = Path(cache_dir)
    if not root.is_dir():
        return out
    for path in sorted(root.rglob("*.provenance.json")):
        try:
            from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
            sidecar = json.loads(read_shared_text(path, encoding="utf-8"))
        except Exception:
            continue
        out.append(assess(sidecar, str(path), needs))
    return out


def tally(rows: Iterable[Row]) -> Dict[str, object]:
    """Counts per state, the interval-blind count, and the worst shortfall.

    A bare total is refused for the reason `quote_coverage.coverage_line`
    gives: "1,000 of 3,000" reads as 2,000 things undone when most of them
    are a different fact with a different owner.
    """
    rows = list(rows)
    counts = {s: 0 for s in NEED_STATES}
    blind = 0
    worst: Optional[Row] = None
    for r in rows:
        counts[r.state] = counts.get(r.state, 0) + 1
        if r.interval_blind:
            blind += 1
        if r.state == SHORT and (worst is None
                                 or (r.shortfall or 0) > (worst.shortfall or 0)):
            worst = r
    return {
        "rows": len(rows),
        "counts": counts,
        "interval_blind": blind,
        "worst_shortfall": (
            None if worst is None
            else {"symbol": worst.symbol, "interval": worst.interval,
                  "have_bars": worst.have_bars, "need_bars": worst.need_bars,
                  "shortfall": worst.shortfall, "need": worst.need_name}),
    }


def undeclared_names(rows: Iterable[Row], limit: int = 12) -> List[str]:
    """The pairs carrying no requirement, BY NAME.

    A count alone lets the set stay abstract, which is `quote_coverage`'s
    reason for the same function and addendum 428's reason for the clause.
    """
    names = sorted({f"{r.symbol}@{r.interval or '?'} ({r.state})"
                    for r in rows
                    if r.state in (UNDECLARED, INTERVAL_UNREADABLE)})
    return names[:limit]


def need_line(summary: Dict[str, object]) -> str:
    """The report's own words. One line, and never a bare total."""
    if not summary or not summary.get("rows"):
        return ("DATA HAVE vs NEED (HC-DQ-6): no sidecar was readable — "
                "nothing measured and nothing to name")
    counts = dict(summary["counts"])  # type: ignore[arg-type]
    body = ", ".join(f"{s} {counts[s]}" for s in NEED_STATES if counts.get(s))
    worst = summary.get("worst_shortfall")
    tail = ""
    if worst:
        w = dict(worst)  # type: ignore[arg-type]
        tail = (f", worst {w['symbol']}@{w['interval']} short "
                f"{w['shortfall']} of {w['need_bars']}")
    blind = summary.get("interval_blind") or 0
    return (f"DATA HAVE vs NEED (HC-DQ-6): {body} of {summary['rows']} "
            f"(instrument, interval) row(s){tail}. {blind} row(s) measured "
            "against an interval-blind requirement (504 bars is two years "
            "daily and five days at 15m). A pair with no declared "
            "requirement is NAMED, never defaulted to zero.")


def grade(repo: str, run_on: str, *,
          cache_dir: Optional[str] = None,
          report_path: Optional[str] = None,
          needs: Sequence[Need] = DECLARED_NEEDS,
          ) -> Tuple[List[CheckReceipt], Dict[str, object]]:
    """Tonight's table, its receipts, and the line the report prints.

    `run_on` is threaded, never read from the wall clock — the determinism
    rule. Three receipts, because three distinct conditions can each be
    true or false independently and one merged verdict would hide two of
    them:

      * `HC-DQ-6.table_exists`  — a table was produced at all
      * `HC-DQ-6.declared`      — every readable pair carries a requirement
      * `HC-DQ-6.shortfall`     — no readable pair is short of its own floor

    `GROUNDED` rather than `CAPABILITY`: `capability_receipt` refuses RED by
    the H34 cap, and a pair short of the floor its own consumer enforces is
    a RED condition, not an AMBER one.
    """
    root = cache_dir or os.path.join(repo, "data", "cache")
    rows = scan(root, needs)
    summary = tally(rows)
    counts = dict(summary["counts"])  # type: ignore[arg-type]
    line = need_line(summary)

    note = (f"{summary['rows']} sidecar(s) under {os.path.relpath(root, repo)} "
            f"against {len(needs)} declared requirement(s)")

    def rc(question: str, outcome: str, detail: str) -> CheckReceipt:
        return CheckReceipt(
            run_on=run_on, checker="GROUNDED", component_no=33,
            component_label="Feed verification",
            question_id=f"HC-DQ-6.{question}", outcome=outcome, seed=None,
            inputs_note=note, detail=detail)

    receipts: List[CheckReceipt] = []

    if not rows:
        receipts.append(rc("table_exists", "SKIPPED",
                           "no readable sidecar under the cache directory, so "
                           "no table could be built — a condition, not a "
                           "silence"))
    else:
        receipts.append(rc("table_exists", "GREEN",
                           f"{summary['rows']} (instrument, interval) row(s), "
                           f"each carrying HAVE, NEED and SHORTFALL or the "
                           f"named reason one could not be derived"))

    unnamed = counts.get(UNDECLARED, 0) + counts.get(INTERVAL_UNREADABLE, 0)
    if not rows:
        receipts.append(rc("declared", "SKIPPED",
                           "nothing read, so nothing to declare against"))
    elif unnamed:
        receipts.append(rc(
            "declared", "AMBER",
            f"{unnamed} row(s) carry no declared requirement "
            f"({counts.get(UNDECLARED, 0)} undeclared interval, "
            f"{counts.get(INTERVAL_UNREADABLE, 0)} unreadable interval) and "
            f"are NAMED: {', '.join(undeclared_names(rows)) or 'none'}"))
    else:
        receipts.append(rc("declared", "GREEN",
                           "every readable pair is governed by a declared "
                           "requirement"))

    short = counts.get(SHORT, 0)
    if not rows:
        receipts.append(rc("shortfall", "SKIPPED",
                           "nothing read, so no shortfall is derivable"))
    elif short:
        worst = summary.get("worst_shortfall") or {}
        receipts.append(rc(
            "shortfall", "RED",
            f"{short} row(s) hold less history than the floor their own "
            f"consumer enforces; worst {dict(worst).get('symbol')}@"
            f"{dict(worst).get('interval')} short "
            f"{dict(worst).get('shortfall')} of {dict(worst).get('need_bars')}"))
    else:
        receipts.append(rc("shortfall", "GREEN",
                           "every readable pair meets the strictest "
                           "requirement that governs its interval"))

    meta: Dict[str, object] = {
        "run_on": run_on,
        "line": line,
        "summary": summary,
        "needs": [
            {"name": n.name, "consumer": n.consumer, "constant": n.constant,
             "bars": n.bars, "basis": n.basis,
             "basis_interval": n.basis_interval,
             "intervals": list(n.intervals)}
            for n in needs
        ],
        "undeclared_named": undeclared_names(rows),
        "rows": [
            {"symbol": r.symbol, "interval": r.interval,
             "have_bars": r.have_bars, "need_bars": r.need_bars,
             "need": r.need_name, "consumer": r.need_consumer,
             "shortfall": r.shortfall, "state": r.state,
             "interval_blind": r.interval_blind, "reason": r.reason}
            for r in rows
        ],
    }

    if report_path:
        Path(report_path).parent.mkdir(parents=True, exist_ok=True)
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(Path(report_path), json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8")

    return receipts, meta
