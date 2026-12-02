"""F53 / CL-154 — the current milestone's done-measures, scored from their own records.

Each test names what it pins. The planted estates are minimal; the full
break test is `scripts/mc_f53_milestone_score.py`.
"""
from __future__ import annotations

import json
import os
import re
import shutil

import pytest

from adaptive_apex.health import milestone_score as M
from adaptive_apex.testing.g3_resolution import HORIZON_PERIODS
from adaptive_apex.testing.promotion_judge import shortfall_ci_gate

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN_ON = "2026-10-08"


def _estate(tmp_path):
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "data", "health"))
    shutil.copy(os.path.join(REPO, M.CONTRACT_REL), os.path.join(root, M.CONTRACT_REL))
    return root


def _w(root, rel, rows):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _wj(root, rel, obj):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def _reading(ms, key):
    return next(r for r in ms.readings if M.measure_key(r.measure) == key)


# ---- the contract and the scorer stay in step ------------------------------

def test_every_measure_of_the_live_contract_has_a_reader_and_every_clause_is_enforced():
    ms = M.score(REPO, RUN_ON)
    assert ms.milestone == "M5.stage1_exit"
    assert len(ms.readings) == len(M.READERS)
    assert ms.integrity == ()


def test_a_reworded_measure_is_an_integrity_finding_not_a_silent_unmeasured(tmp_path):
    root = _estate(tmp_path)
    book = json.load(open(os.path.join(root, M.CONTRACT_REL), encoding="utf-8"))
    for line in book[-1]["lines"]:
        if line.get("line_id") == "M5.stage1_exit":
            line["done_measures"][0] = "a measure nobody wrote a reader for (s41)"
    _wj(root, M.CONTRACT_REL, book)
    ms = M.score(root, RUN_ON)
    assert any("no reader for measure" in f for f in ms.integrity)
    assert any("has no measure in contract" in f for f in ms.integrity)
    assert M.receipt_from(ms).outcome == "AMBER"
    assert M.receipt_from(ms, shadow=True).outcome == "SKIPPED"


def test_an_unenforced_negative_clause_fragment_is_named(tmp_path):
    root = _estate(tmp_path)
    book = json.load(open(os.path.join(root, M.CONTRACT_REL), encoding="utf-8"))
    for line in book[-1]["lines"]:
        if line.get("line_id") == "M5.stage1_exit":
            line["negative_clause"] += ", not with the auditor asleep"
    _wj(root, M.CONTRACT_REL, book)
    assert any("not enforced" in f for f in M.score(root, RUN_ON).integrity)


def test_a_provisional_newest_version_does_not_displace_the_ratified_milestone():
    ratified = {"version": 5, "ratified_by": "H", "provisional": False,
                "lines": [{"line_id": "M5.x", "scope": "stage", "done_measures": []}]}
    draft = {"version": 6, "ratified_by": None, "provisional": True,
             "lines": [{"line_id": "M6.y", "scope": "stage", "done_measures": []}]}
    v, line = M.current_milestone([ratified, draft])
    assert (v, line["line_id"]) == (5, "M5.x")


# ---- the three states ------------------------------------------------------

def test_unmeasured_requires_a_reason_and_states_are_closed():
    with pytest.raises(ValueError):
        M.Reading("m", "UNMEASURED", "FAILED", None, None, (), "", "")
    with pytest.raises(ValueError):
        M.Reading("m", "MAYBE", "MET", None, None, (), "", "")


def test_the_live_estate_reads_one_measured_fail_and_six_unmeasured():
    """The pre-registered expectation of research/R-F53 section 5."""
    ms = M.score(REPO, RUN_ON)
    states = [r.state for r in ms.readings]
    assert "MET" not in states
    assert _reading(ms, "precision and value-weighted recall gates passed").state == "NOT_MET"
    assert states.count("UNMEASURED") == 6
    assert not ms.exit_evidence_complete


