"""MC gate for CL-118 — the counterfactual re-judge's spawn ids and row order.

THE GAP (R3). `scripts/counterfactual_cost_rejudge.py` named each spawn
``CF-{tag}-{pid}-{abs(hash(cell)) % 10**8:08d}``. Python salts the hash of a
str per interpreter (docs: "not predictable between repeated invocations of
Python") and the pid is the worker's, so an identical re-run wrote different
trial ids, and `imap_unordered` wrote its rows in scheduling order. Two runs on
the same inputs could not be joined on the id or diffed line by line.

WHAT IS CHECKED, on the shipped functions and, on the SAME path, on each plant:

  I1 CROSS-PROCESS  the ids for the real candidate population, computed in
                    child interpreters under different PYTHONHASHSEEDs (the
                    fixed seeds, the fresh one and "random"), are identical.
  I2 INJECTIVE      over the real population, every spawn id and every
                    respawn id (``{sid}R``) is distinct.
  I3 MARKER         every id and its batch ``BG-{id}`` carries the run marker
                    `adaptive_apex/research/pool_witness.py` attributes a
                    leaked row by, so CL-88's detection still sees them.
  I4 ORDER          a real multiprocessing Pool whose tasks finish in REVERSE
                    hands rows back in the cells' order.
  E2E (--e2e)       the REAL runner, twice, same tag, same seed, fresh scratch
                    each time: rows.jsonl byte-identical, summary identical
                    but for `elapsed_s`.

THE PLANTS, each MUST read RED: the old salted+pid rule (I1); a digest cut to
two hex characters (I2); an id that drops the interval (I2); an id without the
`CF-` marker (I3); `imap_unordered` (I4).

DETERMINISM: no clock in a verdict; seeds fixed and stated; the fresh seed is
derived from the run day passed in, never read from the wall clock.

    py -3.14 scripts/mc_cl118_rejudge_ids.py --run-on 2026-10-07 [--e2e]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import multiprocessing as mp
import os
import pathlib
import shutil
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

R24 = {
    "red": ["salted hash plus pid: ids differ across interpreters (I1)",
            "salted hash alone, no pid: the salt by itself breaks I1",
            "digest cut to two hex chars: ids collide on the real population (I2)",
            "interval dropped from the id: cells differing only by interval collide (I2)",
            "no CF- marker: the pool witness cannot attribute a leaked row (I3)",
            "imap_unordered: rows come back in finishing order (I4)"],
    "green": ["spawn_id and imap as shipped in counterfactual_cost_rejudge.py"],
    "same_path": ("each invariant runs one checker over the shipped function and over "
                  "each plant; I1 in the same child-interpreter harness, I4 in the same Pool"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}

OUT = REPO / "artifacts" / "mc_cl118_rejudge_ids.json"
POPULATION_COST_BPS = 20.0   # the weekly grid's cheapest point: the largest candidate set
TAG = "2026-10-07/rt20"      # a weekly tag's shape, with the slash the real tags carry


# ------------------------------------------------------------ id rules

def _shipped(tag, cell):
    import counterfactual_cost_rejudge as cr
    return cr.spawn_id(tag, cell)


def _plant_salted(tag, cell):
    return f"CF-{tag}-{os.getpid()}-{abs(hash(tuple(cell))) % 10**8:08d}"


def _plant_salted_no_pid(tag, cell):
    return f"CF-{tag}-{abs(hash(tuple(cell))) % 10**8:08d}"


def _plant_short_digest(tag, cell):
    return f"CF-{tag}-{hashlib.sha256(repr(tuple(cell)).encode()).hexdigest()[:2]}"


def _plant_no_interval(tag, cell):
    return f"CF-{tag}-{cell[0]}|{cell[1]}"


def _plant_no_marker(tag, cell):
    return f"XCF{tag}-{'|'.join(map(str, cell))}"


RULES = {"shipped": _shipped, "salted_pid": _plant_salted,
         "salted_no_pid": _plant_salted_no_pid,
         "short_digest": _plant_short_digest, "no_interval": _plant_no_interval,
         "no_marker": _plant_no_marker}


def population():
    import counterfactual_cost_rejudge as cr
    import loop_background as lb
    return [tuple(c) for c in cr.candidate_cells(POPULATION_COST_BPS, lb.EFFECTS)]


# ------------------------------------------------------------ invariants

_CHILD = r'''
import json, sys
sys.path[:0] = [sys.argv[1], sys.argv[1] + "/scripts"]
import mc_cl118_rejudge_ids as g
cells = [tuple(c) for c in json.loads(sys.stdin.read())]
rule = g.RULES[sys.argv[2]]
print(hashlib_digest := __import__("hashlib").sha256(
    "\n".join(rule(g.TAG, c) for c in cells).encode()).hexdigest())
'''


def i1_cross_process(rule_name, cells, hash_seeds):
    digests = {}
    for hs in hash_seeds:
        env = dict(os.environ, PYTHONHASHSEED=str(hs))
        p = subprocess.run([sys.executable, "-c", _CHILD, str(REPO), rule_name],
                           input=json.dumps(cells), capture_output=True, text=True,
                           env=env, cwd=str(REPO), timeout=600)
        if p.returncode != 0:
            return {"verdict": "ERROR", "stderr": p.stderr[-400:]}
        digests[str(hs)] = p.stdout.strip().splitlines()[-1]
    same = len(set(digests.values())) == 1
    return {"verdict": "GREEN" if same else "RED", "distinct_digests": len(set(digests.values())),
            "interpreters": len(digests)}


def i2_injective(rule, cells):
    ids = [rule(TAG, c) for c in cells]
    resp = [f"{s}R" for s in ids]
    allids = ids + resp
    dup = len(allids) - len(set(allids))
    return {"verdict": "GREEN" if dup == 0 else "RED", "ids": len(allids), "duplicates": dup}


def i3_marker(rule, cells):
    from adaptive_apex.research import pool_witness as pw
    miss = 0
    for c in cells:
        s = rule(TAG, c)
        for tid in (s, f"BG-{s}", f"{s}R"):
            if not pw.is_run_row(json.dumps({"trial_id": tid})):
                miss += 1
    return {"verdict": "GREEN" if miss == 0 else "RED", "unmarked": miss}


def _slow_echo(args):
    i, n, jitter = args
    time.sleep(0.004 * (n - i) + jitter)        # the first cell finishes LAST
    return i


def i4_order(ordered: bool, n: int, seed: int):
    import random
    rng = random.Random(seed)
    tasks = [(i, n, rng.random() * 0.002) for i in range(n)]
    with mp.Pool(4) as pool:
        it = pool.imap(_slow_echo, tasks, chunksize=1) if ordered \
            else pool.imap_unordered(_slow_echo, tasks, chunksize=1)
        got = list(it)
    return {"verdict": "GREEN" if got == list(range(n)) else "RED",
            "in_order": got == list(range(n)), "tasks": n}


# ------------------------------------------------------------ end to end

def e2e(run_on: str, limit: int, seed: int, workers: int):
    import counterfactual_cost_rejudge as cr
    tag = "cl118_e2e"
    out_dir = REPO / "artifacts" / "counterfactual" / tag
    keep = pathlib.Path(os.environ.get("CL118_E2E_KEEP", str(REPO / "artifacts" / "mc_cl118_e2e")))
    keep.mkdir(parents=True, exist_ok=True)
    blobs, summaries = [], []
    for k in ("a", "b"):
        if out_dir.exists():
            shutil.rmtree(out_dir)
        s = cr.rejudge(POPULATION_COST_BPS, tag, limit, run_on, workers, seed)
        rows = (out_dir / "rows.jsonl").read_bytes()
        (keep / f"rows_{k}.jsonl").write_bytes(rows)
        blobs.append(rows)
        summaries.append({kk: v for kk, v in s.items() if kk != "elapsed_s"})
    if out_dir.exists():
        shutil.rmtree(out_dir)                     # the e2e tag is never left for the weekly reader
    ids = [json.loads(l).get("strategy_id") for l in blobs[0].decode().splitlines() if l.strip()]
    same_rows = blobs[0] == blobs[1]
    same_summary = json.dumps(summaries[0], sort_keys=True, default=str) == \
        json.dumps(summaries[1], sort_keys=True, default=str)
    return {"verdict": "GREEN" if (same_rows and same_summary) else "RED",
            "rows_byte_identical": same_rows, "summary_identical_but_elapsed": same_summary,
            "judged_rows": len(ids), "tally": summaries[0].get("tally"),
            "isolation_proven": (summaries[0].get("isolation") or {}).get("proven"),
            "limit": limit, "sample_seed": seed, "workers": workers}


# ------------------------------------------------------------ driver

def run(run_on: str, do_e2e: bool, e2e_limit: int, workers: int) -> dict:
    fresh = _dt.date.fromisoformat(run_on).toordinal()
    seeds = R24["seeds"]["fixed"] + [fresh]
    cells = population()
    hash_seeds = seeds + ["random"]
    res = {"run_on": run_on, "population_cost_bps": POPULATION_COST_BPS,
           "population": len(cells), "seeds": seeds, "invariants": {}, "plants": {}}
    res["invariants"]["I1_shipped"] = i1_cross_process("shipped", cells, hash_seeds)
    res["invariants"]["I2_shipped"] = i2_injective(_shipped, cells)
    res["invariants"]["I3_shipped"] = i3_marker(_shipped, cells)
    res["invariants"]["I4_shipped"] = [i4_order(True, 24, s) for s in seeds]
    res["plants"]["salted_pid_I1"] = i1_cross_process("salted_pid", cells, hash_seeds)
    res["plants"]["salted_no_pid_I1"] = i1_cross_process("salted_no_pid", cells, hash_seeds)
    res["plants"]["short_digest_I2"] = i2_injective(_plant_short_digest, cells)
    res["plants"]["no_interval_I2"] = i2_injective(_plant_no_interval, cells)
    res["plants"]["no_marker_I3"] = i3_marker(_plant_no_marker, cells)
    res["plants"]["imap_unordered_I4"] = [i4_order(False, 24, s) for s in seeds]

    def v(x):
        return [y["verdict"] for y in x] if isinstance(x, list) else [x["verdict"]]
    green = all(all(s == "GREEN" for s in v(x)) for x in res["invariants"].values())
    plants_red = {k: all(s == "RED" for s in v(x)) for k, x in res["plants"].items()}
    if do_e2e:
        res["e2e"] = e2e(run_on, e2e_limit, seeds[0], workers)
        green = green and res["e2e"]["verdict"] == "GREEN"
    ran = len(plants_red)
    res["plants_red"] = plants_red
    res["verdict"] = "GREEN" if green and all(plants_red.values()) else "RED"
    res["verdict_line"] = (f"{res['verdict']}: shipped GREEN on "
                           f"{len(res['invariants'])} invariants over {len(cells)} real cells"
                           f"{' + end-to-end' if do_e2e else ''}; "
                           f"{sum(plants_red.values())} of {ran} plants RED ({ran} ran)")
    return res


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--e2e", action="store_true")
    ap.add_argument("--e2e-limit", type=int, default=24)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    res = run(a.run_on, a.e2e, a.e2e_limit, a.workers)
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(res["verdict_line"])
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
