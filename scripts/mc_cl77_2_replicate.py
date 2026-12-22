"""Replication gate — F08 / CL-77, R-CL77-2: the W1b gate under test, unchanged, at seeds never run before.
Session A9, 2026-12-22. Pre-registration: research/R-CL77-2-hunt-wiring-four-steps.md section 8 (commit bc85ae8f),
committed before this file.

    py -3.14 scripts/mc_cl77_2_replicate.py           # the record: seeds 20261224, 20261225 and the three plants
    py -3.14 scripts/mc_cl77_2_replicate.py --quick   # smoke, never a verdict of record

It refuses to run unless both pinned gates are the blobs the pre-registration names, so the test it runs is the
one fixed before the pre-registration. GREEN = C1-C4 hold at both seeds AND each plant reads RED on its own
criterion (no-job C3, late-snapshot C2, data-date C2). Deterministic; no clock.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["a pinned gate whose blob differs from the pre-registration's -> REFUSED (exit 2), nothing scored",
            "any seed with C1-C4 not all holding, or any plant not RED on its own criterion -> RED (exit 1)"],
    "green": ["seeds 20261224 and 20261225 GREEN under C1-C4, and no-job fails C3, late-snapshot fails C2, data-date fails C2; exit 0"],
    "same_path": "scripts/mc_cl77_2_snapshot_job.run (the gate under test), which imports scripts/mc_cl77_bhy_reach",
    "seeds": {"fresh": [20261224, 20261225]},
}
PINS = {"scripts/mc_cl77_2_snapshot_job.py": "a91cb5f2e37fcf78c266831df378a89c3f47ab22",
        "scripts/mc_cl77_bhy_reach.py": "19e983dfbea0cf2afa6a4c4560bdc07afc9aa699"}
SEEDS = (20261224, 20261225)
PLANTS = {"no_job": "C3", "late_snapshot": "C2", "data_date": "C2"}
OUT = os.path.join("artifacts", "mc_cl77_2_replicate.json")


def git_blob(path):
    """The git blob id of the file's bytes on disk (git's own hash: 'blob <len>\\0' + bytes)."""
    with open(os.path.join(REPO, path), "rb") as fh:
        b = fh.read()
    return hashlib.sha1(b"blob %d\x00" % len(b) + b).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    seen = {p: git_blob(p) for p in PINS}
    bad = {p: seen[p] for p in PINS if seen[p] != PINS[p]}
    if bad:
        print(json.dumps({"verdict": "REFUSED", "pins": PINS, "on_disk": seen}, indent=2))
        return 2
    import mc_cl77_2_snapshot_job as G  # noqa: E402  (the gate under test)
    worlds = 4 if a.quick else 60
    none = {k: False for k in PLANTS}
    res = {"pins": PINS, "worlds": worlds, "quick": a.quick, "R24": R24,
           "prereg": "research/R-CL77-2-hunt-wiring-four-steps.md section 8, bc85ae8f", "seeds": {}, "plants": {}}
    ok = True
    for s in SEEDS:
        r = G.run(s, worlds, dict(none))
        held = all(r[c]["holds"] for c in ("C1", "C2", "C3", "C4"))
        res["seeds"][str(s)] = {"holds": held, **{c: r[c] for c in ("C1", "C2", "C3", "C4")}}
        ok = ok and held
    for plant, crit in PLANTS.items():
        r = G.run(SEEDS[0], worlds, {**none, plant: True})
        red = not r[crit]["holds"]
        res["plants"][plant] = {"criterion": crit, "red_on_it": red, crit: r[crit]}
        ok = ok and red
    res["verdict"] = "GREEN" if ok else "RED"
    text = json.dumps(res, indent=2, sort_keys=True, default=str)
    print(text)
    if not a.quick:
        write_record(text + "\n", os.path.join(REPO, OUT))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