def _hunted(root, *sids):
    """Dated 2026-11-16 (F128 / CL-694, R-F53-3 (b) RULED): measure 3 now counts
    only members the creation hunt found, so the floor tests plant a hunted
    creation pass carrying a g3 for each member. Their subject (the floor and
    the promotion) is unchanged; admissibility is pinned in
    tests/test_cl694_s13_excludes_nominations.py."""
    _w(root, M.PASSES_REL, [{"strategy_id": s, "run_on": RUN_ON, "route": "hunt",
                             "final_pass": True, "g3": 0.8} for s in sids])


def test_below_the_tr3_floor_is_unmeasured_never_not_met(tmp_path):
    root = _estate(tmp_path)
    _hunted(root, "S-1")
    _wj(root, M.T2_STATUS_REL, {"as_of": RUN_ON, "status": {
        "S-1": {"state": "HOLDING_AT_T1", "pool": {"pool_key": ["f", "v"], "pooled_n": 4}}}})
    r = _reading(M.score(root, RUN_ON), "repeatable paper outcome")
    assert (r.state, r.reason) == ("UNMEASURED", "BELOW_FLOOR")
    assert "4 of 30" in r.detail


def test_the_floor_is_the_gates_own_floor():
    """`tr3_floor` cannot drift from `promotion_judge.shortfall_ci_gate`."""
    f = M.tr3_floor()
    below = shortfall_ci_gate([1.0] * (f - 1), cost_dial_bps=10.0).reason
    at = shortfall_ci_gate([1.0] * f, cost_dial_bps=10.0).reason
    assert f"below the {f} floor" in below
    assert "below the" not in at


def test_at_the_floor_without_a_promotion_is_a_measured_fail_and_with_one_is_met(tmp_path):
    root = _estate(tmp_path)
    _hunted(root, "S-1")
    status = {"S-1": {"state": "HOLDING_AT_T1", "pool": {"pool_key": ["f", "v"], "pooled_n": 31}}}
    _wj(root, M.T2_STATUS_REL, {"as_of": RUN_ON, "status": status})
    assert _reading(M.score(root, RUN_ON), "repeatable paper outcome").state == "NOT_MET"
    status["S-1"]["state"] = "READY_AWAITING_LIVE_FLAG"
    _wj(root, M.T2_STATUS_REL, {"as_of": RUN_ON, "status": status})
    r = _reading(M.score(root, RUN_ON), "repeatable paper outcome")
    assert (r.state, r.mode) == ("MET", "PAPER")


# ---- measure 2: replay admissibility and the paper horizon ------------------

def _prl(root, *, dirty=False, periods=10, resolved=False, with_pass=True):
    _w(root, M.PREDICTIONS_REL, [
        {"kind": "registered", "run_on": "2026-10-01"},
        {"kind": "resolved", "run_on": "2026-10-02", "registered_before_run": not dirty}])
    # F127 / CL-495 (2026-11-13): the pass row carries final_pass and g3, as
    # every live creation pass row does; without them g3_resolution.build_ledger
    # never registers it, and the reader now asks the ledger's own predicate.
    _w(root, M.PASSES_REL, [{"strategy_id": "S-1", "run_on": "2026-08-01",
                             "final_pass": True, "g3": 1.0}] if with_pass else [])
    _w(root, M.TELEMETRY_REL, [{"shape": "period", "strategy_id": "S-1",
                                "period_end": f"2026-{7 + i // 28:02d}-{1 + i % 28:02d}"}
                               for i in range(periods)])
    _w(root, M.G3_RECORD_REL, [{"prediction_id": "S-1", "resolved_at": "2026-10-05"}]
       if resolved else [])


def test_an_unregistered_resolution_is_a_measured_fail(tmp_path):
    root = _estate(tmp_path)
    _prl(root, dirty=True)
    r = _reading(M.score(root, RUN_ON), "complete evidence and prl trail")
    assert (r.state, r.mode) == ("NOT_MET", "REPLAY")


