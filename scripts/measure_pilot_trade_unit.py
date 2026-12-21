r"""Station-1 RE-MEASUREMENT for fault rows CL-37 and CL-38 — the pilot's trade UNIT.

    py -3.14 scripts/measure_pilot_trade_unit.py                  # the table + the pool
    py -3.14 scripts/measure_pilot_trade_unit.py --no-pool        # the cells only
    py -3.14 scripts/measure_pilot_trade_unit.py --json out.json  # the artifact path

WHY THIS SCRIPT EXISTS
=======================
The fault log's rows CL-37 and CL-38 (vault `05-build/open-items.md`) quote
figures no harness reproduces: *"true round trips inside the sized window =
10 to 23, never 30"*, *"10,065 resolutions read 'pilot kill ...' vs 5,098
continue"*, and counted-vs-true trip ratios (*"AMD/ts_momentum 226 counted vs
113 true (2.00x)"*). The fold method (plan section "2026-10-05 — FOLDING THE
FAULT LOG INTO THE REGISTER", station 1) requires every figure to be
RE-PRODUCED from the same inputs on the day the row is folded, and where no
script exists the measurement is BUILT. This is that build.

It reads only; it writes one artifact under `artifacts/` and nothing else.

WHAT IT MEASURES, AND WITH WHOSE ARITHMETIC
============================================
The loop's own, imported rather than restated (R-002):

  * the rule functions and pre-registered candidates —
    `scripts.run_specifications.SINGLE` / `GRIDS`, and `single_returns` for
    the net return stream, exactly as `scripts/loop_background.py` calls them
    at its pilot site;
  * the window sizing — `pilot_test.window_bars_for(minimum_trades,
    trips_per_bar)` with `trips_per_bar = flips / len(posmap)` computed the
    way the loop computes it (position FLIPS per bar);
  * the pilot's counter — `pilot_test._count_round_trips` over the window's
    net returns;
  * the series — `held_book.load_adjusted_series`, the loop's own loader
    (adjusted close where an OHLCV cache exists, else the daily value).

Against that, the TRUE round-trip count is read off the position sequence
itself: a round trip OPENS where the position goes 0 -> 1 and COMPLETES where
it goes 1 -> 0. For the long-only families the loop runs, that is the
definition the futures glossaries give a "round turn" — a purchase and its
liquidating sale — and it is the quantity the pilot's minimum is stated in.

THREE QUESTIONS, ONE TABLE
===========================
For every (instrument, family) cell that produces positions:

  SIZING   `need_flips`  — the window the loop sizes today (flips per bar)
           `need_trips`  — the window the same rule sizes if trips/bar is
                           flips/2 (one round trip is two flips)
  COUNTING `counted`     — `_count_round_trips` inside today's window
           `true_open`   — round trips OPENED inside today's window
           `true_done`   — round trips COMPLETED inside today's window
           full-series counted vs true, and their ratio (CL-38's figure)
  VERDICT  what today's pilot would say (counted < 30 -> kill), and what the
           unit-corrected pilot would say (true_done inside need_trips < 30)

Nothing here is a threshold. The minimum is the loop's own `MIN_TRADES = 30`
with the loop's own stated provenance, carried verbatim.

THE POOL
=========
`data/trials/kc4_pool.jsonl` — every RESOLVED row whose result reads
`pilot kill: N completed trades against a minimum of M` (the pre-2026-09
form) or `kill: N completed trades against a minimum of M` (the current
form), against those reading `continue:`. The row's quoted "10,065 vs 5,098"
is re-counted here, and the distribution of N/M is printed because it says
how many kills sit in the band a unit correction would move.

PROVENANCE OF EVERY FIXED INPUT (R1)
=====================================
  MIN_TRADES = 30         `scripts/loop_background.py` MIN_TRADES, basis
                          "chosen a priori: the 30-trade CLT rule of thumb"
                          — carried, not endorsed (addendum 104 graded it B/C)
  cost per class          `scripts/loop_background.py` CLASS_COST /
                          DEFAULT_COST read 2026-10-05: crypto 160 bps,
                          forex 4 bps, else 11.02 bps round trip. The loop
                          prefers a published cost block when one exists;
                          this script uses the class figure so the cells are
                          comparable and says so in the artifact
  dev_n = int(len * 0.75) the loop's own in-sample boundary at its pilot
                          site (also §46.9's 25% holdout)
  instruments             the six cached series the row's Evidence cell
                          names plus the two ratified traded ones, all
                          present under data/cache on this date

HONEST LIMITS
==============
  * The loop drops bars that carry no regime label before sizing
    (`dated = [... if d in labels]`); this script keeps every bar. The window
    is therefore a few bars different from the live one where labels are
    sparse, and the figure is a reproduction of the ARITHMETIC, not a replay
    of one night's run.
  * `true_done` counts exits; a position still open at the window's end is
    an opened trip that has not completed — reported separately, never
    added.
  * Only families with a SINGLE rule and a GRIDS candidate are measured —
    the ones the loop can actually spawn.

AFTER THE WIRING (F262 / CL-1400, 2026-12-21, session A3)
==========================================================
*Dated addition.* L01's Verified-by cell asks for the pool's kill-on-minimum
share to be RE-MEASURED after the loop's wiring (F198, addendum 1367). As
written above, a re-run could not do that, for two reasons:

  * the column this table calls "today" is the PRE-wiring arithmetic (flips
    per bar over the whole series, the pilot counting net-return runs), so
    a re-run would re-measure the old unit and label it current;
  * the pool was split by month only. The wiring was committed 2026-11-19,
    but the standing loops run a RELEASE, and measured on the live pool the
    first resolution counted from positions is dated 2026-12-08; rows from
    11-19 to 12-07 still read "trades counted from return runs". A date
    split at the commit would attribute three weeks of old-unit kills to the
    new unit.

So each cell now carries `window_wired`, the loop's current arithmetic
through its own one-copy functions (`pilot_test.rule_positions`,
`dev_trade_unit`, `window_bars_for`, and `trade_unit` over the window with
its prior, exactly as `run_pilot` counts with `in_sample_positions`); and
the pool is split by each row's OWN `trades counted from ...` clause
(`count_basis`), never by a date. The old columns are kept, renamed in
the printout as "pre-wiring", so the two units sit side by side.

A run with no `--json` writes `artifacts/measure_pilot_trade_unit_<date>.json`
and leaves the 2026-10-22 artifact as it is (`artifacts/` is append-only,
S6).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import scripts.run_specifications as rs                              # noqa: E402
from adaptive_apex.research.held_book import load_adjusted_series    # noqa: E402
from adaptive_apex.research.pilot_test import (                      # noqa: E402
    _count_round_trips, dev_trade_unit, rule_positions, trade_unit,
    window_bars_for)

#: The loop's own floor and its own words for it (`scripts/loop_background.py`).
MIN_TRADES = 30
MIN_TRADES_BASIS = "chosen a priori: the 30-trade CLT rule of thumb (loop_background.MIN_TRADES)"

#: Round-trip cost per class, as `scripts/loop_background.py` falls back to
#: when no cost block is published (read 2026-10-05).
CLASS_COST = {"crypto": 2 * 80.0 / 1e4, "forex": 2 * 2.0 / 1e4}
DEFAULT_COST = 2 * 5.51 / 1e4

#: Instruments: the cells the fault rows name, plus the two ratified members of
#: `traded_universe`. (symbol as cached, class)
INSTRUMENTS = (
    ("AMD.US", "equity"), ("SPY.US", "equity"), ("EURUSD.FOREX", "forex"),
    ("BTC-USD.CC", "crypto"), ("ISUS.LSE", "equity"), ("XRP-USD.CC", "crypto"),
)

#: The families the fault rows name first, then every other spawnable family.
FAMILIES_FIRST = ("ts_momentum", "breakout", "stretch_reversion", "rsi_reversion")

KILL_RE = re.compile(
    r"^(?:pilot kill|kill): (\d+) completed trades against a minimum of (\d+)")
CONTINUE_RE = re.compile(r"^continue:")
# ~~`CONTINUE_RE = re.compile(r"^continue:")`~~ as the only continue form:
# measured 2026-12-21 on the live pool, 10,891 of 21,782 continues read
# "pilot continue:" and were never counted, while kills were counted in both
# forms; L01's "80% of 29,168" is 66.8% like-for-like
# (research/R-CL1400-stage-rescore.md section 8a). Kept
# above for the struck figure's provenance; `measure_pool` reads this one.
CONTINUE_ANY_RE = re.compile(r"^(?:pilot )?continue:")
#: The pilot's own `count_basis` clause (`pilot_test.run_pilot`'s summary:
#: " || trades counted from {count_basis}"). A row without it predates the
#: clause and is the old unit (`_count_round_trips` was the only counter).
BASIS_RE = re.compile(r"\|\| trades counted from (positions|return runs)")


def count_basis_of(summary: str) -> str:
    """'positions', 'return runs', or 'unstated' (pre-clause, old unit)."""
    m = BASIS_RE.search(summary or "")
    return m.group(1) if m else "unstated"


def positions_for(series, family, candidate):
    """The loop's own position pass: one call per bar from WARMUP, flips counted."""
    fn = rs.SINGLE[family]
    pos, posmap, flips = 0, {}, 0
    for i in range(rs.WARMUP, len(series)):
        nxt = fn(series, i, candidate, pos)
        if nxt != pos:
            flips += 1
        pos = nxt
        posmap[i] = pos
    return posmap, flips


