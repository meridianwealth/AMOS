"""The cross-asset panel: ONE definition, a contract it is checked against, and
a producer that can advance it.

THE GAP THIS CLOSES (R3, named before the build — fault CL-130, cluster F33)
==========================================================================
Two panels carried one name. `artifacts/cross_asset_panel.csv` — read by the
cross-asset loop — had no producer anywhere in git history and defined every
column differently from `artifacts/cross_asset_panel.json`, which
`scripts/build_cross_asset_panel.py` wrote once, through a literal END, for
nobody. **What the system did in its absence:** the loop emitted no live call
in its life, and the calls it did record were computed on inputs the
estimator it feeds was not built for.

THE DEFINITION IS THE ESTIMATOR'S, NOT A CHOICE MADE HERE
========================================================
`runtime/cross_asset_regime.py` is the consumer whose meaning depends on the
panel, and its own docstring names the inputs: VIXCLS / VXVCLS, the
point-in-time S&P 500 share below its 200-day MA, and index variance over mean
single-name variance. Its logistic scales are ABSOLUTE in those units
(`term_inversion` 1.0 is where the term structure inverts; `scale=0.25` is a
quarter of a VIX point). So this module adopts that definition as
`PANEL-I1` and the CSV is retired, not re-produced.

MEASURED 2026-10-08 on the held-out span of each panel, under the estimator's
own fit (research note `research/R-F33-cross-asset-panel.md` §2):

  * on the CSV, the `together` term's p5..p95 range was 0.487..0.501 — a dead
    input — and DISLOCATION was the top state on 33.1% of held-out days, the
    "32.7%, unvalidated" the vault's regime note recorded;
  * on this definition it is 1.0%, and it fires on every named stress episode
    in its span (2011-08, 2015-08, 2018-02, 2018-12, 2020-03, 2024-08);
  * the CSV's `rho_proxy` correlates -0.35 with this one: raw cross-sectional
    dispersion RISES in extreme down markets (Christie & Huang 1995), so its
    negation is an anti-signal at the moments the state exists for.

THE CONTRACT, AND WHAT IT CAN AND CANNOT SEE
============================================
Every document carries `definition` and every row is range-checked against
`COLUMNS`. A panel with no identity, another identity, or a value outside the
declared units (a VIX of 0.13 is a realised-vol decimal, not VIX points; a
negative `rho_proxy` is negated dispersion, not a variance ratio) is REFUSED
with the violations named. **Limit, stated:** a column redefined inside its
own range under the SAME identity — an advancing share in place of a
below-MA share, both in [0, 1] — passes the range check. Identity is the
guard; range is the units back-stop. That is why the identity is written by
the producer and never by hand.

THE FIT IS PINNED, NOT 60% OF WHATEVER EXISTS TODAY
===================================================
`FIT_SPAN_END` and `EFFECTIVE_FROM` are fixed dates. The loop used to refit on
`int(len(panel) * 0.6)` at every start, which was harmless only because the
panel never grew: with a producer, every restart would move the split forward
and fold already-scored held-out days into the fit — a moving sample split,
which Hansen & Timmermann (2012) show produces large size distortions, and the
reused holdout Dwork et al. (2015) warn against. R1 — BASIS for the dates:
**derived from data** — the loop's own 60% rule applied ONCE to the frozen
history (3,926 complete rows, 2011-01-04 .. 2026-08-21), giving row 2,355 =
2020-05-13. Pinned by `tests/test_f33_cross_asset_panel.py`.

HISTORY IS FROZEN; ONLY THE EXTENSION IS COMPUTED LIVE
======================================================
The rows through `HISTORY_THROUGH` are the frozen `artifacts/` JSON, read and
never rewritten (the CL-131 ruling, addendum 633: no live store under
`artifacts/`). Days after it are computed by `compute_rows` — the same function
that reproduces the frozen history — from series fetched through the estate's
one data layer (`data_vendors/market_data.get_daily`, addendum 132), and
written with the history to `LIVE` under `data/loop_state/`, where the
store-liveness census looks. Before an extension is accepted, the same
function recomputes the last `SEAM_DAYS` of history from the live series and
must agree with the frozen rows (`seam_agreement`); a disagreement refuses the
extension rather than splicing two measurements under one name — which is
the fault this module exists to close.

DETERMINISM
===========
No clock. `fetched_on` is threaded by the caller; the newest day a panel may
carry is DERIVED from the data (a day both FRED series publish, before the
fetch day, with the cross-section above its coverage floor).
"""

