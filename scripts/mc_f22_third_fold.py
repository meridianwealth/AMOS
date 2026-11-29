"""F22 `HARNESS-HYGIENE` third fold — the gate (CL-233, CL-234, CL-236, CL-244).

Four mechanisms, each checked on the path it guards, each with plants that
MUST read RED and a healthy twin that must stay GREEN:

  F  FENCE   (CL-233) the counterfactual worker judges each cell inside the
             write fence: a judge that writes outside its scratch is refused
             and its verdict withheld; one writing only scratch, or reading
             the live cache through its pair lock, keeps its verdict.
             Plant `unfenced`: the arm is a no-op (HEAD's worker).
  Z  FREEZE  (CL-234) a store that changes between two reads inside one
             freeze reads its first state, for seven read styles; the real
             `build_l` leaves the tripwire empty.
             Plant `three-names`: HEAD's freeze, loaded from git.
  V  VOID    (CL-236) over seeded synthetic lineage ledgers the void rule
             selects the planted harness rows exactly (precision and recall
             1.0), sparing the real loop's own rows on the harness's day and a
             real loop launched on a stale date; a tampered void is not
             applied. Plants `general-rule` (per-task monotonicity, any tick)
             and `tick-only` (every row of the task at the harness's tick).
  D  DEPLOY  (CL-244) a Monte Carlo of editing sessions over the creation
             loop's closure, 7 days a world in 5-minute `ensure` ticks: the
             gated policy never REPLACES a running loop with uncommitted code,
             never replaces it with committed code the preflight can see is
             broken, and in every world crashes no more, is dead no longer
             and does no less productive work than the disk-fingerprint
             policy. Plants `disk-fingerprint` (HEAD's policy) and
             `no-preflight`.

PROVENANCE (R1) of the simulation's inputs:
  * the lead time from a run's start to its first judge — DERIVED FROM DATA,
    the creation loop's own `data/loop_state/bg_events.jsonl` (7 runs that
    reached a judge, 2026-10-13..16: 6.6, 6.8, 11.0, 20.3, 350.1, 543.0,
    579.9 minutes);
  * the share of saves inside an edit session per tick, 0.53 — DERIVED FROM
    DATA, the share of creation `run_start` gaps of 6 minutes or less (24 of
    45) over the same record;
  * session counts (1-6 a day), session length (log-normal, median 2 h,
    sigma 1.0), the chance a save leaves a broken intermediate (2-15%), the
    chance a commit is broken (1%), the share of broken code the preflight
    can see (one half) and the transient crash rate (0.5 a day, Gray 1985's
    Heisenbug) — CHOSEN A PRIORI, each swept or drawn per world so no single
    value carries the verdict.

Determinism: seeded worlds only (`random.Random(seed)`), no clock; the fresh
seed is the run day's digits. Run twice and the numbers must not move.

    py -3.14 scripts/mc_f22_third_fold.py [--plant NAME] [--all-plants] [--twice]
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import pathlib
import random
import subprocess
import sys
import tempfile
import types

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.governance import gate_report  # noqa: E402

ARTIFACT = os.path.join("artifacts", "mc_f22_third_fold_2026-10-16", "result.json")
RUN_DAY = "2026-10-16"

R24 = {
    "red": ["--plant unfenced: the counterfactual worker's arm is a no-op (HEAD); F reads RED",
            "--plant three-names: HEAD's store freeze loaded from git; Z reads RED",
            "--plant general-rule: the void selects by per-task monotonicity on any tick; V reads RED",
            "--plant tick-only: the void selects every row of the task at the harness tick; V reads RED",
            "--plant disk-fingerprint: a running loop is replaced on any on-disk change (HEAD); D reads RED",
            "--plant no-preflight: committed broken code replaces a running loop; D reads RED"],
    "green": ["F: a judge writing only its scratch, and one reading the cache through its pair lock, keep their verdicts",
              "Z: unchanged stores read identically inside the freeze and the tripwire stays empty",
              "V: the real loop's own rows on the harness day and a stale-dated real loop are never selected",
              "D: the gated policy over the same seeded worlds"],
    "same_path": "each plant swaps one component on the path its invariant reads; the twin runs the same path healthy",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's digits (20261016)"},
}

PLANTS = ("unfenced", "three-names", "general-rule", "tick-only",
          "disk-fingerprint", "no-preflight")

LEADS_MIN = (6.6, 6.8, 11.0, 20.3, 350.1, 543.0, 579.9)
SAVE_SHARE = 0.53
TICK_MIN = 5


def _append(path, text):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(text)


# ----------------------------------------------------------------- F (CL-233)

def check_fence(plant):
    import counterfactual_cost_rejudge as cf
    from adaptive_apex.governance.locked_append import pair_lock
    from adaptive_apex.research import write_fence
    out = {}
    real_arm = write_fence.arm
    if plant == "unfenced":
        write_fence.arm = lambda roots, coordination=False: None
    saved_roots, saved_w, saved_j = cf._fence_roots, cf._W, cf._one_cell_judged

    class _PW:
        def isolation_proof(self, *a):
            return {"proven": True}

        def write_proof(self, d, p):
            _append(os.path.join(d, "isolation_gate.json"), "{}")
    try:
        with tempfile.TemporaryDirectory() as td:
            scratch, live = os.path.join(td, "scratch"), os.path.join(td, "live")
            os.makedirs(os.path.join(live, "cache")); os.makedirs(scratch)
            _append(os.path.join(live, "cache", "x.csv"), "d,c\n")
            cf._fence_roots = lambda s: [scratch]
            cf._W = {"proven": True, "scratch_dir": scratch, "pw": _PW(), "lb": None,
                     "data_root": live, "live_pool": ""}
            leak = os.path.join(live, "lineage.jsonl")

            def judged_leak(cell):
                try:
                    _append(leak, "{}\n")
                except PermissionError:
                    pass
                return "final_pass", {"cell": list(cell)}

            def judged_scratch(cell):
                _append(os.path.join(scratch, "scratch_pool_1.jsonl"), "{}\n")
                return "judged_fail", {"cell": list(cell)}

            def judged_lock(cell):
                with pair_lock(os.path.join(live, "cache", "x.csv")):
                    open(os.path.join(live, "cache", "x.csv"), encoding="utf-8").read()
                return "judged_fail", {"cell": list(cell)}
            cell = ("BTC-USD.CC", "macd", "1d")
            cf._one_cell_judged = judged_leak
            cat_leak, _ = cf._one_cell(cell)
            leaked = os.path.exists(leak)
            cf._one_cell_judged = judged_scratch
            cat_scratch, _ = cf._one_cell(cell)
            cf._one_cell_judged = judged_lock
            cat_lock, _ = cf._one_cell(cell)
        out = {"leak_category": cat_leak, "leak_written": leaked,
               "scratch_category": cat_scratch, "lock_category": cat_lock}
        out["holds"] = (cat_leak == cf.NOT_HERMETIC and not leaked
                        and cat_scratch == "judged_fail" and cat_lock == "judged_fail")
    finally:
        write_fence.arm = real_arm
        if write_fence.armed():
            write_fence.disarm()
        cf._fence_roots, cf._W, cf._one_cell_judged = saved_roots, saved_w, saved_j
    return out


# ----------------------------------------------------------------- Z (CL-234)

def _freeze_module(plant):
    if plant != "three-names":
        import tests.frozen_stores as fs
        return fs
    src = subprocess.run(["git", "-C", str(REPO), "show", "3bfe6dc:tests/frozen_stores.py"],
                         capture_output=True, text=True, check=True).stdout
    mod = types.ModuleType("frozen_stores_head")
    mod.__file__ = str(REPO / "tests" / "frozen_stores.py")
    exec(compile(src, "frozen_stores_head.py", "exec"), mod.__dict__)
    return mod


def check_freeze(plant, with_emitter=True):
    fs = _freeze_module(plant)
    reads = {
        "builtins.open": lambda f: open(f, encoding="utf-8").read(),
        "Path.read_text": lambda f: f.read_text(encoding="utf-8"),
        "Path.open": lambda f: f.open(encoding="utf-8").read(),
        "Path.read_bytes": lambda f: f.read_bytes(),
        "Path.stat": lambda f: f.stat().st_size,
        "os.path.exists(new)": None,
        "os.listdir": None,
    }
    leaked = []
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td) / "data"
        root.mkdir()
        saved = fs.DATA
        fs.DATA = str(root) + os.sep
        try:
            for i, (name, read) in enumerate(reads.items()):
                f = root / f"s{i}.jsonl"
                _append(f, "one\n")
                with fs.frozen_stores():
                    if name == "os.path.exists(new)":
                        new = root / "late.json"
                        a = os.path.exists(new)
                        _append(new, "{}")
                        b = os.path.exists(new)
                    elif name == "os.listdir":
                        a = sorted(os.listdir(root))
                        _append(root / "later.jsonl", "x\n")
                        b = sorted(os.listdir(root))
                    else:
                        a = read(f)
                        _append(f, "two\n")
                        b = read(f)
                if a != b:
                    leaked.append(name)
        finally:
            fs.DATA = saved
    out = {"styles": len(reads), "read_through": leaked}
    bypassed = None
    if with_emitter and plant != "three-names":
        from adaptive_apex.reporting import l_emitter
        with fs.frozen_stores() as fz:
            l_emitter.build_l(now=1.7893e9)
        bypassed = len(fz.bypassed)
    out["emitter_bypasses"] = bypassed
    out["holds"] = not leaked and bypassed in (0, None)
    return out


# ----------------------------------------------------------------- V (CL-236)

def _void_tool():
    spec = importlib.util.spec_from_file_location(
        "f22_void_cl236", REPO / "tools" / "fold_pending" / "F22_void_cl236_lineage_rows.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _world(rng):
    """A lineage ledger as the estate writes one: the creation loop 0-2
    cycles a day (10 rows each) on its run day, the tester most days, one
    real creation cycle ON the harness's pinned day, a tester episode
    launched on a stale literal date, and harness bursts at the pinned tick
    written days later. Returns rows and the set of planted line numbers."""
    T = 20260930
    days = [20260920 + d for d in range(11)] + [20261001 + d for d in range(15)]   # 09-20..09-30, 10-01..10-15
    rows, planted = [], set()
    stale_from = rng.randrange(3, 8)
    for i, d in enumerate(days):
        if d == T:
            rows += [{"task": "creation.loop", "tick": T}] * 10
        else:
            rows += [{"task": "creation.loop", "tick": d}] * (10 * rng.randrange(0, 3))
        tester_tick = 20260903 if stale_from <= i < stale_from + 2 else d
        rows += [{"task": "tester.loop", "tick": tester_tick}] * rng.randrange(5, 30)
        if d > T + 6 and rng.random() < 0.6:
            for _ in range(rng.randrange(1, 4)):
                start = len(rows) + 1
                rows += [{"task": "creation.loop", "tick": T}] * 10
                planted.update(range(start, start + 10))
    return rows, planted


def _select_general(rows):
    mx, out = {}, []
    for n, r in enumerate(rows, 1):
        if r["tick"] < mx.get(r["task"], 0):
            out.append(n)
        mx[r["task"]] = max(mx.get(r["task"], 0), r["tick"])
    return out


def _select_tick_only(rows):
    return [n for n, r in enumerate(rows, 1)
            if r["task"] == "creation.loop" and r["tick"] == 20260930]


def check_void(plant, seeds):
    tool = _void_tool()
    sel = {"general-rule": _select_general, "tick-only": _select_tick_only}.get(plant, tool.select)
    worst = {"precision": 1.0, "recall_identifiable": 1.0}
    unidentifiable = planted_total = 0
    for seed in seeds:
        for w in range(40):
            rows, planted = _world(random.Random(seed * 1000 + w))
            # A planted row is IDENTIFIABLE once the real loop has written a
            # later tick before it; earlier ones are indistinguishable from
            # the loop's own rows on that day (the row's own words), counted.
            mx, ident = 0, set()
            for n, r in enumerate(rows, 1):
                if r["task"] != "creation.loop":
                    continue
                if n in planted and mx > 20260930:
                    ident.add(n)
                if n not in planted:
                    mx = max(mx, r["tick"])
            unidentifiable += len(planted - ident)
            planted_total += len(planted)
            got = set(sel(rows))
            prec = len(got & planted) / len(got) if got else 1.0
            rec = len(got & ident) / len(ident) if ident else 1.0
            worst["precision"] = min(worst["precision"], prec)
            worst["recall_identifiable"] = min(worst["recall_identifiable"], rec)
    from adaptive_apex.health.graphs import LineageRecorder
    with tempfile.TemporaryDirectory() as td:
        rec = LineageRecorder(root=td)
        for t in (1, 9, 9, 2):
            _append(rec.path, json.dumps({"tick": t, "task": "a", "action": "write",
                                          "fact_type": "f"}) + "\n")
        rec.void([2, 3], rule="r", reason="planted", voided_on=RUN_DAY)
        applied = [e.tick for e in rec.events()] == [1, 2]
        raw = open(rec.path, encoding="utf-8").read().splitlines()
        raw[1] = raw[1].replace('"tick": 9', '"tick": 8')
        with tempfile.TemporaryDirectory() as td2:
            rec2 = LineageRecorder(root=td2)
            _append(rec2.path, "\n".join(raw) + "\n")
            tamper_refused = (len(rec2.events()) == 4 and len(rec2.void_problems) == 1)
    out = {**worst, "worlds": 40 * len(seeds), "planted_rows": planted_total,
           "planted_unidentifiable": unidentifiable, "void_applied": applied,
           "tampered_void_refused": tamper_refused}
    out["holds"] = (worst["precision"] == 1.0 and worst["recall_identifiable"] == 1.0
                    and applied and tamper_refused)
    return out


def check_void_live():
    """The live ledger, read only: the rule's selection and the graph."""
    tool = _void_tool()
    from adaptive_apex.health.graphs import LineageEvent, LineageRecorder, MeasuredDependencyGraph
    rec = LineageRecorder(root=str(REPO / "data" / "health"))
    rows = []
    for line in rec._raw_lines():
        try:
            r = json.loads(line)
        except ValueError:
            r = None
        rows.append(r if isinstance(r, dict) and "task" in r else None)
    picked = set(tool.select(rows))
    keys = ("tick", "task", "action", "fact_type")
    all_ev = [LineageEvent(*(r[k] for k in keys)) for r in rows if r]
    kept = [LineageEvent(*(r[k] for k in keys)) for n, r in enumerate(rows, 1) if r and n not in picked]
    g1, g2 = MeasuredDependencyGraph(all_ev), MeasuredDependencyGraph(kept)
    return {"selected": len(picked), "graph_unchanged": (g1.edges, g1.writers, g1.readers) ==
            (g2.edges, g2.writers, g2.readers)}


