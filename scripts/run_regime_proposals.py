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

~~THE SERIES ARE THE LOOP'S OWN TOO, through
`scripts/run_specifications.load_prices()` — the same loader
`regime_loop.seed_history` seeds from.~~ *(Struck 2026-11-16, F32 / CL-733,
session A4: that loader opens `artifacts/crypto_group_a_prices_raw.csv`, which
ends 2026-08-25 and which nothing rewrites, so no proposal could ever be
scored.)* THE SERIES COME THROUGH THE RULED DATA LAYER (addendum 132):
`regime_proposals.load_series`, `market_data.get_bars` at `1d` with R-TB-4's
trusted prefix, the creation loop's own pair. ~~`regime_loop.seed_history`
still seeds from the frozen file; that is its own row, not this one.~~
*(Struck the same day, CL-739: `regime_loop.seed_history` now reads through
the same `load_series`, so the loop and the sweep stand on one series again.)*

ONE SWEEP PER RUN DAY. A run day already carrying a campaign row is not swept
again (`regime_proposals.sweep_once`); the creation loop calls the same entry.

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


def series_for(instruments, run_on):
    """F32 / CL-733: the ruled data layer, trusted prefix only."""
    got = RP.load_series(instruments, fetched_on=run_on)
    for inst, rd in RP.series_read(got).items():
        print(f"  series {inst:<9} {rd.get('state', '?'):<12} last trusted "
              f"{rd.get('last_trusted')}"
              + (f"  ({rd['why']})" if rd.get("why") else ""))
    return got


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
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
    got = series_for(instruments, run_on)
    series, missing = got["series"], got["missing"]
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

    out = RP.sweep_once(REPO / RP.RECORD_REL, run_on=run_on,
                        instruments=instruments,
                        loader=lambda _i, fetched_on: got)
    if out["skipped"]:
        print(f"  NOT SWEPT: {out['why']} ({out['run_on']})")
        return 0
    camp = out["campaign"]
    print(f"  awaiting bars: {camp.get('awaiting_bars_now')}")
    print(f"  raised now:   {camp['raised_now']}")
    print(f"  resolved now: {camp['resolved_now']}")
    print(f"  totals: {json.dumps(camp['totals'])}")
    print(f"  skill:  {json.dumps(camp['skill'])}")
    print(f"  record: {RP.RECORD_REL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
