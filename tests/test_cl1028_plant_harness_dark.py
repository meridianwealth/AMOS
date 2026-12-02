"""CL-1028 (F20, session A8, 2026-12-02): the weekly sealed-plant harness went dark after seed 20261108
and HC.plants.harness kept reading GREEN off the old seed, saying "fresh seed ... launched: yes".

Measured on the live tree (research/R-CL1028-plant-harness-dark.md): run_20261122.log and run_20261129.log
exist, no manifest_20261122 or manifest_20261129 exists, and the 2026-11-22 and 2026-11-29 receipts read
GREEN from seed 20261108.

RED plant: that layout, read on 2026-11-29: the receipt must NOT read GREEN, and must name both launched
seeds that never completed. GREEN twin: the same path when last week's launch DID complete (the normal
one-week lag of a detached run): GREEN, nothing named.
"""
from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.health import plant_weekly as pw


def _seed_files(d, seed):
    for name, body in ((f"manifest_{seed}.json", "{}"), (f"truth_{seed}.json", "{}")):
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(body)
    with open(os.path.join(d, f"verdicts_{seed}.jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"trap": "none", "judgement": "PASS"}) + "\n")
        f.write(json.dumps({"trap": "leak", "judgement": "PASS"}) + "\n")


def _launched(d, seed):
    open(os.path.join(d, f"run_{seed}.log"), "w").close()


@pytest.fixture
def plants(tmp_path, monkeypatch):
    d = tmp_path / "data" / "plants"
    d.mkdir(parents=True)
    monkeypatch.setattr(pw, "tally", lambda seed, plants_dir: {"cells_honest": 96, "cells_leak": 96,
                                                               "cells_raised": 0})
    monkeypatch.setattr(pw, "receipts_from_tally", lambda run_on, t: [])
    return tmp_path, str(d)


def _harness(receipts):
    return [r for r in receipts if r.question_id == "HC.plants.harness"]


def test_red_a_dark_harness_is_not_read_green_off_an_old_seed(plants):
    root, d = plants
    _seed_files(d, 20261108)
    _launched(d, 20261108)
    _launched(d, 20261122)
    _launched(d, 20261129)            # tonight's launch, read on its own day
    rs = _harness(pw.plant_weekly_receipts("2026-11-29", repo_root=str(root), launch=False))
    assert rs, "no HC.plants.harness receipt"
    r = rs[-1]
    assert r.outcome != "GREEN", r.detail
    assert "20261122" in r.detail, r.detail
    assert "20261108" in (r.detail + r.inputs_note)


def test_green_twin_last_weeks_launch_completed(plants):
    root, d = plants
    _seed_files(d, 20261122)
    _launched(d, 20261122)
    _launched(d, 20261129)            # tonight's launch: not yet due
    rs = _harness(pw.plant_weekly_receipts("2026-11-29", repo_root=str(root), launch=False))
    assert rs and rs[-1].outcome == "GREEN", [(r.outcome, r.detail) for r in rs]
