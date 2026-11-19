"""F200 / CL-100 — does `open_append` close the multi-process append loss that
the bare text append has, on the same writers and draws, and at what cost?

Arms, each 4 processes x N rows to ONE file, row lengths drawn from the seed:
  bare_single     `open(p, "a")`, one write per row        (today's ~150 sites)
  bare_split      `open(p, "a")`, a record in two flushed writes
  locked_split    `open_append(p, "a")`, the same two writes
  locked_mixed    two writers through `open_append`, two through `append_line`
Plus the cost: microseconds per append, bare vs `open_append`, one process.

Exit 0 only when every LOCKED arm reads 0 torn and 0 lost on every seed AND
some BARE arm shows a tear or a loss on some seed (else the attack did not
reproduce the fault and the green proves nothing).

    py -3.14 scripts/mc_f200_append_lock.py [--seed N] [--rows N]
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import random
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

#: R-24 (addendum 549)
R24 = {
    "red": ["a bare shared append (single-write or split record) tears or loses at least one row "
            "on at least one seed: the attack reproduces CL-100"],
    "green": ["open_append alone, and open_append mixed with append_line, on the same store: "
              "0 torn and 0 lost rows on every seed; exit 0 only then"],
    "same_path": "the same four writers, row counts and seeded row lengths against every arm",
    "seeds": {"fixed": [20261119], "fresh": "--seed <run day> on demand"},
}

ARMS = ("bare_single", "bare_split", "locked_split", "locked_mixed")


def _rows(seed, who, n):
    rnd = random.Random(seed * 1000 + who)
    return [json.dumps({"who": who, "i": i, "pad": "x" * rnd.randint(50, 1500)}) for i in range(n)]


def _writer(path, arm, seed, who, n):
    from adaptive_apex.governance.locked_append import append_line, open_append
    for row in _rows(seed, who, n):
        if arm == "bare_single":
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(row + "\n")
        elif arm == "bare_split":
            with open(path, "a", encoding="utf-8") as fh:
                h = len(row) // 2
                fh.write(row[:h]); fh.flush(); fh.write(row[h:] + "\n")
        elif arm == "locked_mixed" and who % 2:
            append_line(path, row)
        else:
            with open_append(path, "a", encoding="utf-8") as fh:
                h = len(row) // 2
                fh.write(row[:h]); fh.flush(); fh.write(row[h:] + "\n")


def run_arm(tmp, arm, seed, n, procs=4):
    p = os.path.join(tmp, f"{arm}_{seed}.jsonl")
    ws = [mp.Process(target=_writer, args=(p, arm, seed, k, n)) for k in range(procs)]
    [w.start() for w in ws]; [w.join() for w in ws]
    good, torn = set(), 0
    for line in Path(p).read_bytes().splitlines():
        try:
            r = json.loads(line); good.add((r["who"], r["i"]))
        except ValueError:
            torn += 1
    lost = procs * n - len(good)
    return {"torn": torn, "lost": lost}


def cost_us(tmp, k=2000):
    from adaptive_apex.governance.locked_append import open_append
    row = json.dumps({"pad": "x" * 300})
    out = {}
    for name in ("bare", "open_append"):
        p = os.path.join(tmp, f"cost_{name}.jsonl")
        t0 = time.perf_counter()
        for _ in range(k):
            if name == "bare":
                with open(p, "a", encoding="utf-8") as fh:
                    fh.write(row + "\n")
            else:
                with open_append(p, "a", encoding="utf-8") as fh:
                    fh.write(row + "\n")
        out[name] = round((time.perf_counter() - t0) / k * 1e6, 1)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--rows", type=int, default=300)
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    res = {}
    with tempfile.TemporaryDirectory() as tmp:
        for s in seeds:
            for arm in ARMS:
                res[(arm, s)] = run_arm(tmp, arm, s, a.rows)
                print(f"seed {s} {arm:13} torn {res[(arm, s)]['torn']:4}  lost {res[(arm, s)]['lost']:4}"
                      f"  of {4 * a.rows}")
        cost = cost_us(tmp)
    print(f"cost per append, one process: bare {cost['bare']} us, open_append {cost['open_append']} us")
    red = any(v["torn"] or v["lost"] for (arm, _), v in res.items() if arm.startswith("bare"))
    green = all(v["torn"] == 0 and v["lost"] == 0 for (arm, _), v in res.items() if arm.startswith("locked"))
    print(f"RED reproduced: {red}   GREEN held: {green}")
    return 0 if (red and green) else 1


if __name__ == "__main__":
    sys.exit(main())
