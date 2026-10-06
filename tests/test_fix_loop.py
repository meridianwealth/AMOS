"""The fault-to-fix loop (`adaptive_apex/health/fix_loop.py`) — the checker
opens and closes, the agent builds, neither can do the other's act. Every
rule two-way on the same path (R-24 (a)), against a planted health root."""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import fix_loop as fl  # noqa: E402


def _w(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _root(tmp_path, *, orders=None, money=False, fix_class="G"):
    h = tmp_path / "health"
    _w(h / "findings.jsonl", [{"finding_id": "F-2026-09-20-CAP-x", "question_ids": ["Q9.C1"],
                               "fix_class": fix_class, "symptom": "a symptom", "run_on": "2026-09-20"}])
    _w(h / "work_orders.jsonl", orders or [
        {"order_id": "WO-2026-09-20-0001", "finding_ids": ["F-2026-09-20-CAP-x"], "status": "OPEN",
         "money_path": money, "severity": 1.0, "lenses": ["CAPABILITY"]},
        # a second open order on the SAME condition: one row, not two
        {"order_id": "WO-2026-09-24-0007", "finding_ids": ["F-2026-09-24-CAP-x"], "status": "OPEN",
         "money_path": money, "severity": 1.0, "lenses": ["CAPABILITY"]}])
    _w(h / "closure_chain.jsonl", [{"order_id": "WO-2026-09-20-0001", "fix_class": fix_class}])
    return h


def _night(h, day, outcome, detail="d"):
    # I58 / CL-108 (2026-10-06): the receipt carries its finding's id, as the
    # estate's producers write it; the first form keyed it only by a sub-
    # question of the finding's class and was the shape of the bug itself
    _w(h / "harness_ledger.jsonl", [{"run_on": day, "question_id": "Q9.C1.x", "outcome": outcome,
                                     "detail": detail, "finding_id": f"F-{day}-CAP-x"}])


def _state(h):
    rows = fl.load(str(h))
    return rows["FX-F-CAP-x"]          # the canonical (stable-id) row (I58 / CL-108)


NOTE_TEXT = """# R-test

## Route
`a.py` says "x" (file and quote).

## Differential
Gap A or gap B; the store separates them.

## Pre-mortem
Assume it failed: the locus was wrong.

## Gap
What is missing, and what runs today.

## Reconciliation
Code, vault and research agree.

## Classification
Inside the delegation interval.

| Grade | Source |
|---|---|
| A | Someone 2019 |
Measured on this tree: 3 of 9.
`scripts/mc_x.py` over 4,000 worlds.
**Agreement:** the legs agree on the mechanism.
"""


def _drill(h, tmp_path, on="2026-10-01", reader=True):
    """The ratified drill up to the proof (addendum 587): diagnosis with an
    alternative, the contract, a conforming note, an agreeing blind read."""
    fl.agent_event(str(h), row="FX-CAP-x", verb="diagnosed", on=on, klass="K06",
                   locus="data/x.jsonl", gap="the verdict is stored beside a value that no longer reproduces it",
                   alternatives=["a stale input feeding the verdict"])
    fl.agent_event(str(h), row="FX-CAP-x", verb="contracted", on=on, quiet=["Q9.C1"],
                   unmoved=["Q8.never"], by="2026-10-30")
    if reader:
        from adaptive_apex.health.fix_judgement import reader_event
        reader_event(str(h), row="FX-CAP-x", on=on, klass="K06", locus="data/x.jsonl",
                     gap="independently: the stored verdict and its value disagree",
                     perspective="store", reader_id="reader-1")
    note = tmp_path / "R-test.md"
    note.write_text(NOTE_TEXT, encoding="utf-8")
    return str(note)


# ------------------------------------------------------------------ the fold

def test_the_fold_is_order_independent_and_enforces_each_sides_verbs():
    c = [{"row": "r", "who": "checker", "verb": "opened", "inst": 1, "on": "d1"},
         {"row": "r", "who": "checker", "verb": "closed", "inst": 1, "on": "d4"}]
    a = [{"row": "r", "who": "agent", "verb": "taken", "inst": 1, "on": "d2"},
         {"row": "r", "who": "agent", "verb": "proved", "inst": 1, "on": "d3"}]
    outs = set()
    for perm_c in itertools.permutations(c):
        for perm_a in itertools.permutations(a):
            outs.add(fl.fold(list(perm_c), list(perm_a))["r"]["state"])
    assert outs == {"CLOSED"}
    # the agent writing `closed`, or the checker writing `proved`: ignored and named
    bad = fl.fold(c[:1] + [{"row": "r", "who": "checker", "verb": "proved", "inst": 1}],
                  [{"row": "r", "who": "agent", "verb": "closed", "inst": 1}])["r"]
    assert bad["state"] == "OPEN" and len(bad["violations"]) == 2
    # a proof of a PREVIOUS instance never closes the reopened one
    stale = fl.fold([c[0], {"row": "r", "who": "checker", "verb": "reopened", "inst": 2},
                     {"row": "r", "who": "checker", "verb": "closed", "inst": 2}],
                    [{"row": "r", "who": "agent", "verb": "proved", "inst": 1}])["r"]
    assert stale["state"] == "CLOSED_WITHOUT_PROOF"


# ------------------------------------------------------------------ the checker

def test_open_once_per_condition_close_on_three_quiet_days_and_the_order_closes(tmp_path):
    h = _root(tmp_path)
    _night(h, "2026-10-01", "AMBER")
    rs, rec = fl.checker_step("2026-10-01", str(h))
    assert rec["opened"] == 1                               # two orders, one condition, one row
    r = _state(h)
    assert r["state"] == "OPEN" and r["meta"]["since"] == "2026-09-20"
    for d in ("2026-10-02", "2026-10-03"):
        _night(h, d, "GREEN")
        fl.checker_step(d, str(h))
    assert _state(h)["state"] == "OPEN"                     # two quiet days are not three
    _night(h, "2026-10-04", "GREEN")
    fl.checker_step("2026-10-04", str(h))
    assert _state(h)["state"] == "CLOSED_WITHOUT_PROOF"     # quiet, and no fix on record
    orders = [json.loads(l) for l in (h / "work_orders.jsonl").open(encoding="utf-8")]
    assert orders[-1]["status"] == "CLOSED" and "no proof on record" in orders[-1]["closed_by"]


def test_a_skipped_night_is_not_quiet_and_a_fire_after_close_reopens(tmp_path):
    h = _root(tmp_path)
    _night(h, "2026-10-01", "AMBER")
    fl.checker_step("2026-10-01", str(h))
    for d, o in (("2026-10-02", "GREEN"), ("2026-10-03", "SKIPPED"), ("2026-10-04", "GREEN")):
        _night(h, d, o)
        fl.checker_step(d, str(h))
    assert _state(h)["state"] == "OPEN"                     # a missing measurement is not a fix
    for d in ("2026-10-05", "2026-10-06"):
        _night(h, d, "GREEN")
        fl.checker_step(d, str(h))
    assert _state(h)["state"] == "CLOSED_WITHOUT_PROOF"
    # the work-order stream now reads CLOSED; a fresh OPEN order on the condition and a fire reopens
    _w(h / "work_orders.jsonl", [{"order_id": "WO-2026-10-07-0001", "finding_ids": ["F-2026-10-07-CAP-x"],
                                  "status": "OPEN", "money_path": False, "severity": 1.0}])
    _night(h, "2026-10-07", "SKIPPED", "SHADOW — would read AMBER: x")   # a shadow AMBER fires
    fl.checker_step("2026-10-07", str(h))
    r = _state(h)
    assert r["state"] == "OPEN" and r["instance"] == 2


def test_the_full_loop_take_prove_and_the_checker_closes_with_proof(tmp_path):
    h = _root(tmp_path)
    _night(h, "2026-10-01", "AMBER")
    fl.checker_step("2026-10-01", str(h))
    fl.agent_event(str(h), row="FX-CAP-x", verb="taken", on="2026-10-01")
    note = _drill(h, tmp_path)
    fl.agent_event(str(h), row="FX-CAP-x", verb="proved", on="2026-10-01", plant="t::a", twin="t::b",
                   note=note)
    assert _state(h)["state"] == "PROVED_AWAITING_CHECKER"   # the agent's word is not the close
    with pytest.raises(ValueError, match="verbs"):
        fl.agent_event(str(h), row="FX-CAP-x", verb="closed", on="2026-10-01")
    for d in ("2026-10-02", "2026-10-03", "2026-10-04"):
        _night(h, d, "GREEN")
        fl.checker_step(d, str(h))
    assert _state(h)["state"] == "CLOSED"
    with pytest.raises(ValueError, match="not a live row"):
        fl.agent_event(str(h), row="FX-CAP-x", verb="taken", on="2026-10-05")


# ------------------------------------------------------------------ the inspection receipts

def test_claimed_fixed_still_firing_is_amber_and_its_quiet_twin_green(tmp_path):
    h = _root(tmp_path)
    _night(h, "2026-10-01", "AMBER")
    fl.checker_step("2026-10-01", str(h))
    fl.agent_event(str(h), row="FX-CAP-x", verb="proved", on="2026-10-01", plant="a", twin="b",
                   note=_drill(h, tmp_path))
    _night(h, "2026-10-02", "RED")
    rs = {r.question_id: r for r in fl.checker_step("2026-10-02", str(h))[0]}
    # the legacy id given above lands on the canonical row (I58 / CL-108)
    assert rs["HC.fixloop.claimed"].outcome == "AMBER" and "FX-F-CAP-x" in rs["HC.fixloop.claimed"].detail
    h2 = _root(tmp_path / "twin")
    _night(h2, "2026-10-01", "AMBER")
    fl.checker_step("2026-10-01", str(h2))
    fl.agent_event(str(h2), row="FX-CAP-x", verb="proved", on="2026-10-01", plant="a", twin="b",
                   note=_drill(h2, tmp_path / "twin"))
    _night(h2, "2026-10-02", "GREEN")
    rs = {r.question_id: r for r in fl.checker_step("2026-10-02", str(h2))[0]}
    assert rs["HC.fixloop.claimed"].outcome == "GREEN"


def test_an_undelivered_handoff_is_amber_a_taken_one_green(tmp_path):
    h = _root(tmp_path)
    _night(h, "2026-10-01", "AMBER")
    fl.checker_step("2026-10-01", str(h))
    _night(h, "2026-10-09", "AMBER")
    rs = {r.question_id: r for r in fl.checker_step("2026-10-09", str(h))[0]}
    assert rs["HC.fixloop.untaken"].outcome == "AMBER" and "handoff did not land" in rs["HC.fixloop.untaken"].detail
    fl.agent_event(str(h), row="FX-CAP-x", verb="taken", on="2026-10-09")
    rs = {r.question_id: r for r in fl.checker_step("2026-10-09", str(h))[0]}
    assert rs["HC.fixloop.untaken"].outcome == "GREEN"


def test_delegation_by_fix_class_and_the_money_path_parks_for_the_sitting(tmp_path):
    for fx, role in (("G", "engineering"), ("C", "engineering"), ("D", "operator"), ("I", "Hussain")):
        h = _root(tmp_path / fx, fix_class=fx)
        _night(h, "2026-10-01", "AMBER")
        fl.checker_step("2026-10-01", str(h))
        assert _state(h)["meta"]["role"] == role
    h = _root(tmp_path / "money", money=True)
    _night(h, "2026-10-01", "AMBER")
    _, rec = fl.checker_step("2026-10-01", str(h))
    assert rec["queue"][0]["role"] == "sitting"
    # exposure doubles on the money path and runs from the first filing
    assert rec["queue"][0]["exposure"] == 11 * 2.0 * 2.0


def test_the_cli_refuses_a_proof_that_is_not_two_passing_tests(tmp_path, monkeypatch):
    sys.path.insert(0, str(REPO / "scripts"))
    import fix_loop as cli
    h = _root(tmp_path)
    _night(h, "2026-10-01", "AMBER")
    fl.checker_step("2026-10-01", str(h))
    monkeypatch.setattr(cli, "HEALTH", str(h))
    note = _drill(h, tmp_path)
    assert cli.main(["prove", "FX-CAP-x", "--plant", "t::a", "--twin", "t::a", "--note", note]) == 2
    monkeypatch.setattr(cli, "_pytest", lambda node: node != "t::fails")
    assert cli.main(["prove", "FX-CAP-x", "--plant", "t::fails", "--twin", "t::b", "--note", note]) == 2
    assert _state(h)["state"] == "OPEN"
    assert cli.main(["prove", "FX-CAP-x", "--plant", "t::a", "--twin", "t::b", "--note", note]) == 0
    assert _state(h)["state"] == "PROVED_AWAITING_CHECKER"
    assert cli.main(["record", "FX-CAP-x", "--commit", "0000000000000000000000000000000000000000"]) == 2


# ---- I58 / CL-108 (2026-10-06; research/R-I58-fix-loop-detector.md): a ROW
# is read from its OWN receipts — two-way on the same ledger.

def _r(day, qid, outcome, fid=None):
    d = {"run_on": day, "question_id": qid, "outcome": outcome, "detail": "d"}
    if fid:
        d["finding_id"] = fid
    return d


def test_a_siblings_alarm_does_not_fire_a_row_that_cleared():
    led = [_r("2026-10-01", "CAP.G8.a.py", "AMBER", "F-2026-10-01-CAP-a.py"),
           _r("2026-10-01", "CAP.G8.b.py", "AMBER", "F-2026-10-01-CAP-b.py")]
    for d in ("2026-10-02", "2026-10-03", "2026-10-04"):
        led += [_r(d, "CAP.G8.b.py", "AMBER", f"F-{d}-CAP-b.py"), _r(d, "CAP.reconcile", "GREEN")]
    led.append(_r("2026-10-01", "CAP.reconcile", "GREEN"))
    a = fl.detector_days(led, ["CAP.G8"], "2026-10-04", "F-CAP-a.py")
    b = fl.detector_days(led, ["CAP.G8"], "2026-10-04", "F-CAP-b.py")
    assert a["2026-10-01"] == "FIRING" and fl.is_quiet(a)               # cleared: closes
    assert not fl.is_quiet(b) and b["2026-10-04"] == "FIRING"           # its sibling: still firing
    old = fl.detector_days(led, ["CAP.G8"], "2026-10-04")               # the prefix reading
    assert old["2026-10-04"] == "FIRING"                                # read b's alarm as a's


def test_absence_is_green_only_on_a_night_the_roster_completed():
    led = [_r("2026-10-01", "CAP.G8.a.py", "AMBER", "F-2026-10-01-CAP-a.py"),
           _r("2026-10-01", "CAP.reconcile", "GREEN"),
           _r("2026-10-02", "CAP.reconcile", "GREEN"),
           # 10-03: the roster raised before its heartbeat — nothing may be inferred
           _r("2026-10-04", "CAP.reconcile", "GREEN")]
    d = fl.detector_days(led, ["CAP.G8"], "2026-10-04", "F-CAP-a.py")
    assert d.get("2026-10-02") == "GREEN" and "2026-10-03" not in d and not fl.is_quiet(
        {k: v for k, v in d.items() if k <= "2026-10-02"})


def test_no_roster_history_means_absence_proves_nothing():
    # a spec requirement before its producer wrote per-item receipts: the
    # heartbeat ran every night, and the row must NOT read quiet on that
    led = [_r(d, "H35a.requirements", "AMBER") for d in ("2026-10-01", "2026-10-02", "2026-10-03")]
    assert fl.detector_days(led, ["CAP.G8"], "2026-10-03", "F-CAP-spec-req-x") == {}


def test_an_explicit_green_without_a_finding_id_counts_for_the_row_it_names():
    led = [_r("2026-10-01", "REPLAY.OPP-1", "AMBER", "F-2026-10-01-CAP-replay-OPP-1"),
           _r("2026-10-01", "REPLAY.OPP-2", "AMBER", "F-2026-10-01-CAP-replay-OPP-2")]
    for d in ("2026-10-02", "2026-10-03", "2026-10-04"):
        led += [_r(d, "REPLAY.OPP-1", "GREEN"), _r(d, "REPLAY.OPP-2", "AMBER", f"F-{d}-CAP-replay-OPP-2")]
    one = fl.detector_days(led, ["REPLAY.detection"], "2026-10-04", "F-CAP-replay-OPP-1")
    two = fl.detector_days(led, ["REPLAY.detection"], "2026-10-04", "F-CAP-replay-OPP-2")
    assert fl.is_quiet(one) and not fl.is_quiet(two)
    assert fl.detector_days(led, ["REPLAY.detection"], "2026-10-04") == {}   # the prefix reading never saw them


def test_a_dated_and_a_stable_filing_of_one_defect_are_one_row():
    assert fl.condition_key("F-2026-09-18-CAP-x") == fl.condition_key("F-CAP-x") == "F-CAP-x"
    assert fl.canon_row("FX-CAP-x") == "FX-F-CAP-x" and fl.canon_row("FX-F-MECH-y") == "FX-F-MECH-y"
    rows = fl.fold([{"row": "FX-CAP-x", "who": "checker", "verb": "opened", "inst": 1, "on": "2026-09-20"},
                    {"row": "FX-F-CAP-x", "who": "checker", "verb": "opened", "inst": 1, "on": "2026-09-26"}], [])
    assert list(rows) == ["FX-F-CAP-x"] and rows["FX-F-CAP-x"]["state"] == "OPEN"
