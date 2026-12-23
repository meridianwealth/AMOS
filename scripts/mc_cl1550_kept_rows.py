"""CL-1550 gate (F272 / R-CL1550-1, session A1): does the provisional admission keep exactly the builds Hussain
kept (ledger 0766b79b: a build touching Sharia screening, live orders or money), reading the kept kinds over the
rows still OPEN and over the build's declared reach, and not over rows already built?

Pre-registration: research/R-CL1550-1-kept-kinds-over-open-rows.md section 9 (26712fe5). Runs on the SHIPPED
path: `provisional_build.admit_self_resolved` and `provisional_build.admit`, the note and readiness readers
stubbed READY (the four steps are not what is tested). Each plant replaces one decision on the same worlds.

    py -3.14 scripts/mc_cl1550_kept_rows.py

Prints to stdout only; writes nothing.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import provisional_build as PB  # noqa: E402

# Every figure chosen a priori (no data fitted), as pre-registered: each world kind occurs in roughly a tenth or
# more of the draws; a plant is RED when it is wrong on at least 5% of worlds (the CL-989 / CL-1043 bar).
R24 = {"N": 600, "SEEDS": (1550, 20261223), "ROWS": (1, 5), "P_BUILT": 0.4, "P_WORDS": 0.2, "P_STRUCT": 0.1,
       "P_REACH": 0.15, "P_UNREAD": 0.10, "BAR": 0.05,
       "red": ["P1 RAW-ROWS (O2): every unfolded row, built rows too, no reach; must fail C2",
               "P2 STRUCT-CARRY (O3): open rows plus built rows keeping by structure, no reach; must fail C2",
               "P3 ROWS-ONLY (O1 alone): open rows, no reach; must fail C3"],
       "green": ["SHIPPED agrees with planted truth on every world (C1 = 1.0); C4 unreadable open row keeps"],
       "same_path": "plants and SHIPPED score the SAME worlds (one rng per seed)",
       "seeds": {"fixed": [1550], "fresh": [20261223]}}

KEPT_FILE = "adaptive_apex/runtime/sizing_engine.py"     # matches KEPT_LOCI (runtime/sizing)
PLAIN_FILE = "tools/report_printer.py"


def _cells(rid: str, kind: str):
    fault = {"words": "a reader of the position sizing record", "struct": "**[LIVE]** a reader of a record",
             "none": "**[TOOLING]** a reader of a record"}[kind]
    return [f"| **{rid}** ", fault, "tools/report_printer.py", "today", "evidence", "why", "eng", "no", "—",
            "OPEN"]


def world(rng: random.Random, i: int, force_unread: bool) -> dict:
    n = rng.randint(*R24["ROWS"])
    rows = []
    for j in range(n):
        rid = f"CL-{i * 10 + j}"
        built = rng.random() < R24["P_BUILT"]
        u = rng.random()
        kind = "words" if u < R24["P_WORDS"] else "struct" if u < R24["P_WORDS"] + R24["P_STRUCT"] else "none"
        rows.append({"id": rid, "built": built, "kind": kind, "unread": False})
    if force_unread:
        opens = [r for r in rows if not r["built"]] or rows[:1]
        opens[0]["built"], opens[0]["unread"], opens[0]["kind"] = False, True, "none"
    reach = [KEPT_FILE if rng.random() < R24["P_REACH"] else PLAIN_FILE]
    opens = [r for r in rows if not r["built"]]
    truth = any(r["unread"] or r["kind"] != "none" for r in opens) or any(PB._LOCUS.search(f) for f in reach)
    return {"rows": rows, "reach": reach, "truth": truth, "has_open": bool(opens), "forced": force_unread}


def _map(rows):
    return {r["id"]: (None if r["unread"] else _cells(r["id"], r["kind"])) for r in rows}


def _kept(adm) -> bool:
    return any("three kinds Hussain kept" in w for w in adm.refusals)


def readings(w: dict) -> dict:
    opens = [r for r in w["rows"] if not r["built"]]
    note = "research/R-planted.md"
    text = " ".join(r["id"] for r in w["rows"])
    kw = dict(text_of=lambda p: text, ready=lambda p: (True, []), clears={}, claimant="GATE")
    shipped_s = PB.admit_self_resolved("F0-GATE", _map(opens), [note], touched=w["reach"], **kw)
    shipped_r = PB.admit("F0-GATE", [opens[0]["id"]], _map(opens), [note], touched=w["reach"], **kw)
    carry = opens + [r for r in w["rows"] if r["built"] and r["kind"] == "struct"]
    return {
        "SHIPPED": _kept(shipped_s),
        "SHIPPED_ADMIT": _kept(shipped_r),
        "P1": _kept(PB.admit_self_resolved("F0-GATE", _map(w["rows"]), [note], **kw)),
        "P2": _kept(PB.admit_self_resolved("F0-GATE", _map(carry), [note], **kw)),
        "P3": _kept(PB.admit_self_resolved("F0-GATE", _map(opens), [note], **kw)),
    }


def run(seed: int) -> dict:
    rng = random.Random(seed)
    worlds = []
    for i in range(R24["N"]):
        w = world(rng, i, rng.random() < R24["P_UNREAD"])
        if w["has_open"]:
            w["read"] = readings(w)
            worlds.append(w)
    n = len(worlds)
    out = {"seed": seed, "worlds": n}
    for name in ("SHIPPED", "SHIPPED_ADMIT", "P1", "P2", "P3"):
        agree = sum(w["read"][name] == w["truth"] for w in worlds) / n
        fk = sum(w["read"][name] and not w["truth"] for w in worlds) / n
        miss = sum((not w["read"][name]) and w["truth"] for w in worlds) / n
        out[name] = {"C1_agree": round(agree, 4), "C2_false_keep": round(fk, 4), "C3_miss": round(miss, 4)}
    forced = [w for w in worlds if w["forced"]]
    out["C4"] = {"forced_unread_worlds": len(forced), "kept_by_shipped": sum(w["read"]["SHIPPED"] for w in forced)}
    s, b = out["SHIPPED"], R24["BAR"]
    sa = out["SHIPPED_ADMIT"]
    out["verdict"] = {
        "C1": s["C1_agree"] == 1.0 and sa["C1_agree"] == 1.0,
        "C2": s["C2_false_keep"] == 0 and out["P1"]["C2_false_keep"] >= b and out["P2"]["C2_false_keep"] >= b,
        "C3": s["C3_miss"] == 0 and out["P3"]["C3_miss"] >= b,
        "C4": len(forced) > 0 and out["C4"]["kept_by_shipped"] == len(forced),
    }
    return out


def main() -> int:
    import json
    results = [run(s) for s in R24["SEEDS"]]
    for r in results:
        print(json.dumps(r, indent=1))
    ok = all(all(r["verdict"].values()) for r in results)
    print("GATE", "GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
