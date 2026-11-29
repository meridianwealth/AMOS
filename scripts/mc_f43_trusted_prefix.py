r"""THE PLANTED-CONTROL GATE for F43 CR-TRUSTED-PREFIX (fault CL-142).

R-TB-4 at the loader the sweep actually uses. Research:
`research/R-CL142-trusted-prefix-at-the-sweep.md`.

**WHAT A GATE HERE HAS TO EARN, AND WHY THE OBVIOUS PLANT IS NOT ENOUGH.**
A plant that declares a tail and checks it was dropped proves almost nothing:
`provenance.trusted_prefix` already has that test and CL-142 was never about
whether slicing works. The defect was a rule that reached no loop, and the
two ways a repair of it goes wrong are (a) slicing the WRONG bars — which the
resample makes easy and which nothing downstream reports — and (b) a silent
no-op that reads as a pass. Every arm below attacks one of those.

**THE GATE'S OWN FIRST DRAFT WAS FALSE AND IS WHY THIS DOCSTRING EXISTS.**
Its six arms built a world in which each defect WOULD manifest and then
asserted the shipped reader handled it. That is a conformance check, not a
plant: run against a correct reader every arm stayed quiet, so the gate
reported `RED: 3 of 18 plants alarmed` on an implementation with nothing
wrong with it — and a later session reading that RED would have "fixed" the
reader to satisfy it. **A PLANT MUST INJECT THE DEFECT, not the conditions
under which the defect would show.** So each arm now carries a deliberately
broken READER, and the detector is a predicate over the reading it returns;
the twin is the shipped reader on the identical world. That makes this the
nineteenth check in this programme found false by running it rather than by
reading it.

    py -3.14 scripts/mc_f43_trusted_prefix.py
    py -3.14 scripts/mc_f43_trusted_prefix.py --json
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import pathlib
import random
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.series import provenance as pv            # noqa: E402
from adaptive_apex.series import trusted_series as tsx       # noqa: E402

R24 = {
    "red": [
        "NO-SLICE: a reader that honours nothing, so a declared-incomplete "
        "tail reaches the fit while the state still reads OK",
        "RESAMPLE-UNTRANSLATED: a reader that applies the 1h trusted count "
        "to a 4h series, keeping about k times too many bars",
        "RESAMPLE-CEIL: a reader that rounds the translated count UP, so a "
        "4h bar whose closing hour is untrusted survives",
        "SILENT-NOOP: a reader that reports OK when the record could not be "
        "read, making 'nothing excluded' indistinguishable from 'nothing "
        "asked'",
        "LENGTH-BLIND: a reader that slices by count on a series of another "
        "length, dropping the wrong bars rather than fewer",
        "ORDER-INVERTED: the SHIPPED reader called after a front-trim, so "
        "the count no longer counts from the start of the series it slices",
    ],
    "green": [
        "the shipped `trusted_series.trusted_reading` on each of the same "
        "six worlds, called in the loop's own order - 0 alarms",
    ],
    "same_path": (
        "plant and twin run the SAME detector over a reading of the SAME "
        "cache file and sidecar, built by one fixture; they differ only in "
        "which reader produced the reading, or (ORDER-INVERTED) in where the "
        "shipped reader is called relative to the front-trim"),
    "seeds": {"fixed": [7, 11], "fresh": "the run day"},
}


# ───────────────────────────────────────────────────────── the world fixture

def _sidecar(bars, trusted, *, interval_seconds=86400, symbol="PLANT.US",
             basis="SESSION_CALENDAR", declared_bars=None):
    return {
        "schema_version": pv.SCHEMA_VERSION,
        "series_id": f"{symbol}@{interval_seconds}s",
        "bar_interval_seconds": interval_seconds,
        "timestamp_unit": "seconds",
        "timestamp_convention": "open",
        "interval_declared_by": "VENDOR_DOCUMENTED",
        "symbol": symbol, "venue": "ibkr", "source": "eodhd",
        "trusted_bars": trusted,
        "bars": bars if declared_bars is None else declared_bars,
        "completeness_basis": basis,
    }


def _world(root, stem, bars, trusted, *, interval_seconds=86400, step=86400,
           declared_bars=None, basis="SESSION_CALENDAR", rng=None,
           break_sidecar=False):
    """A cache file and its sidecar, in the spelling the fetcher writes.

    `rng` jitters the PRICES only, so no verdict here can depend on the
    seed — which is the point of carrying one: a gate whose answer moves
    with the seed is measuring the seed. The fixed seeds are the ratchet and
    the fresh one is the day.
    """
    path = pathlib.Path(root) / f"{stem}.csv"
    rows = ["date,value"]
    for i in range(bars):
        px = 100.0 + i + (rng.random() if rng is not None else 0.0)
        rows.append(f"{1_700_000_000 + i * step},{px:.6f}")
    path.write_text("\n".join(rows), encoding="utf-8")
    body = ({"symbol": symbol_of(stem), "bars": bars} if break_sidecar
            else _sidecar(bars, trusted, interval_seconds=interval_seconds,
                          declared_bars=declared_bars, basis=basis))
    # F43 / CL-864 (2026-11-19): the fetcher writes `first` and `last` on
    # every sidecar, and the resampled path places the prefix by stamp
    # against them. A world without them was not the fetcher's spelling.
    if not break_sidecar and bars:
        body["first"] = str(1_700_000_000)
        body["last"] = str(1_700_000_000 + (bars - 1) * step)
    path.with_suffix(pv.SIDECAR_SUFFIX).write_text(
        json.dumps(body), encoding="utf-8")
    return path


def symbol_of(stem):
    return stem.rsplit("_", 1)[0].replace("_", ".")


def _series(path):
    rows = path.read_text(encoding="utf-8").splitlines()[1:]
    return [(r.split(",")[0], float(r.split(",")[1])) for r in rows if r]


# ───────────────────────────────── the BROKEN readers — each one a plant

def reader_no_slice(series, symbol, interval, cache_dir):
    """Honours nothing and says OK. The defect CL-142 found, exactly."""
    r = tsx.trusted_reading(series, symbol, interval, cache_dir=cache_dir)
    return dataclasses.replace(r, kept=list(series), exclusion=None,
                               state="OK")


def reader_resample_untranslated(series, symbol, interval, cache_dir):
    """Applies the SOURCE file's trusted count to the resampled series."""
    read = tsx.resolve_cache_read(symbol, interval, cache_dir)
    r = tsx.trusted_reading(series, symbol, interval, cache_dir=cache_dir)
    if read.path is None:
        return r
    try:
        source_trusted = pv.load_provenance(read.path).trusted_bars
    except Exception:                                      # noqa: BLE001
        return r
    return dataclasses.replace(r, kept=list(series)[:source_trusted],
                               trusted=source_trusted, state="OK")


