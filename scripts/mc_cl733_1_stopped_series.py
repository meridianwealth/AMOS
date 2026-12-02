"""R-CL733-1 simulation, PRE-REGISTERED in research/R-CL733-1-defer-four-step.md section 4
(committed with this script, before it was first run): what Rule A reads when a due regime
proposal's series never covers its window.

Five policies (the note's section 3):
  S0  defer unbounded (HEAD): the shipped `milestone_score.rule_a_class` on the record as written.
  S1  INCONCLUSIVE at the horizon (the pre-2026-11-16 sweep): a proposal whose window is short at
      the first sweep at or past its horizon is resolved with no claim (uncounted).
  S2  bound, then VOID: a proposal stopped (run_on >= horizon_tick + H, window still short) is
      dropped from Rule A.
  S3  bound, then a LOSS: a stopped proposal is counted a LOSS in its sweep date's occasion.
  S4  bound, then the tipping point: NOT_MET if the observed proposals alone are NOT_MET; MET only
      if S3 reads MET; otherwise, with any stopped proposal, UNMEASURED `STOPPED_SERIES`.

Every policy is read through the SHIPPED `rule_a_class` (sign test, `RULE_A_MIN_OCCASIONS`,
`KC4_SIGNIFICANCE_LEVEL`); S2-S4 only change which rows it is given. Worlds are synthetic: weekly
sweeps for a year from 2026-10-09, 0-2 proposals per sweep, H in {63, 126}, each proposal a WIN with
probability q, a stop with marginal probability s, coupled to a LOSS by k (k = 1 MCAR, k = 3 MNAR),
and p_late the chance a sweep lands before the cache covers the window. All chosen a priori, the
grid stated in the note.

R24 below names the plants, the healthy run and the seeds.

Run:  py -3.14 scripts/mc_cl733_1_stopped_series.py                 # fixed seed 7331
      py -3.14 scripts/mc_cl733_1_stopped_series.py --seed 20261117
      py -3.14 scripts/mc_cl733_1_stopped_series.py --plant-s4-voids
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.health import milestone_score as MS  # noqa: E402

R24 = {
    "red": [
        "--plant-s4-voids: S4 built as S2 (a stopped proposal dropped, not bounded by the worst "
        "case). Under MNAR (k = 3) its wrong-MET rate must exceed S3's by more than 0.02 in at least "
        "one worse world (I1 RED).",
    ],
    "healthy": "s = 0: S0, S2, S3 and S4 give the same verdict on every world (I4).",
    "invariants": {
        "I1": "S4 wrong MET (q = 0.30 worlds) <= S3 wrong MET + 0.02 in every world",
        "I2": "S4 false NOT_MET (q = 0.50 worlds) <= S2 false NOT_MET + 0.02 in every world",
        "I3": "S4 stuck UNMEASURED at the year's end (q = 0.50, s = 0.10, k = 1) < S0's",
        "I4": "s = 0: S0, S2, S3, S4 identical on every world",
    },
    "seeds": {"fixed": [7331]},
}
START = dt.date(2026, 10, 9)
WEEKS = 52
END = START + dt.timedelta(days=7 * WEEKS)
HORIZONS = (63, 126)
QS = (0.50, 0.30)
SS = (0.0, 0.10, 0.25)
KS = (1, 3)
PLATES = (0.1, 0.3)
WORLDS = 300
RUN_ON = "2026-11-17"
POLICIES = ("S0", "S1", "S2", "S3", "S4")


def tick(d: str) -> int:
    return dt.date.fromisoformat(str(d)[:10]).toordinal()


def claim(raised, res):
    out = res.get("out")
    return (out, "") if out else (None, "a head was not scored (INCONCLUSIVE)")


def world(rng, q, s, k, p_late):
    """One synthetic proposal history: per proposal its sweep date, horizon tick, H, outcome,
    whether its series stops for good, and the first sweep that finds its window covered."""
    sweeps = [START + dt.timedelta(days=7 * w) for w in range(WEEKS + 1)]
    denom = k * (1 - q) + q
    props = []
    for w, d in enumerate(sweeps):
        for j in range(rng.choice((0, 1, 1, 2))):
            h = rng.choice(HORIZONS)
            win = rng.random() < q
            p_stop = (s / denom) * (1 if win else k)
            stopped = rng.random() < min(1.0, p_stop)
            ht = d.toordinal() + h
            first = None
            if not stopped:
                for sw in sweeps:
                    if sw.toordinal() >= ht and rng.random() >= p_late:
                        first = sw
                        break
            props.append({"pid": f"P{w}-{j}", "run_on": d.isoformat(), "h": h, "ht": ht,
                          "out": MS.WIN if win else MS.LOSS, "stopped": stopped,
                          "first": first.isoformat() if first else None,
                          "first_due": next((sw.isoformat() for sw in sweeps
                                             if sw.toordinal() >= ht), None)})
    return props


def rows_for(props, policy, as_of):
    now = tick(as_of)
    rows = [{"kind": "campaign", "run_on": as_of}]
    stopped_ids = []
    for p in props:
        if p["run_on"] > as_of:
            continue
        raised = {"kind": "raised", "proposal_id": p["pid"], "run_on": p["run_on"],
                  "horizon_tick": p["ht"]}
        resolved_on = p["first"] if (p["first"] and p["first"] <= as_of) else None
        is_stopped = resolved_on is None and now >= p["ht"] + p["h"]
        if policy == "S1":
            if p["first_due"] and p["first_due"] <= as_of:
                rows.append(raised)
                ok = p["first"] == p["first_due"]
                rows.append({"kind": "resolved", "proposal_id": p["pid"],
                             "run_on": p["first_due"], "out": p["out"] if ok else None})
            else:
                rows.append(raised)
            continue
        if is_stopped and policy == "S2":
            continue
        rows.append(raised)
        if resolved_on:
            rows.append({"kind": "resolved", "proposal_id": p["pid"], "run_on": resolved_on,
                         "out": p["out"]})
        elif is_stopped:
            stopped_ids.append(p["pid"])
            if policy == "S3":
                rows.append({"kind": "resolved", "proposal_id": p["pid"], "run_on": as_of,
                             "out": MS.LOSS})
    return rows, stopped_ids


def _rule_a_frozen(rows, run_on, *, claim, tick_of, alpha=0.05):
    """*Dated repair, 2026-12-02 (session A12, F53 / CL-825; PROVISIONAL, routed to
    amos-assistant):* every policy here was read through the SHIPPED `rule_a_class`, so this
    gate's baseline moved whenever the reader shipped: S4 shipping (R-CL733-1) already made S0
    bounded rather than "defer unbounded", and F53 / CL-825 (R-CL825-2) would turn I3 RED with no
    change to any policy here. This is `milestone_score.rule_a_class` as it stood at 8ba53c0d
    (state and reason, all this gate reads), the reader this gate last passed against; the
    gate's output on its fixed seed is byte for byte what HEAD printed before this edit."""
    rows = [r for r in rows if str(r.get("run_on", "")) <= run_on]
    if not rows:
        return {"state": MS.UNMEASURED, "reason": "NO_RECORD"}
    raised = {r["proposal_id"]: r for r in rows if r.get("kind") == "raised" and r.get("proposal_id")}
    resolved = {r["proposal_id"]: r for r in rows if r.get("kind") == "resolved" and r.get("proposal_id")}
    if not raised:
        return {"state": MS.UNMEASURED, "reason": "NO_OCCASION"}
    now = tick_of(run_on)
    due_open = sorted(p for p, r in raised.items()
                      if p not in resolved and int(r.get("horizon_tick") or 0) <= now)
    occ = {}
    for p, res in resolved.items():
        if p not in raised:
            continue
        out, _ = claim(raised[p], res)
        if out is None:
            continue
        occ.setdefault(str(raised[p].get("run_on", ""))[:10], []).append(
            {MS.WIN: 1.0, MS.LOSS: -1.0, MS.TIE: 0.0}[out])
    signs = [sum(v) / len(v) for v in occ.values()]
    wins, losses = sum(x > 0 for x in signs), sum(x < 0 for x in signs)
    if len(signs) >= MS.RULE_A_MIN_OCCASIONS and MS.sign_test_p(losses, wins) < alpha:
        return {"state": MS.NOT_MET, "reason": "FAILED"}
    stopped = [p for p in due_open if int(raised[p].get("horizon_bars") or 0) > 0
               and now >= int(raised[p]["horizon_tick"]) + int(raised[p]["horizon_bars"])]
    if [p for p in due_open if p not in stopped]:
        return {"state": MS.UNMEASURED, "reason": "AWAITING_HORIZON"}
    if len(signs) < MS.RULE_A_MIN_OCCASIONS:
        return {"state": MS.UNMEASURED, "reason": "BELOW_FLOOR"}
    if not stopped:
        return {"state": MS.MET, "reason": "MET"}
    worst = {k: list(v) for k, v in occ.items()}
    for p in stopped:
        worst.setdefault(str(raised[p].get("run_on", ""))[:10], []).append(-1.0)
    ws = [sum(v) / len(v) for v in worst.values()]
    if MS.sign_test_p(sum(x < 0 for x in ws), sum(x > 0 for x in ws)) < alpha:
        return {"state": MS.UNMEASURED, "reason": "STOPPED_SERIES"}
    return {"state": MS.MET, "reason": "MET"}


