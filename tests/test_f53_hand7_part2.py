"""F53 hand #7 part 2 (session A1, 2026-12-22): the Stage-1 exit scorer's remaining rows.

CL-1337 a book that left out a leg-date is not read; CL-1193 a leg's comparator stands on the series T1 scores
it on; CL-1347 an undated g3 resolution is not counted; CL-1157 one adoption decision per authority, FREE_TEXT
out; CL-1173 / CL-1122 S1-6 says what its pounds stand on; CL-1125 (R-CL1125-1, PROVISIONAL) measure 3 names
the binding own-fill count; CL-1172 the gate artifact's declines block counts E/F declines and leaves removed
ids out; CL-1127 the universe proposals that wait on his hand are a task in L.json.

Each RED plant reproduces its register row on the code before this build; each GREEN twin runs the same path
on a healthy input.
"""
from __future__ import annotations

import json
import os
from datetime import date, timedelta

from adaptive_apex.health import milestone_score as M
from tests.test_cl746_s42_instruments import C, V, _estate


def _write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in rows))


# --- CL-1337: a losing leg whose comparator is missing leaves the book silently ------------------------------

def _drop_comparator_dates(root, sym, dates):
    p = root / "data" / "cache" / M._cache_name(sym)
    lines = p.read_text(encoding="utf-8").splitlines()
    keep = [lines[0]] + [ln for ln in lines[1:] if ln.split(",")[0] not in dates]
    p.write_text("\n".join(keep) + "\n", encoding="utf-8")


def test_cl1337_plant_a_window_missing_a_legs_comparator_dates_is_not_read(tmp_path):
    # The comparator of S-B stops 10 dates before the end (no close carried: the series simply starts late
    # would also do); here its first 20 closes are absent, so S-B's first returns have no comparator.
    ds = _estate(tmp_path, book_extra=0.002)
    _drop_comparator_dates(tmp_path, "X1.US", set(ds[:20]))
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state == M.UNMEASURED and "CL-1337" in r.detail and "S-B" in r.detail, r


def test_cl1337_plant_s1_6_refuses_the_same_partial_window(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002, equity_gbp=10000.0)
    _drop_comparator_dates(tmp_path, "X1.US", set(ds[:20]))
    r = M.read_continuation(str(tmp_path), ds[-1], C)
    assert r.state == M.UNMEASURED and "CL-1337" in r.detail, r


def test_cl1337_twin_a_whole_book_still_reads(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002)
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state == M.MET, r


# --- CL-1193: the ISUS leg's comparator was SPY.US while T1 scores it on ISUS.LSE ----------------------------

def _isus_estate(root, n=None):
    # F53 hand #8 (2026-12-22, A10): `n` added (default unchanged) so the CL-1193 plant can run twelve windows.
    ds = _estate(root, book_extra=0.0, sids=("BH-ISUS-001",)) if n is None else _estate(
        root, n=n, book_extra=0.0, sids=("BH-ISUS-001",))
    (root / "data" / "tester" / "registry.jsonl").write_text(
        json.dumps({"strategy_id": "BH-ISUS-001", "instrument": "ISUS"}) + "\n", encoding="utf-8")
    cache = root / "data" / "cache"
    os.replace(cache / M._cache_name("X0.US"), cache / M._cache_name("ISUS.LSE"))
    # SPY.US flat: a comparator on it would read the leg's own rise as excess.
    (cache / M._cache_name("SPY.US")).write_text(
        "date,value\n" + "".join(f"{d},1.0\n" for d in ds), encoding="utf-8")
    return ds


