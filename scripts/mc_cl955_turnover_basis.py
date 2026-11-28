"""MC gate for R-CL955's four steps (F260-TURNOVER-TABLE-STALE, CL-955; session A5): does S1 survive?

Pre-registered in research/R-CL955-turnover-table-four-steps.md section 4 (commit e98f37b2) before this script
existed. Read-only: positions and run starts only, no return is scored, no cost is read, nothing but the record
is written.

E1  is halving a Phase-1 run-start figure CONSERVATIVE beyond the two baskets? 200 cached daily series per seed
    (>= 1,000 bars after WARMUP), the six run-start families' GRID candidates; per admitted (family, series)
    pair (>= 10 completed trips): run starts per bar (Phase 1's count, `phase1_measurements.turnover_table`'s
    `abs(v) > 1e-12` on `rs.dated_single`) against flips per bar (positions through `rs.SINGLE`).
    C1 share with run starts > flips <= 5% per family and pooled; C2 no pair with ratio > 1.25.
    Plant: 30% of a real series' bars repeated at the previous close must give run starts > flips somewhere.
E2  a VERIFYING TRACE over the rule's AST, its transitive module helpers and the GRID candidate (TF), against
    the rule alone (TR) and the raw source (TS), on mutations (a) rule literal, (b) helper literal, (c)
    candidate value, (d) formatting only, (e) local rename; flips measured on SPY.US and AAPL.US.
    T1 TF misses 0 of the (a)-(c) mutations that move flips; T2 TF alarms 0 on (d); T3 reported (e).
    Plants: TR misses >= 1 flip-moving (b); TS alarms >= 1 on (d).
E3  the untracked data leg: the 16 families measured on the six names on 2026-09-01, flips per bar pooled over
    the six names to 2025-11-20 against the whole series. D1 |whole/cut - 1| <= 5% in every family; D2 the
    max/min over non-overlapping 3-year windows, reported. Plant: the last year re-drawn with returns x3 must
    move some family > 5%. A causal rule's positions to a date do not depend on later bars, so the cut is the
    whole run restricted to dates <= the cut.

Exit 0 every criterion met and every plant fired; 1 a criterion failed (a finding: the note says how the
recommendation changes); 2 a plant did not fire (the run is void).
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures as cf
import hashlib
import inspect
import json
import os
import random
import sys
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                              # noqa: E402
from adaptive_apex.research.held_book import load_adjusted_series    # noqa: E402
from adaptive_apex.research.stepping_view import StepView           # noqa: E402

R24 = {
    "red": [
        "E1: 30% of a real series' bars repeated at the previous close gives run starts > flips for >= 1 of the six "
        "families; E2: the rule-only trace TR misses >= 1 helper mutation that moves flips, and the raw-source trace "
        "TS alarms on >= 1 formatting-only edit; E3: a series whose last year is re-drawn with returns x3 moves >= 1 "
        "family's flips per bar by > 5%.",
    ],
    "green": [
        "E1: the same real series unmodified is measured with run starts and flips counted apart; E2: TF on an "
        "unmutated rule hashes identically twice; E3: the six names' whole and cut series through the same counter.",
    ],
    "same_path": (
        "Every position comes from run_specifications.SINGLE through StepView, every run start from "
        "run_specifications.dated_single counted as phase1_measurements.turnover_table counts it, every series from "
        "held_book.load_adjusted_series on the live cache; a mutated rule is exec'd into a COPY of the module "
        "namespace, never patched in place."),
    "seeds": {
        "fixed": [20261120, 20261121, 20261122, 20261123, 20261124],
        "fresh": "E1: one per run, drawn from the OS and printed; or --seed",
    },
}

CACHE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache")
RUN_START_FAMILIES = ("breakout", "ma_cross", "rsi_reversion", "seasonality", "stretch_reversion", "ts_momentum")
SIX = ("AMD.US", "AAPL.US", "MSFT.US", "XOM.US", "BTC-USD.CC", "ETH-USD.CC")
PROBES = ("SPY.US", "AAPL.US")
N_SERIES, MIN_BARS, MIN_TRIPS = 200, 1000, 10
C1_SHARE, C2_RATIO, D1_MOVE = 0.05, 1.25, 0.05
E3_CUT = "2025-11-20"
STALE_SHARE = 0.30
E1_FIXED_SEED = 20261120
E2_SEEDS = (20261120, 20261121, 20261122, 20261123, 20261124)
STEP1 = REPO / "artifacts" / "cl955_turnover" / "step1_run1.json"


# ---------------------------------------------------------------- counting (the shipped path)

def positions(fn, series, cand) -> list:
    pos, out = 0, []
    for i in range(rs.WARMUP, len(series)):
        pos = fn(StepView(series, i), i, cand, pos)
        out.append(pos)
    return out


def flips_of(pos_seq) -> int:
    prev, n = 0, 0
    for p in pos_seq:
        n += p != prev
        prev = p
    return n


def run_starts(series, family, cand) -> tuple:
    """Phase 1's count on the shipped `dated_single`: (run starts, bars)."""
    d = rs.dated_single({"X": series}, "X", family, cand, 0.0)
    values = list(d.values())
    active = [abs(v) > 1e-12 for v in values]
    return sum(1 for i, a in enumerate(active) if a and not (i and active[i - 1])), len(values)


