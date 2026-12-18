"""F119 / CL-1303 and CL-1302: the rollback drill and the release pair.

RED plants (each a way a rollback could not be taken, or would not restore a loop) and GREEN twins (the same
path, healthy). Everything runs on a scratch live root under tmp_path: the folder check and the interpreter
check are injected, the release-acts chain is real (`adopt_authority.append_act`), and the rehearsal must leave
the scratch live root's state, chain and folders exactly as they were."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import adopt_authority as AA
from adaptive_apex.governance import live_root as LR
from adaptive_apex.governance import rollback_drill as D
from adaptive_apex.health import release_promotion as RP

CUR, PREV = "r20261207-aaaaaaa", "r20261118-bbbbbbb"
CC, PC = "a" * 40, "b" * 40
LOOPS = ("alerts", "creation", "tester")


def _ok_verify(path):
    return SimpleNamespace(ok=True, reasons=[], stamp={"release_id": Path(path).name, "commit": "x"})


def _bad_verify(path):
    return SimpleNamespace(ok=False, reasons=["manifest differs: 3 file(s)"], stamp={})


def _env_ok(path):
    return True, "OK: moved 0, missing 0"


def _estate(tmp_path, *, previous=PREV, adopted="2026-12-08"):
    live = tmp_path / "live"
    rd = tmp_path / "releases"
    for rid, c in ((CUR, CC), (PREV, PC)):
        (rd / rid).mkdir(parents=True)
        (rd / rid / LR.STAMP).write_text(json.dumps({"release_id": rid, "commit": c}), encoding="utf-8")
    AA.append_act(live, kind=AA.ADOPT, on=adopted, event={"release_id": CUR, "commit": CC, "previous": previous})
    LR.write_release_state(live, {"current": CUR, "previous": previous, "releases_dir": str(rd),
                                  "history": [{"act": "adopt", "on": adopted, "release_id": CUR}]})
    return live


def _record(live, commit, on, endings, tag="000000"):
    d = live / D.INVENTORY_DIR / f"x-{commit[:7]}-{on}"
    d.mkdir(parents=True, exist_ok=True)
    rec = {"commit": commit, "on": on, "hermetic": True,
           "loops": [{"loop": n, "ended": e} for n, e in endings.items()]}
    (d / f"{on}T{tag}.json").write_text(json.dumps(rec), encoding="utf-8")


def _all(ended="exit 0"):
    return {n: ended for n in LOOPS}


def _receipt(live, tmp_path, **kw):
    kw.setdefault("verify", _ok_verify)
    kw.setdefault("env_check", _env_ok)
    sb = tmp_path / "scratch"
    sb.mkdir(exist_ok=True)
    return RP.rollback_receipt("2026-12-18", str(live), scratch_base=str(sb), **kw)


def _healthy(tmp_path):
    live = _estate(tmp_path)
    _record(live, CC, "2026-12-18", _all())
    _record(live, PC, "2026-12-18", dict(_all(), creation="terminated at budget"))
    return live


# ------------------------------------------------------------------ GREEN twins

def test_twin_healthy_pair_reads_green(tmp_path):
    r = _receipt(_healthy(tmp_path), tmp_path)
    assert r.outcome == "GREEN", r.detail
    assert "rehearsed on a copy" in r.detail and "agrees on every loop" in r.detail


def test_twin_a_loop_failing_under_both_releases_is_no_finding(tmp_path):
    live = _estate(tmp_path)
    _record(live, CC, "2026-12-18", dict(_all(), alerts="exit 2"))
    _record(live, PC, "2026-12-18", dict(_all(), alerts="exit 2"))
    assert _receipt(live, tmp_path).outcome == "GREEN"


def test_twin_the_rehearsal_changes_nothing_and_leaves_no_folder(tmp_path):
    live = _healthy(tmp_path)
    state_before = (live / LR.STATE_REL).read_bytes()
    chain_before = (live / AA.ACTS_REL).read_bytes()
    folders_before = sorted(os.listdir(tmp_path / "releases"))
    _receipt(live, tmp_path)
    assert (live / LR.STATE_REL).read_bytes() == state_before
    assert (live / AA.ACTS_REL).read_bytes() == chain_before
    assert sorted(os.listdir(tmp_path / "releases")) == folders_before
    assert os.listdir(tmp_path / "scratch") == []


# ------------------------------------------------------------------ RED plants: a rollback could not be taken

def test_plant_no_previous_reads_red(tmp_path):
    r = _receipt(_estate(tmp_path, previous=None), tmp_path)
    assert r.outcome == "RED" and "no previous release" in r.detail


def test_plant_previous_fails_verification_reads_red(tmp_path):
    r = _receipt(_healthy(tmp_path), tmp_path, verify=_bad_verify)
    assert r.outcome == "RED" and "fails verification" in r.detail


def test_plant_previous_interpreter_absent_reads_red(tmp_path):
    r = _receipt(_healthy(tmp_path), tmp_path,
                 env_check=lambda p: (False, "the stamp's release environment interpreter is absent"))
    assert r.outcome == "RED" and "interpreter would not launch" in r.detail


def test_plant_broken_chain_fails_the_rehearsal_red(tmp_path):
    live = _healthy(tmp_path)
    p = live / AA.ACTS_REL
    rows = p.read_text(encoding="utf-8").splitlines()
    first = json.loads(rows[0])
    first["event"]["tampered"] = True
    rows[0] = json.dumps(first)
    p.write_text("\n".join(rows) + "\n", encoding="utf-8")
    r = _receipt(live, tmp_path)
    assert r.outcome == "RED" and "rehearsed on a copy" in r.detail and "did not chain" in r.detail


# ------------------------------------------------------------------ AMBER plants: taken, but unproved or not restoring

def test_plant_undrilled_reads_amber(tmp_path):
    live = _estate(tmp_path)
    _record(live, CC, "2026-12-18", _all())
    r = _receipt(live, tmp_path)
    assert r.outcome == "AMBER" and "UNDRILLED" in r.detail


def test_plant_a_run_from_before_the_adoption_does_not_count(tmp_path):
    live = _estate(tmp_path)
    _record(live, CC, "2026-12-18", _all())
    _record(live, PC, "2026-11-19", _all())        # the pair did not exist then
    r = _receipt(live, tmp_path)
    assert r.outcome == "AMBER" and "UNDRILLED" in r.detail


def test_plant_previous_fails_a_loop_the_current_runs_reads_amber(tmp_path):
    live = _estate(tmp_path)
    _record(live, CC, "2026-12-18", _all())
    _record(live, PC, "2026-12-18", dict(_all(), tester="exit 1"))
    r = _receipt(live, tmp_path)
    assert r.outcome == "AMBER" and "would not restore loop tester" in r.detail


def test_plant_previous_lacks_a_loop_reads_amber(tmp_path):
    live = _estate(tmp_path)
    _record(live, CC, "2026-12-18", _all())
    _record(live, PC, "2026-12-18", {n: "exit 0" for n in LOOPS if n != "alerts"})
    r = _receipt(live, tmp_path)
    assert r.outcome == "AMBER" and "would stop loop alerts" in r.detail


def test_plant_current_fails_a_loop_the_previous_runs_reads_amber_cl1302(tmp_path):
    live = _estate(tmp_path)
    _record(live, CC, "2026-12-18", dict(_all(), creation="exit 1"))
    _record(live, PC, "2026-12-18", _all())
    r = _receipt(live, tmp_path)
    assert r.outcome == "AMBER" and "current release fails loop creation" in r.detail


def test_the_newest_run_of_each_release_is_the_one_read(tmp_path):
    live = _estate(tmp_path)
    _record(live, CC, "2026-12-18", _all())
    _record(live, PC, "2026-12-18", dict(_all(), tester="exit 1"), tag="010000")
    _record(live, PC, "2026-12-18", _all(), tag="020000")
    assert _receipt(live, tmp_path).outcome == "GREEN"


# ------------------------------------------------------------------ shadow, and the pair as the shadow before adoption

def test_shadow_caps_a_red_in_the_form_the_shadow_exit_reads(tmp_path):
    from adaptive_apex.health import shadow_exit as SE
    r = _receipt(_estate(tmp_path, previous=None), tmp_path, shadow=True)
    assert r.outcome == "SKIPPED"
    assert re.match(r"^SHADOW\b.{0,80}?it would read (AMBER|RED)\b", r.detail, re.S)
    assert SE.REGISTERED_ON["HC.release.rollback"] == "2026-12-18"


def test_compare_names_each_kind_of_difference():
    base = {"loops": [{"loop": "a", "ended": "exit 0"}, {"loop": "b", "ended": "exit 1"},
                      {"loop": "c", "ended": "terminated at budget"}, {"loop": "d", "ended": "exit 0"}]}
    other = {"loops": [{"loop": "a", "ended": "exit 3"}, {"loop": "b", "ended": "exit 0"},
                       {"loop": "c", "ended": "exit 0"}, {"loop": "e", "ended": "exit 0"}]}
    got = {n: v[0] for n, v in D.compare(base, other).items()}
    assert got == {"a": D.OTHER_FAILS, "b": D.BASE_FAILS, "c": D.SAME_OK,
                   "d": D.MISSING_IN_OTHER, "e": D.MISSING_IN_BASE}


def test_the_nightly_asks_it_and_the_gate_holds_it_in_shadow():
    from adaptive_apex.health import detector_changes as DC
    src = Path("scripts/run_health_checker.py").read_text(encoding="utf-8")
    assert "rollback_receipt(" in src and '"HC.release.rollback" in in_shadow' in src
    assert "HC.release.rollback" in DC.refused_questions(".", answers=[])
