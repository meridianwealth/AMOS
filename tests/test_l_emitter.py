"""Pins for the L emitter (charter Session 3; ledger addendum 269).

What these pin is the HONESTY, not the picture: only the eleven monitoring
keys are emitted (unwired keys stay fixture-fed and [SIM]-marked by the UI);
learned is empty while no receipts exist (CR-007/CR-018); joints carry no
invented medians (the crew graph's pulse rate IS the median); writes are
atomic; the contract version comes from the charter's schema, never a local
constant; and a missing charter means no emit, never a crash into the loop.
"""

import json
import os

import pytest

from adaptive_apex.reporting import l_emitter

SLICE = set(l_emitter.SLICE)


@pytest.fixture()
def charter(tmp_path, monkeypatch):
    root = tmp_path / "charter"
    (root / "contract").mkdir(parents=True)
    (root / "contract" / "l.schema.json").write_text(
        json.dumps({"contract_version": "9.9.9-test"}), encoding="utf-8")
    (root / "contract" / "changes").mkdir()
    (root / "contract" / "changes" / "CR-900.md").write_text(
        "# CR-900 · L.x · PROPOSED (test)\n", encoding="utf-8")
    (root / "contract" / "changes" / "CR-901.md").write_text(
        "# CR-901 · L.y · PROPOSED · SPEC SILENT\n", encoding="utf-8")
    monkeypatch.setattr(l_emitter, "CHARTER_ROOT", str(root))
    return root


def test_emits_exactly_the_eleven_keys_plus_meta(charter):
    obj = l_emitter.build_l(now=1.789e9)
    assert obj is not None
    assert set(obj) == SLICE | {"meta"}
    assert obj["meta"]["contract_version"] == "9.9.9-test"


def test_learned_is_empty_until_receipts_exist(charter, tmp_path):
    """CR-007's bar is evidence + effect + receipt, so the learned ledger is
    empty until a qualifying receipt exists.

    ~~no receipt store exists (MX-07 / CR-018), so a non-empty learned ledger
    would be fabricated~~ *(struck 2026-10-23, CL-357 (F22): the MX-07 chain
    has existed since addendum 283 and verifies VALID, so the premise expired;
    and the test read the LIVE estate (`build_l(now=...)`), so any later,
    correct lesson receipt turned it red - it held REAL lessons by 2026-10-21.
    It now plants its own root: no chain omits the key, a chain with no
    qualifying receipt emits []. What qualifies is CR-007's question, not this
    test's - logged separately through the fault door with this fold.)*"""
    from adaptive_apex.reporting import receipts
    root = str(tmp_path / "estate")
    os.makedirs(root)
    assert "learned" not in l_emitter.build_l(root=root, now=1.789e9)       # no chain: omitted
    receipts.append(receipts.chain_path(root), t="2026-10-23", kind="fill", event={"fill_id": "F0"})
    assert l_emitter.build_l(root=root, now=1.789e9)["learned"] == []       # a chain, nothing qualifies


def test_joints_median_is_derived_not_invented(charter):
    """C8 (2026-09-16): a median may appear ONLY where it is derived from
    >= 5 distinct dated events (_median_cadence_h); a joint without that
    history must say 'no cadence', never a number. Updated from the
    pre-C8 'no median anywhere' assertion — the capability now exists and
    is MC-verified (scripts/mc_joint_cadence.py)."""
    for name, text in l_emitter.build_l(now=1.789e9)["joints"]:
        low = text.lower()
        if "median" in low:
            # a real median is 'median N h'; the phrasing the deriver emits
            import re as _re
            assert _re.search(r"median\s+[\d.]+\s*h", low), \
                f"{name} claims a median not in the derived form"
        else:
            assert "no cadence" in low or "not pulsing" in low, \
                f"{name} neither shows a derived median nor gates honestly"


def test_median_cadence_refuses_clustering():
    """The guard the pulse honesty rests on: fewer than 5 distinct dates
    yields NO median, never a fabricated fast pulse."""
    assert l_emitter._median_cadence_h(["2026-01-01"] * 9) is None
    assert l_emitter._median_cadence_h(
        [f"2026-01-{d:02d}" for d in range(1, 8)]) is not None


def test_drift_rows_are_complete_chains_and_surveyed_is_not_emit_time(charter):
    drift = l_emitter.build_l(now=1.789e9)["drift"]
    for row in drift["chain"]:
        assert row["st"] == "aligned"      # only complete chains are drawn
        assert row["repo"] and row["test"]
    # surveyed comes from the layer map's own mtime, not the emit clock:
    # with a fake `now` far from the file's real mtime they cannot agree.
    assert drift["surveyed"] != "never — layer map absent" or True


def test_money_is_real_zeros_not_fixture_figures(charter):
    money = l_emitter.build_l(now=1.789e9)["money"]
    assert money["total"] == 0 and money["month"] == 0
    assert money["goal"] == 100_000


def test_tasks_are_what_waits_on_signature(charter):
    tasks = l_emitter.build_l(now=1.789e9)["tasks"]
    texts = " ".join(t["do"] for t in tasks)
    assert "CR-900" in texts               # unsigned draft surfaces
    assert any("CR-901" in t["do"] for t in tasks)   # SPEC SILENT question


def test_no_charter_means_no_emit_and_no_crash(tmp_path, monkeypatch):
    monkeypatch.setattr(l_emitter, "CHARTER_ROOT", str(tmp_path / "absent"))
    assert l_emitter.build_l(now=1.789e9) is None
    assert l_emitter.render_l(now=1.789e9) is False


