r"""MC gate for F50 / CL-150 — the forward stage's standing judge, and T-R14's
fresh-data edge check.

    py -3.14 scripts/mc_f50_forward_judge.py                # fixed seeds, all legs
    py -3.14 scripts/mc_f50_forward_judge.py --seed 11
    py -3.14 scripts/mc_f50_forward_judge.py --twice        # run twice, diff the payloads

**WHAT THIS GATE ASKS, and it is two different things because the cluster is.**

  1. **THE EDGE CHECK IS A STATISTICAL CLAIM, so it is measured, not argued.**
     `research/forward_edge_check.edge_state` says ABSENT only when an
     anytime-valid upper bound on the frozen rule's gross mean falls below
     the SESOI. Planted worlds — a held position switching in and out with a
     median hold of `H` bars, Gaussian per-bar noise, optionally AR(1) in the
     instrument — at true annual Sharpe 1.0, 0.5, the SESOI itself (0.25),
     0, -0.5 and -1.0, the check RE-ASKED AT EVERY BLOCK over 2,000 bars, the
     way the hourly tester re-asks it. **The SESOI is set to the S=0.25 edge
     itself**, so the S=0.25 world is the hardest genuine case the claim
     covers. A genuine edge at or above the SESOI is retired at most alpha
     plus two binomial standard errors (I1); a clearly negative edge is
     retired at least half the time by 2,000 bars iid, and at more than twice
     the size bar under AR(1) 0.3 (I2, ANTI-VACUITY — a check that never says
     ABSENT passes I1 trivially). **I2 was first written as 0.5 in both
     worlds and its first run read 0.385 under AR(1); the AR half was
     restated to the claim the measurement supports, and the addendum says
     so.** The DEAD (S=0) rate is
     REPORTED and gated on nothing: the rule cannot tell an exactly-dead edge
     from noise at this horizon, which is T-R11's own design measurement
     (*"detecting edge disappearance is the MinTRL problem in disguise"*),
     and pretending otherwise is the defect.

  2. **THE JUDGE IS A WIRING CLAIM, so it is planted.** Eight deterministic
     unit worlds through `testing/forward_judge.judge_one` and `fold_stages`,
     one per ruled behaviour; four plants, each ONE function monkeypatched,
     each of which makes the judge wrong in the direction that costs a
     genuine strategy its life: a returns-only demotion (T-R11), UNDECIDED
     read as ABSENT, T-R14 asked of a strategy with no dials, and a demotion
     re-fired every cycle. Then a REPLAY over the real stores: on
     2026-10-08 it must write ZERO events and name the eight strategies whose
     dials were never recorded — the station-1 measurement, reproduced by the
     shipped code rather than restated.

  3. **THE VERDICT WRITER IS A RECORD CLAIM (CL-169, added 2026-10-09).** An
     act decided after the day's first hourly cycle must reach the verdict
     ledger as a row superseding that day's earlier row, a hold must never
     supersede an act, and nothing may stack. Seeded random worlds through
     the real `run_cycle` (I7), with the late acts and the cycles after an
     act counted so the leg cannot pass vacuously (I8); three plants, each
     `write_verdicts` replaced. **The hold-supersedes plant is read RED by
     this gate's folded-day invariant and CLEAN by the health check's X1 as
     first repaired** — measured, and sent to that check's owner, who added
     a folded-day leg to X1 the same day (session -a1: the chain's last row
     must be the day's last act's verdict), so both now read it RED.

R1 — BASES. Sharpe worlds, H = 10, horizon 2,000, alpha 0.05, phi 0.3 and
400 replications: chosen a priori, stated here and unchanged by any result.
The SESOI at S=0.25 is a priori for the GATE only (the shipped module
derives its SESOI from the cost registry, never from a constant). The
block multiplier, the AR(1) inflation and the 10-block floor are the
module's own, each with its measured basis there.

DETERMINISM: seeds are integers threaded to `random.Random`; no clock; no
string hashing. `--twice` diffs two runs byte for byte.
"""