def test_cl1193_plant_the_isus_leg_is_compared_on_the_series_it_is_scored_on(tmp_path):
    # The leg IS the ISUS.LSE series (book_extra 0), so its excess over its own buy-and-hold is exactly 0:
    # NOT_MET. Compared on a flat SPY.US it read the whole rise as excess: MET.
    # F53 hand #8 (2026-12-22, A10): R-CL1159-1 RULED (addendum 1845 item 15): S1-1 reads O5h, NOT_MET only at
    # look 12, so the estate is twelve windows long (was one, n = S.WINDOW + 1); the assertion is unchanged.
    from adaptive_apex.health import s42_instruments as S
    ds = _isus_estate(tmp_path, n=S.WINDOW * S.GS_LOOKS + 1)
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state == M.NOT_MET, r


def test_cl1193_twin_an_instrument_without_score_on_keeps_its_research_symbol():
    from adaptive_apex.testing.t0_parity import research_symbol
    assert M._scored_symbol("X0.US") == research_symbol("X0.US")[0] == "X0.US"
    assert M._scored_symbol("ISUS") == "ISUS.LSE"


# --- CL-1347: an undated g3 resolution completes S1-2 --------------------------------------------------------

def _prl_estate(root, resolved_at):
    run_on = "2026-12-09"
    _write_jsonl(os.path.join(root, M.PREDICTIONS_REL),
                 [{"kind": "resolved", "run_on": "2026-12-01", "registered_before_run": True}])
    d0 = date(2026, 8, 1)
    _write_jsonl(os.path.join(root, M.TELEMETRY_REL),
                 [{"shape": "period", "strategy_id": "S-BG-1",
                   "period_end": (d0 + timedelta(days=i)).isoformat()} for i in range(70)])
    _write_jsonl(os.path.join(root, M.PASSES_REL),
                 [{"strategy_id": "S-BG-1", "run_on": "2026-08-01", "final_pass": True, "g3": 0.5}])
    row = {"prediction_id": "S-BG-1"}
    if resolved_at is not None:
        row["resolved_at"] = resolved_at
    _write_jsonl(os.path.join(root, M.G3_RECORD_REL), [row])
    return run_on


def test_cl1347_plant_an_undated_resolution_does_not_complete_the_paper_half(tmp_path):
    run_on = _prl_estate(str(tmp_path), None)
    r = M.read_prl_trail(str(tmp_path), run_on, "m")
    assert r.state == M.NOT_MET and "carry no resolved_at" in r.detail, r


def test_cl1347_twin_a_dated_resolution_completes_it(tmp_path):
    run_on = _prl_estate(str(tmp_path), "2026-12-05")
    assert M.read_prl_trail(str(tmp_path), run_on, "m").state == M.MET


# --- CL-1157: release-chain ACTS counted as his adoption decisions -------------------------------------------

def _acts(root, rows):
    _write_jsonl(os.path.join(root, M.RELEASE_ACTS_REL), rows)


def _act(seq, kind, day, rel, token, status="AUTHORISED", quote="okay lets adopt"):
    return {"seq": seq, "kind": kind, "t": f"{day}T10:00:00Z",
            "event": {"release_id": rel, "authority": {"token": token, "status": status, "quote": quote}}}


def test_cl1157_plant_a_re_adopt_and_a_free_text_rollback_are_not_his_decisions(tmp_path, monkeypatch):
    from adaptive_apex.governance import earned_authority as EA
    monkeypatch.setattr(EA, "decisions_from_vault", lambda: [])
    _acts(str(tmp_path), [
        _act(9, "release_adopt", "2026-11-19", "r1", "ADD-1325"),
        _act(10, "release_rollback", "2026-11-19", "r0", "<reason>", status="FREE_TEXT", quote=""),
        _act(11, "release_adopt", "2026-11-19", "r1", "ADD-1325"),
        _act(14, "release_adopt", "2026-12-08", "r2", "ADD-1651", quote="adopt"),
    ])
    ds = M.s42_decisions(str(tmp_path), "2026-12-09")
    assert [(d.klass, d.item) for d in ds] == [("adoption", "r1"), ("adoption", "r2")]