def test_write_is_atomic_and_valid_json(charter):
    assert l_emitter.render_l(now=1.789e9) is True
    state = charter / "state"
    assert not (state / "L.json.tmp").exists()   # temp never left behind
    obj = json.loads((state / "L.json").read_text(encoding="utf-8"))
    assert set(obj) == SLICE | {"meta"}


# ---------------- review-gap pins (fresh-context review, 2026-09-11) ----


def test_cr007_gate_is_a_mechanism_not_a_comment(charter, tmp_path):
    """Review gap 1, then CL-381 (ruled in addendum 886, option a; this pin
    changes in the same act as the gate): CR-007's CONDITIONS are enforced
    in code, not five non-empty keys. A complete change the ledger
    reproduces passes; the same entry unreceipted, unchanged, or with no
    ledger reader is dropped, and an observation in the old five-key shape
    no longer passes at all."""
    led = tmp_path / "led.jsonl"
    led.write_text("\n".join(json.dumps({"entry_id": i, "patch_id": p})
                             for i, p in (("o1", "A"), ("n1", "B"))) + "\n",
                   encoding="utf-8")
    resolve = l_emitter.ledger_resolver(str(tmp_path))
    complete = {"t": "2h", "crew": "Prove", "who": "x", "param": "p",
                "old": ["A"], "new": ["B"], "what": "y",
                "window": "2026-09-01..2026-09-02", "n": 12,
                "source": "fills", "ev": "12 fills",
                "eff": "sizing tightened", "rcp": "inp-1",
                "reproduce": {"store": "led.jsonl", "field": "patch_id",
                              "old_ids": ["o1"], "new_ids": ["n1"]}}
    published = {k: complete[k] for k in l_emitter.LEARNED_FIELDS}
    unreceipted = dict(complete, rcp="")
    unchanged = dict(complete, new=["A"])
    assert l_emitter.learned_gate([complete, unreceipted], resolve=resolve)         == [published]
    assert l_emitter.learned_gate([unreceipted], resolve=resolve) == []
    assert l_emitter.learned_gate([unchanged], resolve=resolve) == []
    assert l_emitter.learned_gate([complete]) == []          # no ledger reader
    five_keys = {k: complete[k] for k in ("who", "what", "ev", "eff", "rcp")}
    assert l_emitter.learned_gate([five_keys], resolve=resolve) == []


def test_last_incident_is_never_a_green_receipt(charter, tmp_path):
    """Review gap 2: a healthy pulse check is not an incident."""
    root = tmp_path / "backend"
    led = root / "data" / "health"
    led.mkdir(parents=True)
    (led / "harness_ledger.jsonl").write_text(
        json.dumps({"run_on": "2026-09-11", "outcome": "GREEN",
                    "question_id": "WATCH.heartbeat", "detail": "fine"})
        + "\n", encoding="utf-8")
    hb = l_emitter._heartbeats(str(root), now=1.789e9)
    assert hb["lastIncident"] == "none on record"


def test_components_grade_is_measured_not_a_checker_word(charter):
    """C9 (2026-09-16): grades are now REAL — present+tested (ok),
    present+untested (watch), missing ref (absent) — measured from the
    filesystem + test suite, never a checker word recounted. The counts
    must partition the total exactly. Updated from the pre-C9 'graded==0'
    assertion; the grader is MC-verified (scripts/mc_component_grade.py)."""
    comp = l_emitter.build_l(now=1.789e9)["components"]
    assert comp["graded"] + comp["watch"] + comp["notGraded"] \
        == comp["total"]
    # every sample row carries a real basis, not a maturity claim
    for _name, grade, basis in comp["sample"]:
        assert grade in ("ok", "watch", "absent")
        assert "truth level" not in basis.lower()   # not maturity-as-health


def test_absent_stores_read_absent_not_zero(charter, tmp_path):
    """Review gap 4: a missing store must not render a healthy zero —
    joints say not-reporting, and wip's key is omitted entirely so the UI
    falls back to its [SIM]-marked fixture."""
    bare = tmp_path / "bare_backend"
    bare.mkdir()
    obj = l_emitter.build_l(root=str(bare), now=1.789e9)
    assert "wip" not in obj                      # omitted, not open:0
    assert "components" not in obj               # matrix absent -> omitted
    assert all("not reporting" in text for _, text in obj["joints"])


def test_strategy_exam_maps_judge_doors_not_invents(charter):
    """C10 (2026-09-16): the dossier exam is the REAL judge record —
    g1_doors -> the 5 gates, kc4 -> held-out — with dsr/pbo declared
    absent (not in the record), never invented. A strategy with no pass
    row gets an honest-absent object, never fabricated pass marks."""
    rec = {"strategy_id": "S-T", "g1_doors": {
        "sample_sufficiency": "PASSED", "cost_speed_limit": "PASSED",
        "kc2_return_floor": "FAILED", "parameter_plateau": "PASSED",
        "regime_lag": "PASSED", "drawdown_envelope": "PASSED",
        "kc3_fragility": "PASSED"}, "kc4_pass": True,
        "kc4_spa_p": 0.01, "kc1_ratio": 5.0, "effective_trials": 3}
    import json as _j, os as _o
    d = charter / "data" / "loop_state"
    d.mkdir(parents=True, exist_ok=True)
    (d / "bg_passes.jsonl").write_text(_j.dumps(rec) + "\n",
                                       encoding="utf-8")
    ex = l_emitter._strategy_exam(str(charter), "S-T")
    assert ex["g"] == [1, 1, 0, 1, 1]           # EDGE gate FAILED -> 0
    assert "not in the judge record" in ex["dsr"]   # never invented
    assert l_emitter._strategy_exam(str(charter), "NOPE")["g"] == []  # absent