def reader_resample_ceil(series, symbol, interval, cache_dir):
    """Rounds the translated count UP — the careless `ceil`."""
    read = tsx.resolve_cache_read(symbol, interval, cache_dir)
    r = tsx.trusted_reading(series, symbol, interval, cache_dir=cache_dir)
    if read.path is None or read.factor == 1:
        return r
    try:
        t = pv.load_provenance(read.path).trusted_bars
    except Exception:                                      # noqa: BLE001
        return r
    up = -(-t // read.factor)
    return dataclasses.replace(r, kept=list(series)[:up], trusted=up,
                               state="OK")


def reader_silent_noop(series, symbol, interval, cache_dir):
    """Reports OK when the record could not be read."""
    r = tsx.trusted_reading(series, symbol, interval, cache_dir=cache_dir)
    if r.state == "OK":
        return r
    return dataclasses.replace(r, state="OK", reason=None)


def reader_length_blind(series, symbol, interval, cache_dir):
    """Slices by the declared count whatever length the series is."""
    read = tsx.resolve_cache_read(symbol, interval, cache_dir)
    r = tsx.trusted_reading(series, symbol, interval, cache_dir=cache_dir)
    if read.path is None:
        return r
    try:
        t = pv.load_provenance(read.path).trusted_bars
    except Exception:                                      # noqa: BLE001
        return r
    return dataclasses.replace(r, kept=list(series)[:t], trusted=t,
                               state="OK")


SHIPPED = tsx.trusted_reading


def shipped(series, symbol, interval, cache_dir):
    return SHIPPED(series, symbol, interval, cache_dir=cache_dir)


# ─────────────────────── the six arms: one world, one detector, two readers

def arm_no_slice(root, rng, reader):
    bars = 600
    path = _world(root, "PLANT_US_daily", bars, bars - 1, rng=rng)
    r = reader(_series(path), "PLANT.US", "1d", root)
    survived = len(r.kept) > bars - 1
    return survived, (f"declared {bars - 1} trusted of {bars}; the reading "
                      f"kept {len(r.kept)}, state {r.state}")


def arm_resample_untranslated(root, rng, reader):
    k, n = 4, 400
    path = _world(root, "PLANT_CC_1h", n, n - 1, interval_seconds=3600,
                  step=3600, basis="VENDOR_CLOSE_TIME", rng=rng)
    resampled = _series(path)[k - 1::k]
    r = reader(resampled, "PLANT.CC", "4h", root)
    too_many = len(r.kept) > len(resampled) or len(r.kept) > (n - 1) // k
    return too_many, (f"4h series of {len(resampled)} bar(s) from {n} hours, "
                      f"{n - 1} trusted; the reading kept {len(r.kept)}, "
                      f"want at most {(n - 1) // k}")


def arm_resample_ceil(root, rng, reader):
    """The untrusted hour IS a group close here, so one 4h bar must go."""
    k, n, trusted = 4, 400, 399
    path = _world(root, "PLANT_CC_1h", n, trusted, interval_seconds=3600,
                  step=3600, basis="VENDOR_CLOSE_TIME", rng=rng)
    resampled = _series(path)[k - 1::k]
    r = reader(resampled, "PLANT.CC", "4h", root)
    if not r.kept:
        return True, "nothing kept at all"
    closing_index = len(r.kept) * k - 1
    return closing_index > trusted - 1, (
        f"last kept 4h bar closes at hour index {closing_index}; the "
        f"trusted prefix ends at {trusted - 1} (kept {len(r.kept)} of "
        f"{len(resampled)})")


def arm_silent_noop(root, rng, reader):
    bars = 600
    path = _world(root, "PLANT_US_daily", bars, bars - 1, rng=rng,
                  break_sidecar=True)
    r = reader(_series(path), "PLANT.US", "1d", root)
    # the record cannot be read, so a reading that says OK is lying, and
    # one that excluded nothing without saying why is the same lie quieter
    reads_clean = r.state == "OK" or "NOT APPLIED" not in r.note()
    return reads_clean, (f"the sidecar omits every required field; the "
                         f"reading says state={r.state!r}, excluded "
                         f"{r.bars_excluded}, note={r.note()[:60]!r}")


def arm_length_blind(root, rng, reader):
    bars, declared = 600, 590
    path = _world(root, "PLANT_US_daily", bars, bars - 1,
                  declared_bars=declared, rng=rng)
    r = reader(_series(path), "PLANT.US", "1d", root)
    sliced = len(r.kept) != bars
    return sliced, (f"the record describes {declared} bar(s) and the series "
                    f"holds {bars}; the reading kept {len(r.kept)}, state "
                    f"{r.state}")


def arm_order_inverted(root, rng, reader):
    """The one arm whose plant is in the CALLER, not the reader.

    `trusted_bars` counts from the start, so a front-trim invalidates it.
    Both sides use the shipped reader; the plant calls it AFTER the trim,
    which is the order the loop deliberately does not use.
    """
    bars, cut = 600, 50
    path = _world(root, "PLANT_US_daily", bars, bars - 1, rng=rng)
    whole = _series(path)
    inverted = reader is not shipped
    if inverted:
        r = SHIPPED(whole[cut:], "PLANT.US", "1d", cache_dir=root)
        kept = r.kept
    else:
        r = SHIPPED(whole, "PLANT.US", "1d", cache_dir=root)
        kept = r.kept[cut:]
    want_last = whole[bars - 2][0]          # the newest TRUSTED bar's stamp
    wrong = (not kept) or kept[-1][0] != want_last
    return wrong, (f"kept {len(kept)} bar(s) ending at "
                   f"{kept[-1][0] if kept else None}; the newest trusted "
                   f"bar is {want_last} (state {r.state})")


#: (name, arm, the BROKEN reader that is this arm's plant). The twin is
#: always `shipped` on the identical world.
ARMS = (
    ("NO-SLICE", arm_no_slice, reader_no_slice),
    ("RESAMPLE-UNTRANSLATED", arm_resample_untranslated,
     reader_resample_untranslated),
    ("RESAMPLE-CEIL", arm_resample_ceil, reader_resample_ceil),
    ("SILENT-NOOP", arm_silent_noop, reader_silent_noop),
    ("LENGTH-BLIND", arm_length_blind, reader_length_blind),
    ("ORDER-INVERTED", arm_order_inverted, None),
)


def run(seed):
    rng = random.Random(seed)
    out = []
    for name, arm, broken in ARMS:
        for world, reader in (("plant", broken or arm_order_inverted),
                              ("twin", shipped)):
            root = tempfile.mkdtemp(prefix="mc_f43_")
            try:
                alarmed, detail = arm(root, rng, reader)
            finally:
                shutil.rmtree(root, ignore_errors=True)
            out.append({"arm": name, "world": world,
                        "alarmed": bool(alarmed), "detail": detail,
                        "seed": seed})
    return out


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--run-on", default=None,
                    help="the fresh seed's day; threaded, never read from a "
                         "clock inside a decision path")
    args = ap.parse_args(argv)

    seeds = list(R24["seeds"]["fixed"])
    if args.run_on:
        seeds.append(int(args.run_on.replace("-", "")))
    else:
        import datetime
        seeds.append(int(datetime.date.today().isoformat().replace("-", "")))

    rows = []
    for seed in seeds:
        rows.extend(run(seed))

    plants = [r for r in rows if r["world"] == "plant"]
    twins = [r for r in rows if r["world"] == "twin"]
    red = [r for r in plants if r["alarmed"]]
    noisy = [r for r in twins if r["alarmed"]]
    ok = len(red) == len(plants) and not noisy

    # The verdict names HOW MANY PLANTS RAN. A gate in this estate has
    # claimed "GREEN with every plant RED" on zero plants run.
    verdict = (f"{'GREEN' if ok else 'RED'}: {len(red)} of {len(plants)} "
               f"plants alarmed across {len(seeds)} seed(s) "
               f"({len(ARMS)} arms x {len(seeds)} seeds), "
               f"{len(noisy)} of {len(twins)} healthy twins alarmed")
    if args.json:
        print(json.dumps({"verdict": verdict, "ok": ok, "seeds": seeds,
                          "rows": rows}, indent=1))
    else:
        for r in rows:
            flag = "ALARM" if r["alarmed"] else "quiet"
            want = "ALARM" if r["world"] == "plant" else "quiet"
            mark = "" if flag == want else "  <-- WRONG"
            print(f"  seed {r['seed']:>9} {r['arm']:<24} {r['world']:<6} "
                  f"{flag:<6}{mark}")
            if flag != want:
                print(f"      {r['detail']}")
        print()
        print(verdict)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
