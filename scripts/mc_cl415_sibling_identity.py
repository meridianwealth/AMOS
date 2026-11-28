r"""F03 / CL-415: is a symbol's daily file the same instrument as its own 1h file? (pre-registered)

    py -3.14 scripts/mc_cl415_sibling_identity.py                    # every seed, print
    py -3.14 scripts/mc_cl415_sibling_identity.py --out DIR          # also the records
    py -3.14 scripts/mc_cl415_sibling_identity.py --seeds 7 --worlds 20 --no-live   # quick

Pre-registered in `artifacts/mc_cl415_sibling_identity/preregistration.md` with
its amendments 1 to 4 (1-3 before any full run, 4 after it); the declared
SHA-1 (LF bytes) is the first token of `prereg_sha1.txt`, and the gate refuses
on a mismatch.

Simulation detail the pre-registration leaves open, fixed here before the first
run: the latent log price moves per UTC hour with Student-t(5) shocks scaled to
unit variance, under a GARCH(1,1) daily variance (alpha 0.08, beta 0.90) driven
by the previous day's realised move; the price of an hour is its END value; an
equity's session is read from the estate's own session calendar for `.US`.
Deterministic: every world draws from `numpy.random.default_rng` seeded by
integers only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.series import sibling_identity as SI        # noqa: E402
from adaptive_apex.series import series_clock as SC            # noqa: E402

FOLDER = REPO / "artifacts" / "mc_cl415_sibling_identity"
PREREG = FOLDER / "preregistration.md"
SEEDS = (7, 11, 415, 281028)          # 281028: fresh, fixed in the pre-registration
WORLDS = 200
N_DAYS = 1600
START = dt.datetime(2019, 1, 7, tzinfo=dt.timezone.utc)        # a Monday
BREAK_DAY = 800
CLEAN = ("T-SAME-CC", "T-SAME-FX", "T-SAME-EQ", "T-SAME-EQ-ILLIQ", "T-PEG", "T-OFFSET")
#: amendment 4 (b): L1 symbols adjudicated TRUE contradictions from the files
ADJUDICATED = {
    "APE-USD.CC": "2022Q2..2023Q2 at level 6.2-7.5, then 13 quarters CONSISTENT: "
                  "the daily file carried another token until mid-2023",
    "COHR.US": "daily 62.66 vs 1h 253.47 on 2021-09-01, both 43.11 on 2023-03-01: "
               "II-VI's adjusted history against Coherent Inc, one ticker from the "
               "July 2022 merger",
}
#: the 22 crypto symbols station 1's whole-file table read as collisions (L2)
L2_COLLISIONS = tuple(f"{t}-USD.CC" for t in (
    "ACT", "ARB", "APT", "GMT", "ZKP", "NTRN", "HFT", "LAYER", "STX", "SUPER", "GTC",
    "UNI", "RARE", "LIT", "JUP", "MASK", "STRK", "CYBER", "LUNA", "OMNI", "ONE", "RED"))
R24 = {
    "red": ["PL-nolevel: the level route removed breaks I2 on P-UNIT (a x1000 unit "
            "tracks perfectly)",
            "PL-notrack: the track route removed breaks I2 on P-COLLIDE-2X",
            "PL-levelforequity: a level gap admitted on an adjusted equity breaks I1 "
            "on T-SAME-EQ",
            "PL-k1: the track over one kept date breaks I1 on T-SAME-EQ-ILLIQ "
            "(amendment 1 is load-bearing)",
            "PL-wholefile: one whole-file verdict per quarter breaks I3 on P-PARTIAL"],
    "green": ["the twin: T-SAME-CC alone under the build, no quarter CONTRADICTED",
              "I1-I7 under the build on every seed"],
    "same_path": "sibling_identity.read_identity and station_reading over the same "
                 "simulated worlds; each plant sets sibling_identity.PLANT, the one "
                 "switch the module reads",
    "seeds": {"fixed": [7, 11, 415], "fresh": "281028, fixed in the pre-registration"},
}

# ---------------------------------------------------------------- calendars

HOURS = N_DAYS * 24
H_KEYS = [(START + dt.timedelta(hours=h)).strftime("%Y-%m-%d %H:%M") for h in range(HOURS)]
DAYS = [(START + dt.timedelta(days=d)).date() for d in range(N_DAYS)]


def _hour_index(t: dt.datetime) -> int:
    """The bar whose END is t."""
    return int((t - START).total_seconds() // 3600) - 1


def _calendar(sym: str):
    """(1h bar indices kept, [(day, end-bar index)] for the daily file)."""
    if sym.endswith(".CC"):
        bars = list(range(HOURS))
        daily = [(d, _hour_index(SC.anchor_close_utc(sym, d))) for d in DAYS]
    elif sym.endswith(".FOREX"):
        bars = []
        for h in range(HOURS):
            t = START + dt.timedelta(hours=h)
            wd = t.weekday()
            if (wd == 4 and t.hour >= 21) or wd == 5 or (wd == 6 and t.hour < 21):
                continue
            bars.append(h)
        daily = [(d, _hour_index(SC.anchor_close_utc(sym, d))) for d in DAYS if d.weekday() < 5]
    else:
        from adaptive_apex.data_vendors.bar_completeness import EQUITY_SUFFIX_VENUE
        from adaptive_apex.runtime.session_calendar import build_default_session_calendar
        venue = next(v for s, v in EQUITY_SUFFIX_VENUE.items() if sym.endswith(s))
        cal = build_default_session_calendar().for_venue(venue)
        bars, daily = [], []
        for d in DAYS:
            c = cal.bar_close_utc(d)
            if c is None:
                continue
            e = _hour_index(c)
            daily.append((d, e))
            bars.extend(range(e - 6, e + 1))
    daily = [(d, e) for d, e in daily if 0 <= e < HOURS]
    return bars, daily


CAL = {}


def calendar(sym):
    if sym not in CAL:
        CAL[sym] = _calendar(sym)
    return CAL[sym]


# ------------------------------------------------------------------- paths

def path(rng, sigma_day: float, p0: float, z=None) -> np.ndarray:
    """Hour-END prices, GARCH(1,1) daily variance, t(5) hourly shocks."""
    if z is None:
        z = rng.standard_t(5, size=HOURS) / math.sqrt(5 / 3)
    a, b = 0.08, 0.90
    w = sigma_day ** 2 * (1 - a - b)
    s2 = sigma_day ** 2
    out = np.empty(HOURS)
    for d in range(N_DAYS):
        sl = slice(d * 24, d * 24 + 24)
        out[sl] = z[sl] * math.sqrt(s2 / 24)
        e2 = float(np.sum(out[sl])) ** 2
        s2 = w + a * e2 + b * s2
    return p0 * np.exp(np.cumsum(out))


def _round_sf(x: float, sf: int) -> float:
    if x <= 0:
        return x
    return round(x, sf - 1 - int(math.floor(math.log10(x))))


def world(name: str, seed: int, w: int):
    """(symbol, daily rows, 1h rows, venue reference) for one world."""
    rng = np.random.default_rng([seed, w, abs(hash_name(name))])
    if name in ("T-SAME-FX", "T-OFFSET", "P-UNIT"):
        sym, sig, p0 = "S.FOREX", 0.005, 0.00525
    elif name in ("T-SAME-EQ", "T-SAME-EQ-ILLIQ"):
        sym, sig, p0 = "S.US", 0.015, 100.0
    elif name == "T-PEG":
        sym, sig, p0 = "P.CC", 0.0002, 1.0
    else:
        sym, sig, p0 = "S.CC", 0.04, 10.0
    bars, dsched = calendar(sym)
    real = path(rng, sig, p0)
    h1 = real.copy()
    dvals = {}
    if name in ("T-SAME-EQ", "T-SAME-EQ-ILLIQ"):
        # unadjusted traded price: a 3:1 split and four 2% dividends; the daily
        # file is ADJUSTED (constant multiple of the economic price)
        step = np.ones(HOURS)
        for day, f in ((BREAK_DAY, 1 / 3), (200, 0.98), (500, 0.98), (1000, 0.98), (1300, 0.98)):
            step[day * 24:] *= f
        h1 = real * step
        adj = (1 / 3) * 0.98 ** 4
        auction = rng.normal(0.0, 0.3 * sig, size=len(dsched))
        for (d, e), u in zip(dsched, auction):
            dvals[d] = real[e] * adj * math.exp(u)
        if name == "T-SAME-EQ-ILLIQ":
            bounce = np.where(rng.random(HOURS) < 0.5, 1.015, 1 / 1.015)
            printed = h1 * bounce
            keep = rng.random(HOURS) >= 0.6
            last = printed[0]
            for i in range(HOURS):
                if keep[i]:
                    last = printed[i]
                h1[i] = last
    else:
        other = None
        if name in ("P-COLLIDE", "P-PARTIAL"):
            other = path(rng, sig, p0 * 1e-3)
        elif name == "P-COLLIDE-2X":
            other = path(rng, sig, p0 * 2.0)
        elif name == "P-COLLIDE-CORR":
            z1 = rng.standard_t(5, size=HOURS) / math.sqrt(5 / 3)
            z2 = rng.standard_t(5, size=HOURS) / math.sqrt(5 / 3)
            real = path(rng, sig, p0, z=z1)
            h1 = real.copy()
            other = path(rng, sig, p0 * 2.0, z=0.6 * z1 + 0.8 * z2)
        for d, e in dsched:
            v = real[e]
            if other is not None and (name != "P-PARTIAL" or (d - DAYS[0]).days >= BREAK_DAY):
                v = other[e]
            if name == "P-UNIT":
                v = v * 1000.0
            if name in ("T-SAME-FX", "T-OFFSET"):
                v = _round_sf(v, 3)
            if name == "T-PEG":
                v = round(v, 4)
            dvals[d + dt.timedelta(days=1) if name == "T-OFFSET" else d] = v
        if name == "T-PEG":
            h1 = np.round(h1, 4)
    daily_rows = [(d.isoformat(), v) for d, v in sorted(dvals.items())]
    h1_rows = [(H_KEYS[i], float(h1[i])) for i in bars]
    ref_day = DAYS[N_DAYS - 30]
    ref = (ref_day.isoformat(), float(h1[(N_DAYS - 30) * 24 + 12]))
    return sym, daily_rows, h1_rows, ref


def hash_name(name: str) -> int:
    """A stable integer per scenario name (never Python's salted hash)."""
    return int(hashlib.sha1(name.encode()).hexdigest()[:8], 16)


# ------------------------------------------------------------------- runs

def scenario(name: str, seed: int, worlds: int, *, with_ref=False):
    """Per-quarter verdict counts and the station readings for one scenario."""
    meas = bad = 0
    first_half = [0, 0]                 # [measured, contradicted] wholly before the break
    second_half = [0, 0]
    accounting_ok = True
    witness_names = []
    separable = []                      # amendment 4: does the reference separate the files?
    station = []
    brk = (DAYS[0] + dt.timedelta(days=BREAK_DAY)).isoformat()
    for w in range(worlds):
        sym, d_rows, h_rows, ref = world(name, seed, w)
        rd = SI.read_identity(sym, d_rows, h_rows, reference=ref if with_ref else None)
        qs = {SC.quarter_of(k) for k, _ in d_rows}
        accounting_ok &= (len(rd.quarters) == len(qs)
                          and all(q.verdict in SI.VERDICTS for q in rd.quarters))
        for q in rd.quarters:
            if q.verdict == SI.UNMEASURED:
                continue
            meas += 1
            c = q.verdict == SI.CONTRADICTED
            bad += c
            if q.end < brk:
                first_half[0] += 1
                first_half[1] += c
            elif q.start >= brk:
                second_half[0] += 1
                second_half[1] += c
        if rd.tally()[SI.CONTRADICTED]:
            witness_names.append(rd.witness)
            separable.append(_separates(d_rows, h_rows, ref) if with_ref else False)
        station.append((SI.station_reading(rd, "1d", None, None).value,
                        SI.station_reading(rd, "1h", None, None).value))
    return {"measured": meas, "contradicted": bad,
            "rate": bad / meas if meas else None,
            "first_half": first_half, "second_half": second_half,
            "accounting": accounting_ok, "witness": witness_names, "station": station,
            "separable": separable}


def _separates(d_rows, h_rows, ref) -> bool:
    """Amendment 4: exactly one file within ln 3 of the reference on its
    date (the last bar on or up to 3 days before it), read here from the rows
    and not through the module."""
    day = ref[0][:10]
    lo = (dt.date.fromisoformat(day) - dt.timedelta(days=3)).isoformat()
    within = 0
    for rows in (d_rows, h_rows):
        got = [v for k, v in rows if lo <= k[:10] <= day]
        if got and abs(math.log(got[-1] / ref[1])) <= math.log(3.0):
            within += 1
    return within == 1


def _rate(x):
    return x[1] / x[0] if x[0] else None


def run_seed(seed: int, worlds: int) -> dict:
    SI.PLANT = None
    res = {n: scenario(n, seed, worlds) for n in
           CLEAN + ("P-COLLIDE", "P-COLLIDE-CORR", "P-COLLIDE-2X", "P-PARTIAL", "P-UNIT")}
    ref = scenario("P-COLLIDE", seed, worlds, with_ref=True)
    inv = {}
    inv["I1"] = all(res[n]["rate"] is not None and res[n]["rate"] <= 0.005 for n in CLEAN)
    inv["I2"] = (res["P-COLLIDE"]["rate"] >= 0.99 and res["P-UNIT"]["rate"] >= 0.99
                 and res["P-COLLIDE-2X"]["rate"] >= 0.90)
    sh, fh = _rate(res["P-PARTIAL"]["second_half"]), _rate(res["P-PARTIAL"]["first_half"])
    inv["I3"] = sh is not None and fh is not None and sh >= 0.95 and fh <= 0.005
    # amendment 4: judged by whether the reference SEPARATES the files
    pairs = list(zip(ref["witness"], ref["separable"]))
    inv["I4"] = (any(sep for _, sep in pairs)
                 and all((w == SI.INTRADAY) if sep else (w is None) for w, sep in pairs)
                 and all(x is None for x in res["P-COLLIDE"]["witness"]))
    inv["I5"] = (all((a and a > 0 and b == 0) if sep else (a and a > 0 and b and b > 0)
                     for (a, b), sep in zip(ref["station"], ref["separable"]))
                 and all(a == 0 and b == 0 for n in ("T-SAME-CC", "T-SAME-FX", "T-SAME-EQ")
                         for a, b in res[n]["station"] if a is not None))
    inv["I6"] = all(r["accounting"] for r in res.values()) and ref["accounting"]
    plants = {}
    for plant, scen, test in (
            ("nolevel", "P-UNIT", lambda r: r["rate"] >= 0.99),
            ("notrack", "P-COLLIDE-2X", lambda r: r["rate"] >= 0.90),
            ("levelforequity", "T-SAME-EQ", lambda r: r["rate"] <= 0.005),
            ("k1", "T-SAME-EQ-ILLIQ", lambda r: r["rate"] <= 0.005),
            ("wholefile", "P-PARTIAL", lambda r: (_rate(r["second_half"]) or 0) >= 0.95
             and (_rate(r["first_half"]) or 1) <= 0.005)):
        SI.PLANT = plant
        r = scenario(scen, seed, worlds)
        SI.PLANT = None
        plants[plant] = {"red": not test(r), "scenario": scen, "rate": r["rate"],
                         "first_half": r["first_half"], "second_half": r["second_half"]}
    twin = scenario("T-SAME-CC", seed, worlds)
    detail = {n: {"rate": None if r["rate"] is None else round(r["rate"], 5),
                  "measured": r["measured"], "contradicted": r["contradicted"]}
              for n, r in res.items()}
    detail["P-PARTIAL"]["first_half"] = res["P-PARTIAL"]["first_half"]
    detail["P-PARTIAL"]["second_half"] = res["P-PARTIAL"]["second_half"]
    detail["P-COLLIDE-CORR"]["stated_limit"] = "reported, no pass condition (amendment 2a)"
    detail["P-COLLIDE+ref"] = {"witness": sorted({str(x) for x in ref["witness"]}),
                               "inseparable_worlds": sum(1 for x in ref["separable"] if not x),
                               "station_1d_breach": sum(1 for a, _ in ref["station"] if a and a > 0),
                               "station_1h_clear": sum(1 for _, b in ref["station"] if b == 0)}
    return {"seed": seed, "invariants": inv,
            "plants_red": {k: v["red"] for k, v in plants.items()},
            "plants": plants, "twin_green": twin["contradicted"] == 0,
            "detail": detail}


# ---------------------------------------------------------------- live leg

def live_leg(cache=None) -> dict:
    """L1 and L2 over every cached symbol holding a daily and a 1h file."""
    import gc
    from adaptive_apex.series import adjusted_source
    cache = Path(cache) if cache else SI._cache_dir(None)
    rows, l1_fail, l2_miss, errors = [], [], [], []
    l2_unmeasured, l1_quarters, l1_false = [], 0, 0
    for p in sorted(cache.glob("*_1h.csv")):
        stem = p.name[: -len("_1h.csv")]
        sym = stem[::-1].replace("_", ".", 1)[::-1]
        SI._MEMO.clear()
        gc.collect()
        try:
            chosen = adjusted_source.resolve(stem, cache).chosen
            if chosen is None:
                continue
            d_rows = SC._read_rows(Path(chosen.path), chosen.column)
            h_rows = SC._read_rows(p)
            if len(d_rows) < 50 or len(h_rows) < 50:
                continue
            rd = SI.read_identity(sym, d_rows, h_rows)
            # station 1's whole-file table, as pre-registered: level and a ONE-day
            # track at the best lag
            times, closes = SI._closes_by_time(h_rows)
            whole = []
            for lag in SI.LAGS:
                pts = SI.level_points(sym, d_rows, times, closes, lag)
                if len(pts) < 40:
                    continue
                lev = float(np.median([abs(x) for _, x, _ in pts]))
                dl = [abs(b[1] - a[1]) for a, b in zip(pts, pts[1:])]
                r = [abs(math.log(b[2] / a[2])) for a, b in zip(pts, pts[1:])]
                mr = float(np.median(r))
                whole.append((lev, None if mr <= 0 else float(np.median(dl)) / mr))
        except MemoryError:
            errors.append(sym)
            continue
        if not whole:
            continue
        lev = min(x[0] for x in whole)
        trs = [x[1] for x in whole if x[1] is not None]
        tr = min(trs) if trs else None
        t = rd.tally()
        meas = t[SI.CONSISTENT] + t[SI.CONTRADICTED]
        in_l1 = ((not rd.corporate_actions and lev <= 0.10)
                 or (rd.corporate_actions and tr is not None and tr <= 0.75))
        if in_l1 and sym not in ADJUDICATED:
            l1_quarters += meas
            l1_false += t[SI.CONTRADICTED]
            if meas and t[SI.CONTRADICTED] / meas > 1 / 20:
                l1_fail.append((sym, t[SI.CONTRADICTED], meas))
        if sym in L2_COLLISIONS and not t[SI.CONTRADICTED]:
            (l2_miss if meas else l2_unmeasured).append(sym)
        if t[SI.CONTRADICTED]:
            rows.append({"symbol": sym, "contradicted": t[SI.CONTRADICTED], "measured": meas,
                         "in_l1": in_l1, "whole_level": round(lev, 4),
                         "whole_track_1d": None if tr is None else round(tr, 4)})
    seen = {r["symbol"] for r in rows}
    return {"state": "RAN", "symbols_with_contradiction": rows,
            "l1_false_alarms": l1_fail, "l2_missed": l2_miss,
            "l1_adjudicated_true": ADJUDICATED, "l2_unmeasured": l2_unmeasured,
            "l1_quarters": {"measured": l1_quarters, "contradicted": l1_false},
            "l2_checked": sum(1 for s in L2_COLLISIONS if (cache / f"{s.replace('.', '_')}_1h.csv").exists()),
            "memory_errors": errors,
            "holds": not l1_fail and not l2_miss and not errors,
            "contradicted_symbols": len(seen)}


# --------------------------------------------------------------- main

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--no-live", action="store_true")
    a = ap.parse_args(argv)
    sha = hashlib.sha1(PREREG.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    declared = (FOLDER / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    if sha != declared:
        print(f"REFUSED: preregistration sha1 {sha} != declared {declared}")
        return 2
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    results, verdicts = {}, []
    for s in seeds:
        r1 = run_seed(s, a.worlds)
        r2 = run_seed(s, a.worlds)                                 # I7: the same seed again
        r1["invariants"]["I7"] = (json.dumps(r1, sort_keys=True, default=str)
                                  == json.dumps(r2, sort_keys=True, default=str))
        results[s] = r1
        ok = (all(r1["invariants"].values()) and all(r1["plants_red"].values())
              and r1["twin_green"])
        verdicts.append(ok)
        print(f"seed {s}: invariants {r1['invariants']}")
        print(f"   plants RED {r1['plants_red']} twin {r1['twin_green']}")
        print(f"   detail {json.dumps(r1['detail'], default=str)[:1800]}")
    live = {"state": "SKIPPED", "reason": "--no-live"} if a.no_live else live_leg()
    live_ok = live.get("holds", False) if live["state"] == "RAN" else a.no_live
    n_plants = sum(len(r["plants_red"]) for r in results.values())
    n_red = sum(sum(r["plants_red"].values()) for r in results.values())
    verdict = "GREEN" if all(verdicts) and live_ok else "RED"
    print(f"live leg: {json.dumps(live, default=str)[:3000]}")
    print(f"VERDICT {verdict}: {len(seeds)} seed(s), {a.worlds} worlds per scenario; "
          f"{n_plants} plants RAN, {n_red} RED; live leg {live['state']}; prereg sha1 {sha[:8]}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        for s, r in results.items():
            rec = {"prereg_sha1": sha, "result": r, "live_leg": live, "verdict": verdict,
                   "worlds": a.worlds}
            write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n",
                         Path(a.out) / f"run_seed{s}.json")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