def true_trips(posmap, lo, hi):
    """Round trips OPENED (0->1) and COMPLETED (1->0) with the transition bar in [lo, hi)."""
    opened = done = 0
    for i in range(lo, hi):
        prev, cur = posmap.get(i - 1, 0), posmap.get(i, 0)
        if not prev and cur:
            opened += 1
        if prev and not cur:
            done += 1
    return opened, done


def measure_cell(sym, cls, family, series):
    candidate = rs.GRIDS[family][1]
    posmap, flips = positions_for(series, family, candidate)
    if not posmap or not flips:
        return None
    n_bars = len(posmap)
    trips_bar_flips = flips / n_bars                       # the loop's figure
    trips_bar_true = (flips / 2) / n_bars                  # one trip is two flips
    need_flips = window_bars_for(minimum_trades=MIN_TRADES, trips_per_bar=trips_bar_flips)
    need_trips = window_bars_for(minimum_trades=MIN_TRADES, trips_per_bar=trips_bar_true)
    cost = CLASS_COST.get(cls, DEFAULT_COST)
    net = rs.single_returns({sym: series}, family, candidate, cost)
    # net[k] is the return of bar WARMUP + k
    dated_n = len(net)
    dev_n = int(dated_n * 0.75)
    if need_flips > dev_n:
        feasible = False
    else:
        feasible = True
    # today's window: the need_flips bars immediately before the holdout
    w_lo_k, w_hi_k = max(dev_n - need_flips, 0), dev_n
    window = net[w_lo_k:w_hi_k]
    counted = _count_round_trips(window)
    bar_lo, bar_hi = rs.WARMUP + w_lo_k, rs.WARMUP + w_hi_k
    opened, done = true_trips(posmap, bar_lo, bar_hi)
    # the unit-corrected window
    c_lo_k, c_hi_k = max(dev_n - need_trips, 0), dev_n
    c_opened, c_done = true_trips(posmap, rs.WARMUP + c_lo_k, rs.WARMUP + c_hi_k)
    c_counted = _count_round_trips(net[c_lo_k:c_hi_k])
    # full series
    full_counted = _count_round_trips(net)
    full_opened, full_done = true_trips(posmap, rs.WARMUP, rs.WARMUP + dated_n)
    flat_inside = sum(1 for k in range(dated_n)
                      if posmap.get(rs.WARMUP + k - 1, 0) and abs(net[k]) <= 1e-12)
    wired = wired_window(series, family, candidate, dev_n)
    return {
        "instrument": sym, "class": cls, "family": family,
        "candidate": candidate, "bars": len(series), "positioned_bars": n_bars,
        "flips": flips, "trips_per_bar_flips": round(trips_bar_flips, 6),
        "trips_per_bar_true": round(trips_bar_true, 6),
        "need_bars_today": need_flips, "need_bars_unit_corrected": need_trips,
        "dev_n": dev_n, "window_feasible_today": feasible,
        "window_today": {"counted": counted, "true_opened": opened, "true_done": done,
                         "kill_today": counted < MIN_TRADES},
        "window_unit_corrected": {"counted_by_runs": c_counted, "true_opened": c_opened,
                                  "true_done": c_done,
                                  "feasible": need_trips <= dev_n,
                                  "kill_corrected": c_done < MIN_TRADES},
        "full_series": {"counted": full_counted, "true_opened": full_opened,
                        "true_done": full_done,
                        "ratio_counted_over_true": (round(full_counted / full_opened, 3)
                                                    if full_opened else None),
                        "flat_bars_inside_a_position": flat_inside},
        "window_wired": wired,
        "cost_round_trip": cost,
    }


