"""F58 / CL-1423 gate: the whole evidence snapshot walks `data/cache/` for its
D/E stores, end to end on throwaway repositories.

Pre-registration: research/R-CL1423-cache-evidence-walk.md, section 5, "Step 4
pre-registration, second (gate scripts/mc_cl1423_cache_walk.py)", commit
9382a2b8. Committed alone after it. The four criteria are the ones fixed at
45646c55:
  (a) a whole take captures a D/E file under data/cache/;
  (b) a take naming every on_disk store but not the cache store is NOT whole;
  (c) on_disk(SNAPSHOT) is unchanged (the monitor and the ignore block do not grow);
  (d) a cache U-class file is never captured.

The healthy arm must hold all four in every world (GREEN). The planted control,
--plant-prune-cache, reduces the snapshot's list to on_disk(SNAPSHOT) alone (the
mechanism before 7ae0ee21) and MUST fail (a) or (b) in every world. A plant that
does not alarm makes the run INCONCLUSIVE, never PASS.

    py -3.14 -I scripts/mc_cl1423_cache_walk.py [--worlds 200] [--fresh YYYYMMDD] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.governance import evidence_snapshot as ES  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402

R24 = {
    "red": ["--plant-prune-cache: the snapshot's list is on_disk(SNAPSHOT) alone (before 7ae0ee21); "
            "criterion (a) or (b) must fail in every world"],
    "green": ["healthy (7ae0ee21): criteria (a), (b), (c) and (d) hold in every world of every seed"],
    "same_path": "evidence_snapshot.take and live_stores.snapshot_paths / on_disk on the same seeded "
                 "throwaway repositories; the plant only swaps snapshot_paths for on_disk",
    "seeds": {"fixed": [1423, 7], "fresh": "the run day as YYYYMMDD"},
}

OUTSIDE = ["data/trials/kc4_pool.jsonl", "data/trials/holdout_reservations.jsonl",
           "data/tester/telemetry.jsonl", "data/alerts/outbox.jsonl",
           "data/governance/fold_claims.jsonl", "data/forward/ibkr_session.jsonl"]


def _git(d, *a):
    return git_env.run_scratch(["git", "-C", str(d), *a], env=git_env.scrubbed())


def _rows(rng, n):
    return b"".join(b'{"i":%d,"v":%d}\n' % (i, rng.randrange(10 ** 6)) for i in range(n))


def world(rng: random.Random) -> tuple:
    """A throwaway repository drawn by `rng`: (its directory, its stores by kind)."""
    d = tempfile.mkdtemp(prefix="mc_cl1423_")
    _git(d, "init", "-q", "-b", "main")
    for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.autocrlf", "false")):
        _git(d, "config", k, v)
    outside = [p for p in rng.sample(OUTSIDE, rng.randint(1, len(OUTSIDE))) if LS.snapshotted(p)]
    ledgers = [f"data/cache/vintages/S{i}_US_daily.jsonl" for i in range(rng.randint(1, 30))]
    ledgers += [f"data/cache/binance_ohlcv/P{i}_1h.jsonl" for i in range(rng.randint(0, 2))]
    unclassed = [f"data/cache/S{i}_US_daily.csv" for i in range(rng.randint(1, 5))]
    for rel in outside + ledgers + unclassed:
        os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
        body = _rows(rng, rng.randint(1, 40)) if rel.endswith(".jsonl") else b"date,close\n2026-12-10,1\n"
        with open(os.path.join(d, rel), "wb") as fh:
            fh.write(body)
    with open(os.path.join(d, "code.py"), "wb") as fh:
        fh.write(b"x = 1\n")
    _git(d, "add", "code.py")
    _git(d, "commit", "-qm", "code")
    return d, {"outside": outside, "ledgers": ledgers, "unclassed": unclassed}


def score(root: str, w: dict) -> dict:
    r = str(root)
    on_disk = LS.on_disk(r, LS.SNAPSHOT)
    c = sorted(on_disk) == sorted(w["outside"])
    partial = ES.take(r, "2026-12-11", paths=on_disk, reason="gate partial")
    b = not partial.whole
    whole = ES.take(r, "2026-12-12", reason="gate whole")
    snap = whole.commit or ES.newest(r)
    held = ES.manifest(r, snap) if snap else {}
    a = all(p in held and ES.holds(r, snap, p) for p in w["ledgers"])
    dd = not any(p in held for p in w["unclassed"])
    return {"a": a, "b": b, "c": c, "d": dd}


def _rm(path):
    def onerr(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    shutil.rmtree(path, onerror=onerr)


def run_arm(seed: int, worlds: int, plant: bool) -> dict:
    rng = random.Random(seed)
    real = LS.snapshot_paths
    if plant:
        LS.snapshot_paths = lambda repo: LS.on_disk(repo, LS.SNAPSHOT)
    fails = {"a": 0, "b": 0, "c": 0, "d": 0}
    alarmed = 0
    try:
        for _ in range(worlds):
            tmp, w = world(rng)
            try:
                s = score(tmp, w)
            finally:
                _rm(tmp)
            for k, ok in s.items():
                fails[k] += not ok
            alarmed += (not s["a"]) or (not s["b"])
    finally:
        LS.snapshot_paths = real
    return {"seed": seed, "worlds": worlds, "fails": fails, "alarmed_a_or_b": alarmed}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--fresh", type=int, required=True, help="the run day as YYYYMMDD")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [args.fresh]
    healthy = [run_arm(s, args.worlds, False) for s in seeds]
    planted = [run_arm(s, args.worlds, True) for s in seeds]
    green = all(sum(h["fails"].values()) == 0 for h in healthy)
    red = all(p["alarmed_a_or_b"] == p["worlds"] for p in planted)
    outcome = "PASS" if green and red else ("INCONCLUSIVE" if green else "FAIL")
    out = {"gate": "mc_cl1423_cache_walk", "prereg": "9382a2b8", "criteria_fixed_at": "45646c55",
           "seeds": seeds, "worlds_per_seed": args.worlds, "healthy": healthy, "planted": planted,
           "green": green, "red_alarmed_every_world": red, "outcome": outcome}
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    path = args.out or str(HERE / "artifacts" / "mc_cl1423_cache_walk" / f"run_{args.fresh}.json")
    from adaptive_apex.governance.gate_report import write_record
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    write_record(text, path)
    print(text)
    return 0 if outcome == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