# ----------------------------------------------------------------- D (CL-244)

def _simulate(rng, policy):
    """One week of 5-minute ticks. Returns the policy's counts."""
    ticks = 7 * 24 * 60 // TICK_MIN
    n_sessions = rng.randint(7, 42)
    p_broken_save = rng.uniform(0.02, 0.15)
    sessions = []
    for _ in range(n_sessions):
        start = rng.randrange(ticks)
        length = max(1, int(round(math.exp(rng.gauss(math.log(24), 1.0)))))
        sessions.append((start, min(ticks, start + length)))
    events = {}
    for s, e in sessions:
        for t in range(s, e):
            if rng.random() < SAVE_SHARE:
                events.setdefault(t, []).append(("save", rng.random() < p_broken_save))
        events.setdefault(e, []).append(("commit", rng.random() < 0.01, rng.random() < 0.5))
    crash_at = {t for t in range(ticks) if rng.random() < 0.5 / (24 * 60 / TICK_MIN)}
    leads = [int(math.ceil(rng.choice(LEADS_MIN) / TICK_MIN)) for _ in range(ticks)]
    open_sessions = 0
    disk_version, disk_broken, disk_visible = 0, False, False
    head_broken, head_visible = False, False
    running, run_version, run_age, run_broken, alive = 0, 0, 0, False, True
    c = {"wip_replacements": 0, "broken_replacements_visible": 0, "crashes": 0,
         "dead_ticks": 0, "productive_ticks": 0, "stale_ticks": 0, "restarts": 0}
    active = [0] * (ticks + 1)
    for s, e in sessions:
        for t in range(s, e):
            active[t] += 1
    head_version = 0
    for t in range(ticks):
        for ev in events.get(t, []):
            if ev[0] == "save":
                disk_version += 1
                disk_broken = ev[1]
                disk_visible = ev[1]
            else:
                disk_version += 1
                head_version = disk_version
                head_broken, head_visible = ev[1], ev[1] and ev[2]
                disk_broken, disk_visible = head_broken, head_visible
        dirty = active[t] > 0
        if not alive:
            alive, run_version, run_age = True, disk_version, 0       # always start
            run_broken = disk_broken
            c["restarts"] += 1
            if dirty:
                pass
        elif run_version != disk_version:
            if policy == "disk-fingerprint" or not dirty:
                if policy == "gated" and disk_visible:
                    pass                                              # REFUSE: keep running
                else:
                    if dirty:
                        c["wip_replacements"] += 1
                    if disk_visible:
                        c["broken_replacements_visible"] += 1
                    run_version, run_age, run_broken = disk_version, 0, disk_broken
                    c["restarts"] += 1
        if run_broken or t in crash_at:
            c["crashes"] += 1
            alive = False
            c["dead_ticks"] += 1
            continue
        if run_version != head_version:
            c["stale_ticks"] += 1
        run_age += 1
        if run_age > leads[t]:
            c["productive_ticks"] += 1
    return c


