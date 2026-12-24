"""R-CL1218-1 to R-CL1218-6 (and meta_plants_fire on CL-1094): do the seven proposed retirements stand on the route?

    py -3.14 scripts/mc_rcl1218_1_d3_retire.py [--as-of 2026-12-24] [--store PATH] [--ledger PATH]

Pre-registered in research/R-CL1218-1-d3-gate-retirements-four-steps.md section 4 (commit 69a82584), before this
file existed. It changes nothing: the seven entries are built in memory and read through the route's own code,
pinned by blob (gate_retirement.py 7571b862, release_gates.py 5b3c0e5f); rc 2 if either differs.

Reads the tree, and READ-ONLY the verdict store (head rows on or before --as-of) and the ledger. No clock, no
randomness. Prints one JSON record and `VERDICT: GREEN` (exit 0) or `VERDICT: RED` (exit 1).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

LIVE = pathlib.Path("C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
PINS = {"adaptive_apex/governance/gate_retirement.py": "7571b862",
        "adaptive_apex/governance/release_gates.py": "5b3c0e5f"}
S = "scripts/"
PROPOSED = [  # (gate, authority, addendum, reason, successor), step 3's table
    (S + "mc_cl780_regime_stall.py", "R-CL1218-1", 0, "SUPERSEDED", S + "mc_cl780_regime_stall_r2.py"),
    (S + "mc_rcl978_1_walk_forward_basis.py", "R-CL1218-2", 0, "NO_VERDICT", S + "mc_rcl978_1_round2.py"),
    (S + "mc_rf193_readings.py", "R-CL1218-3", 0, "SUPERSEDED", S + "mc_rf193_readings_v2.py"),
    (S + "mc_r_cl1021_1_s1_break.py", "R-CL1218-4", 0, "ANSWERED", S + "mc_f12_station.py"),
    (S + "mc_cl993_reach_two_tiers.py", "R-CL1218-5", 0, "ANSWERED", None),
    (S + "mc_cl994_nested_count.py", "R-CL1218-6", 0, "ANSWERED", None),
    (S + "mc_meta_plants_fire.py", "CL-1094", 2033, "NO_VERDICT", None),
]
SIX = [p[0] for p in PROPOSED[:6]]
META = PROPOSED[6][0]


def _blob(path: str) -> str:
    return subprocess.run(["git", "hash-object", str(REPO / path)], capture_output=True, text=True,
                           check=True).stdout.strip()


def entries(GR, override=None, addendum=None):
    out = {}
    for g, auth, add, reason, succ in PROPOSED:
        if addendum is not None and auth.startswith("R-"):
            add = addendum
        out[g] = GR.Retirement(auth, add, "2026-12-24", reason, succ)
    out.update(override or {})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default="2026-12-24")
    ap.add_argument("--store", default=str(LIVE / "data/governance/gate_verdicts.jsonl"))
    ap.add_argument("--ledger", default=str(LIVE / "MILESTONE_LEDGER.md"))
    a = ap.parse_args()
    for p, want in PINS.items():
        got = _blob(p)
        if not got.startswith(want):
            print(f"REFUSED: {p} is blob {got}, not the pinned {want}")
            return 2
    from adaptive_apex.governance import accepted_reds as AR
    from adaptive_apex.governance import gate_retirement as GR
    from adaptive_apex.governance import release_gates as RG
    ledger = pathlib.Path(a.ledger).read_text(encoding="utf-8", errors="replace")
    prop = entries(GR)
    rec: dict = {"as_of": a.as_of, "prereg": "69a82584", "pins": PINS}

    # K1: the real index, retired with the proposal, drops exactly the seven
    full = GR.retire(RG.gate_index(REPO), retired={})          # the index with no retirement at all
    now = GR.retire(full)                                         # as the tree retires today
    after = GR.retire(now, retired=prop)
    dropped = sorted(set(now) - set(after))
    succ = sorted({p[4] for p in PROPOSED if p[4]})
    rec["K1"] = {"dropped": dropped, "successors_kept": all(s in after for s in succ),
                 "pass": dropped == sorted(p[0] for p in PROPOSED) and all(s in after for s in succ)}

    # K2: exactly one "not RULED" refusal per ruling-authority entry, none for meta_plants_fire
    ref = GR.refusals(REPO, ledger, retired=prop, accepted=AR.ACCEPTED)
    per = {g: [r for r in ref if r.startswith(g + ":")] for g in prop}
    rec["K2"] = {"refusals": ref,
                 "pass": all(len(per[g]) == 1 and "is not RULED by Hussain" in per[g][0] for g in SIX)
                 and per[META] == [] and len(ref) == 6}

    # K2-twin: the same entries against a synthetic ledger that RULES all six in addendum 9999
    twin_ledger = ("## Addendum 9999 — synthetic\n\nRULINGS: "
                   + " ".join(f"{pid} RULED by Hussain, \"yes\"." for _, pid, *_ in PROPOSED[:6]) + "\n")
    tref = GR.refusals(REPO, twin_ledger, retired=entries(GR, addendum=9999), accepted=AR.ACCEPTED)
    rec["K2_twin"] = {"refusals": tref, "pass": tref == []}

    # plants: each must draw its refusal
    def plant(over, accepted=None, needle=""):
        r = GR.refusals(REPO, twin_ledger, retired=entries(GR, override=over, addendum=9999),
                        accepted=AR.ACCEPTED if accepted is None else accepted)
        return {"refusals": r, "red": any(needle in x for x in r)}
    g780, g193, g994 = SIX[0], SIX[2], SIX[5]
    rec["P1"] = plant({g780: GR.Retirement("CL-1218", 1961, "2026-12-24", "SUPERSEDED", prop[g780].successor)},
                      needle="per gate")
    rec["P2"] = plant({g193: GR.Retirement("R-CL1218-3", 9999, "2026-12-24", "SUPERSEDED",
                                           S + "mc_rf193_readings_v9.py")}, needle="does not exist")
    rec["P3"] = plant({g780: GR.Retirement("R-CL1218-1", 9999, "2026-12-24", "SUPERSEDED", g193)},
                      needle="is itself retired")
    rec["P4"] = plant({}, accepted=set(AR.ACCEPTED) | {g994}, needle="one list may not accept")

    # K3 and K4: the census, read from the store up to the cut
    rows = []
    with open(a.store, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            day = r.get("on") or r.get("date")
            if day and day <= a.as_of:
                rows.append(r)
    gates = sorted(str(p.relative_to(REPO)).replace("\\", "/") for p in (REPO / "scripts").glob("mc_*.py"))
    c = GR.census(rows, gates, index=full, retired={**GR.RETIRED, **prop})
    rec["K3"] = {"orphaned": c["orphaned_by_retirement"], "pass": c["orphaned_by_retirement"] == []}
    base = GR.census(rows, gates, retired={})
    k4 = {}
    for s in succ:
        p = base["gates"].get(s, {})
        k4[s] = {"verdicts": p.get("verdicts"), "class": p.get("class"),
                 "pass": (p.get("verdicts") or {}).get("GREEN", 0) >= 1
                 and p.get("class") not in ("NEVER_GREEN", "NEVER_VERDICT")}
    rec["K4"] = k4
    rec["K4_declared_fail"] = [S + "mc_rcl978_1_round2.py"]

    plants_red = all(rec[k]["red"] for k in ("P1", "P2", "P3", "P4"))
    k4_ok = all(v["pass"] for s, v in k4.items() if s not in rec["K4_declared_fail"])
    green = rec["K1"]["pass"] and rec["K2"]["pass"] and rec["K2_twin"]["pass"] and plants_red and rec["K3"]["pass"] \
        and k4_ok
    rec["verdict"] = "GREEN" if green else "RED"
    print(json.dumps(rec, indent=1, sort_keys=True))
    print("VERDICT:", rec["verdict"])
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