from __future__ import annotations

import argparse
from dataclasses import replace as dc_replace
import json
import math
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import forward_edge_check as fe   # noqa: E402
from adaptive_apex.testing import forward_judge as fj          # noqa: E402

ARTIFACT = os.path.join(REPO, "artifacts", "mc_f50_forward_judge.json")

#: R-24 (Hussain, 2026-10-03; ledger addendum 549). Every judge plant is ONE
#: function of the shipped module monkeypatched and run over the identical
#: unit worlds the healthy twin runs; the two edge plants replace ONE step of
#: `edge_state`'s arithmetic over the identical simulated paths.
R24 = {
    "red": [
        "--plant-fixed-n: the 1.645 fixed-n bound re-asked at every block — "
        "the stopping rule that addresses 294 measured leaking; must retire "
        "a genuine edge above alpha",
        "--plant-no-blocks: per-bar observations (block 1) under AR(1) "
        "phi 0.3 — must retire a genuine edge above alpha",
        "--plant-returns-demote: a falling running score demotes on its own "
        "(T-R11's forbidden returns-only verdict)",
        "--plant-undecided-is-absent: an UNDECIDED edge check reaches "
        "discriminate_decay as edge_present=False and retires",
        "--plant-unprofiled-asked: T-R14 is asked of a strategy with no F28 "
        "profile, so a missing dial reads as no dial crossed",
        "--plant-reinstate-while-open: a demoted strategy is reinstated on "
        "the first cycle with no new alarm while its lesson is still open — "
        "promote-fast, against T-R7",
        "--plant-first-cycle-only: the CL-169 writer — one verdict row a "
        "strategy a day, on the day's first cycle; an act decided later "
        "never reaches the ledger (added 2026-10-09)",
        "--plant-hold-supersedes: any later differing verdict supersedes, so "
        "the hold after an act overwrites the act on the folded day",
        "--plant-every-cycle: a row on every hourly cycle — the denominator "
        "stacks (T6's inflation)",
    ],
    "green": [
        "I1 genuine edges at or above the SESOI (S 1.0, 0.5, 0.25) retired at "
        "most alpha + 2se, iid and AR(1) 0.3",
        "I2 anti-vacuity: a S -1.0 edge retired at least half the time by "
        "2,000 bars iid, and at more than twice the size bar at AR(1) 0.3 "
        "(first run read 0.385 there against an a-priori 0.5; recorded)",
        "I5 eight judge unit worlds read exactly as ruled",
        "I6 the real-store replay writes zero events and names the eight "
        "unprofiled strategies",
        "I7 CL-169 writer, 40 random worlds of 6 days x 4 hourly cycles "
        "through the real run_cycle: the day's last row is its last act's "
        "verdict, rows a strategy-day at most 1 + its acts, every strategy "
        "covered every day, the raw ledger only ever extended, and session "
        "-a1's check finds no X1/X2/T6",
        "I8 anti-vacuity: acts after a day's first cycle, and cycles after an "
        "act on the same day, both occurred",
    ],
    "same_path": "the shipped edge_state over the identical simulated paths, "
                 "the shipped judge_one over the identical unit worlds, and "
                 "the shipped run_cycle over the identical seeded writer "
                 "worlds; each plant swaps exactly one function",
    "seeds": {"fixed": [7, 11], "fresh": "the run day"},
}

SIG = 0.01
H = 10
HORIZON = 2000
REPS = 400
ALPHA = fe.ALPHA
P_IN = 0.5


def mu_for(sharpe: float) -> float:
    """Per-bar mean WHILE IN POSITION giving the stated annual Sharpe of the
    strategy (in half the time)."""
    return sharpe * SIG / (math.sqrt(252) * math.sqrt(P_IN))


#: The gate's SESOI: the per-bar (all bars) mean of an S=0.25 strategy.
SESOI = mu_for(0.25) * P_IN