from __future__ import annotations

import json
import math
import os
import pathlib
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence

REPO = pathlib.Path(__file__).resolve().parents[2]

#: The one definition. Bump it — never edit it — when any column changes
#: meaning; a reader keyed on the identity then refuses the old rows rather
#: than silently mixing two measurements.
DEFINITION = "PANEL-I1"

#: The frozen history (built 2026-08-24 by `scripts/build_cross_asset_panel.py`
#: from the point-in-time price cache) and the live document.
FROZEN_HISTORY = REPO / "artifacts" / "cross_asset_panel.json"
LIVE = REPO / "data" / "loop_state" / "cross_asset_panel.json"

#: The retired proxy panel. Kept, frozen, because
#: `scripts/mc_f11_regime_modules.py` measured on it and freezing it keeps that
#: measurement reproducible. NOTHING live may read it.
RETIRED_PROXY_CSV = REPO / "artifacts" / "cross_asset_panel.csv"

HISTORY_THROUGH = "2026-08-21"

#: R1 — derived from data: the 60% rule applied once to the frozen history.
FIT_SPAN_END = "2020-05-13"
EFFECTIVE_FROM = "2020-05-14"

#: The columns, their source, units, stress direction and the range a value in
#: those units can take. Ranges are physical, not fitted. R1 — BASIS:
#:   vix          [5, 150]  VIXCLS has never closed outside 9.1..82.7 since
#:                          1990; the bound is wide by an order of magnitude on
#:                          the low side so it refuses a DECIMAL (0.13), not a
#:                          calm market. Chosen a priori.
#:   term_ratio   [0.4, 2.5] VIX/VIX3M; the observed range in the frozen
#:                          history is 0.71..1.34 (measured 2026-10-08). Chosen
#:                          a priori with headroom each side.
#:   participation [0, 1]   a share.
#:   rho_proxy    [0, 1]    (mean r)^2 / mean(r^2) is bounded by Cauchy-Schwarz.
COLUMNS: Dict[str, dict] = {
    "vix": {"source": "FRED VIXCLS", "units": "VIX index points",
            "stress": "higher", "range": (5.0, 150.0)},
    "term_ratio": {"source": "FRED VIXCLS / VXVCLS",
                   "units": "ratio; above 1.0 is backwardation",
                   "stress": "higher", "range": (0.4, 2.5)},
    "participation": {"source": "point-in-time S&P 500 members: share BELOW "
                                "their own 200-day moving average",
                      "units": "share", "stress": "higher", "range": (0.0, 1.0)},
    "rho_proxy": {"source": "point-in-time S&P 500 members: same-day (mean "
                            "log return)^2 / mean(log return^2)",
                  "units": "ratio", "stress": "higher", "range": (0.0, 1.0)},
}
REQUIRED = tuple(COLUMNS)

#: Names needed on a date before a cross-sectional statistic is computed.
#: R1 — chosen a priori, matching `rebuild_breadth_pit`'s floor (unchanged from
#: the builder, so `compute_rows` reproduces the frozen history).
MIN_NAMES = 50

#: An EXTENSION day must cover this share of that day's roster. The frozen
#: history reached ~620 of ~500-650 names; a day built on a quarter of the
#: index is a different cross-section under the same name. R1 — chosen a
#: priori: below 80% the sample is no longer "the S&P 500" in any useful sense.
COVERAGE_FLOOR = 0.80