def check_deploy(plant, seeds, worlds=300):
    gated = "disk-fingerprint" if plant == "disk-fingerprint" else (
        "no-preflight" if plant == "no-preflight" else "gated")
    worst = {"wip_replacements": 0, "broken_replacements_visible": 0,
             "worlds_more_crashes": 0, "worlds_more_dead": 0, "worlds_less_productive": 0}
    sums = {"old_productive": 0, "new_productive": 0, "old_crashes": 0, "new_crashes": 0,
            "new_stale_ticks": 0, "old_restarts": 0, "new_restarts": 0}
    for seed in seeds:
        for w in range(worlds):
            s = seed * 100003 + w
            old = _simulate(random.Random(s), "disk-fingerprint")
            new = _simulate(random.Random(s), gated)
            worst["wip_replacements"] += new["wip_replacements"]
            worst["broken_replacements_visible"] += new["broken_replacements_visible"]
            worst["worlds_more_crashes"] += new["crashes"] > old["crashes"]
            worst["worlds_more_dead"] += new["dead_ticks"] > old["dead_ticks"]
            worst["worlds_less_productive"] += new["productive_ticks"] < old["productive_ticks"]
            sums["old_productive"] += old["productive_ticks"]
            sums["new_productive"] += new["productive_ticks"]
            sums["old_crashes"] += old["crashes"]
            sums["new_crashes"] += new["crashes"]
            sums["new_stale_ticks"] += new["stale_ticks"]
            sums["old_restarts"] += old["restarts"]
            sums["new_restarts"] += new["restarts"]
    n = worlds * len(seeds)
    out = {**worst, "worlds": n,
           "productive_hours_per_week_old": round(sums["old_productive"] * TICK_MIN / 60 / n, 1),
           "productive_hours_per_week_new": round(sums["new_productive"] * TICK_MIN / 60 / n, 1),
           "crashes_per_week_old": round(sums["old_crashes"] / n, 2),
           "crashes_per_week_new": round(sums["new_crashes"] / n, 2),
           "restarts_per_week_old": round(sums["old_restarts"] / n, 1),
           "restarts_per_week_new": round(sums["new_restarts"] / n, 1),
           "hours_behind_head_per_week_new": round(sums["new_stale_ticks"] * TICK_MIN / 60 / n, 1)}
    out["holds"] = all(worst[k] == 0 for k in worst)
    return out