def e1_pair(series, family) -> dict:
    cand = rs.GRIDS[family][1]
    fl = flips_of(positions(rs.SINGLE[family], series, cand))
    n_fl = len(series) - rs.WARMUP
    rst, n_rs = run_starts(series, family, cand)
    return {"flips": fl, "bars_flips": n_fl, "run_starts": rst, "bars_runs": n_rs,
            "flips_per_bar": fl / n_fl if n_fl else None, "run_starts_per_bar": rst / n_rs if n_rs else None}


def _e1_worker(args):
    name, series = args
    out = {}
    for f in RUN_START_FAMILIES:
        try:
            out[f] = e1_pair(series, f)
        except Exception as exc:                                       # noqa: BLE001
            out[f] = {"error": repr(exc)[:200]}
    return name, out


def eligible_draw(seed: int, n: int) -> list:
    """Daily stems in seeded order, loaded until `n` have >= MIN_BARS after WARMUP."""
    stems = sorted(p.name[:-len("_daily.csv")] for p in CACHE.glob("*_daily.csv"))
    random.Random(seed).shuffle(stems)
    got, skipped = [], 0
    for stem in stems:
        name = stem.replace("_", ".")
        rows = load_adjusted_series(name, CACHE)
        if len(rows) - rs.WARMUP >= MIN_BARS:
            got.append((name, rows))
            if len(got) == n:
                break
        else:
            skipped += 1
    return got, skipped


def stale_copy(series, seed: int) -> list:
    rng = random.Random(seed)
    out = [series[0]]
    for d, px in series[1:]:
        out.append((d, out[-1][1] if rng.random() < STALE_SHARE else px))
    return out


def e1_score(results: dict) -> dict:
    fam = {}
    pooled_bad = pooled_n = 0
    worst = (0.0, None)
    for f in RUN_START_FAMILIES:
        bad = n = 0
        for name, per in results.items():
            r = per.get(f, {})
            if "error" in r or not r.get("flips_per_bar") or r["flips"] / 2 < MIN_TRIPS:
                continue
            n += 1
            ratio = r["run_starts_per_bar"] / r["flips_per_bar"]
            bad += ratio > 1.0
            if ratio > worst[0]:
                worst = (ratio, f"{f}/{name}")
        fam[f] = {"admitted": n, "run_starts_gt_flips": bad, "share": bad / n if n else None}
        pooled_bad, pooled_n = pooled_bad + bad, pooled_n + n
    share = pooled_bad / pooled_n if pooled_n else None
    c1 = pooled_n > 0 and share <= C1_SHARE and all(v["share"] is not None and v["share"] <= C1_SHARE
                                                    for v in fam.values())
    return {"families": fam, "pooled": {"admitted": pooled_n, "run_starts_gt_flips": pooled_bad, "share": share},
            "worst_ratio": worst[0], "worst_pair": worst[1], "C1": c1, "C2": worst[0] <= C2_RATIO}


def run_e1(seed: int, workers: int) -> dict:
    drawn, skipped = eligible_draw(seed, N_SERIES)
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        results = dict(ex.map(_e1_worker, drawn))
    score = e1_score(results)
    plant_src = drawn[0]
    plant = _e1_worker((plant_src[0] + "+stale30", stale_copy(plant_src[1], seed)))[1]
    twin = results[plant_src[0]]
    fired = [f for f, r in plant.items() if "error" not in r and r["run_starts_per_bar"] > r["flips_per_bar"]]
    return {"seed": seed, "drawn": len(drawn), "skipped_short": skipped, "score": score,
            "plant": {"series": plant_src[0], "fired_families": fired, "fired": bool(fired), "rows": plant},
            "twin": {"series": plant_src[0], "rows": twin},
            "pairs": results}


# ---------------------------------------------------------------- E2: traces and mutations