#: Trading days of history recomputed from the live series before an extension
#: is accepted, and the tolerances they must meet. R1 — chosen a priori, before
#: the seam was measured: participation and rho are cross-sectional averages
#: over ~500 names, so a median gap of 0.01 is five names; FRED columns come
#: from the same series and must match exactly.
SEAM_DAYS = 60
SEAM_TOL = {"participation": {"median": 0.01, "max": 0.05},
            "rho_proxy": {"median": 0.01, "max": 0.05},
            "vix": {"median": 1e-9, "max": 1e-9},
            "term_ratio": {"median": 1e-9, "max": 1e-9}}

MA_BARS = 200


class PanelContractBroken(ValueError):
    """A panel that is not `DEFINITION`, or whose values are outside its units."""


# ---------------------------------------------------------------- the measure

def moving_averages(series: Mapping[str, float], n: int = MA_BARS) -> Dict[str, float]:
    """Trailing n-observation mean of one name's own bars, keyed by date."""
    it = sorted(series.items())
    vs = [v for _, v in it]
    run, out = 0.0, {}
    for i, (d, v) in enumerate(it):
        run += v
        if i >= n:
            run -= vs[i - n]
        if i >= n - 1:
            out[d] = run / n
    return out


def compute_rows(prices: Mapping[str, Mapping[str, float]],
                 members_on: Callable[[str], Iterable[str]],
                 dates: Sequence[str], *, vix: Mapping[str, float],
                 vxv: Mapping[str, float], curve: Mapping[str, float],
                 min_names: int = MIN_NAMES,
                 ma: Optional[Mapping[str, Mapping[str, float]]] = None
                 ) -> Dict[str, dict]:
    """The panel rows for `dates[1:]`, each against its predecessor in `dates`.

    Moved verbatim in arithmetic from `scripts/build_cross_asset_panel.py`'s
    `build()` (2026-08-24), so the frozen history is reproducible by it — the
    F33 gate checks that before anything is extended.
    """
    if ma is None:
        ma = {t: moving_averages(s) for t, s in prices.items()}
    panel = {}
    for d, prev in zip(dates[1:], dates[:-1]):
        rets, below, n = [], 0, 0
        for t in members_on(d):
            px = prices.get(t)
            if not px:
                continue
            mavg = ma.get(t, {})
            a, b = px.get(d), px.get(prev)
            if a and b and b > 0:
                rets.append(math.log(a / b))
            if d in px and d in mavg:
                n += 1
                if px[d] < mavg[d]:
                    below += 1
        if len(rets) < min_names or n < min_names:
            continue
        k = len(rets)
        index_ret = sum(rets) / k
        mean_sq = sum(r * r for r in rets) / k
        rho = (index_ret * index_ret) / mean_sq if mean_sq > 0 else 0.0
        row = {"participation": below / n, "rho_proxy": rho, "names": k}
        if d in vix:
            row["vix"] = vix[d]
        if d in vix and d in vxv and vxv[d] > 0:
            row["term_ratio"] = vix[d] / vxv[d]
        if d in curve:
            row["curve"] = curve[d]
        panel[d] = row
    return panel


# ------------------------------------------------------------- the contract

def row_violations(ts: str, row: Mapping) -> List[str]:
    """Every way one row breaks the contract; empty when it conforms."""
    out = []
    for col, spec in COLUMNS.items():
        if col not in row:
            out.append(f"{ts}: {col} absent")
            continue
        v = row[col]
        lo, hi = spec["range"]
        if not isinstance(v, (int, float)) or not math.isfinite(v) \
                or not lo <= v <= hi:
            out.append(f"{ts}: {col}={v!r} outside [{lo}, {hi}] "
                       f"({spec['units']})")
    return out


