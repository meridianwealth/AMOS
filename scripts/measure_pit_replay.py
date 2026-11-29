r"""Station-1 RE-MEASUREMENT for fault rows CL-57, CL-58, CL-59 — the point-in-time
replay path and its two double-checks.

    py -3.14 scripts/measure_pit_replay.py                 # the table + the counts
    py -3.14 scripts/measure_pit_replay.py --json out.json

WHY THIS SCRIPT EXISTS
=======================
CL-57's Evidence cell quotes a measurement of 2026-09-28 — *"backtest vs
paper-fill sign agrees 14/14, level differs up to 2x ... 9 of 14 cells hold
30+ round trips in that window; 5 do not ... All 14 windows span 3 FILTERED
regimes"* — that no script, artifact or ledger line reproduces (searched
2026-10-05: no hit for "sign agrees", "paper-fill", "MCK/stoch_rsi 96"). The
fold method (vault 05-build/fault-build-order.md, station 1) requires the
figure to be reproduced from the same inputs today, and where no harness
exists, built. This is that build. CL-58's and CL-59's cells quote
ABSENCES — an uncalled function, a record that does not exist — and those
are re-counted here positively (R4 clause b: silence is not an explanation).

WHAT IT MEASURES, AND WITH WHOSE ARITHMETIC
============================================
The estate's own, imported (R-002):

  * the pass cells — every distinct (instrument, family) in
    `data/loop_state/bg_passes.jsonl`, the creation judge's own passes;
  * the backtest — `scripts.run_specifications.single_returns` (same-bar,
    `cost/2` per flip), the stream the judge scored;
  * the paper engine — `testing.t1_paper.step_paper`, T-R1's pessimistic
    fill (decide at t-1, fill at t's close worsened by the FULL side cost),
    driven over the reserved window with `start_after` = the bar before it,
    INTO SCRATCH STORES under a temporary directory. The engine's own
    contract forbids writing reconstructed history into the decision-time
    telemetry (`data/tester/`), and this script never touches that path;
  * the window — §46.9's reserved most-recent 25% of span, as the loop
    derives it (`int(len * 0.75)`), on the loop's own loader
    (`held_book.load_adjusted_series`);
  * round trips — `pilot_test.round_trips` on the position sequence
    (L01's one definition), counted inside the window;
  * regimes — `runtime.regime_estimator.filtered_labels`, causal only, the
    distinct labels inside the window;
  * side cost — `testing.asset_access.SIDE_COST_BY_CLASS` by
    `asset_class_of`, the table the live paper runner reads.

FOR CL-58 AND CL-59, COUNTED NOT ASSERTED
==========================================
  * callers of `monte_carlo.signal_permutation` outside its own module
    (CL-28 / CL-58: the row says zero);
  * rows in `data/trials/holdout_reservations.jsonl` (CL-59: the record
    I46 built on 2026-10-05; the row said no record existed at all);
  * the departure path: statuses across the newest universe snapshot
    (CL-58 cites *"every node-observation status='listed'"*).

HONEST LIMITS
==============
  * The window is the loop's `int(len * 0.75)` over ALL cached bars; the
    loop drops bars without a regime label before deriving it, so the live
    boundary can differ by a few bars.
  * **The level difference is NOT cost, and CL-57's cell reads it as cost.**
    Decomposed here per cell (`convention_simple_minus_log`,
    `convention_extra_delay`): the backtest streams LOG returns while the
    paper engine compounds SIMPLE ones, which raises the MEAN by about half
    the variance (Jensen) — positive on 12 of the 14 cells, not all, because
    on a skewed series the simple-return variance moves too, so the SHARPE
    effect is not a theorem — and the paper engine carries ONE MORE BAR of
    delay, which moves it either way and is the LARGER term (-0.569 to
    +0.399 against -0.082 to +0.237). Measured 2026-10-05,
    paper reads HIGHER than the backtest on ten of the fourteen cells, so a
    reading of "paper is the pessimistic one" is false at the level of the
    curve. T-R1's pessimism is a claim about FILLS, and it holds there.
  * This is a measurement of the ARITHMETIC. It does not make a replay
    admissible as forward evidence: that is CL-59's rule, researched in
    `research/R-CL57-59-pit-replay.md`.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import scripts.run_specifications as rs                              # noqa: E402
from adaptive_apex.research.held_book import load_adjusted_series    # noqa: E402
from adaptive_apex.research.pilot_test import round_trips            # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels   # noqa: E402
from adaptive_apex.testing.asset_access import (                     # noqa: E402
    SIDE_COST_BY_CLASS, asset_class_of)
from adaptive_apex.testing.t1_paper import step_paper                # noqa: E402

MIN_TRADES = 30          # the loop's own floor, carried not endorsed
PASSES = _ROOT / "data" / "loop_state" / "bg_passes.jsonl"
RESERVATIONS = _ROOT / "data" / "trials" / "holdout_reservations.jsonl"


def _sharpe(rets):
    rets = [r for r in rets if r is not None]
    if len(rets) < 2:
        return None
    m = sum(rets) / len(rets)
    var = sum((x - m) ** 2 for x in rets) / (len(rets) - 1)
    return (m / math.sqrt(var)) * math.sqrt(252) if var > 0 else None


def pass_cells():
    rows = [json.loads(l) for l in PASSES.read_text(encoding="utf-8").splitlines() if l.strip()]
    return sorted({(r["instrument"], r["family"]) for r in rows}), len(rows)


def measure_cell(sym, family, series, scratch: Path):
    cls = asset_class_of(sym) or "equity"
    side = SIDE_COST_BY_CLASS[cls]
    candidate = rs.GRIDS[family][1]
    # the backtest stream and the loop's boundary
    net = rs.single_returns({sym: series}, family, candidate, 2 * side)
    n = len(net)
    dev_n = int(n * 0.75)
    window_bars = n - dev_n
    bt_window = net[dev_n:]
    # positions, the one definition
    fn = rs.SINGLE[family]
    pos, posmap = 0, {}
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, candidate, pos)
        posmap[i] = pos
    seq = [posmap.get(rs.WARMUP + k, 0) for k in range(n)]
    opened, done = round_trips(seq[dev_n:], prior=seq[dev_n - 1] if dev_n else 0)
    # the paper engine over the same window, into scratch stores
    start_after = series[rs.WARMUP + dev_n - 1][0]
    state, tele = scratch / f"{sym}_{family}_state.jsonl", scratch / f"{sym}_{family}_tele.jsonl"
    r = step_paper(state, tele, strategy_id=f"MEASURE-{sym}-{family}", family=family,
                   instrument=sym, params=candidate, series=series, cost_side=side,
                   start_after=start_after)
    eq = [p["equity"] for p in r["equity_points"]]
    paper_rets = [eq[i] / eq[i - 1] - 1 for i in range(1, len(eq))]
    # regimes inside the window, FILTERED
    labels = filtered_labels([{"ts": d, "close": px} for d, px in series])
    win_dates = [series[rs.WARMUP + k][0] for k in range(dev_n, n)]
    states = {labels[d][0] if isinstance(labels.get(d), tuple) else labels.get(d)
              for d in win_dates if d in labels}
    # THE CONVENTION DECOMPOSITION — why the two levels differ, isolated.
    # (a) the same stream, same delay, same cost, in SIMPLE returns;
    # (b) the same stream in LOG returns with ONE MORE bar of delay.
    simple, delayed = [], []
    for k in range(dev_n, n):
        i = rs.WARMUP + k
        held = posmap.get(i - 1, 0)
        v = (series[i][1] / series[i - 1][1] - 1) if held else 0.0
        if posmap.get(i, 0) != held:
            v -= side
        simple.append(v)
        held2 = posmap.get(i - 2, 0)
        dv = math.log(series[i][1] / series[i - 1][1]) if held2 else 0.0
        if posmap.get(i - 1, 0) != held2:
            dv -= side
        delayed.append(dv)
    bt_sr, pp_sr = _sharpe(bt_window), _sharpe(paper_rets)
    simple_sr, delayed_sr = _sharpe(simple), _sharpe(delayed)
    return {
        "instrument": sym, "family": family, "class": cls, "side_cost": side,
        "bars": len(series), "dev_n": dev_n, "window_bars": window_bars,
        "window_start": win_dates[0] if win_dates else None, "window_end": win_dates[-1] if win_dates else None,
        "backtest_sharpe": None if bt_sr is None else round(bt_sr, 3),
        "paper_sharpe": None if pp_sr is None else round(pp_sr, 3),
        "sign_agrees": (bt_sr is not None and pp_sr is not None and (bt_sr > 0) == (pp_sr > 0)),
        "level_ratio_bt_over_paper": (round(bt_sr / pp_sr, 2) if bt_sr and pp_sr and pp_sr != 0 else None),
        "convention_simple_minus_log": (None if (simple_sr is None or bt_sr is None)
                                        else round(simple_sr - bt_sr, 3)),
        "convention_extra_delay": (None if (delayed_sr is None or bt_sr is None)
                                   else round(delayed_sr - bt_sr, 3)),
        "paper_trades": len(r["trades"]), "paper_equity_points": len(eq),
        "round_trips_opened": opened, "round_trips_completed": done,
        "meets_30": done >= MIN_TRADES,
        "regimes_spanned": len({s for s in states if s is not None}),
    }


def count_permutation_callers():
    out = []
    for sub in ("adaptive_apex", "scripts", "tests"):
        for p in (_ROOT / sub).rglob("*.py"):
            if p.name == "monte_carlo.py" or "__pycache__" in p.parts:
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            if re.search(r"\bsignal_permutation\s*\(", txt):
                out.append(str(p.relative_to(_ROOT)))
    return sorted(out)


def count_reservations():
    if not RESERVATIONS.exists():
        return {"exists": False, "rows": 0}
    rows = [l for l in RESERVATIONS.read_text(encoding="utf-8").splitlines() if l.strip()]
    return {"exists": True, "rows": len(rows)}


def departure_statuses():
    snaps = sorted((_ROOT / "data" / "prospecting").glob("universe_u-*.json"))
    if not snaps:
        return None
    d = json.loads(snaps[-1].read_text(encoding="utf-8"))
    nodes = d.get("nodes") or {}
    vals = list(nodes.values()) if isinstance(nodes, dict) else list(nodes)
    from collections import Counter
    return {"snapshot": snaps[-1].name, "snapshots": len(snaps), "nodes": len(vals),
            "statuses": dict(Counter(str(v.get("status")) for v in vals))}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", default=str(_ROOT / "artifacts" / "measure_pit_replay.json"))
    ap.add_argument("--cache", default=str(_ROOT / "data" / "cache"))
    args = ap.parse_args(argv)

    cells, n_rows = pass_cells()
    results, skipped = [], []
    with tempfile.TemporaryDirectory() as td:
        scratch = Path(td)
        for sym, family in cells:
            series = load_adjusted_series(sym, args.cache)
            if len(series) <= rs.WARMUP + 40:
                skipped.append((f"{sym}/{family}", f"{len(series)} cached bars"))
                continue
            try:
                results.append(measure_cell(sym, family, series, scratch))
            except Exception as exc:
                skipped.append((f"{sym}/{family}", f"{type(exc).__name__}: {str(exc)[:90]}"))

    today = _dt.date.today().isoformat()
    print(f"MEASURED {today} — the replay path on {len(results)} pass cells "
          f"({n_rows} pass rows, {len(cells)} distinct); {len(skipped)} skipped")
    print(f"{'cell':34} {'win':>5} {'bt SR':>7} {'paper SR':>9} {'sign':>5} {'ratio':>6} "
          f"{'trips done':>10} {'>=30':>5} {'regimes':>7}")
    for c in results:
        print(f"{c['instrument'] + '/' + c['family']:34} {c['window_bars']:>5} "
              f"{str(c['backtest_sharpe']):>7} {str(c['paper_sharpe']):>9} "
              f"{'yes' if c['sign_agrees'] else 'NO':>5} {str(c['level_ratio_bt_over_paper']):>6} "
              f"{c['round_trips_completed']:>10} {'yes' if c['meets_30'] else 'no':>5} {c['regimes_spanned']:>7}")
    agree = sum(1 for c in results if c["sign_agrees"])
    meets = sum(1 for c in results if c["meets_30"])
    ratios = [abs(c["level_ratio_bt_over_paper"]) for c in results if c["level_ratio_bt_over_paper"]]
    print(f"\nCL-57: sign agrees {agree}/{len(results)}; |bt/paper| ratio max {max(ratios) if ratios else None}; "
          f"cells with 30+ completed round trips in the window {meets}/{len(results)}; "
          f"regimes spanned: {sorted(c['regimes_spanned'] for c in results)}")
    higher = sum(1 for c in results if c["paper_sharpe"] and c["backtest_sharpe"]
                 and c["paper_sharpe"] > c["backtest_sharpe"])
    cs = [c["convention_simple_minus_log"] for c in results if c["convention_simple_minus_log"] is not None]
    cd = [c["convention_extra_delay"] for c in results if c["convention_extra_delay"] is not None]
    cs_pos = sum(1 for x in cs if x > 0)
    print(f"CL-57 RESTATED: paper reads HIGHER than the backtest on {higher}/{len(results)} cells, so the "
          f"level gap is not cost. Decomposed — log->simple {min(cs):+.3f}..{max(cs):+.3f}, positive on "
          f"{cs_pos}/{len(cs)} (the mean effect is a theorem, the SHARPE effect is not: on a skewed "
          f"series the variance moves too), one extra bar of delay {min(cd):+.3f}..{max(cd):+.3f} "
          f"(either way, and the larger term)")
    callers = count_permutation_callers()
    print(f"CL-58: signal_permutation callers outside monte_carlo.py: {len(callers)} {callers}")
    res = count_reservations()
    print(f"CL-59: holdout reservation store {RESERVATIONS.relative_to(_ROOT)}: {res}")
    dep = departure_statuses()
    print(f"departure path: {dep}")
    if skipped:
        print(f"skipped: {skipped}")
    out = {"measured_on": today, "pass_rows": n_rows, "cells": results, "skipped": skipped,
           "cl57": {"sign_agrees": agree, "cells": len(results), "ratio_max": max(ratios) if ratios else None,
                    "cells_meeting_30": meets, "paper_higher_than_backtest": higher,
                    "convention_simple_minus_log": [min(cs), max(cs)] if cs else None,
                    "convention_extra_delay": [min(cd), max(cd)] if cd else None},
           "cl58": {"signal_permutation_callers": callers},
           "cl59": {"reservation_store": res}, "departures": dep,
           "method": "scripts/measure_pit_replay.py (docstring)"}
    Path(args.json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(f"artifact: {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