# ----------------------------------------------------------------- driver

def run(plant=None, seeds=(7, 11, 20261016), emitter=True):
    res = {"F": check_fence(plant if plant == "unfenced" else None),
           "Z": check_freeze(plant if plant == "three-names" else None, with_emitter=emitter),
           "V": check_void(plant if plant in ("general-rule", "tick-only") else None, seeds),
           "D": check_deploy(plant if plant in ("disk-fingerprint", "no-preflight") else None, seeds)}
    res["verdict"] = "GREEN" if all(v["holds"] for v in res.values()) else "RED"
    return res


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--twice", action="store_true")
    ap.add_argument("--record", default=None, help="record path (default: the artifact)")
    a = ap.parse_args(argv)
    if a.plant:
        r = run(a.plant, emitter=False)
        print(json.dumps(r, indent=1))
        return 0 if r["verdict"] == "RED" else 1
    base = run()
    report = {"gate": "mc_f22_third_fold", "run_day": RUN_DAY, "R24": R24,
              "seeds": [7, 11, 20261016], "healthy": base, "live_lineage": check_void_live()}
    if a.all_plants:
        report["plants"] = {}
        for p in PLANTS:
            r = run(p, emitter=False)
            report["plants"][p] = {"verdict": r["verdict"],
                                   "red_on": sorted(k for k in ("F", "Z", "V", "D") if not r[k]["holds"])}
        report["plants_run"] = len(report["plants"])
        report["plants_red"] = sum(v["verdict"] == "RED" for v in report["plants"].values())
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    digest = hashlib.sha1(json.dumps(base, sort_keys=True, default=str).encode()).hexdigest()[:12]
    if a.twice:
        again = hashlib.sha1(json.dumps(run(), sort_keys=True, default=str).encode()).hexdigest()[:12]
        report["twice_identical"] = again == digest
        text = json.dumps(report, indent=1, sort_keys=True, default=str)
    ok = base["verdict"] == "GREEN" and (not a.all_plants or report["plants_red"] == len(PLANTS)) \
        and report.get("twice_identical", True)
    verdict = "GREEN" if ok else "RED"
    print(text)
    print(f"VERDICT {verdict}: healthy {base['verdict']}; plants red "
          f"{report.get('plants_red', '-')} of {report.get('plants_run', 0)} run; sha1 {digest}")
    gate_report.write_record(text, a.record or ARTIFACT)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