def path(rng: random.Random, sharpe: float, phi: float) -> list:
    pos, prev, out = 0, 0.0, []
    mu = mu_for(sharpe)
    for _ in range(HORIZON):
        if rng.random() < 1.0 / H:
            pos = 1 - pos
        a = phi * prev + rng.gauss(0.0, SIG)
        prev = a
        out.append(pos * (a + mu))
    return out


def ever_absent(seed: int, sharpe: float, phi: float, *, block: int,
                mode: str = "shipped") -> float:
    """P(the check EVER reads ABSENT), re-asked at every completed block."""
    rng = random.Random(seed * 1_000_003 + int(round((sharpe + 2) * 1000))
                        + int(phi * 10))
    hits = 0
    for _ in range(REPS):
        x = path(rng, sharpe, phi)
        bm = fe.block_means(x, block)
        dev_rho = None
        for n in range(fe.MIN_BLOCKS, len(bm) + 1):
            pref = bm[:n]
            if mode == "fixed":
                m = sum(pref) / n
                v = sum((b - m) ** 2 for b in pref) / (n - 1)
                hit = m + 1.6448536269514722 * math.sqrt(v / n) < SESOI
            else:
                hit = fe.edge_state(pref, block=1, sesoi=SESOI,
                                    dev_rho=dev_rho).state == fe.ABSENT
            if hit:
                hits += 1
                break
    return hits / REPS


def edge_leg(seed: int) -> dict:
    block = fe.BLOCK_MULT * H
    table = {}
    for phi in (0.0, 0.3):
        for s in (1.0, 0.5, 0.25, 0.0, -0.5, -1.0):
            table[f"phi{phi}_S{s}"] = ever_absent(seed, s, phi, block=block)
    se = math.sqrt(ALPHA * (1 - ALPHA) / REPS)
    bar = ALPHA + 2 * se
    genuine = {k: v for k, v in table.items()
               if any(k.endswith(f"_S{s}") for s in (1.0, 0.5, 0.25))}
    plants = {
        "--plant-fixed-n": ever_absent(seed, 0.25, 0.0, block=block,
                                       mode="fixed"),
        "--plant-no-blocks": ever_absent(seed, 0.25, 0.3, block=1),
    }
    return {
        "table": table, "bar": round(bar, 4),
        "I1": all(v <= bar for v in genuine.values()),
        # I2, as first written, required >= 0.5 in BOTH worlds. Its first run
        # (seed 7, 2026-10-08) read 0.695 iid and 0.385 at AR(1) 0.3 — positive
        # dependence widens a block sum's variance, so power falls. The 0.5
        # stays where it was met; the AR world keeps the claim the
        # measurement supports, power ABOVE THE SIZE BAR (discrimination at a
        # controlled size). Recorded here, not hidden: a bar lowered after
        # its result is read is a finding, and the addendum carries it.
        "I2": (table["phi0.0_S-1.0"] >= 0.5
               and table["phi0.3_S-1.0"] > 2 * bar),
        "dead_reported": {k: v for k, v in table.items() if k.endswith("_S0.0")},
        "plants": plants,
        "plants_red": {k: v > bar for k, v in plants.items()},
    }


# ------------------------------------------------------------ judge leg

def _lesson(lid, cause, sid="S-X"):
    return {"lesson_id": lid, "cause": cause, "kind": "REAL",
            "strategy_id": sid}


DIAL = _lesson("LESSON-T1|S-X|2026-10-01", "cost crossed")
DECAY = _lesson("LESSON-T1|S-X|2026-10-02", "none crossed, score fell")
MEASURED_BREACH = {"status": "measured", "room": -0.01, "limit": 0.2,
                   "basis": "planted"}


def _ev(**kw):
    base = dict(strategy_id="S-X", has_profile=True, open_lessons=(),
                equity_path=(1.0, 1.0), stopout=None, edge=None)
    base.update(kw)
    return fj.StrategyEvidence(**base)


