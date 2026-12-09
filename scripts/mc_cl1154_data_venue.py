"""CL-1154 gate: a sidecar names where its bars CAME FROM (`data_venue`) apart from `venue` (the pricing and calendar
venue, never moved), the replay STATES a cross-venue pricing, and the one writer that fetches another exchange's bars
declares it (PROVISIONAL R-CL1154-1, option (b2)).

    py -3.14 scripts/mc_cl1154_data_venue.py                    # fixed seeds 1154, 20261209
    py -3.14 scripts/mc_cl1154_data_venue.py --seed 1209        # plus the fresh seed
    py -3.14 scripts/mc_cl1154_data_venue.py --seed 1209 --record

Pre-registered in research/R-CL1154-data-venue.md section 9 (commit a03213c4), before this script and before any
code of (b2) landed.

  D1  seeded worlds through the shipped load_provenance and CSVReplayAdapter: data_venue loads as declared, the
      adapter's venue is the explicit one else the sidecar's, cross_venue is stated iff data_venue differs from it.
  D2  the writer: market_data._completeness_sidecar(data_venue="binance") writes data_venue binance and venue kraken,
      which load back through provenance_from_text; without the argument it writes none; get_bars passes it.
  D3  the tracked store: every tracked data/**/*.provenance.json loads, data_venue is binance on exactly the five
      hand-made Binance files, and each venue equals that file's venue at b80ee8bd.
  P1  a loader dropping data_venue (HEAD's behaviour)      -> D1 must read RED
  P2  option (a): priced at the data venue                  -> D1 must read RED
  P3  a statement inferred from `source`, not the field     -> D1 must read RED
  P4  the writer ignores its argument                       -> D2 must read RED

DETERMINISM: seeds fixed and stated; the fresh seed is a stated argument, never the wall clock.
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import inspect
import io
import json
import pathlib
import random
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import market_data as md       # noqa: E402
from adaptive_apex.replay import csv_replay_adapter as cra     # noqa: E402
from adaptive_apex.series import provenance as pv              # noqa: E402

FIXED_SEEDS = (1154, 20261209)
N_WORLDS = 400
PREREG_BASE = "b80ee8bd"
FIVE = (
    "data/BTCUSDT_1d_full.csv.provenance.json",
    "data/btc_1m_march.csv.provenance.json",
    "data/markets/real/BTCUSDT_BINANCE_1d.jsonl.provenance.json",
    "data/markets/real/BTCUSDT_BINANCE_4h.jsonl.provenance.json",
    "data/markets/regime/ETH_USD_BINANCE_1d.jsonl.provenance.json",
)
VENUES = ("kraken", "ibkr", "coinbase")
DATA_VENUES = ("kraken", "ibkr", "coinbase", "binance")

R24 = {
    "red": ["a loader dropping data_venue turns D1 RED (P1)",
            "pricing at the data venue turns D1 RED (P2)",
            "a statement inferred from source turns D1 RED (P3)",
            "a writer ignoring data_venue turns D2 RED (P4)"],
    "green": ["data_venue loads as declared, venue never moves, cross_venue stated iff it differs (D1)",
              "the Binance writer declares data_venue binance under venue kraken (D2)",
              "exactly the five hand-made Binance files declare it, venue unmoved since b80ee8bd (D3)"],
    "same_path": "plants and twins run the one shipped load_provenance, CSVReplayAdapter and _completeness_sidecar on "
                 "the same seeded worlds; only the planted wrapper differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, stated in the pre-registration as 1209"},
}

ROWS = "ts,open,high,low,close,volume\n" + "".join(f"{1700000000 + 86400 * i},1,1,1,1,1\n" for i in range(5))


def _create(path: pathlib.Path, text: str) -> None:
    """A world's files are NEW files in this run's own TemporaryDirectory: created exclusively ("x"), so no write
    here can replace anything, records included; the gate's one record goes through gate_report.write_record."""
    with open(path, "x", encoding="utf-8") as fh:
        fh.write(text)


