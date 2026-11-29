"""MC gate for CL-159 — the cluster tool reports OPEN work, and its known-failure list is verified.

Random cluster maps (seeded) with random fold states, tiers, `alone` flags and
row modules are fed through the REAL `tools/fold_clusters.py` functions with
the register swapped out. Over every world:

  I1  every count a display prints equals the ground-truth open-row count
  I2  no DONE cluster appears in any wave
  I3  every cluster with an open row appears in exactly one wave
  I4  no wave holds two clusters sharing an OPEN-row surface
  I5  no tier-3 cluster sits in a wave at or before the last wave that holds
      a tier-1 or tier-2 cluster (the ruled TIER_GATE)

PLANTS — each is the pre-CL-159 behaviour, and each MUST go RED:
  --plant-total-count   displays count `len(c.rows)`            (fails I1)
  --plant-no-gate       `waves(gate_tiers=False)`               (fails I5)
  --plant-done-in-waves DONE clusters packed like live ones      (fails I2)
  --plant-literal-list  a known-failure list printed, not run:  a planted
                        GREEN test read as FAILS                (fails K1)

KNOWN-FAILURE LEG, on planted tests in a temp tree:
  K1  a planted always-green entry reads PASSES; always-red reads FAILS;
      green-then-red reads FLAKY (never PASSES); a renamed one reads
      NOT_COLLECTED and does not abort the others; a red one whose message
      lacks the declared signature reads CHANGED, never FAILS

Usage:
    py -3.14 scripts/mc_cluster_status.py            # all invariants + plants
    py -3.14 scripts/mc_cluster_status.py --worlds 2000
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tools import fold_clusters as FC  # noqa: E402
from tools import known_failures as KF  # noqa: E402

R24 = {
    "red": [
        "--plant-total-count: displays count every row the map holds, folded "
        "or not (the pre-CL-159 len(c.rows)) — I1 must fail on a partly-folded world",
        "--plant-no-gate: waves packed without TIER_GATE — I5 must fail on a "
        "world where a tier-3 cluster has a free file claim",
        "--plant-done-in-waves: DONE clusters packed as live — I2 must fail",
        "--plant-literal-list: a known-failure list printed without running "
        "it — a planted green test must read FAILS, which K1 refuses",
    ],
    "green": [
        "the real fold_clusters functions over the same worlds: I1-I5 hold on every world",
        "the real known_failures.verify over the same planted tree: K1 holds",
    ],
    "same_path": "tools/fold_clusters.waves/rows_label/open_in and "
                 "tools/known_failures.verify on the same seeded worlds and the "
                 "same planted test file; plant and twin differ only by the planted behaviour",
    "seeds": {"fixed": [11, 7], "fresh": "the run day"},
}

MODULES = [f"m{i}.py" for i in range(12)]


def world(rng: random.Random):
    """(clusters, live, mods) — one random map."""
    n = rng.randint(3, 12)
    clusters, live, mods, rid = [], set(), {}, 1
    for k in range(n):
        rows = []
        for _ in range(rng.randint(1, 6)):
            r = str(rid)
            rid += 1
            rows.append(r)
            if rng.random() < 0.6:
                live.add(r)
            mods[r] = rng.choice(MODULES)
        files = tuple(rng.sample(MODULES, rng.randint(0, 2)))
        clusters.append(FC.Cluster(
            f"F{k:02d}", "m", tuple(rows), files, rng.choice((1, 2, 3)),
            alone=rng.random() < 0.1))
    return clusters, live, mods


def install(clusters, live, mods):
    FC.CLUSTERS = tuple(clusters)
    FC.open_rows = lambda: set(live)

    def row_modules(c, open_only=False):
        return {mods[r] for r in c.rows if (r in live or not open_only)}
    FC.row_modules = row_modules


def check_world(clusters, live, mods, plant: str) -> list:
    install(clusters, live, mods)
    bad = []
    # I1
    for c in clusters:
        truth = sum(1 for r in c.rows if r in live)
        if plant == "total-count":
            shown = len(c.rows)
        else:
            lab = FC.rows_label(c, live)
            shown = int(lab.split()[0])
        if shown != truth:
            bad.append("I1")
            break
    if plant == "no-gate":
        W = FC.waves(gate_tiers=False)
    elif plant == "done-in-waves":
        real_done = FC.done_keys
        FC.done_keys = lambda: set()
        W = FC.waves()
        FC.done_keys = real_done
    else:
        W = FC.waves()
    done = {c.key for c in clusters if all(r not in live for r in c.rows)}
    placed = [c.key for w in W for c in w]
    if any(k in done for k in placed):
        bad.append("I2")
    want = {c.key for c in clusters if c.key not in done}
    if sorted(placed) != sorted(want):
        bad.append("I3")
    for w in W:
        taken = set()
        for c in w:
            s = FC.surfaces(c, open_only=True)
            if taken & s:
                bad.append("I4")
                break
            taken |= s
    last_low = max([i for i, w in enumerate(W)
                    if any(c.tier in (1, 2) for c in w)], default=-1)
    if any(c.tier == 3 for w in W[:last_low + 1] for c in w):
        bad.append("I5")
    return bad


PLANTED_TESTS = '''
import pathlib
COUNTER = pathlib.Path(__file__).with_name("counter.txt")
def test_red():
    assert False, "the declared reason"
def test_red_new_reason():
    assert False, "a new regression"
def test_green():
    assert True
def test_green_then_red():
    n = int(COUNTER.read_text()) if COUNTER.exists() else 0
    COUNTER.write_text(str(n + 1))
    assert n == 0
'''


def known_failure_leg(plant: bool) -> list:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "tests").mkdir()
        (root / "tests" / "test_p.py").write_text(PLANTED_TESTS, encoding="utf-8")
        (root / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
        mk = lambda n: KF.KnownFailure(f"tests/test_p.py::{n}", "2026-10-01",
                                       "plant", "plant", "CL-1",
                                       "the declared reason")
        names = ["test_red", "test_red_new_reason", "test_green",
                 "test_green_then_red", "test_gone"]
        want = {"test_red": "FAILS", "test_red_new_reason": "CHANGED",
                "test_green": "PASSES", "test_green_then_red": "FLAKY",
                "test_gone": "NOT_COLLECTED"}
        if plant:       # the literal list: every entry asserted FAILS, unrun
            got = {n: "FAILS" for n in names}
        else:
            got = {e.nodeid.split("::")[1]: s
                   for e, s, _ in KF.verify([mk(n) for n in names], root=root,
                                            reruns=3, timeout=60)}
        return [] if got == want else [f"K1 {got}"]


def run(seeds, n_worlds: int, plant: str) -> dict:
    saved = (FC.CLUSTERS, FC.open_rows, FC.row_modules, FC.done_keys)
    fails, partial, shared_waves = {}, 0, 0
    try:
        for seed in seeds:
            rng = random.Random(seed)
            for _ in range(n_worlds):
                cl, live, mods = world(rng)
                if any(0 < sum(r in live for r in c.rows) < len(c.rows)
                       for c in cl):
                    partial += 1
                for b in check_world(cl, live, mods, plant):
                    fails[b] = fails.get(b, 0) + 1
                # I4 is vacuous unless waves ever hold two clusters: count it
                if any(len(w) > 1 for w in FC.waves()):
                    shared_waves += 1
    finally:
        FC.CLUSTERS, FC.open_rows, FC.row_modules, FC.done_keys = saved
    return {"fails": fails, "worlds": n_worlds * len(seeds),
            "worlds_with_a_partly_folded_cluster": partial,
            "worlds_with_a_multi_cluster_wave": shared_waves}


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=500)
    ap.add_argument("--out", default=str(REPO / "artifacts" / "mc_cluster_status.json"))
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    today = dt.date.today()        # the fresh seed; never inside a decision path
    seeds = R24["seeds"]["fixed"] + [int(today.strftime("%Y%m%d"))]

    twin = run(seeds, args.worlds, "")
    plants = {p: run(seeds, args.worlds, p)
              for p in ("total-count", "no-gate", "done-in-waves")}
    k_twin = known_failure_leg(False)
    k_plant = known_failure_leg(True)

    expect = {"total-count": "I1", "no-gate": "I5", "done-in-waves": "I2"}
    plant_red = {p: bool(r["fails"].get(expect[p])) for p, r in plants.items()}
    plant_red["literal-list"] = bool(k_plant)
    # a twin that never shares a wave cannot test I4: that is not GREEN
    green = (not twin["fails"] and not k_twin
             and twin["worlds_with_a_multi_cluster_wave"] > 0)
    verdict = "GREEN" if green and all(plant_red.values()) else "RED"
    report = {
        "verdict": verdict, "seeds": seeds, "worlds_per_seed": args.worlds,
        "twin": twin, "known_failure_twin": k_twin or "K1 holds",
        "plants": {p: {"red": plant_red[p],
                       **({"fails": plants[p]["fails"]} if p in plants else
                          {"detail": k_plant})}
                   for p in plant_red},
        "plants_run": len(plant_red),
    }
    Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\n{verdict}: {sum(plant_red.values())} of {len(plant_red)} plants "
          f"RED, twin {'clean' if green else 'NOT clean'} over "
          f"{twin['worlds']} worlds")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
