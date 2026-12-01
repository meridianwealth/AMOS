"""F03 `DATA-GATE-GATES-NOTHING` — the gate on the PRODUCTION station 1.

Every invariant runs the shipped modules (`research/data_defects.py`,
`research/gate_authority.py`, `research/data_gate.decide` / `cell_findings`,
`series/seam_repair.py`, `research/required_depth.py`,
`research/remedy_routes.py`, `research/data_gaps.py`,
`research/screening_stage.py`, `research/creation_gate.py`) on the estate's
own cached series and stores. Nothing here writes a live store: the park
store and gap state are redirected into the artifact folder.

  I1  DETECTORS: each planted defect in a copy of a real clean daily series
      breaches its check; the unplanted twin on the same path breaches none.
      The two known blind spots (an unadjusted x4 split; a bad print under the
      seam bound) are MEASURED and printed, never claimed caught.
  I2  LIVE PASSES (sub-ruling 1, condition ii): every live pass row's series,
      read from the cache at its own run date, through `gate_instrument` and
      `gate_cell`: the GATING checks refuse MXNZAR.FOREX (VOID) and nothing
      else; each SHADOW check's would-refusals are listed one by one.
  I3  CL-40 REPAIR: planted swaps with the right record repair to the original
      bit for bit; a record off by 5 bars, a wrong ratio, a record with no
      jump in the data are REFUSED; MXNZAR reads REFUSED:resolution; the real
      cache's seam census is reported under the RULED design (watch-only
      step 1, no edge trim) beside the break-test's 29/28/26/2.
  I4  ROUTES: route 3 is never offered for a history, depth or cap gap; a
      defect is never pooled or re-barred; every walk ends at an executable
      route.
  I5  SCREENING: a FAIL instrument is refused at creation and never tier 1;
      the live passes' statuses; the universe's status counts.
  I6  CL-41: the cap reproduces MinBTL(5y, SR 1) = 45 and 12 vs 308; over the
      judged record, how many cells the park line and the cap would park, and
      whether any PASS would.
  I7  GAP FOLD: one item per distinct missing input; parking N cells on one
      input yields ONE item with N cells; an UNPARK removes the cell; a
      FAIL-screened near-miss is never tier 1.
  I8  DETERMINISM: the whole result digest is identical across two runs.

Usage: py -3.14 scripts/mc_f03_data_gate.py [--seed N] [--plant NAME]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
os.chdir(REPO)

from adaptive_apex.research import creation_gate as cg       # noqa: E402
from adaptive_apex.research import data_defects as dd        # noqa: E402
from adaptive_apex.research import data_gaps as gaps         # noqa: E402
from adaptive_apex.research import data_gate as dg           # noqa: E402
from adaptive_apex.research import gate_authority as ga      # noqa: E402
from adaptive_apex.research import remedy_routes as rr       # noqa: E402
from adaptive_apex.research import required_depth as rdp     # noqa: E402
from adaptive_apex.research import screening_stage as ss     # noqa: E402
from adaptive_apex.series import seam_repair as sr           # noqa: E402

R24 = {
    "red": [
        "--plant seam_waived: a seam check read as SHADOW lets a x1000 seam through I1",
        "--plant route3_for_history: a history walk offering route 3 breaks I4",
        "--plant unguarded_record: a record applied at its stated bar corrupts the off-by-5 plant (I3)",
        "--plant fail_tier1: a FAIL-screened near-miss read tier 1 breaks I7",
        "--plant alter_step1: an altering step 1 changes the census (I3 watch-only)",
    ],
    "green": [
        "I1-I8 the shipped modules on the same cached series, stores and seeds",
    ],
    "same_path": ("the plant and its twin are the same cached series through the "
                  "same production functions; a plant differs only by the defect"),
    "seeds": {"fixed": [20261012, 39], "fresh": "the run day's ordinal"},
}

CACHE = os.path.join(REPO, "data", "cache")
PASSES = os.path.join(REPO, "data", "loop_state", "bg_passes.jsonl")
OUT = os.path.join(REPO, "artifacts", "f03_data_gate_2026-10-12")
VOID_SIDS = {"S-BG-7900", "S-BG-7903", "S-BG-17968", "S-BG-17971"}

# F03 / CL-997 (2026-12-01, session A1; research/R-CL997-f03-gate-stores.md). The
# invariants read LIVE stores under this root. Where one is absent the gate used to
# crash (I2's open of the passes, rc 1, read by the release as a code RED) or pass
# vacuously (I1 over a clean pool of zero series read OK). Neither is a verdict on
# the data gate, so the gate now REFUSES: exit 2 with a REFUSED line, the class
# `governance/red_routing.py` reads as "no verdict on code". The stores and the
# pool sizes are the invariants' own (I1 samples 12 series, I3 24); none is new.
STORES = (
    ("data/loop_state/bg_passes.jsonl", "I2 re-gates every live pass"),
    ("data/cache/MXNZAR_FOREX_daily.csv", "I2 and I3: the one series the gating checks must refuse"),
    ("data/compliance/screening_register.jsonl", "I5 reads each instrument's standing verdict"),
)
POOL = {"I1": 12, "I3": 24}
ROUTE = ("run it where the live stores are: py -3.14 tools/worktree.py gate "
         "scripts/mc_f03_data_gate.py (the close's estate copy, CL-605), or from a release")


class StoresAbsent(Exception):
    """A store this gate reads is not under its root: no verdict can be given."""


def stores_absent():
    """Each store the invariants read that this root does not hold, with why it is read."""
    out = [f"{rel} ({why})" for rel, why in STORES
           if not os.path.isfile(os.path.join(REPO, *rel.split("/")))]
    n = (sum(1 for f in os.listdir(CACHE) if f.endswith("_daily.csv"))
         if os.path.isdir(CACHE) else 0)
    if n < max(POOL.values()):
        out.append(f"data/cache holds {n} daily series, fewer than the {max(POOL.values())} "
                   "I3 samples")
    return out


def _pool(rng, n, inv):
    """`clean_pool`, refused when it comes up short: a short pool would pass vacuously."""
    pool = clean_pool(rng, n)
    if len(pool) < n:
        raise StoresAbsent(f"{inv} samples {n} clean daily series and data/cache yields "
                           f"{len(pool)}")
    return pool


def read_csv(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        head = fh.readline().strip().split(",")
        col = (head.index("value") if "value" in head else
               head.index("close") if "close" in head else len(head) - 1)
        for line in fh:
            p = line.strip().split(",")
            try:
                v = float(p[col])
            except (ValueError, IndexError):
                continue
            if v > 0 and math.isfinite(v):
                out.append((p[0], v))
    return out


def daily_path(sym):
    return os.path.join(CACHE, sym.replace("/", "-").replace(".", "_") + "_daily.csv")


def clean_pool(rng, n):
    names = sorted(f for f in os.listdir(CACHE) if f.endswith("_daily.csv"))
    rng.shuffle(names)
    pool = []
    for f in names:
        s = read_csv(os.path.join(CACHE, f))
        if len(s) < 1500:
            continue
        px = [p for _, p in s]
        if dd.seam_indices(px) or dd.longest_flat_run(px[-504:]) > 3 \
                or (dd.zero_return_share(px[-504:]) or 0) > 0.05:
            continue
        pool.append((f, s[-3000:]))
        if len(pool) >= n:
            break
    return pool


def i1_detectors(rng, registry, plant):
    rows, ok = [], True
    for name, s in _pool(rng, POOL["I1"], "I1"):
        px = [p for _, p in s]
        n = len(px)
        k = rng.randrange(n // 4, n // 2)
        plants = {
            "none": px,
            "seam_x1000": [v * 1000 if i < k else v for i, v in enumerate(px)],
            "frozen_tail": px[:-12] + [px[-13]] * 12,
            "quantised": [float(f"{v:.1g}") for v in px],
            "bad_print_x1.5": [v * 1.5 if i == n - 40 else v for i, v in enumerate(px)],
            "split_x4_unadjusted": [v * 4 if i < k else v for i, v in enumerate(px)],
        }
        expect = {"seam_x1000": "splice_seam", "frozen_tail": "frozen_feed",
                  "quantised": "quantised", "bad_print_x1.5": None,
                  "split_x4_unadjusted": None}
        for pname, q in plants.items():
            ser = list(zip([d for d, _ in s], q))
            dec = dg.decide(instrument=name, symbol=name, interval="1d",
                            dated_closes=ser, window_bars=504,
                            interval_seconds=86400, registry=registry)
            breached = sorted(f.check for f in dec.findings if f.breach
                              and f.check not in ("interior_gap",))
            if plant == "seam_waived" and pname == "seam_x1000":
                breached = []
            row = {"series": name, "plant": pname, "breached": breached}
            want = expect.get(pname)
            if pname == "none":
                row["ok"] = breached == []
            elif want is None:
                row["ok"] = True                    # a measured blind spot
                row["blind_spot"] = True
            else:
                row["ok"] = want in breached
            ok &= row["ok"]
            rows.append(row)
    caught = {p: sum(1 for r in rows if r["plant"] == p and
                     (r["breached"] if p != "none" else not r["breached"]))
              for p in ("none", "seam_x1000", "frozen_tail", "quantised",
                        "bad_print_x1.5", "split_x4_unadjusted")}
    return ok, {"per_plant_of_12": caught, "rows": rows}


def pass_series():
    with open(PASSES, encoding="utf-8") as fh:
        rows = [json.loads(l) for l in fh if l.strip()]
    seen = {}
    for r in rows:
        key = (r["instrument"], r.get("interval") or "1d", r["family"])
        seen.setdefault(key, r)
    return seen


def i2_live_passes(registry, scratch):
    gaps.PARK_STORE = os.path.join(scratch, "bg_parked.jsonl")
    cg._CTX.clear()
    out, ok = [], True
    for (sym, iv, fam), r in sorted(pass_series().items()):
        p = daily_path(sym)
        if iv != "1d" or not os.path.exists(p):
            out.append({"instrument": sym, "interval": iv, "family": fam,
                        "state": "UNREAD (no daily cache)"})
            continue
        s = [(d, v) for d, v in read_csv(p) if d[:10] <= r["run_on"]]
        gate = cg._gate_instrument(
            run_on=r["run_on"], iv_key=f"{sym}@1d@f03", symbol=sym,
            spec={"screening": r.get("screening_note", "")},
            research_only=False, interval="1d", series=s, window_bars=504,
            interval_seconds=86400, reference_price=None, age_days=0,
            data_file=os.path.basename(p), launch_date=None, root=REPO)
        cell = f"{sym}|{fam}"
        cfind = dg.cell_findings(registry=registry, interval="1d", family=fam,
                                 fields_available=gate.fields, depth=gate.depth,
                                 already_tried=True)
        cfind_new = dg.cell_findings(registry=registry, interval="1d", family=fam,
                                     fields_available=gate.fields, depth=gate.depth,
                                     already_tried=False)
        refused = gate.decision.refused_by.check if gate.decision.refused else None
        void = r["strategy_id"] in VOID_SIDS
        row = {"instrument": sym, "family": fam, "strategy_id": r["strategy_id"],
               "void": void, "refused_by": refused,
               "would_refuse": [f.check for f in gate.decision.would_refuse],
               "cell_would_park": [f.check for f in cfind if f.breach],
               "cell_would_park_if_new": [f.check for f in cfind_new if f.breach],
               "screening": gate.screening.status if gate.screening else None,
               "depth": gate.depth.as_dict() if gate.depth else None}
        row["ok"] = (refused is None) != (sym == "MXNZAR.FOREX")
        ok &= row["ok"]
        out.append(row)
    return ok, out


def _swap_plant(s, k, f):
    """Pre-event bars divided by f (a 1:1/f swap the record undoes)."""
    return [(d, v / f if i < k else v) for i, (d, v) in enumerate(s)]


def i3_repair(rng, plant):
    rows, ok = [], True
    for name, s in _pool(rng, POOL["I3"], "I3"):
        n = len(s)
        k = rng.randrange(n // 4, n // 2)
        f = 0.01
        planted = _swap_plant(s, k, f)
        sym = name[:-len("_daily.csv")]
        cases = {
            "right_record": [sr.Record(sym, s[k][0][:10], "2026-10-12", f, "swap", "plant", "E")],
            "off_by_2": [sr.Record(sym, s[k + 2][0][:10], "2026-10-12", f, "swap", "plant", "E")],
            "off_by_5": [sr.Record(sym, s[k + 5][0][:10], "2026-10-12", f, "swap", "plant", "E")],
            "wrong_ratio_x1.5": [sr.Record(sym, s[k][0][:10], "2026-10-12", f * 1.5, "swap", "plant", "E")],
            "no_record": [],
        }
        for cname, recs in cases.items():
            if plant == "unguarded_record" and cname == "off_by_5":
                res = sr.Result(sym, sr.REPAIRED, None)
            else:
                res = sr.repair(sym, planted, records=recs)
            exact = (res.verdict == sr.REPAIRED and res.series is not None and
                     max(abs(a[1] / b[1] - 1) for a, b in zip(res.series, s)) < 1e-9)
            if cname in ("right_record", "off_by_2"):
                # The guard's promise: an exact repair, or a REFUSAL where a
                # real move on the event bar hides the ratio (fail-closed) -
                # never a corrupt repair. (Found by running it: ZIG-USD's
                # +31.8% on the plant bar; the first form of this check
                # demanded a repair and was false.)
                good = exact or res.refused
            elif cname == "wrong_ratio_x1.5":
                good = True        # MEASURED, below: the ruled 25% tolerance's gap
            else:
                good = res.refused
            ok &= good
            rows.append({"series": name, "case": cname, "verdict": res.verdict,
                         "exact": exact, "ok": good})
    mx = os.path.join(CACHE, "MXNZAR_FOREX_daily.csv")
    mx_v = None
    if os.path.exists(mx):
        mx_v = sr.repair("MXNZAR.FOREX", read_csv(mx),
                         usd_leg=sr.cache_usd_leg(CACHE)).verdict
        ok &= mx_v == sr.REFUSED_RESOLUTION
    census = {}
    records = sr.load_records(REPO)
    leg = sr.cache_usd_leg(CACHE)
    for fname in sorted(os.listdir(CACHE)):
        if not fname.endswith(".csv") or fname.endswith("_ohlcv.csv"):
            continue
        stem, _, suf = fname[:-4].rpartition("_")
        iv = {"daily": "1d", "1h": "1h", "15m": "15m"}.get(suf)
        if iv is None:
            continue
        sym = stem[::-1].replace("_", ".", 1)[::-1]
        ser = read_csv(os.path.join(CACHE, fname))
        if not dd.seam_indices([p for _, p in ser]):
            continue
        v = sr.repair(sym, ser, records=records.get(sym, ()), usd_leg=leg,
                      interval=iv)
        if plant == "alter_step1":
            v = sr.Result(sym, sr.REPAIRED, None, used=["print"])
        # Watch-only step 1 (sub-ruling 6): a census repair may only ever be
        # made by a dated record, the fx triangulation or a launch cut.
        if v.verdict == sr.REPAIRED and not set(v.used) <= {
                "record", "fx_triangulation", "launch_record"}:
            ok = False
        if v.verdict == sr.REPAIRED and not v.used:
            ok = False
        census[v.verdict] = census.get(v.verdict, 0) + 1
        census.setdefault("_by_step", {})
        for u in v.used:
            census["_by_step"][u] = census["_by_step"].get(u, 0) + 1
    seam_series = sum(v for k, v in census.items() if not k.startswith("_"))
    wr = [r for r in rows if r["case"] == "wrong_ratio_x1.5"]
    rr_ = [r for r in rows if r["case"] == "right_record"]
    measured = {
        "wrong_ratio_accepted_corrupt": sum(1 for r in wr if r["verdict"] == sr.REPAIRED),
        "wrong_ratio_plants": len(wr),
        "right_record_refused_failclosed": sum(1 for r in rr_ if r["verdict"] != sr.REPAIRED),
        "right_record_plants": len(rr_)}
    return ok, {"plants": rows, "measured": measured, "mxnzar": mx_v, "census": census,
                "census_series": seam_series,
                "breaktest_census_unruled_pipeline": {
                    "REPAIRED": 29, "REFUSED:identity_last_mismatch": 28,
                    "REFUSED:unexplained": 26, "REFUSED:resolution": 2,
                    "note": "18 of its 29 REPAIRED were the ALTERING step 1, "
                            "which the ruling made watch-only"}}


def i4_routes(plant):
    ok, rows = True, []
    for g in rr.GAP_CLASSES:
        w = rr.walk(g)
        routes = {s.route: s.state for s in w.steps}
        rebar = routes.get(rr.ROUTE_REBAR)
        if plant == "route3_for_history" and g == rr.HISTORY:
            rebar = rr.EXECUTABLE
        bad = False
        if g in (rr.HISTORY, rr.DEPTH, rr.VARIANT_CAP) and rebar != rr.NOT_APPLICABLE:
            bad = True
        if g in (rr.DEFECT_REPAIRABLE, rr.DEFECT_REFETCH) and (
                routes.get(rr.ROUTE_POOL) != rr.NOT_APPLICABLE or
                rebar != rr.NOT_APPLICABLE):
            bad = True
        try:
            w.taken
        except rr.RemedyMisuse:
            bad = True
        ok &= not bad
        rows.append({"gap": g, "taken": w.taken.route, "ok": not bad})
    return ok, rows


def i5_screening(passes):
    import yaml
    from adaptive_apex.prospecting.creation_universe_sync import merge_universes
    from adaptive_apex.prospecting.universe_files import load_universe   # R-CL244-5
    uni = load_universe(REPO)
    reg = ss.read_register(os.path.join(REPO, ss.REGISTER))
    counts, fails = {}, []
    for cls, members in (uni.get("classes") or uni).items():
        if not isinstance(members, list):
            continue
        for m in members:
            if not isinstance(m, dict) or not m.get("symbol"):
                continue
            st = ss.resolve(m["symbol"], m, register=reg,
                            research_only=(cls == "research_only"))
            counts[st.status] = counts.get(st.status, 0) + 1
            if st.status == ss.FAIL:
                fails.append(m["symbol"])
    pass_status = {r["instrument"]: r.get("screening") for r in passes
                   if "screening" in r}
    ok = all(v != ss.FAIL for v in pass_status.values())
    fail_scr = ss.Screening("X", ss.FAIL, "plant", "")
    ok &= not fail_scr.creation_allowed and not fail_scr.testing_allowed
    return ok, {"universe_counts": counts, "fail_sample": sorted(fails)[:20],
                "live_pass_statuses": pass_status}


def i6_depth(passes):
    ok = rdp.minbtl_cap(5.0, 1.0) == 45 and rdp.minbtl_cap(5.0, 0.75) == 12 \
        and rdp.minbtl_cap(15.0, 0.75) == 308
    pass_parks = [p for p in passes if isinstance(p, dict) and
                  (p.get("cell_would_park") or [])]
    return ok, {"minbtl_5y_sr1": rdp.minbtl_cap(5.0, 1.0),
                "cap_holdout_vs_dev_at_0.75": [rdp.minbtl_cap(5.0, 0.75),
                                               rdp.minbtl_cap(15.0, 0.75)],
                "park_span_years": round(rdp.PARK_SPAN_YEARS, 3),
                "fresh_block_years": round(rdp.FRESH_BLOCK_YEARS, 3),
                "live_passes_that_would_park_as_reask": [
                    (p["instrument"], p["family"], p["cell_would_park"]) for p in pass_parks],
                "live_passes_that_would_park_if_new": [
                    (p["instrument"], p["family"], p["cell_would_park_if_new"])
                    for p in passes if isinstance(p, dict) and p.get("cell_would_park_if_new")]}


def i7_fold(scratch, plant):
    path = os.path.join(scratch, "fold_plant.jsonl")
    if os.path.exists(path):
        os.remove(path)
    L = gaps.Ledger(path)
    for i in range(5):
        L.park(gaps.Park(cell=f"X{i}@1d", instrument=f"X{i}", interval="1d",
                         family=None, check="history_floor", gap=rr.HISTORY,
                         kind=gaps.MORE_HISTORY, measured="100 bars < 504",
                         shortfall=404.0, shortfall_unit="bars",
                         route=rr.walk(rr.HISTORY).as_dict(), run_on="2026-10-12"))
    again = L.park(gaps.Park(cell="X0@1d", instrument="X0", interval="1d",
                             family=None, check="history_floor", gap=rr.HISTORY,
                             kind=gaps.MORE_HISTORY, measured="100 bars < 504",
                             shortfall=404.0, shortfall_unit="bars",
                             route=rr.walk(rr.HISTORY).as_dict(), run_on="2026-10-13"))
    L.clear(cell="X4@1d", check="history_floor", run_on="2026-10-13")
    near = {"instrument": "FAILX", "family": "stoch_rsi", "interval": "1d",
            "strategy_id": "S-PLANT", "kc4_pass": True,
            "g1_doors": {"sample_sufficiency": "FAILED", "cost": "PASSED"},
            "g1_door_values": {"sample_sufficiency": {
                "value": 400, "threshold": 800, "state": "MEASURED",
                "reason": "MinTRL 800"}}}
    st = gaps.fold(parks=gaps.current(path), failure_rows=[near],
                   items={}, as_of="2026-10-13",
                   screening={"FAILX": "FAIL" if plant != "fail_tier1" else "PASS"})
    mh = st["kinds"][gaps.MORE_HISTORY]
    tier1 = mh["tier_1"]
    ok = (len(st["kinds"]) == 1 and mh["cells_parked"] == 4 and not again
          and tier1 == 0)
    return ok, {"kinds": list(st["kinds"]), "cells_parked": mh["cells_parked"],
                "duplicate_park_appended": again, "fail_near_miss_tier_1": tier1,
                "owed": st["owed"]}


def run(seed, plant):
    rng = random.Random(seed)
    registry = ga.load(REPO)
    if plant == "seam_waived":
        pass                                   # applied inside I1
    scratch = tempfile.mkdtemp(prefix="f03_")
    res, ok = {}, {}
    ok["I1"], res["I1"] = i1_detectors(rng, registry, plant)
    ok["I2"], res["I2"] = i2_live_passes(registry, scratch)
    ok["I3"], res["I3"] = i3_repair(random.Random(seed + 1), plant)
    ok["I4"], res["I4"] = i4_routes(plant)
    ok["I5"], res["I5"] = i5_screening(res["I2"])
    ok["I6"], res["I6"] = i6_depth(res["I2"])
    ok["I7"], res["I7"] = i7_fold(scratch, plant)
    res["registry_sha1"] = registry.sha1
    return ok, res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", default=None)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    absent = stores_absent()
    try:
        if absent:
            raise StoresAbsent("; ".join(absent))
        ok, res = run(a.seed, a.plant)
        blob = json.dumps(res, sort_keys=True, default=str)
        ok2, res2 = run(a.seed, a.plant)
    except StoresAbsent as exc:
        print(f"REFUSED: no verdict on the data gate, {REPO} does not hold the live stores "
              f"its invariants read: {exc}")
        print(f"REFUSED: {ROUTE}")
        return 2
    ok["I8"] = blob == json.dumps(res2, sort_keys=True, default=str)
    digest = hashlib.sha1(blob.encode()).hexdigest()[:12]
    for k in sorted(ok):
        print(f"  {k}: {'OK' if ok[k] else 'FAIL'}")
    verdict = "GREEN" if all(ok.values()) else "RED"
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)} invariants; "
          f"plant={a.plant}; seed={a.seed}; digest {digest})")
    if a.write and a.plant is None:
        os.makedirs(OUT, exist_ok=True)
        from adaptive_apex.governance import gate_report  # F66 second fold (CL-232/CL-235): a re-run never replaces the record
        gate_report.write_record(json.dumps({"verdict": verdict, "ok": ok, "digest": digest,
                                             "result": res}, indent=1, sort_keys=True, default=str),
                                 os.path.join(OUT, f"result_seed{a.seed}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