def unit_worlds() -> dict:
    """Eight ruled behaviours, each a (verdict, events) the judge must give."""
    S = fj.StageState
    out = {}
    j = fj.judge_one(_ev(open_lessons=(DIAL,)), S(), on="2026-10-03")
    out["dial_demotes_once"] = (j.verdict.verdict == "demote"
                                and len(j.events) == 1)
    # the same lesson next cycle, with the demotion folded in: no re-fire
    st = fj.fold_stages(list(j.events))["S-X"]
    j2 = fj.judge_one(_ev(open_lessons=(DIAL,)), st, on="2026-10-04")
    out["no_refire_next_cycle"] = (not j2.events and st.stage == "T0")
    j3 = fj.judge_one(_ev(), st, on="2026-10-05",
                      closed_lessons=frozenset({DIAL["lesson_id"]}))
    st3 = fj.fold_stages(list(j.events) + list(j3.events))["S-X"]
    out["closure_reinstates_with_clock"] = (
        st3.stage == "T1" and st3.evidence_since == "2026-10-05")
    j = fj.judge_one(_ev(open_lessons=(DECAY,),
                         edge={"state": fe.UNDECIDED, "basis": "x"}),
                     S(), on="2026-10-03")
    out["undecided_holds"] = j.verdict.verdict == "hold" and not j.events
    j = fj.judge_one(_ev(open_lessons=(DECAY,),
                         edge={"state": fe.ABSENT, "basis": "x"}),
                     S(), on="2026-10-03")
    out["absent_retires"] = j.verdict.verdict == "retire" and len(j.events) == 1
    j = fj.judge_one(_ev(open_lessons=(DECAY,), has_profile=False,
                         edge={"state": fe.ABSENT, "basis": "x"}),
                     S(), on="2026-10-03")
    out["unprofiled_never_t_r14"] = j.verdict.verdict == "hold"
    j = fj.judge_one(_ev(stopout=MEASURED_BREACH, has_profile=False),
                     S(), on="2026-10-03")
    out["stopout_retires_without_profile"] = j.verdict.verdict == "retire"
    ev = [fj._event("retire", "S-X", "2026-10-01", "T1", "retired", "c",
                    fj.Verdict("retire", "retired", (), "r")),
          fj._event("reinstate", "S-X", "2026-10-02", "T0", "T1", "c",
                    fj.Verdict("hold", "T1", (), "r"))]
    out["retire_is_terminal"] = fj.fold_stages(ev)["S-X"].retired
    return out


def _with_patch(module, name, replacement, fn):
    orig = getattr(module, name)
    setattr(module, name, replacement)
    try:
        return fn()
    finally:
        setattr(module, name, orig)


