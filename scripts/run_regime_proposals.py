"""Run the regime-threshold shadow-proposal sweep — D7 §4's FIRST Stage-1
adaptation class. Built 2026-10-09 folding F59 (fault CL-168).

WHAT IT DOES. One sweep: resolve every open proposal whose horizon has
been reached, offer it to the A4 gate and record the refusal, score both
heads against the bars that actually arrived, then probe the live
calm/volatile boundary on every instrument the regime loop runs and raise
what the evidence supports. The record is append-only.

THE UNIVERSE IS THE REGIME LOOP'S OWN. `scripts/regime_loop.py`'s `PAIRS`
is imported rather than restated — the proposal is about the parameter
THOSE calls are made with, so a second universe list here would let the
two drift apart. The deflated siblings the loop also labels are left out:
`BTC-USD/USD-DEFLATED` is a derived series, and a proposal about a
parameter is about the parameter, not about one of its inputs.

THE SERIES ARE THE LOOP'S OWN TOO, through
`scripts/run_specifications.load_prices()` — the same loader
`regime_loop.seed_history` seeds from.

DETERMINISM. `--run-on` is required in anything scheduled; it defaults to
the machine's today ONLY for an interactive run and the value used is
printed, so a record can never carry a date nobody chose. Nothing random.

Run:
    py -3.14 scripts/run_regime_proposals.py --run-on 2026-10-09
    py -3.14 scripts/run_regime_proposals.py --dry-run     # probe, write nothing
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from adaptive_apex.research import regime_proposals as RP  # noqa: E402


def universe():
    """The regime loop's own instruments, imported from it."""
    from scripts.regime_loop import PAIRS
    return sorted(set(PAIRS.values()))


def series_for(instruments):
    import scripts.run_specifications as R
    prices = R.load_prices()
    out, missing = {}, []
    for sym in instruments:
        p = prices.get(sym)
        if not p:
            missing.append(sym)
            continue
        out[sym] = [{"ts": d, "close": v} for d, v in sorted(p.items())]
    return out, missing


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", default=None,
                    help="the sweep's date; required in anything scheduled")
    ap.add_argument("--dry-run", action="store_true",
                    help="probe and print, write no row")
    args = ap.parse_args()

    run_on = args.run_on or dt.date.today().isoformat()
    if not args.run_on:
        print(f"  no --run-on given; using this machine's today {run_on} "
              "(an interactive run only)")
    instruments = universe()
    series, missing = series_for(instruments)
    print(f"REGIME-THRESHOLD PROPOSALS — run_on {run_on}")
    print(f"  class: {RP.D7_CLASS_VERBATIM}")
    print(f"  live {RP.LIVE_PARAMETER} = {RP.live_default('vol_quantile'):g}, "
          f"declared tail share {RP.declared_tail_share():.4f}, alpha "
          f"{RP.COVERAGE_ALPHA}, chi2(1) crit {RP.chi2_1_critical():.4f}, "
          f"median floor {RP.MEDIAN_FLOOR}")
    print(f"  universe {len(instruments)}, series loaded {len(series)}"
          + (f", ABSENT {missing}" if missing else ""))
    if not series:
        print("  no series loaded; nothing to probe. Recorded as such only if "
              "not a dry run.")

    if args.dry_run:
        g = RP.generate(series_by_instrument=series)
        for r in g["raise"]:
            print(f"  RAISE  {r.get('instrument') or 'estate':14s} "
                  f"{r['parameter']} {r['current_value']:g} -> "
                  f"{r['proposed_value']:.4f}  H={r.get('horizon', {}).get('horizon')}")
        for d in g["declined"]:
            print(f"  {d['status']:11s} {(d.get('instrument') or 'estate'):14s} "
                  f"{str(d['why'])[:96]}")
        for a in g["absent"]:
            print(f"  ABSENT      {a['sub_class']:14s} {a['why'][:96]}")
        print(f"  {g['seen']['statement']}")
        return 0

    seam = RP.RegimeProposalSeam(REPO / RP.RECORD_REL, run_on=run_on,
                                 tick_ordinal=RP.tick_of(run_on))
    camp = seam.step(series_by_instrument=series)
    print(f"  raised now:   {camp['raised_now']}")
    print(f"  resolved now: {camp['resolved_now']}")
    print(f"  totals: {json.dumps(camp['totals'])}")
    print(f"  skill:  {json.dumps(camp['skill'])}")
    print(f"  record: {RP.RECORD_REL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
