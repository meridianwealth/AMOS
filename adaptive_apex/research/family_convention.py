"""The family convention as one versioned record, and the yearly check on it (F17 /
CL-50, R-CL50-1, RULED by Hussain in ledger addendum 1075, option B).

**THE GAP (R3).** Nothing joined a failed strategy to the next spawn's setting. The
loop read `rs.GRIDS[family][1]` as a bare literal, the spec's re-validation
(`amos_creation_loop_v21.yaml`, `family_conventions`) existed as prose, and
`family_fade` produced a signal nothing consumed.

**WHAT THE RULING BUILDS, AND THE ONE THING IT REFUSES.** The next spawn reads its
convention through `convention()`. Version 1 is the book's values, read from `GRIDS`,
so there is still one copy of them. Each family is re-validated once a year and early on
a whole-family fade, on pooled daily data over a rolling five years. A proposal is
marked only at t >= 3.0 over years. A proposal is a counted trial and a line to
Hussain, and **it changes nothing**: no code path here writes a version. A later
version exists only as a hand-written entry in `config/family_conventions.yaml` naming
his ruling, and the loader refuses one without it. Applying automatically, at any bar,
was refused (options A and C): re-fitting yearly on the trailing three years read t
-2.53 against the book over 275 family-years of real daily data.

**THE BAR, MEASURED** (`research/R-F17-creation-feedback-circuit.md` sections 9 and 11):
on real scores 4 moves in 278 family-years with a next-year effect of t -0.12; on
planted shifts it finds 81% at 0.32 annual Sharpe and 97% at 0.63, about five years
late. The window was chosen after the expanding one proved slow, on the same scores, so
it is not confirmed out of sample, which is the standing reason for applying nothing.

**"DATA AFTER THE CONVENTION'S LAST USE".** The spec's `validate` line, read here as
data after the current version took effect: a live family's convention is used by every
sweep, so the literal reading would leave no data at all (R-CL50-B1, self-resolved,
provisional). Version 1 has no such date, so its window is simply the five years.

**COST:** `COST_ROUND_TRIP` is flat, as the measurement was. DETERMINISM: no clock (the
year comes from the caller's `run_on`), no randomness.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)

#: R1, the ruled bar (addendum 1075 (iii)).
BAR_T = 3.0
#: R1, the ruled window (addendum 1075 (ii)): complete calendar years.
WINDOW_YEARS = 5
#: R1, chosen a priori for the measurement this rule stands on: between the registry's
#: fx and equity schedules. A known gap of the ruling, stated there.
COST_ROUND_TRIP = 0.0020
#: R1, the measurement's own cuts: enough instruments to pool, affordable per sweep,
#: and the floor below which a year's pooled mean is not read.
MAX_INSTRUMENTS = 25
MIN_INSTRUMENTS = 8
MIN_BARS_IN_YEAR = 200
MIN_SERIES_BARS = 1500
#: R1, derived from data: the book's longest look-back is 756 bars (`log_corridor`), so
#: four years before the window lets every member be live by its first year.
LEAD_YEARS = 4
RECORD_NAME = "bg_convention_revalidation.jsonl"
CONFIG_REL = Path("config") / "family_conventions.yaml"

MARKED, QUIET, SHORT, UNMEASURED = "MARKED", "QUIET", "SHORT", "UNMEASURED"
_RULING = re.compile(r"^ADD-\d+$")


class FamilyConventionMisuse(Exception):
    """A convention version that no ruling stands behind, or a family with none."""


@dataclass(frozen=True)
class Convention:
    family: str
    version: int
    candidate: dict
    grid: tuple
    source: str
    effective: Optional[str] = None


def load_versions(text: Optional[str]) -> dict:
    """{family: [version entries]} from the config's text; refuses an unruled one.

    An entry is a governance act: `version` (consecutive from 2), `candidate`, `grid`,
    `ruling` (`ADD-n`) and `effective` (a date)."""
    import yaml
    data = yaml.safe_load(text or "") or {}
    versions = data.get("versions") or {}
    if not isinstance(versions, dict):
        raise FamilyConventionMisuse("`versions` must map a family to its entries")
    for family, entries in versions.items():
        for n, e in enumerate(entries or [], start=2):
            if e.get("version") != n:
                raise FamilyConventionMisuse(f"{family}: versions must run 2, 3, ...; got {e.get('version')!r}")
            if not _RULING.match(str(e.get("ruling") or "")):
                raise FamilyConventionMisuse(
                    f"{family} version {n}: no ruling (`ADD-n`). A convention changes only "
                    "by Hussain's ruling on that one convention (addendum 1075 (iv))")
            if not e.get("candidate") or not e.get("grid") or not e.get("effective"):
                raise FamilyConventionMisuse(f"{family} version {n}: candidate, grid and effective are required")
    return versions


def read_versions(repo) -> dict:
    p = Path(repo) / CONFIG_REL
    return load_versions(p.read_text(encoding="utf-8")) if p.exists() else {}


def in_force(versions: Optional[Mapping], on: Optional[str]) -> dict:
    """The record as it stood on day `on`: every entry whose `effective` is on or before
    `on` (F17 / CL-1624). None reads the whole record, the newest version, as before.

    THE GAP. `convention` took `entries[-1]` with no date and every creation call site
    read the record undated, while the forward (`averaged_position.convention_as_of`,
    CL-663: "a version whose effective date is after `on` was not what the judge ran")
    and the mechanism check read the version in force on the row's date. A ruled
    version therefore took effect at the next process start, not on its ruled day. This
    is the one filter both sides now read, so the two owners cannot disagree."""
    if not on:
        return dict(versions or {})
    day = str(on)[:10]
    out = {}
    for family, entries in (versions or {}).items():
        kept = [e for e in (entries or []) if str(e.get("effective") or "") <= day]
        if kept:
            out[family] = kept
    return out


def convention(family: str, grids: Mapping, versions: Optional[Mapping] = None,
               over: Optional[Mapping] = None, on: Optional[str] = None) -> Convention:
    """The convention the next spawn of `family` carries.

    `grids` is `run_specifications.GRIDS`, the one copy of the book, passed so that
    this library imports no script. `versions` is `read_versions`, empty today.

    `on` (F17 / CL-1624) is the run day: the version IN FORCE on it (`in_force`), so a
    ruled version takes effect on its `effective` date and not before. Without `on` the
    newest version, exactly as before (CL-663's undated pin).

    `over` is a CELL's scope (`family_scope.cell_params`), merged into the candidate
    and every grid point of whichever convention is in force. CL-671 (F17): before
    this a ruled version replaced the book wholesale and the scope, which reached
    only the book, was dropped, so a scoped family's v2 would have been judged on
    the library's baked instrument. Use `family_scope.cell_convention` for a cell;
    without `over` the result is exactly what it always was."""
    entries = in_force(versions, on).get(family)
    if entries:
        e = entries[-1]
        conv = Convention(family, int(e["version"]), dict(e["candidate"]),
                          tuple(dict(g) for g in e["grid"]),
                          f"ruled {e['ruling']}", str(e["effective"]))
    else:
        if family not in grids:
            raise FamilyConventionMisuse(f"{family}: no convention, in the book or the record")
        grid, candidate = grids[family]
        conv = Convention(family, 1, dict(candidate), tuple(grid),
                          "book: run_specifications.GRIDS")
    if not over:
        return conv
    return Convention(family, conv.version, {**conv.candidate, **dict(over)},
                      tuple({**dict(g), **dict(over)} for g in conv.grid),
                      conv.source, conv.effective)


# -------------------------------------------------------------------- the rule
def _t(diffs: Sequence[float]) -> Optional[float]:
    if len(diffs) < 3:
        return None
    m = sum(diffs) / len(diffs)
    sd = math.sqrt(sum((x - m) ** 2 for x in diffs) / (len(diffs) - 1))
    return m / (sd / math.sqrt(len(diffs))) if sd > 0 else None


def key_of(params: Mapping) -> str:
    return json.dumps(dict(params), sort_keys=True)


def window(year: int, effective: Optional[str]) -> List[int]:
    """The complete years the check reads for `year`: the last five, none before the
    current version took effect."""
    first = year - WINDOW_YEARS
    if effective:
        first = max(first, int(str(effective)[:4]) + 1)
    return list(range(first, year))


def revalidate_scores(pooled: Mapping, current: str, year: int,
                      effective: Optional[str] = None) -> dict:
    """The ruled rule on {member key: {year: pooled per-bar Sharpe}}. It decides nothing
    but the word on its own row."""
    years = window(year, effective)
    if len(years) < WINDOW_YEARS:
        return {"state": SHORT, "years": years,
                "reason": f"{len(years)} complete years since the version took effect, below {WINDOW_YEARS}"}
    def has(k, y):
        return y in pooled.get(k, {})
    live = [k for k in pooled if all(has(k, y) for y in years)]
    if current not in live:
        return {"state": SHORT, "years": years,
                "reason": "the current convention has no pooled score in every window year"}
    best = max(live, key=lambda k: (sum(pooled[k][y] for y in years), k))
    if best == current:
        return {"state": QUIET, "years": years, "best": best, "t": None, "mean_diff": 0.0}
    diffs = [pooled[best][y] - pooled[current][y] for y in years]
    t = _t(diffs)
    state = MARKED if t is not None and t >= BAR_T else QUIET
    return {"state": state, "years": years, "best": best, "t": t, "mean_diff": sum(diffs) / len(diffs)}


# ---------------------------------------------------------------- the pooled data
def member_year_sharpes(series: Sequence, fn: Callable, params: Mapping, warmup: int,
                        *, cost: float = COST_ROUND_TRIP) -> Dict[int, float]:
    """{year: per-bar Sharpe} of one member on one (date, close) series; a position held
    from the bar after its decision, and half the round trip charged on each turn."""
    pos, held = 0, 0
    by: Dict[int, list] = defaultdict(list)
    for i in range(warmup, len(series)):
        r = math.log(series[i][1] / series[i - 1][1])
        by[int(series[i][0][:4])].append((r if pos else 0.0) - (cost / 2 if pos != held else 0.0))
        held = pos
        pos = fn(_StepView(series, i), i, params, pos)
    out = {}
    for y, v in by.items():
        if len(v) >= MIN_BARS_IN_YEAR:
            m = sum(v) / len(v)
            sd = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
            out[y] = m / sd if sd > 0 else 0.0
    return out


def pooled_scores(series_by_sym: Mapping, fn: Callable, grid: Sequence, warmup: int) -> dict:
    """{member key: {year: mean Sharpe over instruments}}, where at least
    `MIN_INSTRUMENTS` instruments have that year."""
    out = {}
    for params in grid:
        per_year: Dict[int, list] = defaultdict(list)
        for s in series_by_sym.values():
            for y, sh in member_year_sharpes(s, fn, params, warmup).items():
                per_year[y].append(sh)
        out[key_of(params)] = {y: sum(v) / len(v) for y, v in per_year.items()
                               if len(v) >= MIN_INSTRUMENTS}
    return out


def tried_daily_instruments(trials: Sequence) -> Dict[str, List[str]]:
    """{family: sorted instruments} the pool shows swept on daily bars."""
    from adaptive_apex.research.trial_registry import TrialType
    out: Dict[str, set] = defaultdict(set)
    for t in trials:
        if t.trial_type is TrialType.SWEEP_VARIANT and t.family:
            parts = (t.instrument_bar_size or "").split()
            if len(parts) == 2 and parts[1] == "1d":
                out[t.family].add(parts[0])
    return {k: sorted(v) for k, v in out.items()}


def cached_daily(repo, sym: str, first_year: int) -> Optional[list]:
    """A series from the loop's own daily cache file; never a fetch. Shares delete with
    the cache's publisher (`durable_replace`, the census's rule)."""
    from adaptive_apex.runtime.durable_replace import read_shared_text
    p = Path(repo) / "data" / "cache" / (sym.replace("/", "-").replace(".", "_") + "_daily.csv")
    if not p.exists():
        return None
    rows = []
    for ln in read_shared_text(str(p)).splitlines()[1:]:
        parts = ln.split(",")
        try:
            d, v = parts[0], float(parts[1])
        except (IndexError, ValueError):
            continue
        if v > 0 and int(d[:4]) >= first_year:
            rows.append((d, v))
    return rows


# ------------------------------------------------------------------- the record
def read_record(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    from adaptive_apex.runtime.durable_replace import read_shared_text
    out = []
    for ln in _jsonl_rows.lines(read_shared_text(str(p)).splitlines()):
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
    return out


def choose_due(families: Sequence[str], rows: Sequence[Mapping], year: int,
               fade: Optional[Mapping] = None) -> Optional[tuple]:
    """(family, trigger) for the one family this sweep reads, or None. A family reading a
    whole-family fade goes first, once a year; then any family not yet read this year.
    A raised read is not a read, so it is tried again at the next sweep."""
    done = {(r.get("family"), r.get("year"), r.get("trigger")) for r in rows
            if r.get("state") != "RAISED"}
    read_this_year = {f for f, y, _ in done if y == year}
    for f in sorted(families):
        v = (fade or {}).get(f)
        if isinstance(v, Mapping) and v.get("whole_family_fade") and (f, year, "fade") not in done:
            return f, "fade"
    for f in sorted(families):
        if f not in read_this_year:
            return f, "yearly"
    return None


def proposal_id(family: str, best: str, version: int) -> str:
    return f"CONVENTION-PROPOSAL-{family}-V{version}-{hashlib.sha256(best.encode()).hexdigest()[:10]}".upper()


def open_proposals(rows: Sequence[Mapping], decided: Sequence[str] = ()) -> List[dict]:
    """The MARKED rows no ruling has answered, newest per proposal."""
    seen: Dict[str, dict] = {}
    for r in rows:
        if r.get("state") == MARKED and r.get("proposal_id") not in set(decided):
            seen[r["proposal_id"]] = dict(r)
    return [seen[k] for k in sorted(seen)]


def read_decided(repo) -> List[str]:
    """The proposal ids `config/family_conventions.yaml` says a ruling has answered."""
    import yaml
    p = Path(repo) / CONFIG_REL
    if not p.exists():
        return []
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return [str(d.get("proposal_id")) for d in (data.get("decided") or [])]


def step(*, repo, run_on: str, grids: Mapping, single: Mapping, warmup: int, pool_path,
         record_path, fade: Optional[Mapping] = None, skip: Sequence[str] = (),
         load: Optional[Callable] = None, versions: Optional[Mapping] = None) -> Optional[dict]:
    """One sweep's share of the yearly check: at most one family. Returns the row it
    wrote, or None when nothing is due. **It writes this record and, on a new proposal,
    one trial; it writes no convention, and nothing here can.**"""
    from adaptive_apex.governance.locked_append import append_line
    from adaptive_apex.research.trial_registry import Trial, TrialType, read, register, resolve
    year = int(run_on[:4])
    rows = read_record(record_path)
    families = [f for f in grids if f in single and f not in set(skip)]
    choice = choose_due(families, rows, year, fade)
    if choice is None:
        return None
    family, trigger = choice
    # F17 / CL-1624: the version in force on the check's own day
    conv = convention(family, grids, versions if versions is not None else read_versions(repo),
                      on=run_on)
    row = {"family": family, "year": year, "run_on": run_on, "trigger": trigger,
           "version": conv.version, "applied": False}
    try:
        trials = read(pool_path)
        names = tried_daily_instruments(trials).get(family, [])
        first = year - WINDOW_YEARS - LEAD_YEARS
        loader = load or (lambda s: cached_daily(repo, s, first))
        series = {}
        for s in names:
            got = loader(s)
            if got and len(got) >= min(MIN_SERIES_BARS, 252 * (WINDOW_YEARS + 1)):
                series[s] = got
            if len(series) >= MAX_INSTRUMENTS:
                break
        row["instruments"] = len(series)
        if len(series) < MIN_INSTRUMENTS:
            row.update(state=SHORT, reason=f"{len(series)} daily instruments with enough history, below {MIN_INSTRUMENTS}")
        else:
            try:
                pooled = pooled_scores(series, single[family], conv.grid, warmup)
            except Exception as exc:                    # a rule needing more than closes
                row.update(state=UNMEASURED, reason=f"{type(exc).__name__}: {str(exc)[:160]}")
            else:
                reading = revalidate_scores(pooled, key_of(conv.candidate), year, conv.effective)
                row.update(reading)
                if reading["state"] == MARKED:
                    pid = proposal_id(family, reading["best"], conv.version)
                    row["proposal_id"] = pid
                    if pid not in {t.trial_id for t in trials}:
                        summary = (f"convention proposal for {family}: {reading['best']} over the "
                                   f"current at t {reading['t']:.2f} on years {reading['years']}; "
                                   "applied nothing (addendum 1075 (iv))")
                        register(pool_path, Trial(
                            trial_id=pid, date=run_on, trial_type=TrialType.PHASE_RE_RULING,
                            family=family, basis=summary))
                        resolve(pool_path, pid, date=run_on, result_summary=summary)
    except Exception as exc:                            # noqa: BLE001 - never takes a sweep down
        row.update(state="RAISED", reason=f"{type(exc).__name__}: {str(exc)[:300]}")
    os.makedirs(os.path.dirname(str(record_path)) or ".", exist_ok=True)
    append_line(str(record_path), json.dumps(row, ensure_ascii=False, default=str))
    return row
