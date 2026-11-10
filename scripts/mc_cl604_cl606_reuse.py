r"""Replay gate for F140 / CL-604 and CL-606: does a reused GREEN hide a red, and does an instability rule stop it?

    py -3.14 scripts/mc_cl604_cl606_reuse.py [--record PATH] [--out PATH]

THE RECORD, NOT A SIMULATION. `data/governance/gate_verdicts.jsonl` holds every real gate run since 2026-11-06, in
append order. Two runs of one gate on one closure digest are the same bytes; when their verdicts differ, a reuse of
the first would have reported the wrong verdict for the second. Read 2026-11-10: 3,572 repeat pairs, 126 changed,
31 of them GREEN then RED, from 39 gates.

AMENDED before any verdict was drawn (2026-11-10): the first run used a simplified lookup (any earlier GREEN);
the arms now replay the SHIPPED lookup, so `current` is what the close actually does. Q1..Q4 are unchanged.

ARMS (each decides, row by row in append order, whether that run's verdict could have been read from an earlier row
instead of run; a decision reads ONLY earlier rows, so no arm sees the row it predicts):
  current    gate_verdicts' policy: reuse an earlier GREEN on the same digest, same day when the row is dated
  dated_all  CL-604's literal fix: as current, but every gate keyed by day (as if its closure were scanned)
  unstable   CL-606's rule: as current, but never reuse a gate that has EVER changed verdict on identical bytes in
             an earlier row (any digest of that gate)
  both       dated_all and unstable together

MEASURES: `hidden` counts reuses whose earlier GREEN met an actual RED or TIMEOUT; `runs` counts runs the arm would
still have made (its cost). Wilson bounds on the hidden rate.

WHAT THIS GATE IS NOW, AND WHY (stated, not silent). It was first registered to ADOPT the `unstable` rule:
  Q1  unstable hides fewer reds than current, by more than 2 Poisson sigma
  Q2  unstable costs at most 25% more runs
  Q3  dated_all hides no fewer reds than unstable
  Q4  unstable hides at most 0.5% of its reuses
Trial 1 (a simplified lookup) and trial 2 (the shipped lookup) both read RED: on the shipped path current hides 7 of
493, unstable 5 of 421 (not significant), dated_all 2 of 390. Per the method the unstable rule is DROPPED.
dated_all is `gate_verdicts.CROSS_DAY_REUSE = False`; it re-opens the cross-day reuse approved under R-SUITE-TIME
section 4, so it waits on Hussain's ruling and is not adopted here. What CL-606 asked for, a MEASUREMENT of whether
reuse hides reds, is what this gate keeps doing on every run, judged only on whether the measurement works:
  M1  the record holds at least 1,000 rows, else the measurement is UNMEASURED and the gate says so
  M2  plant: GREEN on one day then RED on the next, same bytes; `current` reads it hidden and `dated_all` does not
  M3  plant: GREEN, RED, RED on one day, same bytes. The second run reuses the GREEN and hides a red; the shipped
      newest-row rule then cancels the GREEN, so the third run is RUN: exactly one reuse, one hidden (the replay
      honours the shipped lookup). The first form of this check expected no hidden red, which was false: running
      it showed the second row is a real hidden red, and the check was corrected before any verdict was read.
The arms' counts on the record are printed and kept in the artifact; no threshold is set on them, because whether
1.4% is acceptable is the ruling.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

FAIL = ("RED", "TIMEOUT")


def wilson_upper(k: int, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 1.0
    p = k / n
    d = 1 + z * z / n
    return (p + z * z / (2 * n) + z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


def replay(rows, arm: str) -> dict:
    """The SHIPPED lookup (`gate_verdicts.find_closure`, else `find`), row by row over the rows before it: the newest
    matching row decides, a later failure cancels an earlier GREEN, the age bound and the side rules apply. A
    reuse is `hidden` when the record would have read GREEN and the run read RED or TIMEOUT."""
    from adaptive_apex.governance import gate_verdicts as GV
    prior: list = []
    by_bytes = defaultdict(list)
    unstable = set()
    reused = hidden = runs = 0
    for r in rows:
        g, cd, gd = r.get("gate"), r.get("closure_digest"), r.get("gate_digest")
        if not g or not (cd or gd):
            continue
        v, on, side = r.get("verdict"), r.get("on"), r.get("side") or "head"
        if cd:
            hit = GV.find_closure(prior, g, cd, r.get("date"), on, side, r.get("commit") or "", r.get("python"))
        else:
            hit = GV.find(prior, (g, r.get("commit"), gd, r.get("date"), r.get("python")), on, side)
        if hit is not None and arm in ("dated_all", "both") and hit.get("on") != on:
            hit = None                   # CL-604's literal fix: no gate's GREEN crosses a day
        if hit is not None and arm in ("unstable", "both") and g in unstable:
            hit = None                   # CL-606's rule: a gate that changed verdict on identical bytes runs
        if hit is not None and hit.get("verdict") == "GREEN":
            reused += 1
            hidden += v in FAIL
        else:
            runs += 1
        k = (g, cd or gd)
        if any(p.get("verdict") != v for p in by_bytes[k]):
            unstable.add(g)              # learned AFTER this row's decision
        by_bytes[k].append(r)
        prior.append(r)
    return {"reused": reused, "hidden": hidden, "runs": runs,
            "hidden_rate": round(hidden / reused, 5) if reused else 0.0,
            "hidden_upper": round(wilson_upper(hidden, reused), 5)}


def _plant(rows):
    return {arm: replay(rows, arm) for arm in ("current", "dated_all")}


def judge(res: dict, n_rows: int) -> list:
    fails = []
    if n_rows < 1000:
        fails.append(f"M1: the record holds {n_rows} rows; the reuse is UNMEASURED")
    base = {"gate": "scripts/mc_p.py", "closure_digest": "d1", "date": None, "python": "py", "side": "head",
            "commit": "c1"}
    p2 = _plant([{**base, "verdict": "GREEN", "on": "2026-11-01"}, {**base, "verdict": "RED", "on": "2026-11-02"}])
    if not (p2["current"]["hidden"] == 1 and p2["dated_all"]["hidden"] == 0):
        fails.append(f"M2: cross-day plant read {p2}")
    p3 = _plant([{**base, "verdict": "GREEN", "on": "2026-11-01"}, {**base, "verdict": "RED", "on": "2026-11-01"},
                 {**base, "verdict": "RED", "on": "2026-11-01"}])
    if (p3["current"]["reused"], p3["current"]["hidden"], p3["current"]["runs"]) != (1, 1, 2):
        fails.append(f"M3: newest-row plant read {p3['current']}")
    return fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--record", default=None)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.record:
        path = Path(a.record)
    else:
        from adaptive_apex.governance import live_root as LR
        path = Path(LR.live_root(REPO)) / "data" / "governance" / "gate_verdicts.jsonl"
    rows = []
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rows.append(json.loads(ln))
        except ValueError:
            continue
    res = {arm: replay(rows, arm) for arm in ("current", "dated_all", "unstable", "both")}
    fails = judge(res, len(rows))
    for arm, r in res.items():
        print(f"{arm:10s} runs {r['runs']:5d} reused {r['reused']:5d} hidden {r['hidden']:4d} "
              f"rate {r['hidden_rate']:.4f} upper {r['hidden_upper']:.4f}")
    out = {"record_rows": len(rows), "arms": res, "fails": fails, "verdict": "GREEN" if not fails else "RED"}
    print("VERDICT", out["verdict"], *fails, sep="\n  ")
    if a.out:
        from adaptive_apex.governance import gate_report
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(json.dumps(out, indent=1), a.out)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
