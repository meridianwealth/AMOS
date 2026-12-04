"""What a family's a-priori turnover figure IS: its unit, basket, bar size, date and script, carried as DATA
beside the value, and a verifying trace of the code it was measured on (F260 / CL-955, CL-965; R-CL955-1).

THE DEFECT THIS CLOSES. `loop_background.TURNOVER` said every entry was *"position flips per bar ... over six
cached series"*. Six entries were not: they were addendum 99's Phase-1 RUN STARTS on the ETF basket
(R-CL955 F2, reproduced to four decimals), so F254's flips-to-trips halving converted them a second time
(CL-965), and the halving was shown NOT conservative beyond two baskets (R-CL955 E1: 12-16% of cached series,
up to 6.4x). The comment beside the value was the only label, and a comment is not read by a converter
(Huang et al. 2024; Danish et al. 2024; VIM 1.19: a quantity value is a number AND its reference).

RULED. Hussain, ledger addendum 1609 (R-CL955-1), *"yes"*: re-measure the six run-start entries in flips per
bar on their own basket; each entry labelled with unit, basket, bar size, date and script; a sealed trace
test; no schedule.

WHAT THIS MODULE HOLDS, and nothing else:

* `TurnoverBasis` — one entry's label, as fields a converter reads.
* `flips_per_bar` — the one count every entry in unit `flips` is measured by: position changes of the
  family's GRID candidate, stepped through `StepView` from `WARMUP`, exactly as R-CL955 step 1 counted it.
* `rule_trace` — R-CL955 E2's trace TF: sha256 over the `ast.dump` of the rule, of every module helper it
  reaches transitively in its OWN module, and of the candidate. E2 measured it: 0 missed of 155 mutations
  that moved flips, 0 alarms on 120 formatting-only edits; a rule-only trace missed 14 of 14 helper edits.
* `trips_prior` / `withheld` — the per-unit conversion. Only a `flips` entry converts (halved, exact for a
  long-or-flat rule, `data_gate.FLIPS_PER_COMPLETED_TRIP`); any other unit is REFUSED, never guessed.

No clock is read (S8): every date here is data written by the measurement that made it.
"""
from __future__ import annotations

import ast
import hashlib
import inspect
import statistics
import sys
import textwrap
from dataclasses import dataclass, field
from typing import Callable, Mapping, Optional, Sequence

from adaptive_apex.research.data_gate import DataGateMisuse, completed_trips_prior
from adaptive_apex.research.stepping_view import StepView

#: The units an entry may be in. Only `flips` converts to completed round trips. R1 - BASIS: chosen a priori
#: as the unit the gate's one conversion (`data_gate.completed_trips_prior`) is defined on; `phase1_run_starts`
#: is named so a figure in it is recognised and refused, never halved (R-CL955 E1).
UNITS = {
    "flips": "position changes per bar of the family's GRID candidate (StepView path, from WARMUP)",
    "phase1_run_starts": ("addendum 99's in-market run starts per bar of the strategy return series; NOT a "
                          "fixed fraction of a completed trip (R-CL955 E1: up to 6.4x flips)"),
}

#: F260 / CL-1067 (2026-12-04): `mean` added; the ten 2026-09-01 entries are the MEAN of the per-name rates
#: (measured: 8 of 10 equal to four decimals on the series cut at 2026-09-01), which a `pooled` label misread.
AGGREGATES = ("pooled", "median", "mean")


@dataclass(frozen=True)
class TurnoverBasis:
    """One `TURNOVER` entry's label: what the number is, measured on what, when, by what.

    * `unit` — a key of `UNITS`.
    * `basket` — the names measured; `source` says where their bars came from: `frozen` (the ETF price
      artefacts tracked in git, reproducible in the sealed suite) or `cache` (the live data cache).
    * `bar_size` — the bar the figure is PER.
    * `window` — the last N bars of each name, or None for the whole series.
    * `aggregate` — `pooled` (all flips over all bars), `median` or `mean` (of the per-name rates).
    * `through` — the series cut the figure was measured on (bars dated BEFORE it), or None for whatever the
      series holds when it is re-run.
    * `measured` — the date the figure in the table was measured (ISO).
    * `script` — the committed script that reproduces it.
    * `note` — where the record of the measurement is, and anything a reader must know.
    """
    unit: str
    basket: tuple
    source: str
    bar_size: str
    window: Optional[int]
    aggregate: str
    measured: str
    script: str
    note: str = ""
    reproduced: tuple = field(default=())
    through: Optional[str] = None

    def __post_init__(self):
        if self.unit not in UNITS:
            raise ValueError(f"unknown turnover unit {self.unit!r}; known: {sorted(UNITS)}")
        if self.aggregate not in AGGREGATES:
            raise ValueError(f"unknown aggregate {self.aggregate!r}")
        if self.source not in ("frozen", "cache"):
            raise ValueError(f"unknown source {self.source!r}")
        if not self.basket:
            raise ValueError("a turnover figure measured on no basket is not a measurement")

    def as_record(self) -> dict:
        return {"unit": self.unit, "basket": list(self.basket), "source": self.source,
                "bar_size": self.bar_size, "window": self.window, "aggregate": self.aggregate,
                "measured": self.measured, "script": self.script, "note": self.note, "through": self.through}


