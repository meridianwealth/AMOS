"""Measure what each venue charges THIS account today, without trading,
and compare it with the cost registry — 2026-09-22 (ledger addendum 327).

  --kraken-fees     Kraken private TradeVolume for the registered crypto
                    pairs (needs KRAKEN_API_KEY / KRAKEN_API_SECRET in the
                    environment; never printed). A query; cannot trade.
  --kraken-spreads  Kraken public Ticker bid/ask samples (no credentials).
  --drift           Resolve every latest measurement (this ledger plus the
                    IBKR preview and quote ledgers) against the registry as
                    of its day and print the verdicts. Nothing is applied.
  --continuous      The standing DAILY loop under daemon_manager
                    (`venue_fees`): each cycle samples the Kraken spread,
                    reads TradeVolume when credentials are present (a
                    refusal is printed and the loop goes on), and prints the
                    drift. The date is read from the clock at the I/O
                    boundary each cycle (orchestration, not a decision).

Usage:
  python scripts/venue_fee_measure.py --on 2026-09-22 --kraken-spreads --samples 10 --interval-s 6 --drift
  python scripts/venue_fee_measure.py --on 2026-09-22 --kraken-fees --drift
"""
from __future__ import annotations

import argparse
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex import secret_env                           # noqa: E402
from adaptive_apex.execution import venue_fee_measure as vf     # noqa: E402
from adaptive_apex.execution.cost_registry import build_default_registry  # noqa: E402

DEFAULT_INSTRUMENTS = ("BTC-USD",)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", "--run-on", dest="on", required=True)
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=24 * 3600)
    ap.add_argument("--instrument", action="append")
    ap.add_argument("--kraken-fees", action="store_true")
    ap.add_argument("--kraken-spreads", action="store_true")
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--interval-s", type=float, default=6.0)
    ap.add_argument("--drift", action="store_true")
    ap.add_argument("--health-root", default=None)
    args = ap.parse_args(argv)
    root = args.health_root or vf.HEALTH_DATA_DIR
    instruments = tuple(args.instrument or DEFAULT_INSTRUMENTS)
    if args.continuous:
        import datetime as _dt
        import time as _time
        run_on = args.on
        while True:
            rc = _one_cycle(run_on, instruments, root, kraken_fees=True, kraken_spreads=True,
                            samples=args.samples, interval_s=args.interval_s, drift=True)
            print(f"[venue_fees] cycle {run_on} rc={rc}", flush=True)
            _time.sleep(args.interval_seconds)
            run_on = _dt.date.today().isoformat()
    return _one_cycle(args.on, instruments, root, kraken_fees=args.kraken_fees,
                      kraken_spreads=args.kraken_spreads, samples=args.samples,
                      interval_s=args.interval_s, drift=args.drift)


def _one_cycle(on, instruments, root, *, kraken_fees, kraken_spreads, samples, interval_s, drift):
    args = argparse.Namespace(on=on, kraken_fees=kraken_fees, kraken_spreads=kraken_spreads,
                              samples=samples, interval_s=interval_s, drift=drift)
    written = []
    if args.kraken_fees:
        # `G11 CP-ENV-DOTENV` (2026-09-26, ledger addendum 433). This read the
        # process environment ONLY, so in any process that did not already carry
        # the credentials — which is every scheduled run — the fee arm fell
        # through to the public-quote arm without saying so. Measured before the
        # fix: 17 rows in the measurements ledger, all `public Ticker`, ZERO
        # with a fee. The credentials were in `.env` the whole time (addendum
        # 360). `secret_env.get` reads the environment FIRST, so an exported
        # value still wins, and it never prints or logs a value.
        key = secret_env.get("KRAKEN_API_KEY") or ""
        secret = secret_env.get("KRAKEN_API_SECRET") or ""
        missing = secret_env.absent(("KRAKEN_API_KEY", "KRAKEN_API_SECRET"))
        if missing:
            # Names only. A length report would be a lie here: they are absent.
            print(f"kraken fees: credential(s) not found in the environment or "
                  f".env: {missing}. The fee arm is SKIPPED, not defaulted.")
        else:
            lengths = secret_env.present(("KRAKEN_API_KEY", "KRAKEN_API_SECRET"))
            print("kraken fees: credentials resolved "
                  + ", ".join(f"{k} ({n} chars)" for k, n in sorted(lengths.items())))
        try:
            rows = vf.kraken_trade_volume(api_key=key, api_secret=secret,
                                          instruments=instruments, run_on=args.on)
        except vf.VenueFeeMisuse as exc:
            print(f"REFUSED (kraken fees): {exc}")
            rows = []
            if not (args.kraken_spreads or args.drift):
                return 1
        if rows:
            vf.append_rows(rows, root=root)
        written += rows
        for r in rows:
            if r.get("measured"):
                print(f"kraken {r['instrument']:8s} taker {r['fee_bps']:.2f} bps, maker "
                      f"{r['maker_fee_bps']} bps, 30d volume {r['volume_30d']:,.0f} "
                      f"{r.get('volume_currency')}, next {r['next_fee_bps']} bps at {r['next_volume']}")
            else:
                print(f"kraken {r['instrument']:8s} UNMEASURED: {r.get('note')}")
    if args.kraken_spreads:
        try:
            rows = vf.kraken_public_spread(instruments=instruments, run_on=args.on,
                                           samples=args.samples, interval_s=args.interval_s)
        except Exception as exc:                     # noqa: BLE001 — a venue outage is a line, not a crash
            print(f"REFUSED (kraken spreads): {type(exc).__name__}: {str(exc)[:120]}")
            rows = []
        if rows:
            vf.append_rows(rows, root=root)
        written += rows
        for r in rows:
            print(f"kraken {r['instrument']:8s} spread median {r['median_spread_bps']} bps, "
                  f"p90 {r['p90_spread_bps']}, two-sided {r['two_sided']}/{r['samples']}")
    if args.drift:
        verdicts = vf.drift_vs_registry(vf.latest_measurements(root), on=args.on,
                                        registry=build_default_registry())
        for v in verdicts:
            print(f"  {v['status']:10s} {v['venue']}/{v['instrument']}: {v['detail'][:150]}")
        print(vf.one_line(verdicts))
    if not (args.kraken_fees or args.kraken_spreads or args.drift):
        print("nothing asked: pass --kraken-fees, --kraken-spreads and/or --drift")
        return 2
    return 0


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("venue_fees", __file__)
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("venue_fees")
    except Exception:
        pass
    raise SystemExit(main())