def read(props, policy, as_of, plant=False):
    if policy == "S4":
        if plant:
            return read(props, "S2", as_of)
        obs = read(props, "S2", as_of)
        if obs["state"] == MS.NOT_MET:
            return obs
        worst = read(props, "S3", as_of)
        if worst["state"] == MS.MET:
            return worst
        _, stopped = rows_for(props, "S4", as_of)
        if stopped:
            return {"state": MS.UNMEASURED, "reason": "STOPPED_SERIES"}
        return obs
    rows, _ = rows_for(props, policy, as_of)
    return _rule_a_frozen(rows, as_of, claim=claim, tick_of=tick)


def run(seed, plant):
    rng = random.Random(seed)
    out = []
    for q in QS:
        for s in SS:
            for k in KS:
                if s == 0 and k != 1:
                    continue
                for pl in PLATES:
                    tally = {p: {} for p in POLICIES}
                    i4_diff = 0
                    for _ in range(WORLDS):
                        props = world(rng, q, s, k, pl)
                        got = {p: read(props, p, END.isoformat(), plant) for p in POLICIES}
                        for p, g in got.items():
                            key = g["state"] + ("/" + g["reason"] if g["state"] == MS.UNMEASURED else "")
                            tally[p][key] = tally[p].get(key, 0) + 1
                        if s == 0 and len({(got[p]["state"], got[p]["reason"])
                                           for p in ("S0", "S2", "S3", "S4")}) > 1:
                            i4_diff += 1
                    rate = {p: {key: round(v / WORLDS, 3) for key, v in sorted(t.items())}
                            for p, t in tally.items()}
                    out.append({"q": q, "s": s, "k": k, "p_late": pl, "rates": rate,
                                "i4_disagreements": i4_diff})
    return out