def wired_window(series, family, candidate, dev_n):
    """The loop's CURRENT pilot arithmetic for one cell (F198 wiring), through
    its own one-copy functions: positions by `rule_positions` (the loop's
    causal pass), the development unit by `dev_trade_unit` over the first
    `dev_n` positioned bars, the window by `window_bars_for` in COMPLETED trips
    per bar, and the count by `trade_unit` over the window's positions with
    the bar before it as prior — `run_pilot(in_sample_positions=...)`'s lines.

    `stopped` names where the loop stops the cell before a pilot runs: no
    completed trip in the development span (refused ex ante), or a window
    longer than the span (infeasible). Neither is a kill on the minimum.
    """
    posmap = rule_positions(series, rs.SINGLE[family], candidate, warmup=rs.WARMUP)
    dev_idx = [rs.WARMUP + k for k in range(dev_n)]
    dev_positions, unit = dev_trade_unit(posmap, dev_idx)
    out = {"dev_unit": unit.record(), "need_bars": None, "stopped": None,
           "completed": None, "opened": None, "flips": None, "kill_wired": None}
    if not unit.completed:
        out["stopped"] = "no completed round trip in the development span"
        return out
    need = window_bars_for(minimum_trades=MIN_TRADES, trips_per_bar=unit.trips_per_bar)
    out["need_bars"] = need
    if need > dev_n:
        out["stopped"] = "infeasible window ex ante"
        return out
    start = dev_n - need
    prior = dev_positions[start - 1] if start > 0 else 0
    wu = trade_unit(dev_positions[start:dev_n], prior=prior)
    out.update(completed=wu.completed, opened=wu.opened, flips=wu.flips,
               kill_wired=wu.completed < MIN_TRADES)
    return out