def _src(fn) -> str:
    return textwrap.dedent(inspect.getsource(fn))


def home(rule_name: str):
    """The module a rule is DEFINED in: six `TURNOVER` rules live in `adaptive_apex.research.rule_library`, not
    in `run_specifications` (the re-run of 2026-11-20 died at E2 on `r_abnormal_day_momentum`); its helpers and
    its globals are that module's."""
    for fn in rs.SINGLE.values():
        if fn.__name__ == rule_name:
            return sys.modules[fn.__module__]
    return rs


def _module_helpers(tree, mod) -> list:
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            obj = getattr(mod, node.id, None)
            if inspect.isfunction(obj) and obj.__module__ == mod.__name__ and node.id not in names:
                names.append(node.id)
    return names


def helper_closure(rule_name: str, sources: dict) -> list:
    """Transitive module helpers of the rule, read from the (possibly mutated) sources."""
    mod = home(rule_name)
    seen, todo = [], [rule_name]
    while todo:
        cur = todo.pop()
        for h in _module_helpers(ast.parse(sources.get(cur) or _src(getattr(mod, cur))), mod):
            if h != rule_name and h not in seen:
                seen.append(h)
                todo.append(h)
    return sorted(seen)


def trace(kind: str, rule_name: str, sources: dict, cand) -> str:
    mod = home(rule_name)

    def text(n):
        return sources.get(n) or _src(getattr(mod, n))
    members = [rule_name] + ([] if kind == "TR" else helper_closure(rule_name, sources))
    if kind == "TS":
        parts = [text(n) for n in members]
    else:
        parts = [ast.dump(ast.parse(text(n))) for n in members]
    return hashlib.sha256(("\x00".join(parts) + "\x00" + repr(sorted(cand.items()))).encode()).hexdigest()


def _numeric_sites(tree):
    return [n for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and type(n.value) in (int, float)]


def _bump(v):
    return v + 1 if type(v) is int else v * 1.1


def mutate_literal(src: str, rng) -> str | None:
    tree = ast.parse(src)
    sites = _numeric_sites(tree)
    if not sites:
        return None
    node = rng.choice(sites)
    node.value = _bump(node.value)
    return ast.unparse(tree)


def mutate_format(src: str) -> str:
    lines = src.splitlines()
    return "\n".join([lines[0], "    # CL-955 E2 formatting-only mutation", ""] + lines[1:]) + "\n\n"