def test_the_paper_half_awaits_its_horizon_and_says_how_far(tmp_path):
    root = _estate(tmp_path)
    _prl(root, periods=24)
    r = _reading(M.score(root, RUN_ON), "complete evidence and prl trail")
    assert (r.state, r.reason) == ("UNMEASURED", "AWAITING_HORIZON")
    assert f"24 of {HORIZON_PERIODS}" in r.detail


def test_a_strategy_past_the_horizon_must_be_resolved(tmp_path):
    root = _estate(tmp_path)
    _prl(root, periods=HORIZON_PERIODS + 1)
    assert _reading(M.score(root, RUN_ON), "complete evidence and prl trail").state == "NOT_MET"
    _prl(root, periods=HORIZON_PERIODS + 1, resolved=True)
    r = _reading(M.score(root, RUN_ON), "complete evidence and prl trail")
    assert (r.state, r.mode) == ("MET", "PAPER")


def test_a_strategy_with_no_creation_pass_is_never_due(tmp_path):
    """A buy-and-hold baseline has no g3 prediction; counting it as due would
    manufacture a permanent NOT_MET."""
    root = _estate(tmp_path)
    _prl(root, periods=HORIZON_PERIODS + 5, with_pass=False)
    r = _reading(M.score(root, RUN_ON), "complete evidence and prl trail")
    assert (r.state, r.reason) == ("UNMEASURED", "AWAITING_HORIZON")


# ---- measure 4, staleness and lookahead ------------------------------------

def _gate(root, day, passed):
    _wj(root, os.path.join("artifacts", "gate", f"m14_gate_run_{day}.json"),
        {"gate": {"passed": passed, "reasons": ["planted"]}})


def test_a_failed_gate_is_not_met_and_a_stale_one_is_carried_as_stale(tmp_path):
    root = _estate(tmp_path)
    _gate(root, "2026-09-01", False)
    assert _reading(M.score(root, RUN_ON), "precision and value-weighted recall gates passed").state == "NOT_MET"
    r = _reading(M.score(root, "2027-01-15"), "precision and value-weighted recall gates passed")
    assert (r.state, r.reason) == ("UNMEASURED", "STALE")
    assert r.last.startswith("NOT_MET")


def test_a_passed_gate_without_the_ground_truth_set_is_not_met_yet(tmp_path):
    root = _estate(tmp_path)
    _gate(root, "2026-09-01", True)
    r = _reading(M.score(root, RUN_ON), "precision and value-weighted recall gates passed")
    assert (r.state, r.reason) == ("UNMEASURED", "NO_INSTRUMENT")


def test_records_dated_after_run_on_are_not_seen(tmp_path):
    root = _estate(tmp_path)
    _gate(root, "2026-09-01", False)
    _gate(root, "2026-10-20", True)          # a decoy from the future
    _wj(root, M.T2_STATUS_REL, {"as_of": "2026-10-20", "status": {}})
    ms = M.score(root, RUN_ON)
    assert _reading(ms, "precision and value-weighted recall gates passed").state == "NOT_MET"
    assert _reading(ms, "repeatable paper outcome").reason == "POSTDATES_RUN"


# ---- measure 7 ---------------------------------------------------------------

def _proposals(root, raised, scored):
    from adaptive_apex.research.shadow_proposals import RECORD_REL
    _w(root, RECORD_REL, [
        {"kind": "considered", "run_on": "2026-10-07", "declined": [{"why": "funnel FLOWING"}]},
        {"kind": "campaign", "run_on": "2026-10-07", "totals": {"raised": raised},
         "skill": {"n_scored": scored}}])


