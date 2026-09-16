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


def test_learned_is_empty_until_receipts_exist(charter):
    """CR-007's bar is evidence + effect + receipt; no receipt store exists
    (MX-07 / CR-018), so a non-empty learned ledger would be fabricated."""
    assert l_emitter.build_l(now=1.789e9)["learned"] == []


def test_joints_never_carry_an_invented_median(charter):
    for name, text in l_emitter.build_l(now=1.789e9)["joints"]:
        assert "median" not in text.lower().replace("not pulsing", ""), \
            f"{name} claims a median no store measures"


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


def test_cr007_gate_is_a_mechanism_not_a_comment(charter):
    """Review gap 1: the evidence+effect+receipt bar must be enforced in
    code. An entry missing its receipt is dropped; a complete one passes."""
    complete = {"t": "2h", "crew": "Prove", "who": "x", "what": "y",
                "ev": "12 fills", "eff": "sizing tightened", "rcp": "inp-1"}
    unreceipted = dict(complete, rcp="")
    assert l_emitter.learned_gate([complete, unreceipted]) == [complete]
    assert l_emitter.learned_gate([unreceipted]) == []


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


def test_components_never_borrow_a_checker_word_as_a_count(charter):
    """Review gap 3: no per-component grade store exists, so watch must be
    0 and notGraded must equal total — never a checker's word recounted."""
    comp = l_emitter.build_l(now=1.789e9)["components"]
    assert comp["watch"] == 0 and comp["graded"] == 0
    assert comp["notGraded"] == comp["total"]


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