def test_cl1157_twin_a_rollback_under_a_ruling_still_counts(tmp_path, monkeypatch):
    from adaptive_apex.governance import earned_authority as EA
    monkeypatch.setattr(EA, "decisions_from_vault", lambda: [])
    _acts(str(tmp_path), [_act(9, "release_adopt", "2026-11-19", "r1", "ADD-1325"),
                          _act(12, "release_rollback", "2026-11-20", "r0", "ADD-1400", quote="roll it back")])
    assert len(M.s42_decisions(str(tmp_path), "2026-12-09")) == 2


# --- CL-1173 / CL-1122: S1-6 says what the pounds stand on ---------------------------------------------------

def test_cl1173_plant_an_equity_read_after_the_window_is_said_not_to_be_its_capital(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002, equity_gbp=10000.0)
    later = (date.fromisoformat(ds[-1]) + timedelta(days=5)).isoformat()
    p = tmp_path / "data" / "tester" / "t2_status.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["as_of"] = later
    p.write_text(json.dumps(doc), encoding="utf-8")
    r = M.read_continuation(str(tmp_path), later, C)
    assert "NOT the window's own capital" in r.detail and "CL-1122" in r.detail, r


def test_cl1173_twin_an_equity_read_inside_the_window_says_so(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002, equity_gbp=10000.0)
    r = M.read_continuation(str(tmp_path), ds[-1], C)
    assert "inside the window" in r.detail and r.state in (M.MET, M.NOT_MET), r


# --- CL-1125 (R-CL1125-1, PROVISIONAL): measure 3's binding count ---------------------------------------------

def test_rcl1125_plant_the_distance_names_the_own_fill_floor(tmp_path):
    root = str(tmp_path)
    _write_jsonl(os.path.join(root, M.PASSES_REL),
                 [{"strategy_id": s, "run_on": "2026-12-01", "final_pass": True, "g3": 0.5, "route": "hunt"}
                  for s in ("S-1", "S-2")])
    os.makedirs(os.path.join(root, "data", "tester"), exist_ok=True)
    with open(os.path.join(root, M.T2_STATUS_REL), "w", encoding="utf-8") as fh:
        json.dump({"as_of": "2026-12-09", "status": {
            "S-1": {"n_fills": 8, "state": "T1", "pool": {"pool_key": ["fam", "ibkr"], "pooled_n": 10}},
            "S-2": {"n_fills": 2, "state": "T1", "pool": {"pool_key": ["fam", "ibkr"], "pooled_n": 10}}}}, fh)
    r = M.read_repeatable_paper(root, "2026-12-09", "m")
    assert r.reason == "BELOW_FLOOR" and "highest own n 8 of 30 (S-1)" in r.detail, r


# --- CL-1172: the declines block --------------------------------------------------------------------------------

def test_cl1172_plant_e_f_declines_count_and_removed_ids_do_not():
    from adaptive_apex.scenarios.apex_impact import ScenarioDecline
    from adaptive_apex.scenarios.gate_artifact import declines_block

    class _O:
        def __init__(self, sid, kind):
            self.scenario_id, self.kind, self.evidence = sid, kind, None

    block = declines_block([ScenarioDecline("E1-4"), ScenarioDecline("F7-1"),
                            _O("C1-4", "NOT_REGISTRABLE"), _O("C1-2", "NOT_REGISTRABLE")])
    assert block["total"] == 3, block
    assert block["by_kind"] == {"EF_DECLINE": 2, "NOT_REGISTRABLE": 1}
    assert block["removed"] == ["C1-4"]


def test_cl1172_twin_a_scored_outcome_is_never_a_decline():
    from adaptive_apex.scenarios.gate_artifact import declines_block

    class _S:
        scenario_id, scored = "A1-1", True

    assert declines_block([_S()])["total"] == 0


# --- CL-1127: proposals that wait on his hand -----------------------------------------------------------------

def _proposals(root, rows):
    from adaptive_apex.research import shadow_proposals as SP
    _write_jsonl(os.path.join(root, SP.RECORD_REL), rows)


