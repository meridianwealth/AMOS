"""MC gate (a replay) for R-CL990-1 (F118 / CL-990): what would WITHHOLDING each G-GROWN gate (interim (i')) have
saved on the record, and what verdicts would it have hidden?

Pre-registered in research/R-CL990-1-breach-cures-four-steps.md, section "4. Step 4a — pre-registration (committed
before the gate script exists)", commit 7cfa1b41, as re-registered in section "4b. Step 4a (round 2)",
commit ddec74fd, for the R24 literal form only, before this file was written. Read only: it reads
data/governance/gate_verdicts.jsonl of the LIVE tree (governance/live_root), rows dated through 2026-11-30.

Per gate: rows of every source and side from the entry's recorded date (gate_budgets.entries) through 2026-11-30;
the withhold window starts on the first day of a TIMEOUT whose seconds reached the budget. saved_h = the window's
seconds / 3600; hidden_green, hidden_red = its GREEN and RED rows; finished_share = (green + red) / runs.
DECISION: finished_share <= 0.10 and hidden_red == 0 -> WITHHOLD-CANDIDATE; hidden_red > 0 -> RUN-ON (HIDES RED);
else RUN-ON. PLANTS: P-ALLOUT, P-ANSWERS (its twin), P-HIDESRED, P-WINDOW, P-RECONCILE (291.9 +/- 0.2 gate-h).

    py -3.14 scripts/mc_rcl990_1_withhold_replay_r2.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Mapping, Sequence

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["P-ALLOUT: one breach then 19 TIMEOUTs reads WITHHOLD-CANDIDATE, saved 20 x 1000.5 s, hidden 0/0",
            "P-HIDESRED: P-ALLOUT with one RED reads RUN-ON (HIDES RED) though its finished share is 1/20"],
    "green": "P-ANSWERS: the same gate and breach, the 19 later rows GREEN at 400 s, reads RUN-ON (hidden_green 19)",
    "same_path": "every plant and every live gate goes through one function, withhold_reading(rows, budget, recorded)",
    "decision": "finished_share <= 0.10 and hidden_red == 0 -> WITHHOLD-CANDIDATE; hidden_red > 0 -> RUN-ON "
                "(HIDES RED); else RUN-ON",
    "seeds": {"fixed": "none: a deterministic replay of gate_verdicts.jsonl rows through 2026-11-30",
              "fresh": "not applicable: a later snapshot is the fresh leg"},
}
GROWN = ("scripts/mc_hunt_by_shape.py", "scripts/mc_f12_station.py", "scripts/mc_f102_averaged_trading.py",
         "scripts/mc_f100_vault_readers.py")
RUN_ON_DAY = "2026-11-30"
SHARE_BAR = 0.10
RECONCILE_H, RECONCILE_TOL = 291.9, 0.2
#: round 1 (c3d7e1b3) as it printed, declared in section 4b; round 2 states whether it equals them
ROUND1 = {"mc_hunt_by_shape": "WITHHOLD-CANDIDATE", "mc_f12_station": "RUN-ON (HIDES RED)",
          "mc_f102_averaged_trading": "RUN-ON (HIDES RED)", "mc_f100_vault_readers": "RUN-ON"}
ROUND1_SAVED_H = 32.7
WITHHOLD, RUN_ON, RUN_ON_RED, NO_BREACH = ("WITHHOLD-CANDIDATE", "RUN-ON", "RUN-ON (HIDES RED)",
                                           "NO BREACH IN WINDOW")


def _day(r: Mapping) -> str:
    return str(r.get("date") or r.get("on") or "")


def withhold_reading(rows: Sequence[Mapping], budget: float, recorded: str, run_on: str = RUN_ON_DAY) -> dict:
    """One gate's reading. `rows` are that gate's rows (any source, any side)."""
    win = sorted((r for r in rows if recorded <= _day(r) <= run_on), key=_day)
    breach = [_day(r) for r in win if r.get("verdict") == "TIMEOUT" and float(r.get("seconds") or 0) >= budget]
    if not breach:
        return {"reading": NO_BREACH, "first_breach": None, "runs": 0, "saved_h": 0.0, "hidden_green": 0,
                "hidden_red": 0, "finished_share": None, "red_digests": []}
    first = breach[0]
    w = [r for r in win if _day(r) >= first]
    green = sum(r.get("verdict") == "GREEN" for r in w)
    red_rows = [r for r in w if r.get("verdict") == "RED"]
    share = (green + len(red_rows)) / len(w)
    reading = RUN_ON_RED if red_rows else (WITHHOLD if share <= SHARE_BAR else RUN_ON)
    return {"reading": reading, "first_breach": first, "runs": len(w),
            "saved_h": round(sum(float(r.get("seconds") or 0) for r in w) / 3600.0, 4),
            "hidden_green": green, "hidden_red": len(red_rows), "finished_share": round(share, 4),
            "red_digests": sorted({str(r.get("gate_digest") or "")[:12] for r in red_rows}),
            "verdicts": {v: sum(r.get("verdict") == v for r in w) for v in sorted({str(r.get("verdict")) for r in w})}}


def _plant_rows(later: str, n_red: int = 0) -> List[dict]:
    rows = [{"date": "2026-11-05", "verdict": "TIMEOUT", "seconds": 1000.5}]
    for i in range(19):
        d = f"2026-11-{6 + i % 20:02d}"
        if later == "TIMEOUT":
            v, s = ("RED", 300.0) if i < n_red else ("TIMEOUT", 1000.5)
        else:
            v, s = "GREEN", 400.0
        rows.append({"date": d, "verdict": v, "seconds": s})
    return rows


def plants() -> Dict[str, bool]:
    b, rec = 1000.0, "2026-11-01"
    allout = withhold_reading(_plant_rows("TIMEOUT"), b, rec)
    answers = withhold_reading(_plant_rows("GREEN"), b, rec)
    hides = withhold_reading(_plant_rows("TIMEOUT", n_red=1), b, rec)
    extra = ([{"date": "2026-11-02", "verdict": "GREEN", "seconds": 400.0} for _ in range(5)]
             + [{"date": "2026-12-01", "verdict": "GREEN", "seconds": 400.0} for _ in range(5)])
    window = withhold_reading(_plant_rows("TIMEOUT") + extra, b, rec)
    return {
        "P-ALLOUT": (allout["reading"] == WITHHOLD and abs(allout["saved_h"] - 20 * 1000.5 / 3600) <= 0.01
                     and allout["hidden_green"] == 0 and allout["hidden_red"] == 0),
        "P-ANSWERS": answers["reading"] == RUN_ON and answers["hidden_green"] == 19,
        "P-HIDESRED": hides["reading"] == RUN_ON_RED and hides["finished_share"] <= SHARE_BAR,
        "P-WINDOW": window == allout,
    }


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance.live_root import live_root
    from adaptive_apex.health import gate_budgets as GB
    utf8_stdio()
    store = Path(live_root()) / "data" / "governance" / "gate_verdicts.jsonl"
    rows = [r for r in GB.load_rows(str(store)) if _day(r) and _day(r) <= RUN_ON_DAY]
    src = (REPO / GB.GATES_REL).read_text(encoding="utf-8")
    ents = {e.gate: e for e in GB.entries(RG.GATE_BUDGETS_S, src, RG.GATE_BUDGETS_MEASURED_ON)}
    by: Dict[str, List[dict]] = {}
    for r in rows:
        by.setdefault(str(r.get("gate") or ""), []).append(r)

    pl = plants()
    readings, _undated = GB.read([ents[g] for g in GROWN], rows, RUN_ON_DAY)
    reader_h = sum(x.hours for x in readings)
    pl["P-RECONCILE"] = abs(reader_h - RECONCILE_H) <= RECONCILE_TOL
    print(f"plants {pl}")
    print(f"reader's TIMEOUT-under-budget gate-h for the four: {reader_h:.2f} (pre-registered {RECONCILE_H})")

    per = {}
    for g in GROWN:
        e = ents[g]
        rd = withhold_reading(by.get(g, []), e.budget, e.recorded_on)
        per[g] = rd
        print(f"  {Path(g).stem}: budget {e.budget} s recorded {e.recorded_on}; first breach {rd['first_breach']}; "
              f"runs {rd['runs']} {rd.get('verdicts', {})}; saved {rd['saved_h']:.1f} gate-h; hidden GREEN "
              f"{rd['hidden_green']} RED {rd['hidden_red']} {rd['red_digests']}; finished share "
              f"{rd['finished_share']}; READING {rd['reading']}")
    record = {"gate": "mc_rcl990_1_withhold_replay", "R24": R24, "plants": pl, "reader_h": round(reader_h, 2),
              "per_gate": {Path(g).stem: {k: v for k, v in r.items()} for g, r in per.items()}}
    print("record " + json.dumps({"reader_h": record["reader_h"],
                                  "readings": {k: v["reading"] for k, v in record["per_gate"].items()}}))
    if not all(pl.values()):
        print("GATE UNSOUND: a plant failed; no verdict is read")
        return 1
    cands = [Path(g).stem for g, r in per.items() if r["reading"] == WITHHOLD]
    saved = sum(per[g]["saved_h"] for g in GROWN if per[g]["reading"] == WITHHOLD)
    kind = ("ALL FOUR" if len(cands) == 4 else "NONE" if not cands else "SPLIT")
    same = ({k: v["reading"] for k, v in record["per_gate"].items()} == ROUND1 and f"{saved:.1f}" == f"{ROUND1_SAVED_H:.1f}")
    print(f"round 1 (c3d7e1b3, declared in section 4b): {'EQUAL' if same else 'DIFFERENT'}")
    print(f"VERDICT {kind}: WITHHOLD-CANDIDATE {cands or 'none'}; their saved gate-h {saved:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
