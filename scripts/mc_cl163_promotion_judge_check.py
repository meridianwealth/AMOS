"""MC gate for CL-163 — can component 41's re-pointed check come out the other
way, on worlds the REAL judge wrote, and does it stay quiet on healthy ones?

WORLDS. Each world is a temporary estate whose verdict ledger and stage
record are written by `forward_judge.run_cycle` itself — the writer the
nightly reads — over several days of one to three hourly cycles: a random
registry (some strategies with an F28 profile, some without), dial lessons
filed BEFORE a day's first cycle, lessons closed (so a demoted strategy is
reinstated), the tester progress rows the loop writes, and a T2 status
folded from the stage record as the station folds it (R-F50-2). Nothing in a
healthy world is hand-written where the real writer writes.

GREEN TWIN. Every healthy world must read GREEN on Q41.C1, Q41.A1 and
Q41.G1 (Q41.P1 waits by design): the false-alarm count is gated at 0.

RED PLANTS. Each plant changes ONE thing on a copy of a healthy world, and
must flip the lens that owns its clause in EVERY world where it applies:

  sameday     a dial lesson filed between two cycles of one day, on the
              REAL writer, then the day's superseding demote row dropped
              from the ledger — what the writer did before CL-169 was fixed
              (X1). The un-planted same-day world must read GREEN on C: it
              is the fixed writer's own GREEN twin.
  lastrow     the same world, and a later `hold` row superseding the
              day's demote, so the folded day reads hold on a demote day
              (X1, the folded-day leg; found by session -1d's F50 gate)
  promote     the forward judge writes a `promote`            (T2)
  heldalarm   a fired alarm held on a never-demoted strategy  (T5)
  badretire   a retirement naming a dial, not a stop-out      (T3)
  afterretire a verdict after the strategy retired            (T4)
  duplicate   two verdicts for one strategy-day               (T6)
  noact       a demote verdict with no stage-record act       (X2)
  station     T2 status not reflecting a demotion             (X3)
  phantom     T2 status claims a demotion the record lacks    (X3)
  unknown     T2 status in a state its writer cannot write    (X4)
  kat         a judge that promotes on precision alone        (K)
  kat2alarms  a judge that needs TWO alarms to demote         (K)
  katreturns  a judge that lets a returns-CUSUM demote        (K)
  peers       a judge that takes peer inputs                  (K)
  raised      the judge raised in the newest tester cycle     (A1)
  silent      the judge ran on a newer day, wrote no verdict  (A2)
  stale       the run is 3 days past the newest verdict day   (A3)
  uncovered   one registered strategy has no verdict that day (A4)
  blind       an open dial lesson from an earlier day, and the
              day's verdict says no dial was seen             (A5)
  ungrounded  a verdict without its thresholds in force       (G1)

THE OLD CHECK, MEASURED BESIDE IT. `legacy_c41` is the removed function,
verbatim in substance: it reads t2_status states against a set of five. It
is run on every plant so the record says what CL-163 cost.

Usage:  py -3.14 scripts/mc_cl163_promotion_judge_check.py [--seed N] [--worlds N]
Writes `artifacts/mc_cl163_promotion_judge_check.json` (fixed seeds only).
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import random
import shutil
import sys
import tempfile
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import promotion_judge_check as P  # noqa: E402
from adaptive_apex.testing import forward_judge as fj  # noqa: E402
from adaptive_apex.testing import promotion_judge as pj  # noqa: E402

ARTIFACT = os.path.join(REPO, "artifacts", "mc_cl163_promotion_judge_check.json")

R24 = {
    "red": ["sameday: a dial lesson filed between two cycles of one day on "
            "the REAL writer, its superseding row dropped, reads X1 RED",
            "lastrow: the same world with a later hold superseding the day's "
            "demote reads X1 RED", "promote", "heldalarm",
            "badretire", "afterretire", "duplicate", "noact", "station",
            "phantom", "unknown", "kat", "kat2alarms", "katreturns", "peers", "raised", "silent", "stale",
            "uncovered", "blind", "ungrounded"],
    "green": ["healthy worlds written by forward_judge.run_cycle over 3-8 "
              "days of 1-3 hourly cycles: 0 non-GREEN on Q41.C1, A1, G1",
              "the same worlds with a dial lesson filed between two cycles of "
              "the last day (CL-169's fixed writer): 0 non-GREEN on Q41.C1"],
    "same_path": "every plant is one change to a copy of a healthy world the "
                 "same real writer produced, read by the same load + lenses",
    "seeds": {"fixed": [20261009, 11], "fresh": "--seed <run day> on demand"},
}

PLANTS = [p.split(":")[0] for p in R24["red"]]
LENS_OF = {"sameday": "C", "lastrow": "C", "promote": "C", "heldalarm": "C", "badretire": "C",
           "afterretire": "C", "duplicate": "C", "noact": "C",
           "station": "C", "phantom": "C", "unknown": "C", "kat": "C", "kat2alarms": "C", "katreturns": "C",
           "peers": "C", "raised": "A", "silent": "A", "stale": "A",
           "uncovered": "A", "blind": "A", "ungrounded": "G"}
CLAUSE_OF = {"sameday": "X1", "lastrow": "X1", "promote": "T2", "heldalarm": "T5",
             "badretire": "T3", "afterretire": "T4", "duplicate": "T6",
             "noact": "X2", "station": "X3", "phantom": "X3", "unknown": "X4",
             "kat": "K", "kat2alarms": "K", "katreturns": "K", "peers": "K", "raised": "A1", "silent": "A2",
             "stale": "A3", "uncovered": "A4", "blind": "A5",
             "ungrounded": "G1"}


def legacy_c41(rec: P.Records) -> str:
    """The check CL-163 found, as it stood until 2026-10-09."""
    status = (rec.t2 or {}).get("status")
    if status is None:
        return "SKIPPED"
    known = {"HOLDING_AT_T1", "REFUSED", "PROMOTED", "DEMOTED", "HOLDING"}
    bad = [r for r in status.values() if r.get("state") not in known
           or not r.get("why")]
    return "AMBER" if bad else "GREEN"


# ------------------------------------------------------------- worlds

def _w(path, rows, mode="a"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _t2_from_events(root, as_of, include_same_day):
    evs = P.stream_jsonl(os.path.join(root, P.STAGE_EVENTS)) or []
    evs = [e for e in evs if e["on"] < as_of
           or (include_same_day and e["on"] == as_of)]
    stages = fj.fold_stages(evs)
    reg = P.stream_jsonl(os.path.join(root, P.REGISTRY)) or []
    status = {}
    for r in reg:
        st = stages.get(r["strategy_id"])
        if st is not None and (st.retired or st.stage == "T0"):
            status[r["strategy_id"]] = {
                "state": "RETIRED" if st.retired else "DEMOTED", "why": "fj"}
        else:
            status[r["strategy_id"]] = {"state": "HOLDING_AT_T1",
                                        "why": "T-R3 floor"}
    return {"as_of": as_of, "status": status}


def build_world(rng: random.Random, root: str, *, sameday: bool = False):
    """A healthy world, or (sameday=True) the same world with one dial lesson
    filed between two cycles of its last day. Returns (run_on, info)."""
    n = rng.randint(3, 7)
    days = [date(2026, 9, 1) + timedelta(d) for d in range(rng.randint(3, 8))]
    sids = [f"S-{i}" for i in range(n)]
    profiled = [s for s in sids if rng.random() < 0.7] or [sids[0]]
    reg = [{"strategy_id": s, "instrument": "I",
            "verified_on": str(days[0] if rng.random() < 0.8
                               else rng.choice(days))} for s in sids]
    _w(os.path.join(root, P.REGISTRY), reg, "w")
    _w(os.path.join(root, "data/loop_state/bg_passes.jsonl"),
       [{"strategy_id": s, "f28": {"cost_dial_bps": 10.0}} for s in profiled],
       "w")
    lessons_path = os.path.join(root, P.LESSONS)
    res_path = os.path.join(root, P.RESOLUTIONS)
    open_l: list = []
    k = 0
    info = {"sameday_target": None}
    for i, d in enumerate(days):
        on = d.isoformat()
        active = [r["strategy_id"] for r in reg if r["verified_on"] <= on]
        # BEFORE the day's first cycle: maybe close a lesson, maybe file one.
        if open_l and rng.random() < 0.3:
            lid = open_l.pop(rng.randrange(len(open_l)))
            _w(res_path, [{"lesson_id": lid, "resolved_on": on}])
        if active and rng.random() < 0.35:
            k += 1
            sid = rng.choice(active)
            lid = f"L{k}"
            _w(lessons_path, [{"lesson_id": lid, "kind": "REAL",
                               "strategy_id": sid, "date": on,
                               "cause": rng.choice(["cost crossed",
                                                    "delay crossed"])}])
            open_l.append(lid)
        cycles = rng.randint(1, 3)
        last = i == len(days) - 1
        if sameday and last:
            cycles = max(cycles, 2)
        for c in range(cycles):
            if sameday and last and c == 1:
                states = fj.fold_stages(
                    P.stream_jsonl(os.path.join(root, P.STAGE_EVENTS)) or [])
                cand = [s for s in profiled if s in active
                        and states.get(s, fj.StageState()).stage == "T1"]
                if cand:
                    sid = rng.choice(cand)
                    k += 1
                    _w(lessons_path, [{"lesson_id": f"L{k}", "kind": "REAL",
                                       "strategy_id": sid, "date": on,
                                       "cause": "cost crossed"}])
                    info["sameday_target"] = sid
            j = fj.run_cycle(root, on=on)
            _w(os.path.join(root, P.PROGRESS),
               [{"cycle_on": on, "forward_learning": {
                   "judge": {"counts": j["counts"],
                             "events_written": j["events_written"]}}}])
        t2 = _t2_from_events(root, on, include_same_day=cycles >= 2)
        with open(os.path.join(root, P.T2_STATUS), "w", encoding="utf-8") as fh:
            json.dump(t2, fh)
    run_on = (days[-1] + timedelta(rng.randint(0, P.ALIVE_MAX_AGE_DAYS))
              ).isoformat()
    return run_on, info


# ------------------------------------------------------------- plants

def _vrow(sid, on, verdict, ch=(), stage="T1", **over):
    r = {"shape": "verdict", "strategy_id": sid, "decided_on": on,
         "stage": stage, "verdict": verdict, "channels_fired": list(ch),
         "reason": "planted", "evidence": {"asked": {}}, "batch_id": "FJ-P",
         "thresholds_in_force": {"judge": fj.JUDGE_VERSION}}
    r.update(over)
    return r


def plant(name, rec: P.Records, rng: random.Random, run_on: str):
    """(records, run_on, judge) after ONE change, or None if inapplicable."""
    V = list(rec.verdicts or [])
    days = sorted({r["decided_on"] for r in V})
    last = days[-1]
    on_last = [r for r in V if r["decided_on"] == last]
    rep = lambda **kw: dataclasses.replace(rec, **kw)       # noqa: E731
    acts = {e["strategy_id"] for e in rec.events}
    if name == "promote":
        r = rng.choice(on_last)
        return rep(verdicts=[x for x in V if x is not r] +
                   [dict(r, verdict="promote", stage_after="T2")]), run_on, None
    if name == "heldalarm":
        cand = [r for r in on_last if r["strategy_id"] not in acts
                and r.get("stage") != "T0"]
        if not cand:
            return None
        r = rng.choice(cand)
        return rep(verdicts=[x for x in V if x is not r] +
                   [dict(r, channels_fired=["dial:cost"])]), run_on, None
    if name == "badretire":
        r = rng.choice(on_last)
        ev = {"event": "retire", "strategy_id": r["strategy_id"], "on": last,
              "stage_after": "retired"}
        return rep(verdicts=[x for x in V if x is not r] +
                   [dict(r, verdict="retire", channels_fired=["dial:cost"])],
                   events=rec.events + [ev]), run_on, None
    if name == "afterretire":
        if len(days) < 2:
            return None
        r = rng.choice([x for x in V if x["decided_on"] == days[-2]])
        ev = {"event": "retire", "strategy_id": r["strategy_id"],
              "on": days[-2], "stage_after": "retired"}
        return rep(verdicts=[x for x in V if x is not r] +
                   [dict(r, verdict="retire", channels_fired=["stopout"])],
                   events=rec.events + [ev]), run_on, None
    if name == "duplicate":
        return rep(verdicts=V + [dict(rng.choice(V))]), run_on, None
    if name == "noact":
        cand = [r for r in on_last if r["strategy_id"] not in acts]
        if not cand:
            return None
        r = rng.choice(cand)
        return rep(verdicts=[x for x in V if x is not r] +
                   [dict(r, verdict="demote", channels_fired=["dial:cost"])]
                   ), run_on, None
    if name in ("station", "phantom", "unknown"):
        t2 = json.loads(json.dumps(rec.t2))
        st = t2["status"]
        if name == "station":
            # owed at the station only where the record holds the act at
            # BOTH cuts the station can have seen; a demotion lifted on the
            # status day itself may read HOLDING truthfully (the check's
            # named limit: on that day a missed act and a seen reinstatement
            # look alike)
            held = P._fold(rec.events, before=t2["as_of"])
            thru = P._fold([e for e in rec.events if e["on"] <= t2["as_of"]])
            hit = [s for s, row in st.items() if row["state"] in
                   ("DEMOTED", "RETIRED") and held.get(s) in ("T0", "retired")
                   and thru.get(s) == held.get(s)]
            if not hit:
                return None
            st[rng.choice(hit)] = {"state": "HOLDING_AT_T1", "why": "x"}
        elif name == "phantom":
            hit = [s for s, row in st.items() if row["state"] ==
                   "HOLDING_AT_T1" and s not in acts]
            if not hit:
                return None
            st[rng.choice(hit)] = {"state": "DEMOTED", "why": "x"}
        else:
            st[rng.choice(sorted(st))] = {"state": "VIBING", "why": "x"}
        return rep(t2=t2), run_on, None
    if name == "kat":
        def broken(**kw):
            if kw["precision"].met:
                return pj.Verdict("promote", "T2", (), "precision alone")
            return pj.judge_promotion(**kw)
        return rec, run_on, broken
    if name == "kat2alarms":
        def two(**kw):
            fired = [c for c, v in kw["dial_cusums"].items() if v > kw["h"]]
            if len(fired) + len(kw["dials_crossed"]) == 1:
                kw = dict(kw, dial_cusums={}, dials_crossed=[])
            return pj.judge_promotion(**kw)
        return rec, run_on, two
    if name == "katreturns":
        def rets(**kw):
            if (kw.get("returns_cusum") or 0) > kw["h"]:
                return pj.Verdict("demote", "T0", ("returns",), "returns")
            return pj.judge_promotion(**kw)
        return rec, run_on, rets
    if name == "peers":
        def ranked(*, stage, dial_cusums, h, dials_crossed, stopout_breached,
                   precision, full_gate_met, returns_cusum=None,
                   decay_route=None, peers=()):
            return pj.judge_promotion(
                stage=stage, dial_cusums=dial_cusums, h=h,
                dials_crossed=dials_crossed, stopout_breached=stopout_breached,
                precision=precision, full_gate_met=full_gate_met,
                returns_cusum=returns_cusum, decay_route=decay_route)
        return rec, run_on, ranked
    if name == "raised":
        return rep(progress=rec.progress + [{"cycle_on": last,
                   "forward_learning": {"judge_error": "OSError: planted"}}]
                   ), run_on, None
    if name == "silent":
        nxt = (date.fromisoformat(last) + timedelta(1)).isoformat()
        return rep(progress=rec.progress + [{"cycle_on": nxt,
                   "forward_learning": {"judge": {"counts": {}}}}]), nxt, None
    if name == "stale":
        return rec, (date.fromisoformat(last) + timedelta(3)).isoformat(), None
    if name == "uncovered":
        r = rng.choice(on_last)
        return rep(verdicts=[x for x in V if x is not r]), run_on, None
    if name == "blind":
        if len(days) < 2:
            return None
        cand = [r for r in on_last if r["strategy_id"] not in acts]
        if not cand:
            return None
        r = rng.choice(cand)
        les = {"lesson_id": "L-BLIND", "kind": "REAL",
               "strategy_id": r["strategy_id"], "date": days[-2],
               "cause": "cost crossed"}
        r2 = dict(r, evidence={"asked": {"t_r7": P._NO_DIAL_SEEN}})
        return rep(lessons=rec.lessons + [les],
                   verdicts=[x for x in V if x is not r] + [r2]), run_on, None
    if name == "ungrounded":
        r = rng.choice(V)
        return rep(verdicts=[x for x in V if x is not r] +
                   [dict(r, thresholds_in_force={})]), run_on, None
    raise KeyError(name)


def lens(rec, run_on, judge=None):
    return {"C": P.correct(rec, judge=judge), "A": P.alive(rec, run_on),
            "G": P.grounded(rec)}


# --------------------------------------------------------------- run

def run(seed: int, worlds: int) -> dict:
    rng = random.Random(seed)
    base = tempfile.mkdtemp(prefix="mc_cl163_")
    healthy_fa = {"C": 0, "A": 0, "G": 0, "C_sameday": 0}
    sameday_green_worlds = 0
    fa_examples = []
    fired = {p: 0 for p in PLANTS}
    applicable = {p: 0 for p in PLANTS}
    clause_ok = {p: 0 for p in PLANTS}
    legacy_fired = {p: 0 for p in PLANTS}
    p_cases = {"absent": [0, 0], "present": [0, 0], "owed_seen": 0}
    try:
        for w in range(worlds):
            wseed = rng.randrange(2 ** 31)
            root = os.path.join(base, f"w{w}")
            run_on, _ = build_world(random.Random(wseed), root)
            rec = P.load(root)
            for k, (out, detail, _) in lens(rec, run_on).items():
                if out != "GREEN":
                    healthy_fa[k] += 1
                    if len(fa_examples) < 5:
                        fa_examples.append(f"w{w} {k}: {detail[:240]}")
            # P1, the stage pattern: owed from the first act. Its truth is
            # the world's own acts, so it is checked against that, three ways.
            acts = any(r["verdict"] != "hold" for r in rec.verdicts)
            want = "RED" if acts else "GREEN"
            p_cases["absent"][0] += 1
            if P.productive(rec, root=root)[0] == want:
                p_cases["absent"][1] += 1
            if acts:
                vs = os.path.join(root, P.VINDICATION_STORE)
                open(vs, "w").close()
                p_cases["present"][0] += 1
                if P.productive(rec, root=root)[0] == "SKIPPED":
                    p_cases["present"][1] += 1
                os.remove(vs)
                p_cases["owed_seen"] += 1
            prng = random.Random(wseed ^ 0x5EED)
            s_world = None
            for p in PLANTS:
                if p == "sameday":
                    sroot = os.path.join(base, f"s{w}")
                    s_run_on, info = build_world(random.Random(wseed), sroot,
                                                 sameday=True)
                    if info["sameday_target"] is None:
                        continue
                    srec = P.load(sroot)
                    s_world = (srec, s_run_on, info["sameday_target"])
                    out, detail, _ = P.correct(srec)
                    sameday_green_worlds += 1
                    if out != "GREEN":
                        healthy_fa["C_sameday"] += 1
                        if len(fa_examples) < 5:
                            fa_examples.append(f"s{w} C: {detail[:240]}")
                    tgt = info["sameday_target"]
                    sday = max(r["decided_on"] for r in srec.verdicts)
                    keep = [r for r in srec.verdicts if not (
                        r["strategy_id"] == tgt and r["decided_on"] == sday
                        and isinstance(r.get("supersedes"), dict))]
                    if len(keep) == len(srec.verdicts):
                        continue
                    got = (dataclasses.replace(srec, verdicts=keep),
                           s_run_on, None)
                elif p == "lastrow":
                    if s_world is None:
                        continue
                    srec, s_run_on, tgt = s_world
                    sday = max(r["decided_on"] for r in srec.verdicts)
                    sup = [r for r in srec.verdicts
                           if r["strategy_id"] == tgt and r["decided_on"] == sday
                           and isinstance(r.get("supersedes"), dict)]
                    if not sup:
                        continue
                    evening = dict(sup[-1], verdict="hold", channels_fired=[],
                                   stage="T0", batch_id="FJ-P-evening",
                                   supersedes={"previous_verdict":
                                               sup[-1]["verdict"],
                                               "previous_batch_id":
                                               sup[-1]["batch_id"],
                                               "why": "planted"})
                    got = (dataclasses.replace(
                        srec, verdicts=srec.verdicts + [evening]),
                        s_run_on, None)
                else:
                    got = plant(p, rec, prng, run_on)
                    if got is None:
                        continue
                prec, prun, judge = got
                applicable[p] += 1
                out, detail, _ = lens(prec, prun, judge)[LENS_OF[p]]
                if out != "GREEN":
                    fired[p] += 1
                if f"[{CLAUSE_OF[p]}]" in detail or (
                        p == "ungrounded" and out == "RED"):
                    clause_ok[p] += 1
                if legacy_c41(prec) != "GREEN":
                    legacy_fired[p] += 1
    finally:
        shutil.rmtree(base, ignore_errors=True)
    plants = {p: {"applicable": applicable[p], "fired": fired[p],
                  "own_clause": clause_ok[p],
                  "legacy_c41_fired": legacy_fired[p]} for p in PLANTS}
    ran = [p for p in PLANTS if applicable[p] > 0]
    ok = (all(v == 0 for v in healthy_fa.values())
          and len(ran) == len(PLANTS)
          and p_cases["absent"][0] == p_cases["absent"][1]
          and p_cases["present"][0] == p_cases["present"][1]
          and p_cases["owed_seen"] > 0
          and sameday_green_worlds > 0
          and all(plants[p]["fired"] == plants[p]["applicable"]
                  and plants[p]["own_clause"] == plants[p]["applicable"]
                  for p in ran))
    return {"seed": seed, "worlds": worlds, "healthy_false_alarms": healthy_fa,
            "sameday_green_worlds": sameday_green_worlds,
            "productive_stage": p_cases,
            "false_alarm_examples": fa_examples, "plants": plants,
            "plants_ran": len(ran), "plants_declared": len(PLANTS),
            "legacy_c41_plants_caught": sum(1 for p in ran
                                            if plants[p]["legacy_c41_fired"]),
            "verdict": "GREEN" if ok else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=60)
    a = ap.parse_args(argv)
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    runs = [run(s, a.worlds) for s in seeds]
    verdict = "GREEN" if all(r["verdict"] == "GREEN" for r in runs) else "RED"
    report = {"gate": "mc_cl163_promotion_judge_check", "verdict": verdict,
              "statement": (f"{verdict}: {runs[0]['plants_ran']} of "
                            f"{runs[0]['plants_declared']} plants ran on every "
                            "seed" if all(r['plants_ran'] == r['plants_declared']
                                          for r in runs) else
                            f"{verdict}: not every plant ran"),
              "runs": runs}
    print(json.dumps(report, indent=1))
    if a.seed is None:
        os.makedirs(os.path.dirname(ARTIFACT), exist_ok=True)
        with open(ARTIFACT, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=1, sort_keys=True)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
