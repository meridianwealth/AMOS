r"""Measure every targeted instrument's cost from the venue's own book.

`G09 CP-FABRIC-COST`, on Hussain's decision of 2026-10-01: per-instrument
figures, near-accurate, tier-recorded.

ROUTE, and why this one. All 109 targeted crypto pairs are listed on Kraken with
USD quotes — checked against `AssetPairs`, 109 of 109 — so each has a public
order book, free and unauthenticated. Pricing them from cached bars was refuted
the same day: Roll-15m reads 86.8 bps on GMAB.CO against a live quoted 8.547, a
factor of 10.16 on an illiquid name.

The FEE TIER is read once per run from Kraken's private `TradeVolume` (read-only
key) and stamped on every row, because a venue fee is a function of the
account's standing and a figure is only true of the tier it was measured under.

CL-439 (RULED by Hussain, ledger addendum 970, option 3): the TRADED MAJORS
(`cost_coverage.TRADED_MAJOR_ROWS`, the pairs the kappa collector measures) are
measured too, read-only, and `--majors-only` measures nothing else. A major's
pair name is the venue's own (`venue_fee_measure.KRAKEN_PAIRS`: Kraken spells
bitcoin XBT, which the base-asset map cannot find), and every row records
`tick_size_bps`, the pair's price increment at the read's mid - the floor of
the band a second read is compared within (`cost_coverage.second_read`). A
read of a major is EVIDENCE until a second read on a LATER day agrees.

CL-442: that later read is taken by the standing loop `major_cost` under the
daemon manager (`--continuous --majors-only`, one read a day), so the ruled
charge no longer waits on a session running this by hand. Under
`--continuous` the run day is read from the clock once per cycle at the I/O
boundary, a failed cycle is a log line and the loop sleeps to the next, and
every row carries the release id. ~~The whole-target measurement stays on
demand.~~

*Dated correction, 2026-11-18 (F10 / CL-845, session A8):* the line struck
above no longer holds. The standing loop drops `--majors-only` and reads
every crypto target once a day, the majors FIRST, each row appended as it is
folded so a kill keeps what was measured. Before this, 133 of 136 instruments
had one read, dated 2026-10-01 or 2026-10-03
(`research/R-CL845-noncore-cost-cadence.md`). `--majors-only` keeps its
CL-439 meaning on demand.

Writes one row per instrument per sample to its own ledger. **Registration into
`cost_registry` is NOT done here** — that is a cost act with its own evidence and
ruling, and this produces the evidence for it.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex import secret_env                              # noqa: E402
from adaptive_apex.execution.per_instrument_cost import (
    fold_samples,          # noqa: E402
    FeeTier, PerInstrumentMisuse, SIZE_GRID_USD, measure_instrument,
)
from adaptive_apex.execution import venue_fee_measure as vfm       # noqa: E402
from adaptive_apex.prospecting.cost_coverage import TRADED_MAJOR_ROWS  # noqa: E402

OUT = os.path.join("data", "health", "per_instrument_cost.jsonl")
TARGETS = os.path.join("data", "prospecting", "targeting_table.json")


def kraken_depth(pair: str, count: int = 100) -> dict:
    url = (f"https://api.kraken.com/0/public/Depth?pair={pair}&count={count}")
    with urllib.request.urlopen(url, timeout=15) as r:
        d = json.loads(r.read().decode())
    if d.get("error"):
        raise RuntimeError(f"{pair}: {d['error']}")
    k = next(iter(d["result"]))
    return {"bids": [(float(p), float(v)) for p, v, *_ in d["result"][k]["bids"]],
            "asks": [(float(p), float(v)) for p, v, *_ in d["result"][k]["asks"]]}


def kraken_usd_pairs() -> dict:
    """base asset -> Kraken pair name, for every USD-quoted pair."""
    with urllib.request.urlopen(
            "https://api.kraken.com/0/public/AssetPairs", timeout=25) as r:
        d = json.loads(r.read().decode())
    out = {}
    for name, v in d["result"].items():
        if v.get("quote") not in ("ZUSD", "USD"):
            continue
        out[str(v.get("base", "")).lstrip("X").upper()] = name
        alt = str(v.get("altname", ""))
        if alt.endswith("USD"):
            out[alt[:-3].upper()] = name
        TICKS[name] = _tick(v.get("tick_size"))
    return out


#: pair name -> the venue's price increment (`AssetPairs` `tick_size`), filled
#: by `kraken_usd_pairs`. None where the venue states none.
TICKS: dict = {}


def _tick(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f > 0 else None


def tick_size_bps(tick, bids, asks):
    """One tick as bps of the read's mid, or None without a tick or a book."""
    if not tick or not bids or not asks:
        return None
    mid = (float(bids[0][0]) + float(asks[0][0])) / 2.0
    return tick / mid * 1e4 if mid > 0 else None