def measure_pool(pool_path: Path):
    kills, conts, ratios, by_year = 0, 0, [], {}
    conts_all, by_basis = 0, {}
    forms = {"pilot kill:": 0, "kill:": 0}
    with pool_path.open(encoding="utf-8") as fh:
        for line in fh:
            if '"RESOLVED"' not in line or "completed trades" not in line and "continue:" not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("event") != "RESOLVED":
                continue
            s = r.get("result_summary") or ""
            m = KILL_RE.match(s)
            basis = count_basis_of(s)
            if m:
                kills += 1
                n, mn = int(m.group(1)), int(m.group(2))
                ratios.append(n / mn if mn else 0.0)
                forms["pilot kill:" if s.startswith("pilot") else "kill:"] += 1
                y = (r.get("date") or "")[:7]
                by_year.setdefault(y, [0, 0])[0] += 1
                _basis_add(by_basis, basis, "kills", n / mn if mn else 0.0, r)
            elif CONTINUE_ANY_RE.match(s):
                if CONTINUE_RE.match(s):
                    conts += 1
                    y = (r.get("date") or "")[:7]
                    by_year.setdefault(y, [0, 0])[1] += 1
                conts_all += 1
                _basis_add(by_basis, basis, "continues", None, r)
    band = {
        "n/m < 0.5": sum(1 for x in ratios if x < 0.5),
        "0.5 <= n/m < 1 (a 2x window plausibly clears)": sum(1 for x in ratios if 0.5 <= x < 1),
    }
    return {"kills_on_minimum": kills, "continues": conts, "forms": forms,
            "by_month": dict(sorted(by_year.items())), "n_over_m_bands": band,
            "median_n_over_m": (sorted(ratios)[len(ratios) // 2] if ratios else None),
            "continues_both_forms": conts_all,
            "kill_share_both_forms": (round(kills / (kills + conts_all), 4)
                                      if kills + conts_all else None),
            "by_count_basis": {b: _basis_summary(v) for b, v in sorted(by_basis.items())}}


def _basis_add(by_basis, basis, kind, ratio, row):
    d = by_basis.setdefault(basis, {"kills": 0, "continues": 0, "ratios": [],
                                    "first": None, "last": None, "strategies": set()})
    d[kind] += 1
    if ratio is not None:
        d["ratios"].append(ratio)
    day = (row.get("date") or "")[:10]
    if day:
        d["first"] = day if d["first"] is None else min(d["first"], day)
        d["last"] = day if d["last"] is None else max(d["last"], day)
    sid = row.get("strategy_id")
    if sid:
        d["strategies"].add(sid)


def _basis_summary(d):
    """One count basis's kill share, with its date span and distinct
    strategies (the loop re-pilots a strategy nightly, so resolutions are
    not independent trials; the distinct count says how many there are)."""
    n = d["kills"] + d["continues"]
    rs_ = sorted(d["ratios"])
    return {"kills_on_minimum": d["kills"], "continues": d["continues"],
            "kill_share": round(d["kills"] / n, 4) if n else None,
            "median_n_over_m_of_kills": rs_[len(rs_) // 2] if rs_ else None,
            "first_date": d["first"], "last_date": d["last"],
            "distinct_strategies": len(d["strategies"])}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-pool", action="store_true")
    # ~~`default=str(_ROOT / "artifacts" / "measure_pilot_trade_unit.json")`~~
    # overwrote the one artifact (F262 / CL-1400): a run with no --json now
    # writes a dated file beside it, artifacts/ being append-only (S6).
    ap.add_argument("--json", default=None)
    ap.add_argument("--cache", default=str(_ROOT / "data" / "cache"))
    ap.add_argument("--pool", default=str(_ROOT / "data" / "trials" / "kc4_pool.jsonl"))
    args = ap.parse_args(argv)

    families = [f for f in FAMILIES_FIRST if f in rs.SINGLE and f in rs.GRIDS]
    families += sorted(f for f in rs.SINGLE if f in rs.GRIDS and f not in families)
    cells, skipped = [], []
    for sym, cls in INSTRUMENTS:
        series = load_adjusted_series(sym, args.cache)
        if len(series) <= rs.WARMUP + 10:
            skipped.append((sym, "no cached series"))
            continue
        for fam in families:
            try:
                cell = measure_cell(sym, cls, fam, series)
            except Exception as exc:                 # a family that cannot run here is a skip, said
                skipped.append((f"{sym}/{fam}", f"{type(exc).__name__}: {str(exc)[:80]}"))
                continue
            if cell is None:
                skipped.append((f"{sym}/{fam}", "no positions / no flips"))
                continue
            cells.append(cell)

    print(f"MEASURED {_dt.date.today().isoformat()} — the pilot's trade unit, "
          f"{len(cells)} cells, {len(skipped)} skipped")
    print(f"{'cell':34} {'need':>6} {'need2':>6} {'cnt':>5} {'open':>5} {'done':>5} "
          f"{'kill?':>6} | {'cnt2':>5} {'done2':>5} {'kill2?':>7} | {'full c/true':>11}")
    for c in cells:
        w, c2, f = c["window_today"], c["window_unit_corrected"], c["full_series"]
        name = f"{c['instrument']}/{c['family']}"
        print(f"{name:34} {c['need_bars_today']:>6} {c['need_bars_unit_corrected']:>6} "
              f"{w['counted']:>5} {w['true_opened']:>5} {w['true_done']:>5} "
              f"{str(w['kill_today']):>6} | {c2['counted_by_runs']:>5} {c2['true_done']:>5} "
              f"{str(c2['kill_corrected']) + ('' if c2['feasible'] else '*'):>7} | "
              f"{f['counted']:>4}/{f['true_opened']:<4} {f['ratio_counted_over_true']}")
    named = [c for c in cells if c["family"] in FAMILIES_FIRST]
    trues = [c["window_today"]["true_done"] for c in named]
    print(f"\nCL-37 figure — true round trips COMPLETED inside today's window over the "
          f"{len(named)} named-family cells: min {min(trues) if trues else None}, "
          f"max {max(trues) if trues else None}, "
          f"at or above {MIN_TRADES}: {sum(1 for t in trues if t >= MIN_TRADES)}")
    ratios = [c["full_series"]["ratio_counted_over_true"] for c in named
              if c["full_series"]["ratio_counted_over_true"] is not None]
    print(f"CL-38 figure — full-series counted/true over the same cells: "
          f"min {min(ratios) if ratios else None}, max {max(ratios) if ratios else None}; "
          f"cells over 1.2x: {sum(1 for r in ratios if r > 1.2)}, under 0.9x: "
          f"{sum(1 for r in ratios if r < 0.9)}, within [0.9, 1.1]: "
          f"{sum(1 for r in ratios if 0.9 <= r <= 1.1)}")
    kills_today = sum(1 for c in cells if c["window_today"]["kill_today"])
    kills_corr = sum(1 for c in cells if c["window_unit_corrected"]["kill_corrected"])
    wired = [c["window_wired"] for c in cells]
    kills_wired = sum(1 for w in wired if w["kill_wired"])
    stopped_wired = sum(1 for w in wired if w["stopped"])
    piloted_wired = sum(1 for w in wired if w["kill_wired"] is not None)
    print(f"VERDICTS — today's arithmetic kills {kills_today}/{len(cells)}; "
          f"unit-corrected (window in trips, count from positions) kills {kills_corr}/{len(cells)} "
          f"(* = corrected window infeasible on the development span)")
    print(f"WIRED (the loop since F198: window and count in COMPLETED trips off the "
          f"development positions) — of {len(cells)} cells, {stopped_wired} stopped before "
          f"a pilot, {piloted_wired} piloted, {kills_wired} killed on the minimum")
    for c in cells:
        w = c["window_wired"]
        name = f"{c['instrument']}/{c['family']}"
        print(f"  {name:34} need {w['need_bars']} completed {w['completed']} "
              f"kill {w['kill_wired']} "
              f"{('STOPPED: ' + w['stopped']) if w['stopped'] else ''}")
    if skipped:
        print(f"skipped: {skipped[:12]}{' ...' if len(skipped) > 12 else ''}")

    pool = None
    if not args.no_pool and Path(args.pool).exists():
        pool = measure_pool(Path(args.pool))
        print(f"\nPOOL {args.pool}: kills on the minimum {pool['kills_on_minimum']:,} "
              f"({pool['forms']}) vs continues {pool['continues']:,}; "
              f"median N/M {pool['median_n_over_m']}; bands {pool['n_over_m_bands']}")
        print(f"  continues of both forms ('continue:' and 'pilot continue:') "
              f"{pool['continues_both_forms']:,}; kill share {pool['kill_share_both_forms']}")
        for b, s in pool["by_count_basis"].items():
            print(f"  counted from {b:12} kills {s['kills_on_minimum']:>6,} continues "
                  f"{s['continues']:>6,} kill share {s['kill_share']} median N/M of kills "
                  f"{s['median_n_over_m_of_kills']} {s['first_date']}..{s['last_date']} "
                  f"{s['distinct_strategies']:,} strategies")

    out = {
        "measured_on": _dt.date.today().isoformat(),
        "method": "scripts/measure_pilot_trade_unit.py (this file's docstring)",
        "min_trades": MIN_TRADES, "min_trades_basis": MIN_TRADES_BASIS,
        "class_cost": CLASS_COST, "default_cost": DEFAULT_COST,
        "cells": cells, "skipped": skipped, "pool": pool,
        "summary": {
            "named_cells": len(named),
            "true_done_in_window_min": min(trues) if trues else None,
            "true_done_in_window_max": max(trues) if trues else None,
            "named_cells_reaching_minimum_today": sum(1 for t in trues if t >= MIN_TRADES),
            "full_ratio_min": min(ratios) if ratios else None,
            "full_ratio_max": max(ratios) if ratios else None,
            "kills_today": kills_today, "kills_unit_corrected": kills_corr,
            "kills_wired": kills_wired, "stopped_wired": stopped_wired,
            "piloted_wired": piloted_wired,
            "cells": len(cells),
        },
    }
    if args.json is None:
        args.json = str(_ROOT / "artifacts"
                        / f"measure_pilot_trade_unit_{out['measured_on']}.json")
    Path(args.json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(f"\nartifact: {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
