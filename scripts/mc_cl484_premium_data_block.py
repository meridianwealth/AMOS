"""CL-484 (F29 `RESTATED-CACHES`) — does a judged row the PREMIUM STAGE writes
name the bytes it was judged on, as the timing judge's rows have since F29;
and would a reader see the next judge that forgets?

    py -3.14 scripts/mc_cl484_premium_data_block.py [--seed N] [--worlds N] [--out PATH] [--no-real]
    py -3.14 scripts/mc_cl484_premium_data_block.py --plant-no-block         # must go RED
    py -3.14 scripts/mc_cl484_premium_data_block.py --plant-returns-block    # must go RED
    py -3.14 scripts/mc_cl484_premium_data_block.py --plant-stale-source     # must go RED
    py -3.14 scripts/mc_cl484_premium_data_block.py --plant-last-observed    # must go RED
    py -3.14 scripts/mc_cl484_premium_data_block.py --plant-no-detector      # must go RED

THE WORLDS. Each is one cached daily series in a temporary cache, PUBLISHED
through the real `market_data._publish` (so the sidecar, the served-file
record and the vintage ledger are the real writer's), observed by the REAL
`PremiumStage` with the source identity the real `market_data.source_identity`
answers, judged where the real hold screen nominates, and then a SECOND
vintage published over it in one of F29's five shapes (SAME, EXTENDED,
BACK_ADJUSTED, CORRECTED, RESPANNED; an extension on half the restated
worlds). Half the worlds carry a strong drift so the screen nominates and the
judge writes a row. Dates are the world's; no clock enters a figure (the
fresh seed is the run day, as R24 requires).

THE INVARIANTS, fixed before the first run (research/R-CL484-premium-judged-bytes.md §0):
  I1  every single-name judged hold row carries `data`; consumed digest ==
      `fingerprint_rows(series handed to observe)`; source digest == the served
      sidecar's `content_digest`
  I2  the screen trial's basis (every observed world) and the nomination
      trial's basis (every judged world) name that consumed digest
  I3  after the second publish `verdict_for_row` reads SAME on SAME, EXTENDED on
      an extension only, RESTATED wherever the history differs (the money
      invariant: no history-differs world reads SAME or EXTENDED)
  I4  `holder_restatement.anchor_for` on the row reads JUDGED with the row's
      digest and finds its vintage-ledger record
  I5  a bucket SINGLE_NAME nomination of an EARLIER-observed member carries
      that member's own block
  I6  the decision is untouched: every key of a judged row but `data` equals
      the same stage's row with no source handed in
  I7  `restated_trials.writer_gaps` names every post-cut row without `data`
      under its route, and no row that carries one, and no pre-cut row
  I8  two runs of one seed produce identical records

THE PLANTS (each runs the same worlds and the same checks):
  --plant-no-block       HEAD's behaviour: the row is written without `data` (I1, I4)
  --plant-returns-block  the block of the dated hold returns, not the series (I1, I2)
  --plant-stale-source   the previous instrument's source identity (I1)
  --plant-last-observed  the block of the last observed symbol (I5)
  --plant-no-detector    the reader names no writer gap (I7)

MEASUREMENT M1 (pre-registered, recorded whichever way, never a pass condition):
the hold screen's `nominate` on the old against the new vintage over the old
span — flips on BACK_ADJUSTED worlds predicted < 2%, on CORRECTED worlds < 5%.

THE REAL LEG (read-only): `scripts/restated_trials.py`'s summary over the
live judged rows, with its writer gaps.

R24: the literal below. The report goes through `gate_report.write_report`
(scratch) or `write_record` (`--out`, never over a committed record).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import pathlib
import random
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.data_vendors import market_data as md  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.research import creation_route  # noqa: E402
from adaptive_apex.research import hold_route as hr  # noqa: E402
from adaptive_apex.research import premium_stage as ps  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated  # noqa: E402
from adaptive_apex.series import fingerprint as fp  # noqa: E402
from adaptive_apex.testing import holder_restatement as hrs  # noqa: E402
import restated_trials as rt  # noqa: E402

R24 = {
    "red": ["--plant-no-block: the hold row written without a data block, HEAD's behaviour (I1, I4)",
            "--plant-returns-block: the block taken over the dated hold returns, not the series handed in (I1, I2)",
            "--plant-stale-source: the previous instrument's source identity carried (I1)",
            "--plant-last-observed: a bucket nomination carries the last observed symbol's block (I5)",
            "--plant-no-detector: the reader names no writer gap (I7)"],
    "green": ["the shipped premium stage and reader on the same worlds: I1-I8 hold on every world"],
    "same_path": "the same drawn worlds, published through the real market_data._publish into the same temporary cache, observed and judged by the real PremiumStage, read by the real verdict_for_row, anchor_for and writer_gaps, with one method substituted",
    "seeds": {"fixed": [484, 120], "fresh": "the run day"},
}

SHAPES = ("SAME", "EXTENDED", "BACK_ADJUSTED", "CORRECTED", "RESPANNED")
BARS_PER_YEAR = 60
RUN_ON = "2026-11-03"
COST = 0.002
M1_PREDICTION = {"BACK_ADJUSTED": 0.02, "CORRECTED": 0.05}
I8_WORLDS = 20
PLANTS = ("no_block", "returns_block", "stale_source", "last_observed", "no_detector")


# ---- worlds ----------------------------------------------------------------
def _year_dates(y: int, n: int = BARS_PER_YEAR) -> list:
    return [f"{y}-{1 + k // 28:02d}-{1 + k % 28:02d}" for k in range(n)]


def _text(rows) -> str:
    return "date,value\n" + "\n".join(f"{d},{v:.6f}" for d, v in rows) + "\n"


def draw_world(rng: random.Random, i: int) -> dict:
    y0 = rng.randint(1995, 2015)
    years = list(range(y0, y0 + rng.randint(4, 10)))
    dates = [d for y in years for d in _year_dates(y)]
    drift = 0.004 if rng.random() < 0.5 else 0.0003
    vals, v = [], 100.0 * rng.uniform(0.5, 2.0)
    for _ in dates:
        v *= math.exp(rng.gauss(drift, 0.015))
        vals.append(v)
    old = list(zip(dates, vals))
    shape = rng.choice(SHAPES)
    extend = shape == "EXTENDED" or (shape != "SAME" and rng.random() < 0.5)
    new = list(old)
    if shape == "BACK_ADJUSTED":
        ev = rng.randint(1, len(old) - 1)
        factor = rng.uniform(0.90, 0.999)
        new = [(d, x * factor) if k < ev else (d, x) for k, (d, x) in enumerate(old)]
    elif shape == "CORRECTED":
        ks = set(rng.sample(range(len(old)), rng.randint(1, 3)))
        new = [(d, x * rng.uniform(1.001, 1.05)) if k in ks else (d, x)
               for k, (d, x) in enumerate(old)]
    elif shape == "RESPANNED":
        pre = [(d, old[0][1] * math.exp(rng.gauss(0, 0.02)))
               for d in _year_dates(years[0] - 1)[-rng.randint(3, 20):]]
        new = pre + old
    if extend:
        new = new + [(d, new[-1][1] * math.exp(rng.gauss(drift, 0.015)))
                     for d in _year_dates(years[-1] + 1)[: rng.randint(1, 30)]]
    # read back as published: six decimals, as the cache prints them
    old = [(d, float(f"{x:.6f}")) for d, x in old]
    new = [(d, float(f"{x:.6f}")) for d, x in new]
    return {"i": i, "sym": f"W{i}.US", "old": old, "new": new, "shape": shape,
            "extended": extend,
            "history_differs": shape in ("BACK_ADJUSTED", "CORRECTED", "RESPANNED")}


# ---- plants ------------------------------------------------------------------
def _install(plant, stage, state):
    """Substitute one method on THIS stage instance (never the class)."""
    if plant == "no_block":
        orig = stage._append

        def _append(path, row):
            row = {k: v for k, v in row.items() if k != "data"}
            orig(path, row)
        stage._append = _append
    elif plant == "returns_block":
        stage._data_block = lambda series, source: fp.judged_data_block(
            hr.hold_returns(series, round_trip_cost=COST), source=source)
    elif plant == "stale_source":
        orig = stage._data_block

        def _data_block(series, source):
            prev = state.get("prev_source")
            state["prev_source"] = source
            return orig(series, prev)
        stage._data_block = _data_block
    elif plant == "last_observed":
        stage._block_for = lambda sym: list(stage._data.values())[-1]


def _gaps(plant):
    return (lambda rows, since=rt.F29_FROM: {}) if plant == "no_detector" else rt.writer_gaps


# ---- one world ---------------------------------------------------------------
def _stage(tmp, tag, seed):
    d = pathlib.Path(tmp) / tag
    d.mkdir(parents=True, exist_ok=True)
    return ps.PremiumStage(pool_path=d / "pool.jsonl", passes_path=d / "passes.jsonl",
                           failures_path=d / "failures.jsonl",
                           bucket_record=d / "bucket.jsonl", run_on=RUN_ON, seed=seed,
                           bucket_of={}, log=lambda *_: None,
                           asset_class_of=lambda s: hr.EQUITY)


def _row_for(stage, sym):
    for p in (stage.passes, stage.failures):
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                if r.get("instrument") == sym:
                    return r
    return None


def _pool(stage):
    from adaptive_apex.research.trial_registry import read
    return {t.trial_id: t for t in read(stage.pool)} if stage.pool.exists() else {}


def _screen_flip(old, new):
    """M1: the shipped screen on both vintages over the OLD dates."""
    newmap = dict(new)
    common = [(d, x) for d, x in old if d in newmap]
    out = []
    for s in (common, [(d, newmap[d]) for d, _ in common]):
        r = hr.hold_returns(s, round_trip_cost=COST)
        n = boundary_for_dated(r).index
        out.append(bool(hr.nominate_hold([x for _, x in r[:n]])[0]))
    return out[0] != out[1]


def run_worlds(plant, seed: int, n_worlds: int) -> dict:
    rng = random.Random(seed)
    fails = {f"I{k}": 0 for k in range(1, 9) if k != 8}
    counts = {s: 0 for s in SHAPES}
    judged = {"worlds_judged": 0, "passes": 0}
    m1 = {k: {"worlds": 0, "flips": 0} for k in M1_PREDICTION}
    examples, digests = {}, []
    gaps_fn = _gaps(plant)
    state = {}

    def bad(name, info):
        fails[name] += 1
        examples.setdefault(name, info)

    with tempfile.TemporaryDirectory() as tmp:
        saved = (md.CACHE, md.VINTAGES, dict(md._TOUCHED))
        md.CACHE = pathlib.Path(tmp) / "cache"
        md.VINTAGES = md.CACHE / "vintages"
        md._TOUCHED.clear()
        try:
            stage = _stage(tmp, "main", seed)
            twin = _stage(tmp, "nosource", seed)
            _install(plant, stage, state)
            worlds, rows = [], []
            for i in range(n_worlds):
                w = draw_world(rng, i)
                worlds.append(w)
                counts[w["shape"]] += 1
                sym = w["sym"]
                path = md.cache_path(sym, "1d")
                # as the real fetch path writes it: observed_at is the completeness
                # declaration's moment (market_data `get_*` -> `_publish`)
                meta = {"symbol": sym, "fetched_on": "2026-10-29", "vendor": "EODHD",
                        "observed_at": "2026-10-29T06:00:00+00:00",
                        "field": "adjusted_close", "bars": len(w["old"]),
                        "first": w["old"][0][0], "last": w["old"][-1][0]}
                md._publish(path, _text(w["old"]), meta)
                old_sc = md.read_sidecar(path)
                src = md.source_identity(sym, "1d")
                labels = {d for d, _ in w["old"]}
                stage.observe(sym=sym, interval="1d", series=w["old"], labels=labels,
                              cost=COST, source=src)
                twin.observe(sym=sym, interval="1d", series=w["old"], labels=labels,
                             cost=COST, source=None)
                want = fp.fingerprint_rows(w["old"]).digest
                pool = _pool(stage)
                scr = pool.get(f"HOLD-SCREEN-{sym}-1d")
                if scr is None or want not in (scr.basis or ""):
                    bad("I2", {"world": i, "where": "screen", "want": want})
                row = _row_for(stage, sym)
                if row is None:
                    continue
                rows.append(row)
                judged["worlds_judged"] += 1
                judged["passes"] += int(bool(row.get("final_pass")))
                blk = row.get("data") or {}
                got_c = (blk.get("consumed") or {}).get("digest")
                got_s = (blk.get("source") or {}).get("digest")
                digests.append((sym, got_c, got_s))
                if got_c != want or got_s != old_sc.get(fp.SIDECAR_DIGEST) or not got_s:
                    bad("I1", {"world": i, "want": want, "got": got_c,
                               "src_want": old_sc.get(fp.SIDECAR_DIGEST), "src_got": got_s})
                nom = pool.get(hr.trial_id(sym, "1d"))
                if nom is None or want not in (nom.basis or ""):
                    bad("I2", {"world": i, "where": "nomination", "want": want})
                trow = _row_for(twin, sym)
                strip = lambda r: {k: v for k, v in (r or {}).items() if k != "data"}
                if strip(trow) != strip(row):
                    diff = sorted(k for k in set(strip(row)) | set(strip(trow))
                                  if strip(row).get(k) != strip(trow).get(k))
                    bad("I6", {"world": i, "keys": diff[:8]})
                # the second vintage
                new_text = _text(w["new"])
                md._publish(path, new_text, dict(meta, fetched_on="2026-11-02",
                                                 observed_at="2026-11-02T06:00:00+00:00",
                                                 bars=len(w["new"]),
                                                 first=w["new"][0][0], last=w["new"][-1][0]))
                vin = md.vintage_record(path, got_s) if got_s else None
                v = fp.verdict_for_row(row, new_text, old_vintage=vin)["verdict"]
                if w["history_differs"]:
                    ok3 = v == "RESTATED"
                elif w["extended"]:
                    ok3 = v == "EXTENDED"
                else:
                    ok3 = v == "SAME"
                if not ok3:
                    bad("I3", {"world": i, "shape": w["shape"], "extended": w["extended"],
                               "verdict": v})
                anc = hrs.anchor_for(row, md.read_vintages(path), vendor="EODHD",
                                     file=path.name, judged_on=w["old"][-1][0],
                                     run_on="2099-12-31")
                if not (anc and anc["basis"] == "JUDGED" and anc["digest"] == got_s
                        and anc.get("record")):
                    bad("I4", {"world": i, "anchor": (anc or {}).get("basis")})
            # M1, every restated world, judged or not
            for w in worlds:
                if w["shape"] in m1:
                    m1[w["shape"]]["worlds"] += 1
                    m1[w["shape"]]["flips"] += int(_screen_flip(w["old"], w["new"]))
            # I5: a fresh stage observes three earlier worlds, then a bucket
            # SINGLE_NAME nomination of the FIRST observed member
            for k in range(0, max(0, len(worlds) - 2), max(1, len(worlds) // 10)):
                trio = worlds[k:k + 3]
                bstage = _stage(tmp, f"bucket{k}", seed)
                _install(plant, bstage, {})
                for w in trio:
                    p = md.cache_path(w["sym"], "1d")
                    md._publish(p, _text(w["old"]), {"symbol": w["sym"], "fetched_on": "2026-10-29",
                                                     "observed_at": "2026-10-29T06:00:00+00:00",
                                                     "vendor": "EODHD", "bars": len(w["old"]),
                                                     "first": w["old"][0][0], "last": w["old"][-1][0]})
                    bstage._ids.add(f"HOLD-SCREEN-{w['sym']}-1d")   # screened already: no row
                    bstage.observe(sym=w["sym"], interval="1d", series=w["old"],
                                   labels={d for d, _ in w["old"]}, cost=COST,
                                   source=md.source_identity(w["sym"], "1d"))
                m = trio[0]["sym"]
                mdev, mheld = bstage._split(bstage._dated[m])
                bstage._nominate_and_judge(
                    sym=m, members=(m,), dev=[r for _, r in mdev],
                    held=[r for _, r in mheld], held_dates=[d for d, _ in mheld],
                    route=creation_route.BUCKET_VERDICT, dev_psr=1.0,
                    basis="gate I5 probe", cost=COST)
                row = _row_for(bstage, m)
                got = (((row or {}).get("data") or {}).get("consumed") or {}).get("digest")
                if got != fp.fingerprint_rows(trio[0]["old"]).digest:
                    bad("I5", {"probe": k, "member": m, "got": got})
            # I7: the reader over the gate's own rows, stripped and dated
            post = [{k: v for k, v in r.items() if k != "data"} for r in rows]
            pre = [dict(r, run_on="2026-10-01") for r in post]
            g = gaps_fn(rows + post + pre)
            if rows and g != {creation_route.HOLD_PREMIUM: len(post)}:
                bad("I7", {"got": g, "want": len(post)})
        finally:
            md.CACHE, md.VINTAGES = saved[0], saved[1]
            md._TOUCHED.clear()
            md._TOUCHED.update(saved[2])
    m1_out = {k: dict(v, rate=(v["flips"] / v["worlds"] if v["worlds"] else None),
                      prediction=M1_PREDICTION[k],
                      held=(v["worlds"] > 0 and v["flips"] / v["worlds"] < M1_PREDICTION[k]))
              for k, v in m1.items()}
    return {"seed": seed, "worlds": n_worlds, "counts": counts, "judged": judged,
            "n_fails": fails, "examples": examples, "m1": m1_out,
            "digest_sample": digests[:5]}


def real_leg() -> dict:
    v = rt.read_verdicts(os.path.join(rt.STATE, "bg_passes.jsonl"),
                         os.path.join(rt.STATE, "bg_failures.jsonl"),
                         os.path.join(REPO, "data", "cache"))
    return rt.summary(v)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=80)
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-real", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p.replace('_', '-')}", action="store_true")
    a = ap.parse_args()
    plant = next((p for p in PLANTS if getattr(a, f"plant_{p}")), None)
    seeds = [a.seed] if a.seed is not None else list(R24["seeds"]["fixed"]) + [
        int(_dt.date.today().strftime("%Y%m%d"))]
    runs = [run_worlds(plant, s, a.worlds) for s in seeds]
    # I8: one seed run twice in this process must give the same record (on
    # I8_WORLDS worlds: the judge's own bootstrap costs ~5 s a judged row)
    n8 = min(I8_WORLDS, a.worlds)
    i8 = 0 if json.dumps(run_worlds(plant, seeds[0], n8), sort_keys=True, default=str)         == json.dumps(run_worlds(plant, seeds[0], n8), sort_keys=True, default=str) else 1
    ran = sum(r["judged"]["worlds_judged"] for r in runs)
    ok = i8 == 0 and ran > 0 and all(sum(r["n_fails"].values()) == 0 for r in runs)
    report = {"gate": "mc_cl484_premium_data_block", "plant": plant, "seeds": seeds,
              "runs": runs, "I8_fails": i8, "judged_rows_checked": ran, "R24": R24,
              "verdict": ("GREEN" if ok else "RED") + (f" (plant {plant})" if plant else "")
              + f" on {ran} judged hold rows over {len(seeds)} seed(s)"}
    if not plant and not a.no_real:
        report["real"] = real_leg()
    text = json.dumps(report, indent=1, default=str)
    path = gate_report.write_record(text, os.path.abspath(a.out)) if a.out else \
        gate_report.write_report(report, "mc_cl484_premium_data_block")
    print(report["verdict"], "->", path)
    for r in runs:
        print(json.dumps({"seed": r["seed"], "counts": r["counts"], "judged": r["judged"],
                          "n_fails": r["n_fails"], "m1": r["m1"]}))
    print("I8 fails:", i8)
    if "real" in report:
        print(json.dumps({"verdicts": report["real"]["verdicts"],
                          "writer_gaps": report["real"]["writer_gaps"]}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
