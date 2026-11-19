"""F74 / CL-511 (session A6, 2026-11-19): the F86 retirement gates' live predictions, restated.

Both gates read RED on their live leg alone. Their pre-registrations DATED those predictions ("17
measured today", 2026-10-16; "Prediction on the live stores (2026-10-19)"), each first run recorded them
GREEN, and CL-293's change then closed those 17 orders, so the live count reads 0 for good. The row's
stated cause (CONDITION_FAULTS empty) is not what reddened them: with no key, `all_unkeyed` and
`no_false_done_without_keys` held. Research: research/R-CL511-first-keys.md.

Plants (RED on the base gate bytes, 8191102b) and twins (GREEN, the same path, healthy):

* the pre-registration hash: a CRLF checkout hashed 9d747094 / d7fe509b for the recorded 9b33a7f9 /
  6861ff80; the dated records now verify under the LF hash (twin), and a mismatched hash or a RED
  record does not (plant);
* the live prediction: an undeclared order read as anything but UNKEYED is RED (plant); with the first
  key declared, every undeclared order UNKEYED is GREEN (twin).

The first key itself (HC.arch.cited_values -> CL-106, CL-868) lands once CL-868's door row is at HEAD.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(f"cl511_{name}", REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"cl511_{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


ORDER = _load("mc_f86_order_retirement")
BUILD = _load("mc_f86_build_retirement")


# ------------------------------------------------------------------ the dated predictions
def test_twin_the_dated_records_hold_under_the_lf_hash():
    assert ORDER.prereg_sha1(ORDER.PREREG) == "9b33a7f9238caaa974b6d26d742befaf4b5d0d2a"
    assert BUILD.prereg_sha1(BUILD.PREREG) == "6861ff805e653d0bbc461f4c995aef9a99999cce"
    assert ORDER.dated_held(ORDER.DATED_RECORD, ORDER.prereg_sha1(ORDER.PREREG))
    assert BUILD.dated_held(BUILD.DATED_RECORD, BUILD.prereg_sha1(BUILD.PREREG))


def test_plant_a_red_or_rehashed_record_does_not_hold(tmp_path):
    rec = json.loads(ORDER.DATED_RECORD.read_text(encoding="utf-8"))
    sha = rec["prereg_sha1"]
    red = tmp_path / "red.json"
    red.write_text(json.dumps({**rec, "verdict": "RED"}), encoding="utf-8")
    false_pred = tmp_path / "false.json"
    false_pred.write_text(json.dumps({**rec, "predictions": {"cl293_in_15_19": False}}), encoding="utf-8")
    assert not ORDER.dated_held(red, sha)
    assert not ORDER.dated_held(false_pred, sha)
    assert not ORDER.dated_held(ORDER.DATED_RECORD, "0" * 40)          # another pre-registration
    assert not ORDER.dated_held(tmp_path / "absent.json", sha)


# ------------------------------------------------------------------ the live prediction
def test_twin_with_a_declared_key_every_undeclared_order_reads_unkeyed():
    real = {"classes": {ORDER.UNKEYED: 237, "OPEN_WORK": 1}, "keyed_live": 1, "cl293_would_close": 0}
    assert ORDER.live_predictions(real, True) == {"undeclared_unkeyed": True, "dated_predictions_held": True}


def test_plant_an_undeclared_order_joined_by_name_is_red():
    real = {"classes": {ORDER.UNKEYED: 236, "OPEN_WORK": 2}, "keyed_live": 1, "cl293_would_close": 0}
    assert ORDER.live_predictions(real, True)["undeclared_unkeyed"] is False
    assert not all(ORDER.live_predictions({"classes": {ORDER.UNKEYED: 3}, "keyed_live": 0}, False).values())


def test_build_gate_reads_a_false_done_only_against_the_live_vault():
    assert all(BUILD.live_predictions({"false_dones": 0, "register_source": "x"}, True).values())
    assert all(BUILD.live_predictions({"false_dones": 2, "register_source": "live vault"}, True).values())
    assert not BUILD.live_predictions({"false_dones": 2, "register_source": "vault absent"}, True)[
        "no_false_done_without_keys"]

# ------------------------------------------------------------------ the first key
def test_every_declared_key_names_issued_faults():
    """CL-511: the first key, HC.arch.cited_values -> (CL-106, CL-868), names faults the door issued."""
    from adaptive_apex.governance.id_registry import CONDITION_FAULTS
    from adaptive_apex.health.benchmark import FAULT_CLASS
    assert CONDITION_FAULTS, "CL-511: at least one key is declared"
    for cond, cls in CONDITION_FAULTS.items():
        assert cond.startswith(("F-MECH-", "F-CAP-")), cond
        for cl in cls:
            assert cl in FAULT_CLASS, f"{cond} keys {cl}, which the fault log never issued"