def validate(doc) -> List[dict]:
    """The rows of a conforming document, oldest first, each with `ts`.

    Raises `PanelContractBroken` naming every violation (up to ten) — never
    returns a partial panel, because a regime call on a panel that is half one
    definition and half another means neither.
    """
    if not isinstance(doc, Mapping) or "definition" not in doc:
        raise PanelContractBroken(
            "panel carries no definition: refused. The retired proxy CSV and "
            "the frozen history file both lack one; only `write_document` "
            f"produces a {DEFINITION} panel")
    if doc["definition"] != DEFINITION:
        raise PanelContractBroken(
            f"panel definition {doc['definition']!r} is not {DEFINITION!r}: a "
            "reader fitted on one definition does not read another")
    rows = doc.get("rows")
    if not isinstance(rows, Mapping) or not rows:
        raise PanelContractBroken("panel has no rows")
    bad = []
    for ts in sorted(rows):
        bad.extend(row_violations(ts, rows[ts]))
    if bad:
        raise PanelContractBroken(
            f"{len(bad)} contract violation(s): " + "; ".join(bad[:10]))
    return [dict(rows[ts], ts=ts) for ts in sorted(rows)]


def complete_rows(rows: Mapping[str, Mapping]) -> Dict[str, dict]:
    """Rows carrying every required column — what the estimator can use."""
    return {d: dict(r) for d, r in rows.items() if all(c in r for c in REQUIRED)}


def document(rows: Mapping[str, Mapping], *, built_through: str,
             history_through: str = HISTORY_THROUGH, sources: Mapping = ()) -> dict:
    return {"definition": DEFINITION,
            "columns": {c: {k: (list(v) if k == "range" else v)
                            for k, v in s.items()} for c, s in COLUMNS.items()},
            "history_through": history_through,
            "built_through": built_through,
            "fit_span_end": FIT_SPAN_END,
            "effective_from": EFFECTIVE_FROM,
            "sources": dict(sources),
            "rows": {d: rows[d] for d in sorted(rows)}}


