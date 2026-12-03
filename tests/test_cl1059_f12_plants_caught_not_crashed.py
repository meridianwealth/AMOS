"""F118 / CL-1059: f12's plants are caught by an invariant, never by a crash.

The gap. CL-361 (a+) (2a3f3a9c) added `charge` to `spec_ensemble.ensemble`; the
gate's `_plant_overcharged` did not take it, so from 2026-11-17 `--plant-overcharged`
raised TypeError at `station_doors.build`, and `--all-plants`, which read any
non-zero exit as a plant caught, reported it caught. Measured by R-CL1021-1's
break-test (research/R-CL1021-1-f12-s1-four-steps.md section 5).

The mechanism: the plant takes and passes the charge, and `--all-plants` counts a
plant as caught only when the planted run printed a RED verdict; a run that dies
without one is NOT PROVED, whatever its exit code.
"""

from __future__ import annotations

import scripts.mc_f12_station as G
from adaptive_apex.research import spec_ensemble as se

DATES = ["d0", "d1", "d2", "d3", "d4", "d5"]
LR = [0.0, 0.02, -0.03, 0.015, 0.04, -0.01]
POS = {"a": [1, 1, 0, 1, 1, 0], "b": [0, 1, 1, 1, 0, 0]}


def test_the_overcharged_plant_takes_the_charge_the_station_is_built_with():
    charge = se.ProportionalCharge(0.004)
    st = G._plant_overcharged({k: list(v) for k, v in POS.items()}, dates=DATES, logret=LR,
                              cost=0.004, omitted={"_": "CL-1059"}, charge=charge)
    singles = [se.ensemble({k: list(v)}, dates=DATES, logret=LR, cost=0.004,
                           omitted={"_": "t"}, charge=charge).net for k, v in POS.items()]
    avg = [sum(st.weights[k] * s[i] for k, s in zip(POS, singles)) for i in range(len(DATES))]
    assert st.net == tuple(avg)


def test_a_red_verdict_is_a_plant_caught():
    out = "cells 150 (skipped 0); S0 0\n\nRED: S2b  [planted: --plant-overcharged]\nrecord x\n"
    assert G._plant_caught(1, out) is True


def test_a_crash_is_not_a_plant_caught():
    out = ("Traceback (most recent call last):\n  ...\nTypeError: _plant_overcharged() got an "
           "unexpected keyword argument 'charge'\n")
    assert G._plant_caught(1, out) is False


def test_a_green_planted_run_is_not_caught():
    assert G._plant_caught(0, "\nGREEN: S0-S5, D0, G1 OK  [planted: --plant-x]\n") is False