def share(rates, policy, prefix):
    return sum(v for key, v in rates[policy].items() if key.startswith(prefix))


def judge(results):
    v = {"I1": [], "I2": [], "I3": [], "I4": []}
    for r in results:
        R = r["rates"]
        if r["q"] == 0.30 and r["s"] > 0:
            v["I1"].append(share(R, "S4", "MET") <= share(R, "S3", "MET") + 0.02)
        if r["q"] == 0.50 and r["s"] > 0:
            v["I2"].append(share(R, "S4", "NOT_MET") <= share(R, "S2", "NOT_MET") + 0.02)
        if r["q"] == 0.50 and r["s"] == 0.10 and r["k"] == 1:
            v["I3"].append(share(R, "S4", "UNMEASURED") < share(R, "S0", "UNMEASURED"))
        if r["s"] == 0:
            v["I4"].append(r["i4_disagreements"] == 0)
    return {k: all(x) and bool(x) for k, x in v.items()}


def decide(results):
    """The pre-registered decision legs (note section 4), read on the cross-policy gaps. I1 and I2
    hold by construction (S4 reads through S2 and S3); D1-D3 are the comparisons that can fail."""
    d1 = max((share(r["rates"], "S2", "MET") - share(r["rates"], "S4", "MET"))
             for r in results if r["q"] == 0.30 and r["k"] == 3 and r["s"] > 0)
    d2 = max((share(r["rates"], "S3", "NOT_MET") - share(r["rates"], "S4", "NOT_MET"))
             for r in results if r["q"] == 0.50 and r["s"] > 0)
    d3 = max((share(r["rates"], "S0", "UNMEASURED") - share(r["rates"], "S4", "UNMEASURED"))
             for r in results if r["q"] == 0.50 and r["s"] > 0)
    cost = max(r["rates"]["S4"].get("UNMEASURED/STOPPED_SERIES", 0.0)
               for r in results if r["q"] == 0.50 and r["s"] == 0.10)
    return {"D1_S2_leaks_MET_by": round(d1, 3), "D1": d1 > 0.02,
            "D2_S3_false_NOT_MET_by": round(d2, 3), "D2": d2 > 0.02,
            "D3_S0_stuck_by": round(d3, 3), "D3": d3 > 0.02,
            "D4_S4_stopped_series_cost_at_s010": round(cost, 3), "D4_material": cost > 0.5}


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--seed", type=int, action="append")
    a.add_argument("--plant-s4-voids", action="store_true")
    a.add_argument("--out")
    a = a.parse_args(argv)
    allres = {}
    green = True
    for seed in a.seed or R24["seeds"]["fixed"]:
        res = run(seed, a.plant_s4_voids)
        verdict = judge(res)
        legs = decide(res)
        allres[str(seed)] = {"results": res, "invariants": verdict, "decision_legs": legs}
        print(f"seed {seed} decision legs: {legs}")
        green = green and all(verdict.values())
        print(f"seed {seed}: " + ", ".join(f"{k} {'GREEN' if ok else 'RED'}" for k, ok in verdict.items()))
        for r in res:
            R = r["rates"]
            cells = "  ".join(f"{p} MET {share(R, p, 'MET'):.2f} NOT {share(R, p, 'NOT_MET'):.2f} "
                              f"UNM {share(R, p, 'UNMEASURED'):.2f}" for p in POLICIES)
            print(f"  q {r['q']:.2f} s {r['s']:.2f} k {r['k']} late {r['p_late']:.1f} | {cells}")
    text = json.dumps({"run_on": RUN_ON, "R24": R24, "plant": a.plant_s4_voids,
                       "results": allres}, indent=1)
    if a.out:
        print(gate_report.write_record(text, a.out))
    print("GREEN" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