def read_tiers(instruments, run_on: str) -> dict:
    """`{instrument: FeeTier}` — the account's standing PER PAIR.

    **Was `read_tier`, which read BTC-USD once and stamped every instrument.**
    Measured 2026-10-01: Kraken prices stablecoin pairs at taker 20.0 / maker
    20.0 against 80.0 / 40.0 for the rest, so one pair's rate is not the
    account's rate. The earlier claim that the fee has no instrument variation
    was an artefact of that stamp.

    A pair the venue returns no fee for is ABSENT from the result and is skipped
    by the caller. **It is never given another pair's rate**, which is the defect
    this replaced.
    """
    env = secret_env.from_env_file()
    rows = vfm.kraken_trade_volume(
        api_key=env["KRAKEN_API_KEY"], api_secret=env["KRAKEN_API_SECRET"],
        instruments=list(instruments), run_on=run_on)
    if not rows:
        raise PerInstrumentMisuse("TradeVolume returned no rows")
    out = {}
    for row in rows:
        try:
            out[str(row.get("instrument"))] = FeeTier.from_trade_volume_row(row)
        except PerInstrumentMisuse:
            continue                      # unmeasured: absent, never borrowed
    return out


def today_utc() -> str:
    """The run day at the I/O boundary of a standing cycle (CL-442)."""
    return time.strftime("%Y-%m-%d", time.gmtime())


def _release_id_here():
    # CL-244, addendum 717 ruling 1: every record row carries the release id
    from adaptive_apex.governance.live_root import release_id_here
    return release_id_here()


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    p = argparse.ArgumentParser()
    p.add_argument("--on", default=None,
                   help="run day, YYYY-MM-DD; required for a one-off, the "
                        "launch day under --continuous")
    p.add_argument("--samples", type=int, default=3)
    p.add_argument("--interval-s", type=float, default=1.2)
    p.add_argument("--limit", type=int, default=0, help="0 = all targeted")
    p.add_argument("--out", default=OUT)
    p.add_argument("--majors-only", action="store_true",
                   help="CL-439: measure only the traded majors")
    p.add_argument("--continuous", action="store_true",
                   help="CL-442, the standing loop: one read per interval, the "
                        "run day read from the clock once per cycle")
    p.add_argument("--interval-seconds", type=int, default=86400)
    p.add_argument("--max-cycles", type=int, default=None,
                   help="stop after this many cycles (tests); default forever")
    a = p.parse_args(argv)
    if not a.continuous:
        if not a.on:
            p.error("--on is required for a one-off measurement")
        return run_once(a, a.on)
    cycles = 0
    while True:
        run_on = today_utc()                      # the I/O boundary, once per cycle
        started = time.time()
        try:
            run_once(a, run_on)
        except Exception as exc:                  # noqa: BLE001 - logged, next cycle
            print(f"major_cost: cycle on {run_on} failed: {exc!r}; sleeping to the next")
        sys.stdout.flush()
        cycles += 1
        if a.max_cycles is not None and cycles >= a.max_cycles:
            return 0
        time.sleep(max(0.0, a.interval_seconds - (time.time() - started)))