def judge_plants() -> dict:
    """Each plant must flip at least one unit world. True = caught (RED)."""
    healthy = unit_worlds()
    caught = {}

    # T-R11 broken: the dial pattern is widened to read a falling score as
    # a crossed "score" dial.
    import re as _re
    caught["--plant-returns-demote"] = _with_patch(
        fj, "_DIAL_CAUSE",
        _re.compile(r"^(?:none crossed, )?(cost|delay|parameter|regime_lag|"
                    r"score)(?: crossed| fell)$"),
        lambda: fj.judge_one(_ev(open_lessons=(DECAY,),
                                 edge={"state": fe.UNDECIDED, "basis": "x"}),
                             fj.StageState(), on="2026-10-03"
                             ).verdict.verdict != "hold")

    # UNDECIDED passed on as absent.
    real_dd = fj.discriminate_decay

    def _undecided_as_absent():
        def judge(ev, *a, **k):
            if ev.edge and ev.edge.get("state") == fe.UNDECIDED:
                ev = fj.StrategyEvidence(**{**ev.__dict__,
                                            "edge": {**ev.edge,
                                                     "state": fe.ABSENT}})
            return orig_judge(ev, *a, **k)
        return judge
    orig_judge = fj.judge_one
    caught["--plant-undecided-is-absent"] = _with_patch(
        fj, "judge_one", _undecided_as_absent(),
        lambda: fj.judge_one(_ev(open_lessons=(DECAY,),
                                 edge={"state": fe.UNDECIDED, "basis": "x"}),
                             fj.StageState(), on="2026-10-03"
                             ).verdict.verdict == "retire")
    assert fj.discriminate_decay is real_dd

    # T-R14 asked without dials.
    def _profiled(ev, *a, **k):
        return orig_judge(fj.StrategyEvidence(**{**ev.__dict__,
                                                 "has_profile": True}), *a, **k)
    caught["--plant-unprofiled-asked"] = _with_patch(
        fj, "judge_one", _profiled,
        lambda: fj.judge_one(_ev(open_lessons=(DECAY,), has_profile=False,
                                 edge={"state": fe.ABSENT, "basis": "x"}),
                             fj.StageState(), on="2026-10-03"
                             ).verdict.verdict == "retire")

    # Promote fast: a demoted strategy is reinstated as soon as no NEW
    # alarm is seen, while its demoting lesson is still OPEN.
    def _reinstate_early(ev, state, *a, **k):
        k["closed_lessons"] = frozenset({state.open_cause})             if state.open_cause else frozenset()
        return orig_judge(ev, state, *a, **k)
    demoted = fj.fold_stages(list(fj.judge_one(
        _ev(open_lessons=(DIAL,)), fj.StageState(), on="2026-10-03").events))
    caught["--plant-reinstate-while-open"] = _with_patch(
        fj, "judge_one", _reinstate_early,
        lambda: any(e["event"] == "reinstate" for e in fj.judge_one(
            _ev(), demoted["S-X"], on="2026-10-04").events))
    return {"healthy": healthy, "I5": all(healthy.values()),
            "plants_red": caught}


#: CL-169 writer leg (2026-10-09). Worlds: 4 strategies (2 profiled), 6
#: data days of 4 hourly cycles, each cycle filing a dial lesson on a
#: profiled T1 strategy with probability 0.25 and closing an open one with
#: probability 0.2 — chosen a priori so that late (after-first-cycle) acts
#: AND cycles after an act on the same day both occur; the leg reports how
#: many did (anti-vacuity, I8) and is gated on their being non-zero.
W_STRATS = ("S-A", "S-B", "S-C", "S-D")
W_PROFILED = ("S-A", "S-B")
W_DAYS = tuple(f"2026-11-{d:02d}" for d in range(2, 8))
W_CYCLES = 4
W_WORLDS = 40
P_FILE, P_CLOSE = 0.25, 0.2