def _world(rng: random.Random, d: pathlib.Path) -> dict:
    venue = rng.choice(VENUES)
    k = rng.randrange(3)
    data_venue = None if k == 0 else venue if k == 1 else rng.choice([v for v in DATA_VENUES if v != venue])
    explicit = rng.choice([v for v in VENUES]) if rng.random() < 0.5 else None
    source = "Binance /api/v3/klines, test" if rng.random() < 1 / 3 else "eodhd composite, test"
    d.mkdir(parents=True)
    csv = d / "S_1d.csv"
    _create(csv, ROWS)
    side = {"schema_version": 2, "series_id": "T", "bar_interval_seconds": 86400, "timestamp_unit": "seconds",
            "timestamp_convention": "open", "interval_declared_by": "VENDOR_DOCUMENTED", "symbol": "BTC-USD",
            "venue": venue, "source": source, "trusted_bars": 5}
    if data_venue is not None:
        side["data_venue"] = data_venue
    _create(d / ("S_1d.csv" + pv.SIDECAR_SUFFIX), json.dumps(side))
    return {"csv": csv, "venue": venue, "data_venue": data_venue, "explicit": explicit, "source": source}


@contextlib.contextmanager
def _plant_p1():
    """HEAD's behaviour: the loader carries no data_venue."""
    orig_load, orig_lav = pv.load_provenance, cra.load_and_verify

    def strip(p):
        return dataclasses.replace(p, data_venue=None)

    def load(path):
        return strip(orig_load(path))

    def lav(path, *a, **k):
        p, v = orig_lav(path, *a, **k)
        return strip(p), v

    pv.load_provenance, cra.load_and_verify = load, lav
    try:
        yield
    finally:
        pv.load_provenance, cra.load_and_verify = orig_load, orig_lav


def d1(seed: int, tmp: pathlib.Path, plant: str = "") -> dict:
    rng = random.Random(seed)
    bad, n = 0, 0
    ctx = _plant_p1() if plant == "P1" else contextlib.nullcontext()
    with ctx, contextlib.redirect_stdout(io.StringIO()):
        for i in range(N_WORLDS):
            w = _world(rng, tmp / f"d1_{plant or 'ship'}_{seed}_{i}")
            p = pv.load_provenance(w["csv"])
            a = cra.CSVReplayAdapter(csv_path=str(w["csv"]), venue=w["explicit"])
            if plant == "P2" and p.data_venue:
                a.venue = p.data_venue
            if plant == "P3":
                a.cross_venue = ("cross-venue (inferred from source)"
                                 if "binance" in w["source"].lower() and a.venue != "binance" else None)
            pricing = w["explicit"] or w["venue"]
            want_stated = bool(w["data_venue"]) and w["data_venue"] != pricing
            ok = (p.data_venue == w["data_venue"] and a.venue == pricing
                  and bool(a.cross_venue) == want_stated)
            n += 1
            bad += 0 if ok else 1
    return {"n": n, "wrong": bad, "green": bad == 0}


def _series(rng: random.Random, interval: str):
    step = {"15m": 15, "1h": 60}[interval]
    k = rng.randrange(40, 120)
    rows = [(f"2026-11-0{1 + (i * step) // 1440} {((i * step) // 60) % 24:02d}:{(i * step) % 60:02d}",
             100.0 + rng.random()) for i in range(k)]
    return rows, "2026-11-30T00:00:00Z"