def test_a_d7_class_without_a_generator_holds_measure_seven_unmeasured(tmp_path, monkeypatch):
    # Planted, not read from the live map: on 2026-10-08 the first class had no
    # generator in the estate; F59 (CL-168, addendum 667) built one on
    # 2026-10-09, so the state this test pins must now be constructed.
    from adaptive_apex.research.shadow_proposals import RECORD_REL
    monkeypatch.setattr(M, "proposal_generators",
                        lambda: {M.D7_STAGE1_CLASSES[1]: RECORD_REL})
    root = _estate(tmp_path)
    _proposals(root, 3, 3)
    r = _reading(M.score(root, RUN_ON), "scored adaptation-proposal record for the testable classes")
    assert (r.state, r.reason) == ("UNMEASURED", "NO_INSTRUMENT")
    # Dated 2026-11-17 (F53 / CL-740, Rule A RULED, ledger 03c8f3b0): the
    # campaign's no-change n_scored is no longer read, so "3 scored" is no
    # longer in the detail; the subject (a class with no generator holds the
    # measure NO_INSTRUMENT) is unchanged. Rule A is pinned in
    # tests/test_cl740_cl745_rule_a.py.
    assert "no proposal generator" in r.detail


def test_measure_seven_moves_the_day_both_classes_have_a_generator(tmp_path, monkeypatch):
    from adaptive_apex.research.shadow_proposals import RECORD_REL
    monkeypatch.setattr(M, "proposal_generators",
                        lambda: {c: RECORD_REL for c in M.D7_STAGE1_CLASSES})
    root = _estate(tmp_path)
    key = "scored adaptation-proposal record for the testable classes"
    _proposals(root, 0, 0)
    assert _reading(M.score(root, RUN_ON), key).reason == "NO_OCCASION"
    # Dated 2026-11-17 (F53 / CL-740, Rule A RULED, ledger 03c8f3b0): a
    # campaign's raised/n_scored totals no longer move the measure, so the
    # two struck steps below planted a state the reader no longer reads.
    # The subject stands: with both generators wired, the measure is read
    # from the records and reaches MET on Rule A's own evidence (the plants
    # and twins are tests/test_cl740_cl745_rule_a.py).
    # ~~_proposals(root, 2, 0) -> AWAITING_HORIZON; _proposals(root, 2, 2) -> MET~~
    from adaptive_apex.research.shadow_proposals import RECORD_REL as REL
    rows = []
    for i, day in enumerate(("2026-10-01", "2026-10-02", "2026-10-03",
                             "2026-10-04", "2026-10-05")):
        pid = f"SP-{day}"
        # One record serves both classes here (the monkeypatch), so each row
        # carries both claims: the regime's shares and the universe's floor.
        rows += [{"kind": "raised", "proposal_id": pid, "run_on": day,
                  "horizon_tick": 0, "declared_share": 0.30},
                 {"kind": "resolved", "proposal_id": pid, "run_on": day,
                  "scores": {"no_change": {"actual_share": 0.10},
                             "if_applied": {"class": "AS_EXPECTED",
                                            "passes_floor": 2,
                                            "actual_share": 0.28}}}]
    _w(root, REL, rows)
    assert _reading(M.score(root, RUN_ON), key).state == "MET"


# ---- the verdict: non-compensatory, mode rule, no tally ---------------------

def _ms(spec):
    return M.MilestoneScore(RUN_ON, "M", 5, tuple(
        M.Reading(f"m{i}", s, "MET" if s == "MET" else "FAILED", mode, RUN_ON, (), "", "")
        for i, (s, mode) in enumerate(spec)), ())


def test_the_verdict_is_non_compensatory_and_needs_paper_evidence():
    assert _ms([("MET", "PAPER")] * 7).exit_evidence_complete
    assert not _ms([("MET", "PAPER")] * 6 + [("NOT_MET", "PAPER")]).exit_evidence_complete
    assert not _ms([("MET", "SIMULATION")] * 4 + [("MET", "REPLAY")] * 3).exit_evidence_complete
    assert "Hussain's" in _ms([("MET", "PAPER")] * 7).verdict_words()


def test_nothing_the_scorer_emits_carries_a_tally():
    """Kujawski 2010 / the v10 posture ruling: rows, never 'N of 7'."""
    rc, ms = M.milestone_receipt(RUN_ON, REPO, write=False)
    text = rc.detail + " " + ms.verdict_words() + " " + " ".join(M.rows(ms))
    assert not re.search(r"\b\d+\s+(of|/)\s+7\b", text)
    assert not re.search(r"\b\d+\s*/\s*7\b", text)


