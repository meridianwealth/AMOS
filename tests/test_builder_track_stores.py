"""Builder Track V-gates: G-05 kill drill (exhaustive leg enumeration),
G-07 admission object (exhaustive condition enumeration), G-04 witness
registry pins, G-08/G-09/G-10/G-18 emit honesty.

Methods per R-gate records: the drill and admission object have small
finite state spaces — enumeration, not sampling, per the track's own
V-gate menu.
"""

import importlib.util
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(script):
    spec = importlib.util.spec_from_file_location(
        script, os.path.join(HERE, "scripts", f"{script}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------ G-05 drill
def _drill_root(tmp_path):
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "config"), exist_ok=True)
    with open(os.path.join(root, "config", "system.yaml"), "w",
              encoding="utf-8") as fh:
        fh.write("risk:\n  max_position_size: 0.001\n"
                 "  max_open_orders: 1\n  max_daily_loss_quote: 25.0\n")
    return root


def test_drill_passes_on_the_real_mechanism(tmp_path):
    mod = _load("run_kill_drill")
    row = mod.run_drill(_drill_root(tmp_path), run_on="2026-09-16")
    assert row["outcome"] == "PASS" and all(row["legs"].values())
    assert row["mode"] == "SHADOW" and row["rcp"].startswith("rcp:")


def test_drill_fails_loudly_when_a_leg_breaks(tmp_path, monkeypatch):
    """Enumeration: break the fire leg (no conditions registered) — the
    drill must FAIL, not pass vacuously. A drill that cannot fail is
    not a drill (gate-4 first-run suspicion rule applied here)."""
    mod = _load("run_kill_drill")
    import adaptive_apex.runtime.kill_conditions as kc
    real = kc.build_default_kill_conditions
    monkeypatch.setattr(mod, "build_default_kill_conditions",
                        lambda risk: real({}))   # nothing registered
    row = mod.run_drill(_drill_root(tmp_path), run_on="2026-09-16")
    assert row["outcome"] == "FAIL" and row["legs"]["fire"] is False


def test_drill_without_ruled_threshold_refuses(tmp_path):
    mod = _load("run_kill_drill")
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "config"), exist_ok=True)
    with open(os.path.join(root, "config", "system.yaml"), "w",
              encoding="utf-8") as fh:
        fh.write("risk:\n  max_open_orders: 1\n")
    with pytest.raises(SystemExit, match="no ruled threshold|no "
                                         "max_daily_loss_quote"):
        mod.run_drill(root, run_on="2026-09-16")


def test_drill_receipt_lands_on_the_chain(tmp_path):
    from adaptive_apex.reporting import receipts
    mod = _load("run_kill_drill")
    root = _drill_root(tmp_path)
    row = mod.run_drill(root, run_on="2026-09-16")
    rc = receipts.find(receipts.chain_path(root), kind="drill",
                       key="run_id", value=row["run_id"])
    assert rc is not None and receipts.receipt_id(rc) == row["rcp"]


# ------------------------------------------------------ G-07 admission
def test_admission_exhaustive_no_class_is_admitted_today():
    """Enumeration over every mapped class + an unknown: condition 5
    (signed CR) is unmet everywhere by construction, so NOTHING is
    admitted — the object is fail-closed end to end today."""
    from adaptive_apex.compliance.admission import admission, _VENUE_ADAPTERS
    for cls in list(_VENUE_ADAPTERS) + ["unknown", ""]:
        a = admission(HERE, cls)
        assert a.admitted is False
        assert len(a.conditions) == 5
        assert a.why()   # a failing admission always states why


def test_admission_conditions_carry_bases():
    from adaptive_apex.compliance.admission import admission
    a = admission(HERE, "spot_crypto")
    for c in a.conditions:
        assert c.basis.strip(), c.name


def test_admission_kill_condition_requires_a_drill(tmp_path):
    """kill_path met needs mechanism AND a PASS drill on record —
    mechanism alone was exactly G-05's overstatement."""
    from adaptive_apex.compliance.admission import admission
    a = admission(str(tmp_path), "spot_crypto")   # bare root: no drill
    kill = {c.name: c for c in a.conditions}["kill_path"]
    assert kill.met is False


# ------------------------------------------------------ G-04 witnesses
def test_witness_registry_pins():
    from adaptive_apex.data_vendors.witnesses import (
        witness_count, witness_status, REQUIRED)
    assert REQUIRED == 3
    assert witness_count("crypto") == 2
    assert witness_count("commodity") == 0
    assert "blocked by ruling" in witness_status("commodity")
    assert "[SIM]" in witness_status("crypto")
    assert "fail-closed" in witness_status("nonsense")


# ------------------------------------------------- emit honesty checks
def test_stress_projects_drill_rows(tmp_path):
    from adaptive_apex.reporting import l_emitter
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "data/health"), exist_ok=True)
    assert l_emitter._stress(root) == []          # empty store -> []
    with open(os.path.join(root, "data/health/adversarial_runs.jsonl"),
              "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"run_id": "KD-X", "run_on": "2026-09-16",
                             "clazz": "kill_drill", "mode": "SHADOW",
                             "legs": {"fire": True}, "outcome": "PASS",
                             "rcp": "rcp:abc"}) + "\n")
    rows = l_emitter._stress(root)
    assert len(rows) == 1 and len(rows[0]) == 2
    assert "rcp:abc" in rows[0][0] and "PASS" in rows[0][1]


def test_sched_states_why_when_no_batch_exists(tmp_path):
    from adaptive_apex.reporting import l_emitter
    root = str(tmp_path)
    assert l_emitter._sched(root) is None       # store ABSENT -> omitted
    os.makedirs(os.path.join(root, "data/tester"), exist_ok=True)
    open(os.path.join(root, "data/tester/telemetry.jsonl"), "w").close()
    rows = l_emitter._sched(root)               # present, no batch -> why
    assert len(rows) == 1 and "no allocation batch has ever run" in rows[0][1]


def test_compliance_pending_is_derived_not_asserted():
    from adaptive_apex.reporting import l_emitter
    out = l_emitter._compliance(HERE)
    assert out is not None
    # 5 dossiers, 3 signed -> 2 unsigned + 1 owed forex dossier = 3
    assert out["pending"] == 3
    assert "currency_pair_forex" in out["dossiers"]


def test_drift_surveyed_reads_the_recurring_survey(tmp_path):
    from adaptive_apex.reporting import l_emitter
    mod = _load("run_drift_survey")
    root = str(tmp_path)
    mod.run_survey(root, run_on="2026-09-16")
    d = l_emitter._drift(root)
    assert "recurring survey" in d["surveyed"]


def test_drift_survey_records_broken_chains(tmp_path):
    mod = _load("run_drift_survey")
    row = mod.run_survey(str(tmp_path), run_on="2026-09-16")
    # bare tmp root: every pin is missing -> all BROKEN, none dropped
    assert row["aligned"] == 0 and row["chains"] == 6
    assert all(r["st"] == "BROKEN" and r["missing"]
               for r in row["results"])