def d2(seed: int, plant: str = "") -> dict:
    rng = random.Random(seed)
    writer = md._completeness_sidecar
    if plant == "P4":
        def writer(*a, data_venue=None, **k):          # noqa: F811 - the planted writer drops its argument
            return md._completeness_sidecar(*a, **k)
    bad, n, why = 0, 0, []
    for interval in ("15m", "1h"):
        for _ in range(10):
            rows, obs = _series(rng, interval)
            f = writer(rows, symbol="BTC-USD.CC", interval=interval, observed_at=obs,
                       source="binance-public-klines", data_venue="binance")
            g = writer(rows, symbol="BTC-USD.CC", interval=interval, observed_at=obs,
                       source="binance-public-klines")
            n += 1
            try:
                p = pv.provenance_from_text(json.dumps(f), pathlib.Path("w_1h.csv" + pv.SIDECAR_SUFFIX))
                ok = (f.get("data_venue") == "binance" and f.get("venue") == "kraken"
                      and p.data_venue == "binance" and p.venue == "kraken" and "data_venue" not in g)
            except Exception as exc:                      # noqa: BLE001 - a writer that cannot be read is RED
                ok, _ = False, why.append(repr(exc)[:120])
            bad += 0 if ok else 1
    call_site = 'data_venue="binance"' in inspect.getsource(md.get_bars)
    return {"n": n, "wrong": bad, "get_bars_passes_it": call_site, "why": why[:3],
            "green": bad == 0 and call_site}


def d3() -> dict:
    files = subprocess.run(["git", "ls-files", "data/*.provenance.json"], cwd=REPO, capture_output=True,
                           text=True, check=True).stdout.split()
    out = {"files": len(files), "unloadable": [], "declared": [], "venue_moved": []}
    for f in files:
        path = REPO / f
        try:
            p = pv.provenance_from_text(path.read_text(encoding="utf-8"), path)
        except Exception as exc:                          # noqa: BLE001
            out["unloadable"].append(f"{f}: {type(exc).__name__}")
            continue
        if p.data_venue:
            out["declared"].append((f, p.data_venue))
        old = subprocess.run(["git", "show", f"{PREREG_BASE}:{f}"], cwd=REPO, capture_output=True, text=True)
        if old.returncode == 0 and json.loads(old.stdout).get("venue") != p.venue:
            out["venue_moved"].append(f)
    out["green"] = (not out["unloadable"] and not out["venue_moved"]
                    and sorted(out["declared"]) == sorted((f, "binance") for f in FIVE))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append", default=[])
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    seeds = list(FIXED_SEEDS) + a.seed
    out = {"seeds": seeds, "n_worlds": N_WORLDS, "D1": {}, "D2": {}, "plants": {}}
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        for s in seeds:
            out["D1"][str(s)] = d1(s, tmp)
            out["D2"][str(s)] = d2(s)
        for pl in ("P1", "P2", "P3"):
            r = {str(s): d1(s, tmp, pl) for s in seeds}
            out["plants"][pl] = {"leg": "D1", "red": any(not x["green"] for x in r.values()),
                                 "wrong": {k: v["wrong"] for k, v in r.items()}}
        r = {str(s): d2(s, "P4") for s in seeds}
        out["plants"]["P4"] = {"leg": "D2", "red": any(not x["green"] for x in r.values()),
                               "wrong": {k: v["wrong"] for k, v in r.items()}}
    out["D3"] = d3()
    green = (all(v["green"] for v in out["D1"].values()) and all(v["green"] for v in out["D2"].values())
             and out["D3"]["green"])
    reds = sum(1 for p in out["plants"].values() if p["red"])
    out["verdict"] = ("GREEN" if green and reds == 4 else "RED") + f" - {reds} of 4 plants RED"
    for s in seeds:
        print(f"seed {s}: D1 {out['D1'][str(s)]}  D2 {out['D2'][str(s)]}")
    for k, v in out["plants"].items():
        print(f"{k} ({v['leg']}): {'RED' if v['red'] else 'GREEN'} wrong={v['wrong']}")
    print(f"D3: {out['D3']}")
    print(f"VERDICT: {out['verdict']}")
    if a.record:
        rec = REPO / "artifacts" / "mc_cl1154_data_venue" / f"run_seeds_{'_'.join(map(str, seeds))}.json"
        from adaptive_apex.governance import gate_report
        held = gate_report.write_record(json.dumps(out, indent=1, default=str) + "\n", rec)
        print(f"recorded {held}")
    return 0 if out["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