def write_document(doc: Mapping, path: pathlib.Path = LIVE) -> None:
    """Validate, then write atomically: a reader never sees half a panel."""
    validate(doc)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(doc, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def load(path: pathlib.Path = LIVE) -> List[dict]:
    """The validated live panel, oldest first. Raises on any contract break."""
    return validate(json.loads(path.read_text(encoding="utf-8")))


def frozen_history(path: pathlib.Path = FROZEN_HISTORY) -> Dict[str, dict]:
    """The frozen 2026-08-24 build, complete rows only, range-checked."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = complete_rows({d: r for d, r in raw.items() if d <= HISTORY_THROUGH})
    bad = [v for d in sorted(rows) for v in row_violations(d, rows[d])]
    if bad:
        raise PanelContractBroken("frozen history breaks its own contract: "
                                  + "; ".join(bad[:10]))
    return rows


# ------------------------------------------------------------ the extension

def newest_emittable_day(*, vix: Mapping, vxv: Mapping, fetched_on: str) -> Optional[str]:
    """The newest day both FRED series publish, strictly before the fetch day.

    Strictly before: a daily bar dated the fetch day may still be forming.
    Derived from the data; no clock is read here.
    """
    days = [d for d in vix if d in vxv and d < fetched_on]
    return max(days) if days else None


def seam_agreement(frozen: Mapping[str, Mapping], recomputed: Mapping[str, Mapping],
                   days: Sequence[str]) -> dict:
    """Do the live series reproduce the frozen history on `days`?

    Returns {"ok", "n", "per_column": {col: {"median", "max", "ok"}}, "missing"}.
    A frozen day the recomputation cannot produce is MISSING, and any missing
    day fails the seam — silence is not agreement.
    """
    per, missing = {}, [d for d in days if d not in recomputed]
    for col, tol in SEAM_TOL.items():
        gaps = sorted(abs(frozen[d][col] - recomputed[d][col]) for d in days
                      if d in recomputed and col in frozen[d] and col in recomputed[d])
        if not gaps:
            per[col] = {"median": None, "max": None, "ok": False}
            continue
        med, mx = gaps[len(gaps) // 2], gaps[-1]
        per[col] = {"median": med, "max": mx,
                    "ok": med <= tol["median"] and mx <= tol["max"]}
    ok = bool(days) and not missing and all(p["ok"] for p in per.values())
    return {"ok": ok, "n": len(days), "per_column": per, "missing": missing}


def extend(history: Mapping[str, Mapping], *, prices: Mapping[str, Mapping[str, float]],
           members_on: Callable[[str], Iterable[str]], vix: Mapping, vxv: Mapping,
           curve: Mapping, fetched_on: str) -> dict:
    """History plus every emittable day after it, or a refusal with its reason.

    Returns {"rows", "built_through", "added", "seam", "refused"}. `refused`
    is None on success; otherwise a sentence, and `rows` is the history alone.
    """
    hist_days = sorted(history)
    through = newest_emittable_day(vix=vix, vxv=vxv, fetched_on=fetched_on)
    base = {"rows": dict(history), "built_through": hist_days[-1], "added": 0,
            "seam": None, "refused": None}
    if through is None or through <= hist_days[-1]:
        base["refused"] = (f"no emittable day after {hist_days[-1]} "
                           f"(newest FRED day both series carry: {through})")
        return base
    seam_days = hist_days[-SEAM_DAYS:]
    all_dates = sorted({d for s in prices.values() for d in s
                        if seam_days[0] <= d <= through} | set(seam_days))
    # One trading day before the seam, so its first day has a predecessor.
    prior = [d for s in prices.values() for d in s if d < seam_days[0]]
    if prior:
        all_dates = [max(prior)] + all_dates
    computed = compute_rows(prices, members_on, all_dates, vix=vix, vxv=vxv,
                            curve=curve)
    seam = seam_agreement(history, computed, seam_days)
    base["seam"] = seam
    if not seam["ok"]:
        base["refused"] = ("the live series do not reproduce the frozen "
                           f"history on its last {len(seam_days)} days: {seam}")
        return base
    rows, added, skipped = dict(history), 0, []
    # Walk the CALENDAR, not the computed rows: `compute_rows` omits a day
    # with fewer than MIN_NAMES priced, and walking only what it returned
    # would end the panel there without saying why — found by the thin-
    # cross-section test, not by reading.
    for d in all_dates:
        if d <= hist_days[-1] or d > through:
            continue
        if d not in computed:
            base["stopped"] = (f"{d}: fewer than {MIN_NAMES} members priced; "
                               "no cross-section to measure")
            break
        r = computed[d]
        if not all(c in r for c in ("vix", "term_ratio")):
            # A day the equity market traded and FRED did not publish both
            # series. Recorded, not filled: the frozen history holds complete
            # rows only, so the extension does too.
            skipped.append(d)
            continue
        roster = len(set(members_on(d)))
        if roster and r["names"] < COVERAGE_FLOOR * roster:
            # STOPPED, not refused: the usual cause is the vendor not having
            # published the newest bar for every name yet. The panel ends the
            # day before and the next refresh tries again.
            base["stopped"] = (f"{d}: {r['names']} of {roster} members priced, "
                               f"below the {COVERAGE_FLOOR:.0%} floor")
            break
        if row_violations(d, r):
            base["refused"] = "; ".join(row_violations(d, r))
            break
        rows[d] = r
        added += 1
    base.update(rows=rows, added=added, skipped_no_fred=skipped,
                built_through=max(rows) if rows else hist_days[-1])
    return base


def eodhd_symbol(ticker: str) -> str:
    """S&P ticker -> EODHD code (`BRK.B` -> `BRK-B.US`)."""
    return ticker.replace(".", "-") + ".US"


def refresh(*, fetched_on: str, live: pathlib.Path = LIVE,
            fred=None, get_daily=None, membership=None, history=None,
            log: Callable[[str], None] = print) -> dict:
    """Fetch, extend, validate, write. The producer `CL-130` found missing.

    Network I/O lives here and only here; every argument that touches the
    world is injectable so the gate and the tests run it offline. Returns
    `extend`'s result plus `written`.
    """
    if fred is None:
        from adaptive_apex.data_vendors.fred_adapter import fetch_series
        fred = lambda sid, start: fetch_series(sid, observation_start=start).observations  # noqa: E731
    if get_daily is None:
        from adaptive_apex.data_vendors import market_data
        get_daily = lambda sym: market_data.get_daily(  # noqa: E731
            {"symbol": sym, "source": "eodhd"}, fetched_on=fetched_on, refresh=True)
    if membership is None:
        import adaptive_apex.data_vendors.index_membership as im
        wiki = REPO / "artifacts" / "breadth_pit_cache" / "_wikitext"
        membership = im.load(lambda page: (wiki / (page.replace("/", "_")
                             .replace("&", "and") + ".wikitext")).read_text(encoding="utf-8"))

    # THE EXTENSION IS RECOMPUTED WHOLE FROM THE FROZEN HISTORY EVERY TIME.
    # Earlier live rows are never a base for later ones: that would splice
    # yesterday's fetch onto today's, two measurements under one name again.
    history = dict(history) if history is not None else frozen_history()
    hist_days = sorted(history)
    start = hist_days[-SEAM_DAYS - 5]
    vix, vxv = fred("VIXCLS", start), fred("VXVCLS", start)
    curve = fred("T10Y2Y", start)
    newest = newest_emittable_day(vix=vix, vxv=vxv, fetched_on=fetched_on)
    current = None
    if live.exists():
        try:
            current = {r["ts"]: {k: v for k, v in r.items() if k != "ts"}
                       for r in load(live)}
        except PanelContractBroken as exc:
            log(f"  live panel refused ({exc}); it will be rebuilt")
    if newest is None or newest <= hist_days[-1]:
        res = {"rows": history, "built_through": hist_days[-1], "added": 0,
               "seam": None, "failed": [], "written": False,
               "refused": f"FRED has no day after {hist_days[-1]}"}
    else:
        if current and max(current) >= newest:
            return {"rows": current, "built_through": max(current), "added": 0,
                    "seam": None, "failed": [], "written": False,
                    "refused": None, "unchanged": True}
        # Every name that was a member on ANY seam day or on the newest day:
        # the seam reproduces the frozen cross-section only if it prices the
        # names that cross-section held.
        roster = set(membership.members_on(newest))
        for d in hist_days[-SEAM_DAYS:]:
            roster |= set(membership.members_on(d))
        prices, failed = {}, []
        for t in sorted(roster):
            try:
                prices[t] = dict(get_daily(eodhd_symbol(t)))
            except Exception as exc:  # noqa: BLE001 — recorded, never silent
                failed.append(f"{t}:{type(exc).__name__}")
        log(f"  panel refresh: {len(prices)} of {len(roster)} names priced"
            + (f"; failed {len(failed)} ({', '.join(failed[:5])})"
               if failed else ""))
        res = extend(history, prices=prices, members_on=membership.members_on,
                     vix=vix, vxv=vxv, curve=curve, fetched_on=fetched_on)
        res["failed"] = failed
        res["written"] = False
        res["sources"] = {"fetched_on": fetched_on, "names_priced": len(prices),
                          "names_needed": len(roster)}
    # A REFUSED extension never overwrites a valid live panel: shrinking it
    # would make the loop re-emit days it already called once the refusal
    # clears. The refusal is returned for the caller to record.
    if current is None or (res["refused"] is None and res["rows"] != current):
        write_document(document(res["rows"], built_through=res["built_through"],
                                sources=res.get("sources", {})), live)
        res["written"] = True
    return res
