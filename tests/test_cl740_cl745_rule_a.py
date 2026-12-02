"""F53 / CL-740 and CL-745 (session A10, 2026-11-17).

CL-740: S1-7 is read by Rule A, RULED by Hussain 2026-11-16 (ledger note
03c8f3b0): only a proposal's own claim that can fail counts, scored against
the current value on the same target; every proposal past its horizon
resolved; freshness per class; one sweep date is one occasion; at least 5
occasions per class; NOT_MET when significantly worse at KC4.

CL-745: a criterion changed without a CRITERIA_VERSION bump is an integrity
finding, because the version is checked against a fingerprint of the criteria.

Research: research/R-F53-cl740-745-746-747.md.
"""
from __future__ import annotations

import json
import os

from adaptive_apex.health import milestone_score as M
from adaptive_apex.research import regime_proposals as RP
from adaptive_apex.research import shadow_proposals as SP

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN_ON = "2026-11-17"
KEY = "scored adaptation-proposal record for the testable classes"
DAYS = ("2026-11-01", "2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05",
        "2026-11-06", "2026-11-07")


def _estate(tmp_path):
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "data", "health"))
    with open(os.path.join(REPO, M.CONTRACT_REL), encoding="utf-8") as fh:
        contract = fh.read()
    with open(os.path.join(root, M.CONTRACT_REL), "w", encoding="utf-8") as fh:
        fh.write(contract)
    return root


def _w(root, rel, rows):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _regime(day, n, nc_share, ia_share, *, resolved=True, horizon_tick=0):
    """A regime proposal raised on `day` against a declared share of 0.30,
    with both heads scored on the same bars."""
    pid = f"RP-{day}-X{n}"
    rows = [{"kind": "raised", "proposal_id": pid, "run_on": day,
             "declared_share": 0.30, "horizon_tick": horizon_tick}]
    if resolved:
        rows.append({"kind": "resolved", "proposal_id": pid, "run_on": day,
                     "scores": {"no_change": {"actual_share": nc_share},
                                "if_applied": {"actual_share": ia_share}}})
    return rows


def _universe(day, n, cls, floor):
    pid = f"SP-{day}-{n}"
    return [{"kind": "raised", "proposal_id": pid, "run_on": day, "horizon_tick": 0,
             "forecasts": {"if_applied": {"passes_floor": floor}}},
            {"kind": "resolved", "proposal_id": pid, "run_on": day,
             "scores": {"if_applied": {"class": cls, "passes_floor": floor}}}]


def _read(root):
    return next(r for r in M.score(root, RUN_ON).readings if M.measure_key(r.measure) == KEY)


def _campaign(rows):
    """The campaign row each sweep writes, carrying the no-change head's
    n_scored as `summarise` does: what the struck reader counted."""
    n = sum(1 for r in rows if r.get("kind") == "resolved")
    day = max((r["run_on"] for r in rows), default=DAYS[0])
    return {"kind": "campaign", "run_on": day, "totals": {"raised": n},
            "skill": {"n_scored": n}}


def _both(root, regime_rows, universe_rows):
    _w(root, RP.RECORD_REL, regime_rows + [_campaign(regime_rows)])
    _w(root, SP.RECORD_REL, universe_rows + [_campaign(universe_rows)])


def _good_universe():
    return [r for i, d in enumerate(DAYS[:5]) for r in _universe(d, i, "AS_EXPECTED", 3)]


# ---- CL-740: the plants ------------------------------------------------------

def test_plant_a_proposer_that_always_loses_reads_not_met(tmp_path):
    """RED on the struck reader: it counted the no-change head's n_scored and
    read MET for a proposer whose every claim lost. Rule A's negative case."""
    root = _estate(tmp_path)
    losing = [r for i, d in enumerate(DAYS[:5]) for r in _regime(d, i, 0.29, 0.10)]
    _both(root, losing, _good_universe())
    r = _read(root)
    assert r.state == "NOT_MET", r.detail
    assert "0 won, 5 lost" in r.detail


def test_twin_a_proposer_no_worse_than_the_current_value_reads_met(tmp_path):
    """Green twin: same path, 3 wins and 2 losses over 5 occasions in each
    class. Rule A proves the loop honest, not skilled, so this is MET."""
    root = _estate(tmp_path)
    mixed = []
    for i, d in enumerate(DAYS[:5]):
        mixed += _regime(d, i, 0.10, 0.28) if i < 3 else _regime(d, i, 0.29, 0.10)
    univ = [r for i, d in enumerate(DAYS[:5])
            for r in _universe(d, i, "AS_EXPECTED" if i < 3 else "WORSE", 3)]
    _both(root, mixed, univ)
    r = _read(root)
    assert r.state == "MET", r.detail


