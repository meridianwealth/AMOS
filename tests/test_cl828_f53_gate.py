"""F53 / CL-828: the milestone-score gate read RED on every world because its
worlds and oracle predated the readers they guard (CL-746's three §42
instruments, 7c20d02f; Rule A, 84c4265d). research/R-F53-CL825-CL828-rule-a-reader-and-gate.md.

The PLANT is the gate's own verdict on a fixed seed (RED on 052d42cd: 200 of
200 worlds disagree on measures 1, 5 and 6). The TWIN is the gate still
catching every wrong scorer on the same worlds, so a gate made green by
weakening it fails here."""
from __future__ import annotations

import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_f53_milestone_score as G  # noqa: E402

WORLDS = 60


def test_cl828_the_real_scorer_agrees_with_the_oracle_on_every_world():
    res = [G.run(s, WORLDS) for s in G.R24["seeds"]["fixed"]]
    for r in res:
        assert r["estate_disagreements"]["real"] == 0, r
        assert r["verdict_disagreements"]["real"] == 0, r
    assert G.judge(res)["verdict"].startswith("GREEN"), G.judge(res)


def test_cl828_every_plant_still_reads_red_on_the_same_worlds():
    res = [G.run(s, WORLDS) for s in G.R24["seeds"]["fixed"]]
    j = G.judge(res)
    assert j["plants_run"] == 5 and all(j["red"].values()), j


def test_cl828_measure_7_worlds_reach_every_rule_a_state():
    """Rule A's NOT_MET, BELOW_FLOOR and MET paths are each planted, so a
    reader that loses one of them disagrees with the oracle."""
    assert {"below", "scored", "failed", "raised"} <= set(G.M7)
    truths = {G.oracle({"m2": "absent", "m3": "absent", "m4": "absent",
                        "m7": s, "m7_gen": "both"})[6] for s in G.M7}
    assert {("MET", "MET"), ("NOT_MET", "FAILED"), ("UNMEASURED", "BELOW_FLOOR"),
            ("UNMEASURED", "AWAITING_HORIZON")} <= truths