# ---- the record and the firewall --------------------------------------------

def test_the_history_is_append_only_idempotent_and_the_only_write(tmp_path):
    root = _estate(tmp_path)
    before = {os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs}
    M.milestone_receipt(RUN_ON, root)
    M.milestone_receipt(RUN_ON, root)
    after = {os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs}
    # F200 / CL-100 (2026-11-19): the history is appended under the estate's
    # append lock (`locked_append.open_append`), whose OS lock lives on the
    # store's own `<store>.lock` sidecar — an empty lock file, no row. That one
    # name is admitted; any OTHER new file is still a write the firewall refuses.
    hist = os.path.join(root, M.HISTORY_REL)
    assert after - before - {hist + ".lock"} == {hist}
    assert os.path.getsize(hist + ".lock") == 0
    rows = open(os.path.join(root, M.HISTORY_REL), encoding="utf-8").read().splitlines()
    assert len(rows) == 1
    assert json.loads(rows[0])["criteria_version"] == M.CRITERIA_VERSION


def test_two_runs_are_identical():
    a = M.history_row(M.score(REPO, RUN_ON))
    b = M.history_row(M.score(REPO, RUN_ON))
    assert a == b


#: The DECLARED readers of the readout. Anything else that names the module or
#: its store is a new reader the firewall must hear about (Campbell 1979).
ALLOWED_READERS = {
    "adaptive_apex/health/milestone_score.py",
    "scripts/run_health_checker.py",
    "scripts/score_milestone.py",
    "scripts/mc_f53_milestone_score.py",
    # dated 2026-11-17 (F53 / CL-740): the Rule A simulation, which calls
    # `rule_a_class` on synthetic worlds and reads no store; like the F53 one
    "scripts/mc_cl740_rule_a.py",
    # dated 2026-11-17 (F32 / CL-821, session A4): the R-CL733-1 stopped-series
    # simulation, frozen in pre-registration 767b9a30; it calls `rule_a_class`
    # on synthetic worlds and reads no store, like the two above
    "scripts/mc_cl733_1_stopped_series.py",
    # dated 2026-12-02 (F53 / CL-825, session A8): the R-CL825-1 open-proposals
    # simulation, frozen after pre-registration 41b73e18; it calls `rule_a_class`
    # on synthetic worlds and reads no store, like the three above
    "scripts/mc_cl825_rule_a_open_proposals.py",
    # the fold's one-off register writer: it NAMES the store in the row text
    # it writes and reads nothing — declared, so the pattern stays strict
    "tools/fold_pending/F53_apply_fold.py",
}


#: What READING is: importing the module, or naming its store. A file that
#: only mentions a gate script's name in an evidence string (the detector
#: register does) is not a reader — the first form of this test said it was.
_READS = re.compile(r"(from\s+[\w.]*milestone_score\s+import|import\s+[\w.]*milestone_score\b"
                    r"|from\s+\.+\s+import\s+[^\n]*\bmilestone_score\b|milestone_scores\.jsonl)")


def test_the_firewall_no_undeclared_reader_of_the_readout():
    found = set()
    for top in ("adaptive_apex", "scripts", "tools"):
        for d, _, fs in os.walk(os.path.join(REPO, top)):
            if "__pycache__" in d:
                continue
            for f in fs:
                if not f.endswith(".py"):
                    continue
                p = os.path.join(d, f)
                src = open(p, encoding="utf-8", errors="replace").read()
                if _READS.search(src):
                    found.add(os.path.relpath(p, REPO).replace("\\", "/"))
    # the pattern must still see the declared readers, or it reads nothing
    assert {"scripts/run_health_checker.py", "scripts/score_milestone.py",
            "scripts/mc_f53_milestone_score.py"} <= found
    assert found <= ALLOWED_READERS, (
        f"undeclared readers of the milestone readout: {sorted(found - ALLOWED_READERS)} — "
        "a done-measure reading reaching a learner or a loop is the Goodhart "
        "surface the firewall exists to prevent")