def test_a_claim_that_cannot_fail_does_not_count(tmp_path):
    root = _estate(tmp_path)
    good = [r for i, d in enumerate(DAYS[:5]) for r in _regime(d, i, 0.10, 0.28)]
    zero_floor = [r for i, d in enumerate(DAYS[:5]) for r in _universe(d, i, "AS_EXPECTED", 0)]
    _both(root, good, zero_floor)
    r = _read(root)
    assert (r.state, r.reason) == ("UNMEASURED", "BELOW_FLOOR")
    assert "passes_floor 0 cannot fail 5" in r.detail


def test_one_sweep_date_is_one_occasion(tmp_path):
    root = _estate(tmp_path)
    same_day = [r for i in range(6) for r in _regime(DAYS[0], i, 0.10, 0.28)]
    _both(root, same_day, _good_universe())
    r = _read(root)
    assert (r.state, r.reason) == ("UNMEASURED", "BELOW_FLOOR")
    assert "1 occasion(s) counted" in r.detail


def test_a_proposal_past_its_horizon_must_be_resolved(tmp_path):
    """*Dated note, 2026-12-02 (F53 / CL-825, R-CL825-2 RULED by Hussain, "yes", ledger addendum
    1540; session A12):* a due unresolved proposal now holds the class only where, counted a LOSS,
    it could tip Rule A. The observed record is changed from five wins to one tie and four losses
    (not significantly worse alone, p 0.0625), so the one due proposal could tip it (p 0.03125):
    the clause this pins, "every proposal past its horizon resolved", still holds it."""
    root = _estate(tmp_path)
    good = (_regime(DAYS[0], 0, 0.20, 0.20)
            + [r for i, d in enumerate(DAYS[1:5], 1) for r in _regime(d, i, 0.28, 0.10)])
    due = _regime(DAYS[5], 9, 0, 0, resolved=False, horizon_tick=RP.tick_of(DAYS[6]))
    _both(root, good + due, _good_universe())
    r = _read(root)
    assert (r.state, r.reason) == ("UNMEASURED", "AWAITING_HORIZON")
    assert "RP-2026-11-06-X9" in r.detail


def test_freshness_is_per_class_and_the_older_class_dates_the_reading(tmp_path):
    root = _estate(tmp_path)
    old = ("2026-07-01", "2026-07-02", "2026-07-03", "2026-07-04", "2026-07-05")
    stale_regime = [r for i, d in enumerate(old) for r in _regime(d, i, 0.10, 0.28)]
    _both(root, stale_regime, _good_universe())
    r = _read(root)
    assert (r.state, r.reason) == ("UNMEASURED", "STALE")
    assert r.as_of == "2026-07-05"


def test_the_sign_test_is_exact_and_five_is_the_smallest_floor_that_can_fail():
    assert M.sign_test_p(5, 0) == 0.5 ** 5
    assert M.sign_test_p(4, 0) > 0.05
    assert M.RULE_A_MIN_OCCASIONS == 5
    assert M.sign_test_p(0, 0) == 1.0


def test_the_regime_claim_is_scored_on_the_declared_share():
    raised = {"declared_share": 0.30}
    res = lambda nc, ia: {"scores": {"no_change": {"actual_share": nc},
                                     "if_applied": {"actual_share": ia}}}
    assert M.regime_claim(raised, res(0.10, 0.25))[0] == M.WIN
    assert M.regime_claim(raised, res(0.25, 0.10))[0] == M.LOSS
    assert M.regime_claim(raised, res(0.20, 0.40))[0] == M.TIE
    assert M.regime_claim(raised, {"scores": {"no_change": {"class": "INCONCLUSIVE"}}})[0] is None


# ---- CL-745: the version is checked ------------------------------------------

def test_plant_a_criterion_changed_without_a_version_is_an_integrity_finding(tmp_path, monkeypatch):
    """RED on HEAD: CRITERIA_VERSION was a hand-bumped constant nothing checked
    (d6118f40 changed measure 3 and left it at 1)."""
    root = _estate(tmp_path)
    orig = M.READERS["complete evidence and prl trail"]

    def reworded(root_, run_on, measure):
        r = orig(root_, run_on, measure)
        return M.Reading(r.measure, r.state, r.reason, r.mode, r.as_of, r.sources,
                         r.criterion + " (reworded)", r.detail, r.last)
    monkeypatch.setitem(M.READERS, "complete evidence and prl trail", reworded)
    ms = M.score(root, RUN_ON)
    assert any("criteria changed without a version" in i for i in ms.integrity)
    assert M.receipt_from(ms).outcome == "AMBER"


def test_twin_the_landed_criteria_match_their_pinned_version(tmp_path):
    assert M.CRITERIA_FINGERPRINTS[M.CRITERIA_VERSION] == M.criteria_fingerprint()
    ms = M.score(_estate(tmp_path), RUN_ON)
    assert not any("criteria changed" in i for i in ms.integrity)
    assert M.history_row(ms)["criteria_fingerprint"] == M.criteria_fingerprint()


def test_the_version_moved_past_the_criterion_d6118f40_changed():
    assert M.CRITERIA_VERSION >= 2
    assert "R-F53-3 (b)" in M.read_repeatable_paper("/nonexistent", RUN_ON, "x").criterion
