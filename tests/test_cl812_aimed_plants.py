"""CL-812 (F20, L14 (a) and (f)): plants AIMED at a question FAMILY, scored for power and size against the
benchmark's own control copy, and the MISSED hunt list. research/R-CL812-aimed-plants.md, pre-registered
ba1ecb9f. The plants are RED on the tree before the build (no `aimed_plants` module; `question_proof`
prints the proof as "not built"); the twins hold what must not move."""
from __future__ import annotations

import json
import os
import random

import pytest

from adaptive_apex.health import benchmark as bm
from adaptive_apex.health import question_proof as qp


def _obs(**qids):
    return bm.Observation(receipts={("ARCHITECTURE", "48", q): (o, "") for q, o in qids.items()},
                          findings={}, orders={}, report=())


# ---------------------------------------------------------------- plants (RED before the build)

def test_plant_family_of_folds_instances_to_their_deciding_template():
    from adaptive_apex.health.aimed_plants import family_of
    assert family_of("H38a.chain.WO-2026-11-19-feec2048") == "H38a.chain"
    assert family_of("ARCH.append_only.claims.jsonl") == "ARCH.append_only"
    assert family_of("HC.governance.interval") == "HC.governance.interval"


def test_plant_the_append_only_aim_is_caught_by_the_real_monitor_on_its_store_only(tmp_path):
    """The aimed plant against the deciding condition itself: `AppendOnlyMonitor` with an explicit root."""
    from adaptive_apex.health.aimed_plants import aim
    from adaptive_apex.health.checkers.architecture import AppendOnlyMonitor
    d = tmp_path / "data"
    d.mkdir()
    for name in ("a.jsonl", "b.jsonl"):
        (d / name).write_text("".join(json.dumps({"i": i}) + "\n" for i in range(4)), encoding="utf-8")
    mon = AppendOnlyMonitor(root=str(tmp_path / "health"))
    paths = [str(d / "a.jsonl"), str(d / "b.jsonl")]
    assert [mon.check_and_update(p) for p in paths] == ["SKIPPED", "SKIPPED"]     # baseline taken
    p = aim("ARCH.append_only", str(tmp_path), 20261119, "2026-11-19")
    hit = os.path.join(str(tmp_path), *p.files[0].split("/"))
    verdicts = {os.path.basename(x): mon.check_and_update(x) for x in paths}
    assert verdicts[os.path.basename(hit)] == "RED"
    assert [v for k, v in verdicts.items() if k != os.path.basename(hit)] == ["GREEN"]
    assert p.target == f"ARCH.append_only.{os.path.basename(hit)}"


def test_plant_score_is_proven_only_with_power_and_no_false_alarm():
    from adaptive_apex.health.aimed_plants import score
    t, o = "ARCH.append_only.a.jsonl", "ARCH.append_only.b.jsonl"
    assert score("ARCH.append_only", t, _obs(**{t: "RED", o: "GREEN"}), _obs(**{t: "GREEN", o: "GREEN"}))[
        "verdict"] == "PROVEN"
    s = score("ARCH.append_only", t, _obs(**{t: "RED", o: "RED"}), _obs(**{t: "GREEN", o: "GREEN"}))
    assert s["verdict"] == "FAIL" and s["others_flipped"] == 1                     # indiscriminate
    s = score("ARCH.append_only", t, _obs(**{t: "RED", o: "RED"}), _obs(**{t: "GREEN", o: "RED"}))
    assert s["verdict"] == "FAIL" and s["control_alarms"] == 1                     # a standing false alarm
    assert score("ARCH.append_only", t, _obs(**{t: "GREEN"}), _obs(**{t: "GREEN"}))["verdict"] == "FAIL"


def test_plant_a_missed_class_stays_on_the_hunt_list_until_found_and_reopens_if_missed_again():
    from adaptive_apex.health.aimed_plants import hunt_list
    run = lambda d, *g: {"run_on": d, "rows": [{"klass": k, "grade": x} for k, x in g]}
    h = hunt_list([run("2026-10-02", ("K02", "MISSED"), ("K05", "MISSED")),
                   run("2026-10-03", ("K02", "MISSED"), ("K05", "CAUGHT"))])
    assert [(e["klass"], e["plants_missed"], e["first_missed"], e["last_missed"]) for e in h] == [
        ("K02", 2, "2026-10-02", "2026-10-03")]
    h = hunt_list([run("2026-10-02", ("K05", "MISSED")), run("2026-10-03", ("K05", "NOTICED")),
                   run("2026-10-04", ("K05", "MISSED"))])
    assert [(e["klass"], e["first_missed"]) for e in h] == [("K05", "2026-10-04")]