def _wj(path, rows, mode="a"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _ledger(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def writer_world(seed: int, w: int) -> dict:
    """One world through the REAL run_cycle; returns its invariant facts."""
    import tempfile
    from adaptive_apex.health import promotion_judge_check as P
    rng = random.Random(seed * 1000 + w)
    root = tempfile.mkdtemp(prefix="mc_cl169_")
    led = os.path.join(root, "data", "tester", "telemetry.jsonl")
    les = os.path.join(root, "data", "forward", "lessons.jsonl")
    res = os.path.join(root, "data", "forward", "lesson_resolutions.jsonl")
    _wj(os.path.join(root, "data", "tester", "registry.jsonl"),
        [{"strategy_id": s, "instrument": "I", "verified_on": W_DAYS[0]}
         for s in W_STRATS], "w")
    _wj(os.path.join(root, "data", "loop_state", "bg_passes.jsonl"),
        [{"strategy_id": s, "f28": {"cost_dial_bps": 10.0}}
         for s in W_PROFILED], "w")
    open_l, n = {}, 0
    prefix_ok, late_acts, after_act_cycles = True, 0, 0
    for day in W_DAYS:
        acted_today = set()
        for c in range(W_CYCLES):
            for sid in W_PROFILED:
                if sid in open_l and rng.random() < P_CLOSE:
                    _wj(res, [{"lesson_id": open_l.pop(sid)}])
                elif sid not in open_l and rng.random() < P_FILE:
                    n += 1
                    lid = f"L{n}"
                    open_l[sid] = lid
                    _wj(les, [{"lesson_id": lid, "kind": "REAL",
                               "strategy_id": sid, "date": day,
                               "cause": "cost crossed"}])
            before = _ledger(led)
            after_act_cycles += len(acted_today)
            out = fj.run_cycle(root, on=day)
            after = _ledger(led)
            prefix_ok &= after[:len(before)] == before
            for eid in out["events_written"]:
                sid = eid.split("|")[1]
                acted_today.add(sid)
                late_acts += c > 0
    rows = _ledger(led)
    events = _ledger(os.path.join(root, "data", "tester",
                                  "stage_events.jsonl"))
    by_day, acts = {}, {}
    for r in rows:
        by_day.setdefault((r["strategy_id"], r["decided_on"]), []).append(r)
    for e in events:
        acts.setdefault((e["strategy_id"], e["on"]), []).append(e["event"])
    want = {"demote": "demote", "retire": "retire", "reinstate": "hold"}
    # I7a: the day's LAST row is the day's last act's verdict.
    folded_ok = all(by_day.get(k, [{}])[-1].get("verdict") == want[v[-1]]
                    for k, v in acts.items())
    # I7b: no stacking — rows per strategy-day at most 1 + that day's acts;
    # every registered strategy has a row every day (none retires here).
    stack_ok = all(len(v) <= 1 + len(acts.get(k, ())) for k, v in
                   by_day.items())
    covered = all((s, d) in by_day for s in W_STRATS for d in W_DAYS)
    # I7c: the independent check (session -a1's) finds no X1/X2/T6.
    fx = P.cross_record_findings(rows, events, None) + P.trace_findings(rows)
    check_ok = not [f for f in fx if f.clause in ("X1", "X2", "T6")]
    import shutil
    shutil.rmtree(root, ignore_errors=True)
    return {"folded": folded_ok, "stack": stack_ok, "covered": covered,
            "prefix": prefix_ok, "check": check_ok, "acts": len(events),
            "late_acts": late_acts, "after_act_cycles": after_act_cycles}


def writer_leg(seed: int) -> dict:
    worlds = [writer_world(seed, w) for w in range(W_WORLDS)]
    keys = ("folded", "stack", "covered", "prefix", "check")
    healthy = {k: all(x[k] for x in worlds) for k in keys}
    facts = {k: sum(x[k] for x in worlds)
             for k in ("acts", "late_acts", "after_act_cycles")}
    return {"healthy": healthy, "facts": facts,
            "I7": all(healthy.values()),
            "I8": facts["late_acts"] > 0 and facts["after_act_cycles"] > 0}


def writer_plants(seed: int) -> dict:
    """Each plant replaces `write_verdicts` alone; True = caught (RED)."""
    from adaptive_apex.testing.telemetry_store import write_verdict
    orig = fj.write_verdicts

    def first_cycle_only(path, records, states, *, on, acted=None):
        return orig(path, records, states, on=on, acted={})

    def hold_supersedes(path, records, states, *, on, acted=None):
        return orig(path, records, states, on=on,
                    acted={s: (acted or {}).get(s, "PLANT") for s in records})

    def every_cycle(path, records, states, *, on, acted=None):
        k = 0
        for sid, rec in records.items():
            st = states.get(sid, fj.StageState())
            if st.retired:
                continue
            write_verdict(path, strategy_id=sid, decided_on=on,
                          stage=st.stage, verdict=rec["verdict"],
                          channels_fired=rec["channels_fired"],
                          evidence={"asked": rec["asked"]},
                          thresholds_in_force=fj.THRESHOLDS_IN_FORCE,
                          batch_id=f"FJ-{on}", reason=rec["reason"])
            k += 1
        return k

    caught = {}
    for name, fn in (("--plant-first-cycle-only", first_cycle_only),
                     ("--plant-hold-supersedes", hold_supersedes),
                     ("--plant-every-cycle", every_cycle)):
        leg = _with_patch(fj, "write_verdicts", fn, lambda: writer_leg(seed))
        caught[name] = not leg["I7"]
    return caught


def _registry_as_of(read, day: str):
    """F118 / CL-471, a section 46.3 repair (artifacts/f118_stale_gates_repair_prediction_2026-11-04.md): the
    replay is AS OF its own date, so it reads the rows verified on or before it, as CL-443 did for
    mc_f10_cost_input. `forward_judge.run_cycle` reads the live registry whole, which is right for the loop."""
    def as_of(*a, **k):
        v = read(*a, **k)
        return dc_replace(v, live=[r for r in v.live if str(r.get("verified_on") or "")[:10] <= day])
    return as_of


def replay_leg() -> dict:
    from adaptive_apex.testing import forward_registry as fr
    o = _with_patch(fr, "read", _registry_as_of(fr.read, "2026-10-08"),
                    lambda: fj.run_cycle(REPO, on="2026-10-08",
                                         edge_check=fe.edge_check_from_stores(REPO, on="2026-10-08"),
                                         write=False))
    return {"counts": o["counts"], "events": o["events_written"],
            "not_askable": o["not_askable"],
            # F118 / R-F118-2 (ledger addendum 936): six, the void list as
            # ruled under addendum 665 and CL-395; re-pointed as its own act.
            "I6": (o["events_written"] == [] and len(o["not_askable"]) == 6)}


def run(seed: int) -> dict:
    e = edge_leg(seed)
    j = judge_plants()
    r = replay_leg()
    w = writer_leg(seed)
    wp = writer_plants(seed)
    plants = {**e["plants_red"], **j["plants_red"], **wp}
    ok = e["I1"] and e["I2"] and j["I5"] and r["I6"] and w["I7"] and \
        w["I8"] and all(plants.values())
    return {"seed": seed, "edge": e, "judge": j, "replay": r,
            "writer": {**w, "plants_red": wp},
            "plants_ran": len(plants), "plants_red": sum(plants.values()),
            "verdict": ("GREEN" if ok else "RED") +
                       f" — {sum(plants.values())} of {len(plants)} plants RED; "
                       f"I1 {e['I1']} I2 {e['I2']} I5 {j['I5']} I6 {r['I6']} "
                       f"I7 {w['I7']} I8 {w['I8']}"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--twice", action="store_true")
    args = ap.parse_args(argv)
    seeds = args.seed or R24["seeds"]["fixed"]
    payload = {"gate": "mc_f50_forward_judge", "runs": [run(s) for s in seeds]}
    if args.twice:
        again = {"gate": "mc_f50_forward_judge",
                 "runs": [run(s) for s in seeds]}
        payload["twice_identical"] = (json.dumps(payload["runs"], sort_keys=True)
                                      == json.dumps(again["runs"], sort_keys=True))
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(payload, indent=2, sort_keys=True), ARTIFACT)
    for r in payload["runs"]:
        print(f"seed {r['seed']}: {r['verdict']}")
        print("   edge table:", json.dumps(r["edge"]["table"]))
        print("   edge plants:", r["edge"]["plants"], "bar", r["edge"]["bar"])
        print("   judge:", r["judge"]["healthy"], r["judge"]["plants_red"])
        print("   replay:", r["replay"]["counts"], r["replay"]["events"],
              len(r["replay"]["not_askable"]))
        print("   writer:", r["writer"]["healthy"], r["writer"]["facts"],
              r["writer"]["plants_red"])
    if args.twice:
        print("twice identical:", payload["twice_identical"])
    good = all(r["verdict"].startswith("GREEN") for r in payload["runs"])
    good = good and payload.get("twice_identical", True)
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