def mutate_rename(src: str, rng) -> str | None:
    tree = ast.parse(src)
    fn = tree.body[0]
    args = {a.arg for a in fn.args.args}
    stores = sorted({n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
                    - args)
    if not stores:
        return None
    old = rng.choice(stores)
    for n in ast.walk(fn):
        if isinstance(n, ast.Name) and n.id == old:
            n.id = old + "_cl955"
    return ast.unparse(tree)


def build_rule(rule_name: str, sources: dict):
    """Exec the rule (and any mutated helper) into a COPY of its own module's namespace."""
    mod = home(rule_name)
    ns = dict(vars(mod))
    for name, src in sources.items():
        if name != rule_name:
            exec(compile(src, f"<cl955:{name}>", "exec"), ns)          # noqa: S102
    exec(compile(sources.get(rule_name) or _src(getattr(mod, rule_name)), f"<cl955:{rule_name}>", "exec"), ns)
    return ns[rule_name]


def probe_flips(fn, cand, probes) -> tuple:
    out = []
    for name, series in probes:
        try:
            out.append(flips_of(positions(fn, series, cand)))
        except Exception as exc:                                       # noqa: BLE001
            out.append("error:" + type(exc).__name__)
    return tuple(out)


def _e2_worker(args):
    family, seed, probes = args
    rng = random.Random(f"{seed}:{family}")
    fn0 = rs.SINGLE[family]
    rule = fn0.__name__
    cand0 = dict(rs.GRIDS[family][1])
    base_sources = {}
    base = {k: trace(k, rule, base_sources, cand0) for k in ("TF", "TR", "TS")}
    twin_ok = trace("TF", rule, {}, cand0) == base["TF"]
    flips0 = probe_flips(fn0, cand0, probes)
    rows = []
    helpers = helper_closure(rule, {})

    def record(kind, sources, cand, note=""):
        try:
            fn = build_rule(rule, sources) if sources else fn0
            fl = probe_flips(fn, cand, probes)
        except Exception as exc:                                       # noqa: BLE001
            fl = ("build-error:" + type(exc).__name__,)
        rows.append({"family": family, "seed": seed, "kind": kind, "note": note,
                     "moved": fl != flips0,
                     **{t: trace(t, rule, sources, cand) != base[t] for t in ("TF", "TR", "TS")}})

    src = _src(fn0)
    m = mutate_literal(src, rng)
    if m:
        record("a", {rule: m}, cand0)
    if helpers:
        h = rng.choice(helpers)
        mh = mutate_literal(_src(getattr(home(rule), h)), rng)
        if mh:
            record("b", {h: mh}, cand0, note=h)
    nums = sorted(k for k, v in cand0.items() if type(v) in (int, float))
    if nums:
        k = rng.choice(nums)
        record("c", {}, {**cand0, k: _bump(cand0[k])}, note=k)
    record("d", {rule: mutate_format(src)}, cand0)
    r = mutate_rename(src, rng)
    if r:
        record("e", {rule: r}, cand0)
    return family, seed, twin_ok, rows


def run_e2(workers: int) -> dict:
    probes = [(p, load_adjusted_series(p, CACHE)) for p in PROBES]
    missing = [p for p, s in probes if len(s) <= rs.WARMUP]
    if missing:
        return {"unmeasured": f"probe series absent or short: {missing}"}
    import scripts.loop_background as lb
    jobs = [(f, s, probes) for s in E2_SEEDS for f in sorted(lb.TURNOVER)]
    rows, twins = [], []
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        for family, seed, twin_ok, rr in ex.map(_e2_worker, jobs):
            rows += rr
            twins.append(twin_ok)
    abc = [r for r in rows if r["kind"] in "abc" and r["moved"]]
    t1_missed = [r for r in abc if not r["TF"]]
    d = [r for r in rows if r["kind"] == "d"]
    e = [r for r in rows if r["kind"] == "e"]
    b_moved = [r for r in rows if r["kind"] == "b" and r["moved"]]
    return {
        "mutations": len(rows), "by_kind": {k: sum(r["kind"] == k for r in rows) for k in "abcde"},
        "T1": {"flip_moving_abc": len(abc), "TF_missed": len(t1_missed), "met": len(abc) > 0 and not t1_missed},
        "T2": {"d": len(d), "TF_alarms": sum(r["TF"] for r in d), "met": bool(d) and not any(r["TF"] for r in d)},
        "T3": {"e": len(e), "TF_alarms": sum(r["TF"] for r in e),
               "e_moved_flips": sum(r["moved"] for r in e)},
        "T3b_abc_TF_alarm_without_move": sum(1 for r in rows if r["kind"] in "abc" and r["TF"] and not r["moved"]),
        "plant_TR_misses_b": {"b_moved": len(b_moved), "TR_missed": sum(not r["TR"] for r in b_moved),
                              "fired": any(not r["TR"] for r in b_moved)},
        "plant_TS_alarms_d": {"TS_alarms": sum(r["TS"] for r in d), "fired": any(r["TS"] for r in d)},
        "twin_TF_stable": all(twins),
        "rows": rows,
    }


# ---------------------------------------------------------------- E3: the data leg

def _flips_by_date(series, family):
    cand = rs.GRIDS[family][1]
    pos = positions(rs.SINGLE[family], series, cand)
    dates = [d for d, _ in series[rs.WARMUP:]]
    prev, out = 0, []
    for d, p in zip(dates, pos):
        out.append((d, int(p != prev)))
        prev = p
    return out


def _e3_worker(args):
    family, named = args
    per = {}
    for name, series in named:
        try:
            per[name] = _flips_by_date(series, family)
        except Exception as exc:                                       # noqa: BLE001
            per[name] = "error:" + repr(exc)[:120]
    return family, per


def _rate(per, lo=None, hi=None):
    fl = n = 0
    for v in per.values():
        if isinstance(v, str):
            continue
        for d, x in v:
            if (lo is None or d >= lo) and (hi is None or d <= hi):
                fl, n = fl + x, n + 1
    return fl / n if n else None


def _windows(per):
    dates = sorted({d for v in per.values() if not isinstance(v, str) for d, _ in v})
    if not dates:
        return []
    y0, y1 = int(dates[0][:4]), int(dates[-1][:4])
    out = []
    for y in range(y0, y1 - 2, 3):
        r = _rate(per, f"{y}-01-01", f"{y + 2}-12-31")
        if r is not None:
            out.append((y, r))
    return out


def shifted_last_year(series):
    out = [r for r in series if r[0] <= E3_CUT]
    for i in range(len(out), len(series)):
        prev_raw, raw = series[i - 1][1], series[i][1]
        out.append((series[i][0], out[-1][1] * (1 + 3 * (raw / prev_raw - 1))))
    return out


def run_e3(workers: int) -> dict:
    fams = sorted(json.loads(STEP1.read_text(encoding="utf-8"))["families"])
    named = [(n, load_adjusted_series(n, CACHE)) for n in SIX]
    plant_named = [(n + "+x3", shifted_last_year(s)) for n, s in named]
    jobs = [(f, named) for f in fams] + [(f + "|plant", plant_named) for f in fams]
    out, plant = {}, {}
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:      # map keeps the order of `jobs`
        res = list(ex.map(_e3_worker, [(f.split("|")[0], nm) for f, nm in jobs]))
    for (key, _), (family, per) in zip(jobs, res):
        cut, whole = _rate(per, hi=E3_CUT), _rate(per)
        move = (whole / cut - 1) if cut else None
        row = {"cut": cut, "whole": whole, "move": move}
        if key.endswith("|plant"):
            plant[family] = row
        else:
            w = _windows(per)
            rates = [r for _, r in w if r]
            row["windows_3y"] = w
            row["D2_max_over_min"] = (max(rates) / min(rates)) if rates and min(rates) > 0 else None
            out[family] = row
    d1 = all(r["move"] is not None and abs(r["move"]) <= D1_MOVE for r in out.values())
    fired = [f for f, r in plant.items() if r["move"] is not None and abs(r["move"]) > D1_MOVE]
    return {"families": out, "D1": d1, "plant": {"fired_families": fired, "fired": bool(fired), "rows": plant}}


# ---------------------------------------------------------------- main

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, help="E1's fresh seed (default: drawn from the OS)")
    # Windows' ProcessPoolExecutor refuses more than 61 workers (the first run, seed 1335735614, died on it at E1
    # before any pair was scored); 16 is chosen a priori, a worker count changes no result
    ap.add_argument("--workers", type=int, default=min(16, max(1, (os.cpu_count() or 2) - 2)))
    ap.add_argument("--write", action="store_true", help="write the record through gate_report.write_record")
    ap.add_argument("--artifact", default="artifacts/mc_cl955_turnover_basis.json")
    a = ap.parse_args(argv)
    fresh = a.seed if a.seed is not None else random.SystemRandom().randrange(1, 2**31)
    print(f"E1 fixed seed {E1_FIXED_SEED}, fresh seed {fresh}", flush=True)

    rec = {"prereg": "e98f37b2", "gate": "scripts/mc_cl955_turnover_basis.py", "R24": R24}
    rec["E1"] = {"fixed": run_e1(E1_FIXED_SEED, a.workers)}
    print("E1 fixed done", json.dumps(rec["E1"]["fixed"]["score"])[:400], flush=True)
    rec["E1"]["fresh"] = run_e1(fresh, a.workers)
    print("E1 fresh done", json.dumps(rec["E1"]["fresh"]["score"])[:400], flush=True)
    rec["E2"] = run_e2(a.workers)
    print("E2 done", {k: v for k, v in rec["E2"].items() if k != "rows"}, flush=True)
    rec["E3"] = run_e3(a.workers)
    print("E3 done D1", rec["E3"]["D1"], "plant", rec["E3"]["plant"]["fired_families"], flush=True)

    e1 = [rec["E1"][k] for k in ("fixed", "fresh")]
    e2 = rec["E2"]
    plants = [all(x["plant"]["fired"] for x in e1),
              "unmeasured" not in e2 and e2["plant_TR_misses_b"]["fired"] and e2["plant_TS_alarms_d"]["fired"]
              and e2["twin_TF_stable"],
              rec["E3"]["plant"]["fired"]]
    criteria = {"C1": all(x["score"]["C1"] for x in e1), "C2": all(x["score"]["C2"] for x in e1),
                "T1": "unmeasured" not in e2 and e2["T1"]["met"], "T2": "unmeasured" not in e2 and e2["T2"]["met"],
                "D1": rec["E3"]["D1"]}
    rec["plants_fired"] = plants
    rec["criteria"] = criteria
    verdict = "VOID" if not all(plants) else ("GREEN" if all(criteria.values()) else "RED")
    rec["verdict"] = verdict
    print("VERDICT", verdict, criteria, "plants", plants, flush=True)
    text = json.dumps(rec, indent=1, sort_keys=True, default=str)
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        print("record", write_record(text + "\n", a.artifact))
    return 2 if verdict == "VOID" else (0 if verdict == "GREEN" else 1)


if __name__ == "__main__":
    raise SystemExit(main())
