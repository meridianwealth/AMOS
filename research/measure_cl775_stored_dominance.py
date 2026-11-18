"""CL-775 own measurement: every stored PBO block that carries the retired
`stochastic_dominance` field, and whether it equals sign(performance_degradation)
in each one. Prints only; writes nothing. Run:

    py -3.14 -I research/measure_cl775_stored_dominance.py [STORE ...]

Default store: the live tree's data/loop_state/bg_failures.jsonl, the only
data/ file the 2026-11-18 grep found carrying the key (judged rows persist a
slim selection_overfit with max_hold_bars_raw only, loop_background.py).
"""
import json
import sys
from pathlib import Path

LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
stores = [Path(a) for a in sys.argv[1:]] or [LIVE / "data/loop_state/bg_failures.jsonl"]


def blocks(o):
    """Every dict under `o` that carries the key."""
    if isinstance(o, dict):
        if "stochastic_dominance" in o:
            yield o
        for v in o.values():
            yield from blocks(v)
    elif isinstance(o, list):
        for v in o:
            yield from blocks(v)


for st in stores:
    lines = rows = bad_json = 0
    n = agree = disagree = no_deg = ties = 0
    states = {}
    with open(st, "rb") as fh:
        for raw in fh:
            lines += 1
            raw = raw.strip().strip(b"\0")
            if not raw:
                continue
            try:
                o = json.loads(raw)
            except ValueError:
                bad_json += 1
                continue
            rows += 1
            for b in blocks(o):
                n += 1
                states[b.get("state")] = states.get(b.get("state"), 0) + 1
                d = b.get("performance_degradation")
                if not isinstance(d, (int, float)):
                    no_deg += 1
                    continue
                if d == 0:
                    ties += 1
                if bool(b["stochastic_dominance"]) == (d > 0):
                    agree += 1
                else:
                    disagree += 1
    print(json.dumps({"store": str(st), "lines": lines, "rows_parsed": rows,
                      "unparsed": bad_json, "blocks_with_field": n,
                      "states": states, "equal_to_sign_of_degradation": agree,
                      "differ": disagree, "no_degradation": no_deg,
                      "degradation_exactly_zero": ties}, indent=1))