# ---------------------------------------------------------------- the count

def flips_of_series(fn: Callable, series: Sequence, cand, warmup: int) -> tuple:
    """(flips, bars) of one name: the candidate stepped through `StepView` from `warmup`."""
    pos = flips = n = 0
    for i in range(warmup, len(series)):
        nxt = fn(StepView(series, i), i, cand, pos)
        flips += nxt != pos
        pos, n = nxt, n + 1
    return flips, n


def flips_per_bar(fn: Callable, cand, series_by_name: Mapping, *, warmup: int,
                  window: Optional[int] = None, aggregate: str = "pooled",
                  through: Optional[str] = None) -> dict:
    """The figure, aggregated over the basket as the basis says, with each name's count beside it.

    `window` keeps the last `window` bars of each name AFTER the warm-up is prepended, so every counted bar
    has its full look-back. `through` drops every bar dated on or after it (rows are (date, ...) tuples)."""
    per = {}
    for name in sorted(series_by_name):
        s = list(series_by_name[name])
        if through is not None:
            s = [r for r in s if r[0] < through]
        if window is not None:
            s = s[-(window + warmup):]
        per[name] = flips_of_series(fn, s, cand, warmup)
    rates = [f / n for f, n in per.values() if n]
    tf, tn = sum(f for f, _ in per.values()), sum(n for _, n in per.values())
    if aggregate == "pooled":
        value = tf / tn if tn else None
    elif aggregate == "median":
        value = statistics.median(rates) if rates else None
    elif aggregate == "mean":
        value = statistics.fmean(rates) if rates else None
    else:
        raise ValueError(f"unknown aggregate {aggregate!r}")
    return {"value": value, "flips": tf, "bars": tn,
            "per_name": {k: {"flips": f, "bars": n} for k, (f, n) in per.items()}}


# ---------------------------------------------------------------- the verifying trace (R-CL955 E2, TF)

def _source(obj) -> str:
    return textwrap.dedent(inspect.getsource(obj))


def _module_helpers(tree, mod) -> list:
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            obj = getattr(mod, node.id, None)
            if inspect.isfunction(obj) and obj.__module__ == mod.__name__ and node.id not in names:
                names.append(node.id)
    return names


def helper_closure(fn: Callable) -> list:
    """Every function of the rule's OWN module that the rule reaches, transitively, by name."""
    mod = sys.modules[fn.__module__]
    seen, todo = [], [fn.__name__]
    while todo:
        cur = todo.pop()
        for h in _module_helpers(ast.parse(_source(getattr(mod, cur))), mod):
            if h != fn.__name__ and h not in seen:
                seen.append(h)
                todo.append(h)
    return sorted(seen)


def rule_trace(fn: Callable, cand) -> str:
    """TF: sha256 of the rule's AST, its transitive own-module helpers' ASTs (sorted by name) and the
    candidate. A comment or blank line does not move it; a changed literal, helper or candidate does."""
    mod = sys.modules[fn.__module__]
    members = [fn.__name__] + helper_closure(fn)
    parts = [ast.dump(ast.parse(_source(getattr(mod, n)))) for n in members]
    cand_repr = repr(sorted(cand.items())) if isinstance(cand, Mapping) else repr(cand)
    return hashlib.sha256(("\x00".join(parts) + "\x00" + cand_repr).encode()).hexdigest()


def stale_traces(table: Mapping, traces: Mapping, single: Mapping, grids: Mapping) -> dict:
    """{family: why} for every entry whose code no longer matches the trace pinned when it was measured,
    or that has no trace at all. Empty means every figure still describes the code that runs."""
    out = {}
    for fam in sorted(table):
        pinned = traces.get(fam)
        if pinned is None:
            out[fam] = "no trace pinned"
            continue
        if fam not in single or fam not in grids:
            out[fam] = "rule or GRID candidate no longer defined"
            continue
        now = rule_trace(single[fam], grids[fam][1])
        if now != pinned:
            out[fam] = (f"rule, helper or candidate changed since the figure was measured "
                        f"(pinned {pinned[:12]}, now {now[:12]}): re-measure with the entry's script")
    return out


# ---------------------------------------------------------------- the per-unit conversion

def withheld(bases: Mapping) -> dict:
    """{family: reason} for every entry not in `flips`: such an entry gets NO converted reading."""
    return {f: (f"turnover unit {b.unit!r} is not flips (CL-965): it does not convert to completed round "
                f"trips by halving, so no reading is made")
            for f, b in sorted(bases.items()) if b.unit != "flips"}


def trips_prior(family: str, table: Mapping, bases: Mapping) -> float:
    """The family's a-priori turnover in COMPLETED round trips per bar, read through its stated unit.
    REFUSES an entry with no basis or in a unit other than `flips` (CL-965: never a second halving)."""
    b = bases.get(family)
    if b is None:
        raise DataGateMisuse(f"{family}: turnover entry carries no basis, so its unit is unknown")
    if b.unit != "flips":
        raise DataGateMisuse(f"{family}: turnover unit {b.unit!r} does not convert to completed trips")
    return completed_trips_prior(table[family])