def run_once(a, run_on: str) -> int:
    """One measurement on `run_on`: the body the one-off and every standing
    cycle share."""

    majors = [r["instrument"] for r in TRADED_MAJOR_ROWS]
    if a.majors_only:
        crypto = list(majors)
    else:
        targets = json.load(open(TARGETS, encoding="utf-8"))["rows"]
        crypto = [r["instrument"] for r in targets if r["asset_class"] == "crypto"]
        if a.limit:
            crypto = crypto[:a.limit]
        # CL-845: the majors FIRST. The standing loop now reads every target
        # (~7 min a cycle), and a cycle cut short must still have taken the
        # read CL-439's second-read rule charges from.
        crypto = list(majors) + [c for c in crypto if c not in majors]

    tiers = read_tiers(crypto, run_on)
    by_rate = {}
    for inst, t in tiers.items():
        by_rate.setdefault((t.taker_bps, t.maker_bps), []).append(inst)
    print(f"fee tiers read PER PAIR: {len(tiers)} of {len(crypto)} priced by the "
          f"venue")
    for (tk, mk), insts in sorted(by_rate.items()):
        print(f"  taker {tk} / maker {mk} bps: {len(insts)} pair(s)"
              + (f"  e.g. {insts[:3]}" if len(insts) < len(tiers) else ""))
    unpriced = [i for i in crypto if i not in tiers]
    if unpriced:
        print(f"  NO FEE RETURNED for {len(unpriced)}: {unpriced[:6]} — these are "
              f"SKIPPED, never given another pair's rate")
    pairs = kraken_usd_pairs()

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    # CL-442: a standing loop writes this store, so each row is one whole
    # locked append (F98's census refuses a multi-row append a kill can tear)
    from adaptive_apex.governance.locked_append import append_line
    rows, absent, failed = [], [], []
    for i, inst in enumerate(crypto, 1):
        base = inst.replace("-USD", "").upper()
        pair = vfm.KRAKEN_PAIRS.get(inst) or pairs.get(base)
        if not pair:
            absent.append(inst)
            continue
        tier = tiers.get(inst)
        if tier is None:
            absent.append(inst)
            continue
        spreads, samples = [], []
        for _ in range(a.samples):
            try:
                b = kraken_depth(pair)
                rec = measure_instrument(
                    instrument=inst, venue_pair=pair, bids=b["bids"],
                    asks=b["asks"], tier=tier, run_on=run_on)
                rec["tick_size_bps"] = tick_size_bps(TICKS.get(pair), b["bids"], b["asks"])
                samples.append(rec)
                spreads.append(rec["quoted_spread_bps"])
            except Exception as e:                   # noqa: BLE001
                failed.append((inst, f"{type(e).__name__}: {str(e)[:70]}"))
            time.sleep(a.interval_s)
        if not samples:
            continue
        # G09 (2026-10-01): fold through the PURE rule, which retains the
        # samples and refuses a width when they are all identical. The
        # sample spacing travels with the row, because `--interval-s`
        # defaults to a RATE-LIMIT courtesy interval and a reader cannot
        # otherwise tell a measured dispersion from an unmoved book.
        best = fold_samples(samples, interval_s=a.interval_s)
        best["release"] = _release_id_here()
        rows.append(best)
        # CL-845: the row is appended as soon as it is folded. It used to be
        # written after the whole loop, so a wide cycle killed at instrument k
        # kept NOTHING; now it keeps k rows. Each row is still one whole locked
        # append (CL-442 / F98).
        append_line(a.out, json.dumps(best))
        if i % 10 == 0 or i == len(crypto):
            print(f"  {i}/{len(crypto)}  last {inst} "
                  f"spread {best['quoted_spread_bps_median']:.2f} bps")

    print()
    print(f"measured {len(rows)} instruments · not listed {len(absent)} · "
          f"sample failures {len(failed)}")
    if rows:
        sp = sorted(r["quoted_spread_bps_median"] for r in rows)
        print(f"quoted spread bps: median {statistics.median(sp):.3f}  "
              f"p10 {sp[len(sp)//10]:.3f}  p90 {sp[9*len(sp)//10]:.3f}  "
              f"max {sp[-1]:.3f}")
        zero = [r["instrument"] for r in rows if r["quoted_spread_bps_median"] == 0]
        print(f"exactly zero (would be refused): {len(zero)}")
        thin = sum(1 for r in rows
                   if not r["profile"][1]["filled"])      # USD 1,000 unfillable
        print(f"cannot absorb USD 1,000 on the visible book: {thin}")
    if absent:
        print(f"not listed on Kraken: {absent[:6]}")
    if failed:
        print(f"first failures: {failed[:3]}")
    print(f"-> {a.out}")
    return 0


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("major_cost", __file__)
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("major_cost")
    except Exception:
        pass
    raise SystemExit(main())