def test_cl1127_plant_an_undecided_proposal_inside_its_horizon_is_a_task(tmp_path):
    from adaptive_apex.reporting import l_emitter as L
    _proposals(str(tmp_path), [{"kind": "raised", "proposal_id": "P-1", "horizon_on": "2026-12-25"}])
    t = L._proposals_task(str(tmp_path), "2026-12-22")
    assert t and "P-1 by 2026-12-25" in t["do"], t


def test_cl1127_twin_a_decided_or_lapsed_proposal_is_not(tmp_path):
    from adaptive_apex.reporting import l_emitter as L
    _proposals(str(tmp_path), [
        {"kind": "raised", "proposal_id": "P-1", "horizon_on": "2026-12-25"},
        {"kind": "decided", "proposal_id": "P-1", "disposition": "applied_by_hand", "on": "2026-12-22"},
        {"kind": "raised", "proposal_id": "P-2", "horizon_on": "2026-12-01"}])
    assert L._proposals_task(str(tmp_path), "2026-12-22") is None


# --- R-CL1159-1 (PROVISIONAL, OFF by default): O5h, the cumulative HAC rule over 12 looks --------------------

def test_rcl1159_plant_switched_on_s1_1_reads_the_cumulative_rule(tmp_path, monkeypatch):
    from adaptive_apex.health import s42_instruments as S
    ds = _estate(tmp_path, book_extra=0.002)
    monkeypatch.setattr(S, "S11_GROUP_SEQUENTIAL", True)
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state == M.MET and "O5h" in r.detail and "look 1 of 12" in r.detail, r


def test_rcl1159_twin_switched_off_the_window_rule_still_reads(tmp_path, monkeypatch):
    # F53 hand #8 (2026-12-22, A10): ~~test_rcl1159_twin_off_by_default_the_ruled_window_rule_stands~~, which
    # asserted S11_GROUP_SEQUENTIAL is False. R-CL1159-1 is RULED (addendum 1845 item 15, "yes") and the switch is
    # ON, so this twin now pins the OFF branch by switching it off; the default is pinned in
    # tests/test_f53_hand8_rulings.py. The reading assertion is unchanged.
    from adaptive_apex.health import s42_instruments as S
    monkeypatch.setattr(S, "S11_GROUP_SEQUENTIAL", False)
    ds = _estate(tmp_path, book_extra=0.002)
    r = M.read_value_proposition(str(tmp_path), ds[-1], V)
    assert r.state == M.MET and "O5h" not in r.detail and "lower 95%" in r.detail, r


def test_rcl1159_not_met_only_at_the_last_look():
    from adaptive_apex.health import s42_instruments as S
    d0 = date(2026, 11, 17)
    flat = [((d0 + timedelta(days=i)).isoformat(), 0.001 * (1 if i % 2 else -1), 0.0)
            for i in range(S.WINDOW * S.GS_LOOKS)]
    assert S.group_sequential(flat[:S.WINDOW * 2])[0] == S.UNMEASURED
    assert S.group_sequential(flat)[0] == S.NOT_MET


def test_rcl1159_the_shipped_rule_is_the_simulated_one():
    import random
    from pathlib import Path
    from adaptive_apex.health import s42_instruments as S
    from scripts import mc_f53_7_round2 as G
    rng = random.Random(1159)
    xs = [rng.gauss(0.0, 0.01) for _ in range(S.WINDOW * 3)]
    assert S.nw_sd(xs) == G.nw_sd(xs)
    root = Path(__file__).resolve().parents[1]
    for seed in ("20261221", "7731"):
        rec = json.loads((root / "artifacts" / "gate" / f"mc_f53_7_round2_seed{seed}.json").read_text(encoding="utf-8"))
        assert rec["c_O5h"] == S.GS_CRITICAL and G.K == S.GS_LOOKS
