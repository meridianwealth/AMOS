"""R-CL768-1 step 4 results: classify EVERY miss of arm A' in the registered runs (seeds 768, 20261203, and the
fresh 117834815), by re-drawing the same worlds with the committed gate's own `draw` (same seeds, same order).

A miss is classified `timeout-dash-after-duration` when a `timeout` in its chain carries `--` AFTER its DURATION
operand. GNU coreutils timeout's synopsis is `timeout [OPTION] DURATION COMMAND [ARG]...`: the first word after
DURATION is the COMMAND, so that text runs a program named `--`, not the inner form. The gate's TRUTH (judge of the
inner command alone) is then wrong for that draw. Every other miss is `other`, and an `other` miss is a defect.

    py -3.14 research/measure_rcl768_1_misses.py OUT.json
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import mc_rcl768_1_wrapped_enforce as G                     # noqa: E402

SEEDS = (768, 20261203, 117834815)


def dash_after_duration(full: str) -> bool:
    toks = full.split()
    for i, t in enumerate(toks):
        if t == "timeout":
            j = i + 1
            while j < len(toks) and toks[j].startswith("-") and toks[j] != "--":
                j += 1 if "=" in toks[j] else 2
            if j < len(toks) and toks[j] == "--":
                return False                 # `--` before DURATION: valid
            if j + 1 < len(toks) and toks[j + 1] == "--":
                return True
    return False


def main(out):
    truth_of = {c: G.matches(c) for c in G.RULED + G.ORDINARY}
    res = {}
    for seed in SEEDS:
        rng = random.Random(seed)
        kinds, misses = Counter(), []
        for _ in range(2000):
            d = G.draw(rng)
            if truth_of[d["inner"]] and not G.matches(d["full"]):
                k = "timeout-dash-after-duration" if dash_after_duration(d["full"]) else "other"
                kinds[k] += 1
                if k == "other":
                    misses.append(d["full"])
        res[seed] = {"misses": dict(kinds), "other": misses}
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
