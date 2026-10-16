"""F29 `RESTATED-CACHES` (CL-120) — does the identity a judged row carries, with
the vintage ledger beside the cache, LOCATE a later restatement of the series
it was scored on; and do the four identities a session might have used
instead fail to?

    py -3.14 scripts/mc_f29_restated_caches.py [--seed N] [--worlds N] [--out PATH] [--no-real]
    py -3.14 scripts/mc_f29_restated_caches.py --plant-date-key      # must go RED
    py -3.14 scripts/mc_f29_restated_caches.py --plant-size-key      # must go RED
    py -3.14 scripts/mc_f29_restated_caches.py --plant-whole-only    # must go RED
    py -3.14 scripts/mc_f29_restated_caches.py --plant-last-bar      # must go RED

THE WORLDS. Each is one cached daily series under a temporary cache: a drawn
price path over 3-10 calendar years, PUBLISHED through the real
`market_data._publish` (so the sidecar and the vintage ledger are the real
writer's), its sidecar read as a judged row's `data.source` would read it, and
then a SECOND vintage published over it, drawn from the five shapes the
vendor's documented behaviour produces: SAME, EXTENDED (new bars only),
BACK_ADJUSTED (every bar before a drawn event re-scaled — a dividend or split
applied retroactively, or a whole-history methodology change), CORRECTED (one
to three isolated bars changed), RESPANNED (history prepended). A restatement
is combined with an extension on half the worlds, as every live refresh does.
A second fetch on the SAME day as the first is drawn on a fifth of the
worlds, because the vendor recomputes on every dividend. Dates are the
world's; no clock enters a figure.

THE INVARIANTS, fixed before the first run (research note §0):
  I1  CORRECTED: the located years are EXACTLY the years holding a corrected
      bar — its year and no other
  I2  BACK_ADJUSTED: the kind is BACK_ADJUSTED and `through` is the last year
      holding a re-scaled bar
  I3  EXTENDED alone: reads EXTENDED with no changed year
  I4  SAME: reads SAME
  I5  RESPANNED: the kind is RESPANNED and the new first date is named
  I6  determinism: two reads of one world are identical records, and
      re-publishing the old text reproduces the old digest
  I7  THE MONEY INVARIANT: no world whose history truly differs reads SAME
      or EXTENDED
  I8  the ledger holds one row per publish and the second row names the
      first's digest as its previous

THE PLANTS, each an identity a reasonable session might have recorded
instead, run through the same worlds and the same checks:
  --plant-date-key     the sidecar's `fetched_on` as the identity (I7: two
                       fetches on one day read SAME; I1/I2: nothing located)
  --plant-size-key     the KC4 pattern's name + size (I7: a re-scale that
                       keeps the byte length reads SAME)
  --plant-whole-only   the whole digest and no year blocks (I1/I2/I5: a
                       difference is seen and never located)
  --plant-last-bar     the newest bar's date, `data_as_of`, as the identity —
                       what the row carried before this fold (I7: a
                       restatement without an extension reads SAME)

THE REAL LEG (this tree's cache and stores, read-only):
  (a) every `.US` pair fetched on two days (`_ohlcv` adjusted_close against
      `_daily`, two vintages of one series) located by the shipped rule;
  (b) `scripts/restated_trials.py`'s summary over the judged rows;
  (c) the PRE-REGISTERED measurement (§0): on the back-adjusted pairs, for
      every family in `rs.GRIDS`, the loop's own development-window
      direction screen and dev Sharpe on both vintages over the common
      window — how many (pair, family) cells FLIP. Prediction fixed before
      running: fewer than 10% flip. Recorded whichever way.

R24: the literal below. The report goes through `gate_report.write_report`
(scratch) or `write_record` (`--out`, never over a committed record).
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import glob
import json
import math
import os
import random
import statistics
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.data_vendors import market_data as md  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.series import fingerprint as fp  # noqa: E402

R24 = {
    "red": ["--plant-date-key: fetched_on as the identity — a same-day refetch reads SAME (I7), nothing located (I1, I2)",
            "--plant-size-key: name + byte size as the identity — a length-preserving re-scale reads SAME (I7)",
            "--plant-whole-only: the whole digest with no year blocks — a difference is seen and never located (I1, I2, I5)",
            "--plant-last-bar: the newest bar's date as the identity (the row's data_as_of before this fold) — a restatement without an extension reads SAME (I7)"],
    "green": ["the shipped identity (content digest + year blocks + the vintage ledger) on the same worlds: I1-I8 hold on every world"],
    "same_path": "the same drawn worlds, published twice through the real market_data._publish into the same temporary cache, read through the same verdict with one identity substituted",
    "seeds": {"fixed": [29, 120], "fresh": "the run day"},
}

OUT = os.path.join(REPO, "artifacts", "mc_f29_restated_caches.json")
SHAPES = ("SAME", "EXTENDED", "BACK_ADJUSTED", "CORRECTED", "RESPANNED")
BARS_PER_YEAR = 40
FLIP_PREDICTION = 0.10          # §0: fewer than 10% of (pair, family) cells flip
SCREEN_COST = 0.001             # flat 10 bps round trip, identical on both vintages


# ---- worlds ----------------------------------------------------------------
def _year_dates(y: int, n: int = BARS_PER_YEAR) -> list:
    return [f"{y}-{1 + k // 28:02d}-{1 + k % 28:02d}" for k in range(n)]


def draw_world(rng: random.Random, i: int) -> dict:
    y0 = rng.randint(1995, 2015)
    years = list(range(y0, y0 + rng.randint(3, 10)))
    dates = [d for y in years for d in _year_dates(y)]
    vals, v = [], 100.0 * rng.uniform(0.5, 2.0)
    for _ in dates:
        v *= math.exp(rng.gauss(0.0003, 0.015))
        vals.append(v)
    old = list(zip(dates, vals))
    shape = rng.choice(SHAPES)
    extend = shape == "EXTENDED" or (shape != "SAME" and rng.random() < 0.5)
    truth = {"shape": shape, "extended": extend, "years": [], "through": None,
             "new_first": old[0][0]}
    new = list(old)
    if shape == "BACK_ADJUSTED":
        ev = rng.randint(1, len(old) - 1)
        factor = (rng.uniform(0.01, 100.0) if rng.random() < 0.1
                  else rng.uniform(0.90, 0.999))
        new = [(d, v * factor) if k < ev else (d, v) for k, (d, v) in enumerate(old)]
        truth["years"] = sorted({d[:4] for d, _ in old[:ev]})
        truth["through"] = old[ev - 1][0][:4]
    elif shape == "CORRECTED":
        ks = sorted(rng.sample(range(len(old)), rng.randint(1, 3)))
        new = [(d, v * rng.uniform(1.001, 1.05)) if k in ks else (d, v)
               for k, (d, v) in enumerate(old)]
        truth["years"] = sorted({old[k][0][:4] for k in ks})
    elif shape == "RESPANNED":
        pre_year = years[0] - 1
        pre = [(d, old[0][1] * math.exp(rng.gauss(0, 0.02)))
               for d in _year_dates(pre_year)[-rng.randint(3, 20):]]
        new = pre + old
        truth["new_first"] = new[0][0]
    if extend:
        last_y = years[-1]
        extra = [(d, new[-1][1] * math.exp(rng.gauss(0.0003, 0.015)))
                 for d in _year_dates(last_y + 1)[: rng.randint(1, 30)]]
        new = new + extra
    old_day = _dt.date(2026, 9, 1) + _dt.timedelta(days=rng.randint(0, 20))
    same_day = rng.random() < 0.2
    new_day = old_day if same_day else old_day + _dt.timedelta(days=rng.randint(1, 60))
    return {"i": i, "stem": f"W{i}_US", "old": old, "new": new, "truth": truth,
            "old_day": old_day.isoformat(), "new_day": new_day.isoformat(),
            "same_day": same_day,
            "history_differs": shape in ("BACK_ADJUSTED", "CORRECTED", "RESPANNED")}


def _text(rows) -> str:
    return "date,value\n" + "\n".join(f"{d},{v:.6f}" for d, v in rows) + "\n"


# ---- the identities under test ---------------------------------------------
def shipped(world, path, old_sc, old_text, new_text) -> dict:
    row = {"data": {"source": fp.source_from_sidecar(old_sc, file=os.path.basename(path))}}
    vin = md.vintage_record(path, old_sc[fp.SIDECAR_DIGEST])
    return fp.verdict_for_row(row, new_text, old_vintage=vin)


def plant_date_key(world, path, old_sc, old_text, new_text) -> dict:
    same = old_sc.get("fetched_on") == md.read_sidecar(path).get("fetched_on")
    return {"verdict": "SAME" if same else "DIFFERS", "change": None,
            "why": "fetched_on as the identity"}


def plant_size_key(world, path, old_sc, old_text, new_text) -> dict:
    same = len(old_text.encode()) == len(new_text.encode())
    return {"verdict": "SAME" if same else "DIFFERS", "change": None,
            "why": "name + size as the identity (KC4's data_hash without the bytes)"}


def plant_whole_only(world, path, old_sc, old_text, new_text) -> dict:
    same = fp.fingerprint_text(old_text).digest == fp.fingerprint_text(new_text).digest
    return {"verdict": "SAME" if same else "DIFFERS", "change": None,
            "why": "the whole digest, no year blocks"}


def plant_last_bar(world, path, old_sc, old_text, new_text) -> dict:
    o, n = fp.fingerprint_text(old_text), fp.fingerprint_text(new_text)
    return {"verdict": "SAME" if o.last == n.last else "EXTENDED", "change": None,
            "why": "the newest bar's date (data_as_of) as the identity"}


RULES = {"shipped": shipped, "date_key": plant_date_key, "size_key": plant_size_key,
         "whole_only": plant_whole_only, "last_bar": plant_last_bar}


# ---- running one seed -------------------------------------------------------
def run_worlds(rule, seed: int, n_worlds: int) -> dict:
    rng = random.Random(seed)
    fails = {f"I{k}": 0 for k in range(1, 9)}
    counts = {s: 0 for s in SHAPES}
    examples = {}
    with tempfile.TemporaryDirectory() as tmp:
        cache = os.path.join(tmp, "cache")
        saved = (md.CACHE, md.VINTAGES)
        md.CACHE = __import__("pathlib").Path(cache)
        md.VINTAGES = md.CACHE / "vintages"
        try:
            for i in range(n_worlds):
                w = draw_world(rng, i)
                counts[w["truth"]["shape"]] += 1
                path = md.CACHE / f"{w['stem']}_daily.csv"
                old_text, new_text = _text(w["old"]), _text(w["new"])
                md._publish(path, old_text, {"symbol": w["stem"].replace("_", "."),
                                             "fetched_on": w["old_day"], "bars": len(w["old"]),
                                             "first": w["old"][0][0], "last": w["old"][-1][0]})
                old_sc = md.read_sidecar(path)
                md._publish(path, new_text, {"symbol": w["stem"].replace("_", "."),
                                             "fetched_on": w["new_day"], "bars": len(w["new"]),
                                             "first": w["new"][0][0], "last": w["new"][-1][0]})
                v1 = rule(w, path, old_sc, old_text, new_text)
                v2 = rule(w, path, old_sc, old_text, new_text)
                t = w["truth"]
                ch = v1.get("change") or {}
                bad = []
                if t["shape"] == "CORRECTED" and list(ch.get("changed_years") or []) != t["years"]:
                    bad.append("I1")
                if t["shape"] == "BACK_ADJUSTED" and not (
                        ch.get("kind") == "BACK_ADJUSTED" and ch.get("through") == t["through"]):
                    bad.append("I2")
                if t["shape"] == "EXTENDED" and not (
                        v1["verdict"] == "EXTENDED" and not (ch.get("changed_years") or [])):
                    bad.append("I3")
                if t["shape"] == "SAME" and v1["verdict"] != "SAME":
                    bad.append("I4")
                if t["shape"] == "RESPANNED" and not (
                        ch.get("kind") == "RESPANNED" and ch.get("new_first") == t["new_first"]):
                    bad.append("I5")
                if v1 != v2 or fp.fingerprint_text(old_text).digest != old_sc[fp.SIDECAR_DIGEST]:
                    bad.append("I6")
                if w["history_differs"] and v1["verdict"] in ("SAME", "EXTENDED"):
                    bad.append("I7")
                ledger = md.read_vintages(path)
                if not (len(ledger) == 2 and ledger[1].get("previous_digest") == ledger[0].get("digest")):
                    bad.append("I8")
                for b in bad:
                    fails[b] += 1
                    examples.setdefault(b, {"world": i, "shape": t["shape"], "truth": t,
                                            "verdict": v1["verdict"], "change": ch or None,
                                            "same_day": w["same_day"]})
        finally:
            md.CACHE, md.VINTAGES = saved
    return {"seed": seed, "worlds": n_worlds, "counts": counts, "n_fails": fails,
            "examples": examples}


# ---- the real leg -----------------------------------------------------------
def _pair_texts(d_path: str):
    o_path = d_path.replace("_daily.csv", "_ohlcv.csv")
    if not os.path.exists(o_path):
        return None
    try:
        with open(o_path, encoding="utf-8") as fh:
            o_rows = [(r["date"], float(r["adjusted_close"])) for r in csv.DictReader(fh)
                      if r.get("adjusted_close")]
        with open(d_path, encoding="utf-8") as fh:
            d_rows = [(r["date"], float(r["value"])) for r in csv.DictReader(fh)]
    except (OSError, ValueError, KeyError):
        return None
    po, pd = md.read_sidecar(o_path) or {}, md.read_sidecar(d_path) or {}
    if po.get("fetched_on") == pd.get("fetched_on"):
        return None
    return o_rows, d_rows, po.get("fetched_on"), pd.get("fetched_on")


def real_pairs(cache_dir: str) -> dict:
    """(a) every `.US` pair of two vintages, located by the shipped rule —
    the OLD vintage is the `_ohlcv` file's adjusted close rendered as the
    daily file's own canonical text, so the two are compared as two
    publishes of one series."""
    kinds, through, pairs, worst = {}, [], 0, []
    for d in sorted(glob.glob(os.path.join(cache_dir, "*_US_daily.csv"))):
        pt = _pair_texts(d)
        if not pt:
            continue
        o_rows, d_rows, fo, fd = pt
        if len(o_rows) < 50 or len(d_rows) < 50:
            continue
        pairs += 1
        old = fp.fingerprint_rows(o_rows)
        ch = fp.locate_rows(old, d_rows)
        kinds[ch.kind] = kinds.get(ch.kind, 0) + 1
        if ch.kind == "BACK_ADJUSTED":
            through.append(ch.through)
            worst.append((len(ch.changed_years), os.path.basename(d)[:-10], ch.through, fo, fd))
    worst.sort(reverse=True)
    return {"pairs": pairs, "kinds": kinds,
            "back_adjusted_through": sorted(set(through)),
            "widest": worst[:8],
            "basis": ("derived from data: data/cache/*_US_ohlcv.csv adjusted_close (the "
                      "older fetch) against *_US_daily.csv (the newer), located by "
                      "fingerprint.locate_rows; pairs fetched on one day skipped")}


def real_flips(cache_dir: str) -> dict:
    """(c) the pre-registered measurement: for each back-adjusted pair and each
    family in `rs.GRIDS`, the loop's own development-window direction screen
    and dev Sharpe on both vintages over the COMMON window."""
    import scripts.run_specifications as rs
    from adaptive_apex.research.holdout import boundary_for_dated
    cells = flips = sharpe_flips = skipped = 0
    deltas, per_family = [], {}
    pairs_used = []
    for d in sorted(glob.glob(os.path.join(cache_dir, "*_US_daily.csv"))):
        pt = _pair_texts(d)
        if not pt:
            continue
        o_rows, d_rows, fo, fd = pt
        if len(o_rows) < 600 or len(d_rows) < 600:
            continue
        ch = fp.locate_rows(fp.fingerprint_rows(o_rows), d_rows)
        if ch.kind != "BACK_ADJUSTED":
            continue
        common = sorted(set(x for x, _ in o_rows) & set(x for x, _ in d_rows))
        om, dm = dict(o_rows), dict(d_rows)
        a = [(x, om[x]) for x in common]
        b = [(x, dm[x]) for x in common]
        pairs_used.append(os.path.basename(d)[:-10])
        for family in sorted(rs.GRIDS):
            try:
                cand = rs.GRIDS[family][1]
                fn = rs.SINGLE[family]
                stats = []
                for series in (a, b):
                    # The rule engine's `_ema` caches by `(id(series), n)` with
                    # no invalidation (found by prod-8a, 2026-10-16, logged by
                    # them): a freed list whose id is recycled is served the
                    # OLD series' EMA. Cleared before every scoring here so the
                    # two vintages are each scored on their own bars — the
                    # first record of this gate (2026-10-16) was taken without
                    # this and its macd flips are suspect; run2 is the record.
                    try:
                        rs._ema.__defaults__[0].clear()
                    except Exception:                   # noqa: BLE001
                        pass
                    net = rs.single_returns({"X": series}, family, cand, SCREEN_COST)
                    dated = [(series[k][0], net[k - rs.WARMUP]) for k in range(rs.WARMUP, len(series))]
                    dev_n = boundary_for_dated(dated).index
                    pos, posmap = 0, {}
                    for k in range(rs.WARMUP, len(series)):
                        pos = fn(series, k, cand, pos)
                        posmap[k] = pos
                    on, off = [], []
                    for k in range(rs.WARMUP + 1, rs.WARMUP + dev_n):
                        r = math.log(series[k][1] / series[k - 1][1])
                        (on if posmap.get(k - 1) else off).append(r)
                    present = (len(on) >= 2 and len(off) >= 2
                               and sum(on) / len(on) > sum(off) / len(off))
                    dev = [r for _, r in dated[:dev_n]]
                    mu = sum(dev) / len(dev)
                    sd = statistics.pstdev(dev) or 1e-12
                    stats.append((present, mu / sd * math.sqrt(252)))
            except Exception:                           # noqa: BLE001
                skipped += 1
                continue
            cells += 1
            if stats[0][0] != stats[1][0]:
                flips += 1
                per_family[family] = per_family.get(family, 0) + 1
            if (stats[0][1] > 0) != (stats[1][1] > 0):
                sharpe_flips += 1
            deltas.append(abs(stats[0][1] - stats[1][1]))
    rate = flips / cells if cells else None
    return {"pairs": pairs_used, "cells": cells, "screen_flips": flips,
            "screen_flip_rate": rate, "sharpe_sign_flips": sharpe_flips,
            "skipped_family_cells": skipped,
            "abs_delta_sharpe": {"median": statistics.median(deltas) if deltas else None,
                                 "p90": sorted(deltas)[int(0.9 * len(deltas))] if deltas else None,
                                 "max": max(deltas) if deltas else None},
            "flips_by_family": per_family,
            "prediction": f"fewer than {FLIP_PREDICTION:.0%} of cells flip the direction screen (§0)",
            "prediction_held": (rate is not None and rate < FLIP_PREDICTION),
            "basis": ("derived from data: the back-adjusted .US pairs above, the loop's "
                      "own direction screen (mean on-return > mean off-return over the "
                      "development window, boundary_for_dated) and dev Sharpe, candidate "
                      "rs.GRIDS[family][1], flat 10 bps round trip on both vintages")}


def real_leg(cache_dir: str) -> dict:
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    import restated_trials as rt
    judged = rt.summary(rt.read_verdicts(
        os.path.join(REPO, "data", "loop_state", "bg_passes.jsonl"),
        os.path.join(REPO, "data", "loop_state", "bg_failures.jsonl"), cache_dir))
    return {"pairs": real_pairs(cache_dir), "judged_rows": judged,
            "flips": real_flips(cache_dir)}


# ---- main --------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--out", default=None)
    ap.add_argument("--cache", default=os.path.join(REPO, "data", "cache"))
    ap.add_argument("--no-real", action="store_true")
    for p in ("date-key", "size-key", "whole-only", "last-bar"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args()
    plant = next((p for p in ("date_key", "size_key", "whole_only", "last_bar")
                  if getattr(a, f"plant_{p}")), None)
    rule = RULES[plant or "shipped"]
    seeds = [a.seed] if a.seed is not None else list(R24["seeds"]["fixed"]) + [
        int(_dt.date.today().strftime("%Y%m%d"))]
    runs = [run_worlds(rule, s, a.worlds) for s in seeds]
    ok = all(sum(r["n_fails"].values()) == 0 for r in runs)
    report = {"gate": "mc_f29_restated_caches", "rule": plant or "shipped", "plant": plant,
              "seeds": seeds, "runs": runs, "R24": R24,
              "verdict": ("GREEN" if ok else "RED") + (f" (plant {plant})" if plant else "")}
    if not plant and not a.no_real:
        report["real"] = real_leg(a.cache)
    text = json.dumps(report, indent=1, default=str)
    path = gate_report.write_record(text, os.path.abspath(a.out)) if a.out else \
        gate_report.write_report(report, "mc_f29_restated_caches")
    print(report["verdict"], "->", path)
    for r in runs:
        print(json.dumps({"seed": r["seed"], "counts": r["counts"], "n_fails": r["n_fails"]}))
    if "real" in report:
        print(json.dumps({"pairs": report["real"]["pairs"]["kinds"],
                          "judged": report["real"]["judged_rows"]["verdicts"],
                          "flips": {k: report["real"]["flips"][k] for k in
                                    ("cells", "screen_flips", "screen_flip_rate",
                                     "sharpe_sign_flips", "prediction_held")}}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
