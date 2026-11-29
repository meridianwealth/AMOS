r"""CL-359 gate — does a joint consumer of a cache CSV and its sidecar ever pair
one vintage's series with another vintage's record while a publisher
republishes the pair? Research note `research/R-CL359-cache-pair-joint-read.md`.

    py -3.14 scripts/mc_cl359_cache_pair_joint_read.py               # fixed seeds
    py -3.14 scripts/mc_cl359_cache_pair_joint_read.py --seed 99     # plus a fresh one
    py -3.14 scripts/mc_cl359_cache_pair_joint_read.py --record      # the dated record

Writes only with --record, through `gate_report.write_record`. Every arm runs
on a temporary cache: one PUBLISHER process republishes two pairs through
`market_data._publish` (the real journal, the real pair lock), alternating two
VINTAGES, while three READER processes of one arm read for `--secs` seconds.

THE PAIRS
  S  same bar count in both vintages (400), A trusts 400, B trusts 397 and its
     values differ: the case the length guard cannot see, where a mixed read
     silently excludes by the wrong record.
  C  different counts: A 400 bars trusting 400, B 401 trusting 398.

ARMS (plant = the PRE-FOLD code, loaded from git at PRE_FOLD; twin = this tree;
the same publisher, readers, lock and cache — only the reader's code differs)
  TRUSTED   the door serves S, then `trusted_series.trusted_reading` reads its
            record. Mixed: the series' vintage (its first value) is not the
            record's (its trusted count).
  CENSUS    `cache_provenance.census` over the cache. Mixed: C's counted rows
            and its record's trusted count belong to different vintages.
  IDENTITY  the door serves S, then its source identity is read. Plant: the
            pre-fold body, `read_sidecar` after the read. Twin:
            `market_data.source_identity`. Mixed: the identity's digest is
            not the served text's.
  REST      deterministic: a hand-mixed pair read by `read_pair` and by the
            census; its twin, a whole pair.

INVARIANTS (fixed before the first run):
  P1 TRUSTED plant: at least one mixed reading (the harm is reachable here,
     so the twin's zero is a measurement, not an idle publisher).
  P2 TRUSTED twin: 0 mixed, and every reading's record is the one SERVED.
  P3 CENSUS plant: at least one mixed verdict.
  P4 CENSUS twin: 0 mixed and 0 PAIR_MISMATCH (whole publishes under the
     lock are never mismatched pairs).
  P5 IDENTITY plant at least one mixed; twin 0.
  P6 every arm's publisher landed at least 50 publishes and every reader
     arm at least 100 readings (200 before amendment 2; the work draw slows
     the readers, measured, before this run's verdicts were read).
  P7 REST: the mixed pair raises CachePairMismatch in `read_pair` and reads
     PAIR_MISMATCH in the census; the whole pair reads AGREE and OK.

DETERMINISM: the arms are timed runs between real processes, recorded and
never compared for identity; `--seed` only orders the arms (a fresh seed must
give the same verdicts in any order). No wall clock enters any reading.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

FIXED_SEEDS = (20261029, 7)
PRE_FOLD = "282eae9889c82878977e98ba0b98e6810165a95d"
#: The FIRST record, `run_2026-10-29.json`, is RED on P6 alone and stays as
#: written: on seed 7 the pre-fold census readers slowed the publisher to 49
#: publishes against P6's floor of 50, while every mixing invariant held
#: (plant 48 mixed, twin 0). Amendment 3 lengthened each arm from 8 s to 12 s,
#: leaving the floor where it was; this is the record of the amended gate.
RECORD = REPO / "artifacts" / "mc_cl359_cache_pair_joint_read" / "run_2026-10-29_r2.json"

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["the pre-fold trusted-prefix rule pairs a series with another vintage's record (P1)",
            "the pre-fold census pairs one vintage's rows with another's trusted count (P3)",
            "the pre-fold source identity reads a later vintage's digest (P5)",
            "a hand-mixed pair is refused by read_pair and named by the census (P7)"],
    "green": ["the trusted-prefix rule reads the record served with the series (P2)",
              "the census reads each pair once, checked (P4)",
              "the source identity is the served record's (P5)",
              "a whole pair reads AGREE and OK (P7)"],
    "same_path": "plant and twin run the same publisher, readers, lock and cache; only the reader's code differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}

N = 400

#: The consumer's own work between taking the series and reading its record,
#: in BOTH plant and twin (amendment 1, after the first run: with no work at
#: all the plants fired 0 and 1 times in ~2,400 reads, an underpowered plant,
#: not a closed window). The loop does real work there (`scripts/
#: loop_background.py` reads the source identity, among other things, between
#: `get_bars` and `trusted_reading`); the census's window is its whole loop.
WORK_S = 0.05
#: Amendment 2, after the second run: a FIXED 5 ms read 0 mixed again,
#: because reader and publisher phase-lock through the pair lock (each
#: publish lands ~15 ms after the reader releases it, its files being
#: flushed), so a fixed delay always reads before the rename. The work is
#: now a seeded uniform draw on [0, WORK_S] per reading, the same in plant
#: and twin; the loop's own work between the two reads is longer than this.


def _sidecar(symbol, bars, trusted, vintage):
    from adaptive_apex.series import provenance as pv
    return {"schema_version": pv.SCHEMA_VERSION, "series_id": f"{symbol}@86400s",
            "bar_interval_seconds": 86400, "timestamp_unit": "seconds",
            "timestamp_convention": "open", "interval_declared_by": "VENDOR_DOCUMENTED",
            "symbol": symbol, "venue": "ibkr", "source": "eodhd", "trusted_bars": trusted,
            "bars": bars, "completeness_basis": "SESSION_CALENDAR", "vintage": vintage}


def _text(bars, offset):
    return "date,value\n" + "\n".join(
        f"{1_700_000_000 + i * 86400},{100 + i + offset}" for i in range(bars))


VINTAGES = {
    "S": {"A": (N, N, 0.0), "B": (N, N - 3, 0.5)},
    "C": {"A": (N, N, 0.0), "B": (N + 1, N - 2, 0.5)},
}


def _point(cache):
    from adaptive_apex.data_vendors import market_data as M
    M.CACHE = Path(cache)
    M.VINTAGES = Path(cache) / "vintages"
    return M


def _publish(M, cache, pair, v):
    bars, trusted, off = VINTAGES[pair][v]
    M._publish(Path(cache) / f"{pair}_US_daily.csv", _text(bars, off),
               _sidecar(f"{pair}.US", bars, trusted, v))


def _load_old(module, relpath):
    """The PRE-FOLD source of `module`, loaded under its package so its
    relative imports resolve to this tree's siblings."""
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{PRE_FOLD}:{relpath}"],
                         capture_output=True, check=True).stdout.decode("utf-8")
    name = module + "_prefold"
    spec = importlib.util.spec_from_loader(name, loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = module.rsplit(".", 1)[0]
    sys.modules[name] = mod
    exec(compile(src, f"<{PRE_FOLD[:8]}:{relpath}>", "exec"), mod.__dict__)
    return mod


# ───────────────────────────────────────────── worker processes

def w_publisher(cache, secs):
    M = _point(cache)
    n, t_end, v = 0, time.monotonic() + secs, "A"
    while time.monotonic() < t_end:
        v = "B" if v == "A" else "A"
        for pair in ("S", "C"):
            _publish(M, cache, pair, v)
        n += 1
    print(json.dumps({"publishes": n}))


def _door(M, p):
    return M._read_cached(p, lambda rows: [(r["date"], float(r["value"])) for r in rows])


def _series_vintage(series):
    return "A" if series[0][1] == 100.0 else "B"


def w_reader(cache, secs, arm, code, seed):
    M = _point(cache)
    rng = random.Random(seed)
    from adaptive_apex.series import fingerprint as fp
    if arm == "TRUSTED":
        tsx = (_load_old("adaptive_apex.series.trusted_series",
                         "adaptive_apex/series/trusted_series.py") if code == "plant"
               else __import__("adaptive_apex.series.trusted_series", fromlist=["x"]))
    if arm == "CENSUS":
        cp = (_load_old("adaptive_apex.series.cache_provenance",
                        "adaptive_apex/series/cache_provenance.py") if code == "plant"
              else __import__("adaptive_apex.series.cache_provenance", fromlist=["x"]))
    digests = {v: fp.fingerprint_text(_text(b, o)).digest for v, (b, _t, o) in VINTAGES["S"].items()}
    trusted_of = {pair: {t: v for v, (_b, t, _o) in vs.items()} for pair, vs in VINTAGES.items()}
    out = {"reads": 0, "mixed": 0, "errors": 0, "states": {}, "record_read": {}}
    t_end = time.monotonic() + secs
    sp = Path(cache) / "S_US_daily.csv"
    while time.monotonic() < t_end:
        try:
            if arm == "TRUSTED":
                series = _door(M, sp)
                time.sleep(rng.uniform(0, WORK_S))
                r = tsx.trusted_reading(series, "S.US", "1d", cache_dir=cache)
                out["states"][r.state] = out["states"].get(r.state, 0) + 1
                how = getattr(r, "record_read", "n/a")
                out["record_read"][str(how)] = out["record_read"].get(str(how), 0) + 1
                if r.state == "OK" and trusted_of["S"].get(r.trusted) != _series_vintage(series):
                    out["mixed"] += 1
            elif arm == "CENSUS":
                rep = cp.census("2026-10-29", str(cache))
                for v in rep.verdicts:
                    out["states"][v.record_state] = out["states"].get(v.record_state, 0) + 1
                    if v.instrument != "C_US" or v.record_state != "OK":
                        continue
                    rows_v = "A" if v.loaded_bars == N else "B"
                    if trusted_of["C"].get(v.trusted_bars) != rows_v:
                        out["mixed"] += 1
            elif arm == "IDENTITY":
                series = _door(M, sp)
                time.sleep(rng.uniform(0, WORK_S))
                if code == "plant":
                    got = fp.source_from_sidecar(M.read_sidecar(sp), file=sp.name)
                else:
                    got = M.source_identity("S.US", "1d")
                if got.get("digest") != digests[_series_vintage(series)]:
                    out["mixed"] += 1
            out["reads"] += 1
        except Exception as exc:                          # noqa: BLE001
            out["errors"] += 1
            out.setdefault("first_error", f"{type(exc).__name__}: {exc}"[:200])
    print(json.dumps(out))


# ───────────────────────────────────────────── arms

def _run_arm(arm, code, secs, seed, readers=3):
    with tempfile.TemporaryDirectory(prefix="cl359_") as d:
        M = _point(d)
        for pair in ("S", "C"):
            _publish(M, d, pair, "A")
        me = [sys.executable, str(Path(__file__).resolve())]
        procs = [subprocess.Popen(me + ["--worker", "publisher", d, str(secs)],
                                  stdout=subprocess.PIPE, text=True)]
        procs += [subprocess.Popen(me + ["--worker", "reader", d, str(secs), arm, code,
                                         str(seed * 10 + k)],
                                   stdout=subprocess.PIPE, text=True) for k in range(readers)]
        outs = []
        for p in procs:
            o, _ = p.communicate(timeout=secs + 300)
            outs.append(json.loads(o.strip().splitlines()[-1]))
    rd = outs[1:]
    agg = {"publishes": outs[0]["publishes"],
           "reads": sum(r["reads"] for r in rd), "mixed": sum(r["mixed"] for r in rd),
           "errors": sum(r["errors"] for r in rd)}
    for key in ("states", "record_read"):
        merged = {}
        for r in rd:
            for k, v in r.get(key, {}).items():
                merged[k] = merged.get(k, 0) + v
        if merged:
            agg[key] = merged
    errs = [r["first_error"] for r in rd if "first_error" in r]
    if errs:
        agg["first_error"] = errs[0]
    return agg


def arm_rest():
    from adaptive_apex.series import fingerprint as fp
    with tempfile.TemporaryDirectory(prefix="cl359r_") as d:
        M = _point(d)
        from adaptive_apex.series import cache_provenance as cp
        p = Path(d) / "R_US_daily.csv"
        text = _text(30, 0.0)
        sc = _sidecar("R.US", 30, 30, "A")
        sc[fp.SIDECAR_DIGEST] = fp.fingerprint_text(text).digest
        # kill-safe whole-file writes into the world's temporary folder, never
        # in place (the record goes through write_record)
        from adaptive_apex.runtime import durable_replace as D
        D.write_texts(((p, text), (p.with_suffix(".provenance.json"), json.dumps(sc))),
                      encoding="utf-8")
        whole = M.read_pair(p).digest_state
        whole_census = cp.census("2026-10-29", d).verdicts[0].record_state
        D.write_texts(((p, _text(31, 0.5)),), encoding="utf-8")   # the CSV alone: a mixed pair
        try:
            M.read_pair(p)
            mixed = "READ AS ONE PAIR"
        except M.CachePairMismatch:
            mixed = "CachePairMismatch"
        mixed_census = cp.census("2026-10-29", d).verdicts[0].record_state
    return {"whole_read_pair": whole, "whole_census": whole_census,
            "mixed_read_pair": mixed, "mixed_census": mixed_census}


def evaluate(secs, seed):
    order = [("TRUSTED", "plant"), ("TRUSTED", "twin"), ("CENSUS", "plant"),
             ("CENSUS", "twin"), ("IDENTITY", "plant"), ("IDENTITY", "twin")]
    random.Random(seed).shuffle(order)
    res = {"seed": seed, "secs": secs, "pre_fold": PRE_FOLD, "arms": {}}
    for arm, code in order:
        res["arms"][f"{arm}:{code}"] = _run_arm(arm, code, secs, seed)
    res["rest"] = arm_rest()
    a = res["arms"]
    tw = a["TRUSTED:twin"]
    inv = {
        "P1": a["TRUSTED:plant"]["mixed"] >= 1,
        "P2": tw["mixed"] == 0 and set(tw.get("record_read", {})) == {"served"},
        "P3": a["CENSUS:plant"]["mixed"] >= 1,
        "P4": a["CENSUS:twin"]["mixed"] == 0 and not a["CENSUS:twin"].get("states", {}).get("PAIR_MISMATCH"),
        "P5": a["IDENTITY:plant"]["mixed"] >= 1 and a["IDENTITY:twin"]["mixed"] == 0,
        "P6": all(x["publishes"] >= 50 and x["reads"] >= 100 for x in a.values()),
        "P7": res["rest"] == {"whole_read_pair": "AGREE", "whole_census": "OK",
                              "mixed_read_pair": "CachePairMismatch",
                              "mixed_census": "PAIR_MISMATCH"},
    }
    res["invariants"] = inv
    res["verdict"] = ("GREEN" if all(inv.values()) else "RED") + \
        f" ({sum(inv.values())} of {len(inv)})"
    return res


def main(argv=None):
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--worker", nargs="+")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--secs", type=float, default=12.0)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    if a.worker:
        kind, cache, secs = a.worker[0], a.worker[1], float(a.worker[2])
        if kind == "publisher":
            w_publisher(cache, secs)
        else:
            w_reader(cache, secs, a.worker[3], a.worker[4], int(a.worker[5]))
        return 0
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    runs = [evaluate(a.secs, s) for s in seeds]
    green = all(r["verdict"].startswith("GREEN") for r in runs)
    text = json.dumps({"gate": "mc_cl359_cache_pair_joint_read", "r24": R24,
                       "verdict": "GREEN" if green else "RED", "runs": runs},
                      indent=2, sort_keys=True)
    print(text)
    if a.record:
        from adaptive_apex.governance import gate_report
        print(gate_report.write_record(text, RECORD))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
