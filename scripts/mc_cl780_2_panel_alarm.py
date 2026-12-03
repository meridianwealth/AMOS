"""Gate for F211 / CL-780 (b), option B4: does an ADOPTED question alarm when
the cross-asset panel stops advancing?

    py -3.14 scripts/mc_cl780_2_panel_alarm.py --recorded-on 2026-12-03 [--write]

Pre-registered in `research/R-CL780-2-panel-alarm-four-steps.md` section 4
(commit ef9213bd), before this file and before any code. Run on HEAD (before
the build) and again, unchanged, after it.

The shipped path: `scripts/run_health_checker.py` `alive_step` once the build
lands; on HEAD, where it does not exist, the HEAD step-3 body (LOOP_LEDGERS
through `check_alive`, as written there). Shadow exclusion through
`store_liveness.store_liveness_receipt(shadow=True)`; escalation through
`authority_gate.effective_outcomes`.

Reads no live store; every world is a temporary root. Writes only
`artifacts/mc_cl780_2_panel_alarm.json`, and only with `--write`.
DETERMINISM: no clock is read in a decision; the run day is threaded in, and
the fresh seed is derived from it.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

OUT = REPO / "artifacts" / "mc_cl780_2_panel_alarm.json"
PANEL = "data/loop_state/cross_asset_panel.json"
STAGE = "store:" + PANEL
OTHER = "data/loop_state/zz_cl780_other.json"

#: Derived from data: the live ALIVE baseline of the panel store, read
#: 2026-12-03 (sha256 of the 6-place list 90b0a84ee49f).
PINNED = [
    0.556006, 1.001233, 2.994973, 0.997070, 0.998221, 1.006326, 0.998713,
    3.999192, 0.998177, 0.997946, 1.009706, 2.991250, 0.998728, 1.011700,
    0.996895, 0.998980, 3.041703, 0.999575, 1.007377, 0.995779, 1.002208,
    3.262846, 0.730783, 1.001830, 1.002861, 3.993850, 1.003263, 1.002533,
    1.007825, 0.996824, 2.996762, 0.994324, 1.004609, 1.995568, 3.009474,
    0.995673, 0.994913]

R24 = {
    "red": [
        "Q1 the panel file unwritten for 10 daily looks: an ALIVE receipt for "
        "the panel stage, AMBER at the first look past the deadline",
        "Q2 the shadow pass in the same world must NOT name the panel",
        "Q3 three consecutive AMBER run days escalate the panel's condition",
    ],
    "green": [
        "Q1 the file rewritten before each look: GREEN at every look",
        "Q2 an unadopted stale store in the same world IS named by the shadow pass",
        "Q3 the twin's GREEN days escalate nothing",
        "Q4 each pinned spacing 20..36 as a look's age against the earlier spacings: no AMBER",
        "Q5 the full baseline, a look at age 4.0 days: GREEN",
        "Q6 the three loop ledgers read identically by the HEAD body and alive_step",
    ],
    "seeds": {"fixed": [7802, 20261203]},
}

DAY = 86400.0
T0 = 1_800_000_000.0


def _rhc():
    import run_health_checker as R
    return R


def _built() -> bool:
    return hasattr(_rhc(), "alive_step")


def head_body(run_on, now, baselines, root):
    """The HEAD step-3 body, verbatim in effect: LOOP_LEDGERS only."""
    from adaptive_apex.health.checkers.alive import StageObservation, check_alive
    R = _rhc()
    out = []
    for stage, path in R.LOOP_LEDGERS.items():
        p = os.path.join(root, path)
        if not os.path.exists(p):
            continue
        age_days = (now - os.path.getmtime(p)) / 86400.0
        obs = StageObservation(run_on, stage, age_ticks=age_days, queue_len=0,
                               heartbeat_age=age_days, observed_at=now)
        rec, _ = check_alive(obs, baselines,
                             {"prospecting.loop": 16, "tester.loop": 38,
                              "creation.loop": 32}[stage], stage)
        out.append(rec)
    return out


def step(run_on, now, baselines, root):
    if _built():
        return _rhc().alive_step(run_on, now, baselines, root=root)
    return head_body(run_on, now, baselines, root)


def _baselines(root, samples, last_t):
    from adaptive_apex.health.checkers.alive import AliveBaselines
    b = AliveBaselines(os.path.join(root, "data", "health"))
    for stage, xs in samples.items():
        b.samples[stage] = list(xs)
        b._last_write[stage] = {"t": last_t[stage], "quiet": 0}
    b.flush()
    return AliveBaselines(os.path.join(root, "data", "health"))


def _touch(root, rel, t):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p):
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("{}\n")
    os.utime(p, (t, t))


def _run_on(day):
    return f"2027-01-{day:02d}"


def q1_q3(seed, root):
    from adaptive_apex.health import authority_gate as AG
    from adaptive_apex.health.authority import AuthorityLadder
    rng = random.Random(seed)
    hours = [rng.uniform(0, 23) for _ in range(10)]
    res = {}
    for world in ("plant", "twin"):
        w = os.path.join(root, f"q1_{world}")
        _touch(w, PANEL, T0)
        b = _baselines(w, {STAGE: PINNED}, {STAGE: T0})
        looks, history, escalated = [], [], []
        for day in range(1, 11):
            now = T0 + day * DAY + hours[day - 1] * 3600.0
            if world == "twin":
                _touch(w, PANEL, now - 0.1 * DAY)
            recs = step(_run_on(day), now, b, w)
            mine = [r for r in recs if r.question_id == STAGE + ".A1"]
            age = (now - os.path.getmtime(os.path.join(w, PANEL))) / DAY
            looks.append({"day": day, "age": round(age, 3),
                          "outcome": mine[0].outcome if mine else None,
                          "component": mine[0].component_no if mine else None})
            if mine:
                eff = AG.effective_outcomes(mine, history,
                                            AuthorityLadder(os.path.join(w, "data", "health")),
                                            _run_on(day))
                if eff.get(STAGE + ".A1", {}).get("escalated"):
                    escalated.append(day)
                history.extend(mine)
        res[world] = {"deadline": b.deadline(STAGE), "looks": looks,
                      "escalated_days": escalated}
    pl = res["plant"]["looks"]
    dl = 4.287
    first_past = next((l["day"] for l in pl if l["age"] > dl), None)
    first_amber = next((l["day"] for l in pl if l["outcome"] in ("AMBER", "RED")), None)
    q1 = (first_past is not None and first_amber is not None
          and first_amber <= first_past + 1
          and all(l["outcome"] == "GREEN" for l in res["twin"]["looks"]))
    ambers = [l["day"] for l in pl if l["outcome"] in ("AMBER", "RED")]
    q3 = (len(ambers) >= 3 and ambers[2] in res["plant"]["escalated_days"]
          and not res["twin"]["escalated_days"])
    return {"Q1": "CAUGHT" if q1 else "MISSED", "Q3": "CAUGHT" if q3 else "MISSED",
            "first_past_deadline": first_past, "first_amber": first_amber, **res}


def q2(root):
    from adaptive_apex.health.store_liveness import store_liveness_receipt
    w = os.path.join(root, "q2")
    other = [1.0, 1.02, 0.98, 1.01, 0.99, 1.0, 1.03]
    _touch(w, PANEL, T0)
    _touch(w, OTHER, T0)
    _baselines(w, {STAGE: PINNED, "store:" + OTHER: other},
               {STAGE: T0, "store:" + OTHER: T0})
    now = T0 + 10 * DAY
    rec, late = store_liveness_receipt(_run_on(11), now, root=w, shadow=True,
                                       retired={}, in_force=lambda by: None)
    named = sorted(s["store"] for s in late)
    return {"named": named, "outcome": rec.outcome,
            "panel_named": PANEL in named, "other_named": OTHER in named,
            "Q2": "PASS" if (PANEL not in named and OTHER in named) else "FAIL"}


def _single_look(root, samples, age):
    w = root
    now = T0 + 40 * DAY
    _touch(w, PANEL, now - age * DAY)
    b = _baselines(w, {STAGE: samples}, {STAGE: now - age * DAY})
    recs = step(_run_on(28), now, b, w)
    mine = [r for r in recs if r.question_id == STAGE + ".A1"]
    return mine[0].outcome if mine else None, b.deadline(STAGE)


def q4(root):
    ambers, looks = [], []
    for i in range(20, len(PINNED)):
        out, dl = _single_look(os.path.join(root, f"q4_{i}"), PINNED[:i], PINNED[i])
        looks.append({"i": i, "age": PINNED[i], "deadline": dl, "outcome": out})
        if out in ("AMBER", "RED"):
            ambers.append(i)
    return {"n": len(looks), "ambers": ambers, "looks": looks,
            "unjudged": sum(1 for l in looks if l["outcome"] is None)}


def q5(root):
    out, dl = _single_look(os.path.join(root, "q5"), PINNED, 4.0)
    return {"outcome": out, "deadline": dl}


def q6(root):
    if not _built():
        return {"Q6": "NOT APPLICABLE (HEAD)"}
    R = _rhc()
    ages = {"prospecting.loop": 0.3, "tester.loop": 9.0, "creation.loop": 1.2}
    got = {}
    for who, fn in (("head", head_body), ("built", R.alive_step)):
        w = os.path.join(root, f"q6_{who}")
        now = T0 + 50 * DAY
        samples, last = {}, {}
        for k, (stage, path) in enumerate(R.LOOP_LEDGERS.items()):
            _touch(w, path, now - ages[stage] * DAY)
            samples[stage] = [1.0 + 0.01 * ((j * (k + 3)) % 7) for j in range(25)]
            last[stage] = now - ages[stage] * DAY - DAY
        b = _baselines(w, samples, last)
        recs = fn(_run_on(29), now, b, root=w) if who == "built" else fn(_run_on(29), now, b, w)
        got[who] = [(r.question_id, r.component_no, r.outcome, r.detail)
                    for r in recs if r.question_id[:-3] in R.LOOP_LEDGERS]
    return {"head": got["head"], "built": got["built"],
            "Q6": "IDENTICAL" if got["head"] == got["built"] and len(got["head"]) == 3 else "DIFFER"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded-on", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    fresh = int(a.recorded_on.replace("-", "")) % 100000
    seeds = list(R24["seeds"]["fixed"]) + [fresh]
    with tempfile.TemporaryDirectory() as td:
        worlds = {str(s): q1_q3(s, os.path.join(td, str(s))) for s in seeds}
        once = {"Q2": q2(td), "Q4": q4(td), "Q5": q5(td), "Q6": q6(td)}
    verdicts = {s: (w["Q1"], w["Q3"]) for s, w in worlds.items()}
    stable = len(set(verdicts.values())) == 1
    payload = {"gate": "mc_cl780_2_panel_alarm", "fault": "CL-780",
               "prereg": "ef9213bd", "recorded_on": a.recorded_on,
               "built": _built(), "seeds": seeds, "worlds": worlds, "once": once,
               "stable_across_seeds": stable}
    print(f"built={_built()} stable_across_seeds={stable}")
    for s, w in worlds.items():
        print(f"seed {s}: Q1 {w['Q1']} (past {w['first_past_deadline']}, amber "
              f"{w['first_amber']}) Q3 {w['Q3']} escalated {w['plant']['escalated_days']} "
              f"twin {[l['outcome'] for l in w['twin']['looks']]}")
    print("Q2", json.dumps({k: once["Q2"][k] for k in ("Q2", "named")}))
    print("Q4", json.dumps({k: once["Q4"][k] for k in ("n", "ambers", "unjudged")}))
    print("Q5", json.dumps(once["Q5"]))
    print("Q6", once["Q6"]["Q6"])
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        held = write_record(json.dumps(payload, indent=1, sort_keys=True,
                                       default=str) + "\n", OUT)
        print(f"record: {held}")
    ok = (all(v == ("CAUGHT", "CAUGHT") for v in verdicts.values())
          and once["Q2"]["Q2"] == "PASS" and not once["Q4"]["ambers"]
          and once["Q5"]["outcome"] == "GREEN" and once["Q6"]["Q6"] == "IDENTICAL"
          and stable)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