def test_plant_an_aimed_proven_family_covers_its_unproven_instances_and_the_hunt_list_prints():
    rs = [qp.Reading("H38a.chain.WO-1", qp.UNPROVEN, 9, (("GREEN", 9),), 0, 0),
          qp.Reading("H38a.chain.WO-2", qp.UNPROVEN, 3, (("GREEN", 3),), 0, 0),
          qp.Reading("HC.x", qp.UNPROVEN, 5, (("GREEN", 5),), 0, 0)]
    aimed = {"H38a.chain": {"verdict": "PROVEN", "target_flipped": 1, "others_flipped": 0, "control_alarms": 0,
                            "seed": 1, "run_on": "2026-11-19"}}
    r = qp.receipt_from("2026-11-19", rs, aimed=aimed, hunt=[{"klass": "K02", "plants_missed": 23,
                                                              "first_missed": "2026-10-02",
                                                              "last_missed": "2026-10-03"}])
    assert r.outcome == "AMBER" and "1 of 3 questions" in r.detail and "HC.x" in r.detail
    assert "2 UNPROVEN id(s) covered by an aimed-PROVEN family" in r.detail
    assert "K02 (23 plants missed" in r.detail and "not built" not in r.detail


def test_plant_a_copy_with_no_closed_order_voids_h2_and_never_passes(tmp_path):
    from adaptive_apex.health.aimed_plants import AimUnavailable, aim
    h = tmp_path / "data" / "health"
    h.mkdir(parents=True)
    (h / "closure_chain.jsonl").write_text(json.dumps({"order_id": "WO-1", "state": "DIAGNOSED",
                                                       "question_ids": ["Q.a"]}) + "\n", encoding="utf-8")
    (h / "harness_ledger.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(AimUnavailable):
        aim("H38a.chain", str(tmp_path), 1, "2026-11-19")


# ---------------------------------------------------------------- twins (GREEN before and after)

def test_twin_an_unplanted_store_reads_green_on_the_real_monitor(tmp_path):
    from adaptive_apex.health.checkers.architecture import AppendOnlyMonitor
    d = tmp_path / "data"
    d.mkdir()
    p = d / "a.jsonl"
    p.write_text("".join(json.dumps({"i": i}) + "\n" for i in range(4)), encoding="utf-8")
    mon = AppendOnlyMonitor(root=str(tmp_path / "health"))
    assert mon.check_and_update(str(p)) == "SKIPPED"
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"i": 4}) + "\n")                                     # an append is healthy
    assert mon.check_and_update(str(p)) == "GREEN"


def test_twin_without_an_aimed_record_every_unproven_question_is_still_listed():
    rs = [qp.Reading("H38a.chain.WO-1", qp.UNPROVEN, 9, (("GREEN", 9),), 0, 0)]
    r = qp.receipt_from("2026-11-19", rs)
    assert r.outcome == "AMBER" and "H38a.chain.WO-1" in r.detail


# ---------------------------------------------------------------- pre-registration 2 (3e07fdcc): the corrected aims

def test_plant_h1_prime_never_draws_a_store_the_nightly_does_not_watch(tmp_path):
    """Results 10e865c1: the first aim drew vintage caches the nightly never asks about (target NOT ASKED)."""
    from adaptive_apex.governance import live_stores as LS
    from adaptive_apex.health.aimed_plants import aim
    d = tmp_path / "data"
    (d / "cache" / "vintages").mkdir(parents=True)
    (d / "cache" / "vintages" / "VZ_US_daily.jsonl").write_text(
        "".join(json.dumps({"i": i}) + "\n" for i in range(5)), encoding="utf-8")
    (d / "alerts").mkdir()
    (d / "alerts" / "asks.jsonl").write_text("".join(json.dumps({"i": i}) + "\n" for i in range(5)),
                                             encoding="utf-8")
    watched = {p for p in LS.on_disk(str(tmp_path), LS.SNAPSHOT)}
    assert "data/alerts/asks.jsonl" in watched and "data/cache/vintages/VZ_US_daily.jsonl" not in watched
    for seed in range(20):
        assert aim("ARCH.append_only", str(tmp_path), seed, "2026-11-19").files == ("data/alerts/asks.jsonl",)


def test_plant_h2_prime_targets_a_remediation_applied_order(tmp_path):
    from adaptive_apex.health.aimed_plants import aim
    h = tmp_path / "data" / "health"
    h.mkdir(parents=True)
    rows = [{"order_id": "WO-C", "state": "CLOSED", "question_ids": ["Q.c"]},
            {"order_id": "WO-A", "state": "REMEDIATION_APPLIED", "question_ids": ["Q.a"]}]
    (h / "closure_chain.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (h / "harness_ledger.jsonl").write_text("", encoding="utf-8")
    p = aim("H38a.chain", str(tmp_path), 1, "2026-11-19")
    assert p.target == "H38a.chain.WO-A"
    last = json.loads((h / "harness_ledger.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert last["question_id"] == "Q.a" and last["outcome"] == "RED" and last["run_on"] == "2026-11-19"
