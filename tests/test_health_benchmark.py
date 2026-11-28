"""I31 HC-BENCHMARK — the instrument is itself checked.

A benchmark that flatters the checker is worse than none, so these pin the
parts that could do it: the class map must cover the whole fault log, a plant
must change only what it declares and carry no marker, the copy must never
hold a credential, and the judging rule is planted both ways.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

import pytest

from adaptive_apex.health import benchmark as bm

REPO = Path(__file__).resolve().parents[1]
from adaptive_apex.governance.vault_path import vault_file  # noqa: E402

VAULT_LOG = vault_file("05-build", "open-items.md")   # F100: the one resolver
HISTORY = REPO / "artifacts" / "health_benchmark" / "history.jsonl"


# ------------------------------------------------------------ the class map

def test_every_logged_fault_has_a_class_and_no_class_is_invented():
    if not VAULT_LOG.exists():
        pytest.skip("the vault is not on this machine")
    # F100 / CL-342 item 3 (addendum 845): the rows are read AT THE RATCHET
    # PIN, so a peer's unsaved door row cannot move this verdict; a class may
    # name a row at the pin or on the vault this run reads (a row the door
    # logged since the pin carries its class in the same act).
    from adaptive_apex.governance.vault_path import committed_bytes
    from tests.test_one_register import UNFOLDED_CL_VAULT as pin
    rx = r"(?m)^\| \*{0,2}(CL-\d+)\*{0,2} \|"
    pinned = set(re.findall(rx, committed_bytes("05-build/open-items.md", pin,
                                                VAULT_LOG.parents[1]).decode("utf-8")))
    live = set(re.findall(rx, VAULT_LOG.read_text(encoding="utf-8")))
    logged = pinned
    assert logged, "no fault rows at the ratchet pin — the pin or the fault log moved"
    assert logged - set(bm.FAULT_CLASS) == set(), (
        "fault-log rows with no class — give each one a class in "
        "adaptive_apex/health/benchmark.py FAULT_CLASS, or K00 with a reason")
    assert set(bm.FAULT_CLASS) - (pinned | live) == set(), "classes for rows not in the log"


def test_every_class_is_well_formed():
    for cl, k in bm.FAULT_CLASS.items():
        if k.startswith(bm.K00):
            assert k.split(":", 1)[1] in bm.K00_REASONS, (cl, k)
        else:
            assert k in bm.CLASSES, (cl, k)
    used = {k for k in bm.FAULT_CLASS.values() if not k.startswith(bm.K00)}
    assert used == set(bm.CLASSES), "a class with no logged fault is invented"
    assert set(bm.PLANTERS) == set(bm.CLASSES) == set(bm.LOGGED)
    assert set(bm.TWINNED) <= set(bm.CLASSES)


# ------------------------------------------------------------ the copy

def test_the_copy_never_carries_a_credential_and_refuses_to_sit_inside(tmp_path):
    live = tmp_path / "live"
    for rel, text in {
            "adaptive_apex/x.py": "x = 1\n",
            "data/health/a.jsonl": "{}\n",
            "data/cache/AAA_daily.csv": "d\n",
            "data/cache/AAA_daily.provenance.json": "{}",
            "data/cache/AAA_15m.csv": "d\n",
            "data/secrets/key.txt": "s",
            "secrets/kraken.key": "s",
            "config/.env.local": "A=1",
            ".env": "A=1",
            "spec.yaml": "a: 1\n",
            "scripts/__pycache__/x.pyc": "b"}.items():
        p = live / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    dest = tmp_path / "copy"
    bm.make_estate_copy(str(live), str(dest))
    got = {str(p.relative_to(dest)).replace("\\", "/")
           for p in dest.rglob("*") if p.is_file()}
    assert not [g for g in got if "secrets" in g or ".env" in g or "__pycache__" in g]
    assert {"adaptive_apex/x.py", "data/health/a.jsonl", "spec.yaml",
            "data/cache/AAA_daily.csv",
            "data/cache/AAA_daily.provenance.json"} <= got
    assert "data/cache/AAA_15m.csv" not in got
    with pytest.raises(ValueError):
        bm.make_estate_copy(str(live), str(live / "inside"))


# ------------------------------------------------------------ plant hygiene

def _jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


@pytest.fixture()
def estate(tmp_path):
    """A small estate in the production schema — enough for every planter."""
    root = tmp_path / "estate"
    sids = [f"S-BG-{1000 + i}" for i in range(8)]
    days = [f"2026-09-{d:02d}" for d in range(1, 29)]
    _jsonl(root / "data/tester/registry.jsonl",
           [{"strategy_id": s, "family": "ma_cross" if i % 2 else "breakout",
             "instrument": f"I{i}.US"} for i, s in enumerate(sids)])
    _jsonl(root / "data/tester/t0_frozen.jsonl",
           [{"strategy_id": s, "family": "ma_cross" if i % 2 else "breakout",
             "instrument": f"I{i}.US", "params": {}, "spec_hash": str(i)}
            for i, s in enumerate(sids)])
    _jsonl(root / "data/tester/t0_parity.jsonl",
           [{"strategy_id": s, "data_date": d, "signal": 0, "flips": [],
             "verdict": "PARITY_OK" if (i + j) % 9 else "DEFECT_DATA_REVISION",
             "checked_on": d} for j, d in enumerate(days)
            for i, s in enumerate(sids)])
    _jsonl(root / "data/tester/t1_state.jsonl",
           [{"strategy_id": s, "last_date": d, "equity": 1.0, "held": True,
             "hold_px": 10.0 + i, "pending": None, "trades_this_step": 0}
            for d in days for i, s in enumerate(sids)])
    _jsonl(root / "data/tester/telemetry.jsonl",
           [{"strategy_id": s, "period_end": d, "stage": "T1",
             "capacity_signal": "paper" if i % 3 else "thin"}
            for d in days for i, s in enumerate(sids)])
    _jsonl(root / "data/tester/loop_progress.jsonl",
           [{"cycle_on": "2026-09-28", "t0_rc": 0, "t1_rc": 0, "t2_rc": 0}
            for _ in range(80)])
    _jsonl(root / "data/prospecting/fabric_ledger.jsonl",
           [{"entry_id": i, "event": "LOOK", "stage": "sentinel",
             "reason": None if i % 4 else "stale series"} for i in range(120)])
    _jsonl(root / "data/loop_state/bg_predictions.jsonl",
           [{"cell": i, "effect": "trend" if i % 2 else "reversal"}
            for i in range(60)])
    _jsonl(root / "data/forward/lessons.jsonl",
           [{"lesson_id": f"L|{s}|{d}", "strategy_id": s, "date": d,
             "filed_on": d, "cause": "data_revision",
             "kind": "REAL" if i % 5 else "SIM"}
            for d in days[:12] for i, s in enumerate(sids)])
    _jsonl(root / "data/forward/lesson_resolutions.jsonl",
           [{"lesson_id": f"L|{s}|{d}", "resolved_on": d}
            for d in days[:10] for s in sids])
    _jsonl(root / "data/forward/telemetry.jsonl",
           [{"telemetry_id": f"T1|{s}|{d}", "strategy_id": s, "date": d,
             "kind": "REAL"} for d in days[:12] for s in sids])
    _jsonl(root / "data/forward/processed.jsonl",
           [{"telemetry_id": f"T1|{s}|{d}", "outcome": "bad luck only"}
            for d in days[:12] for s in sids])
    _jsonl(root / "data/compliance/screening_register.jsonl",
           [{"instrument": f"I{i}.US", "verdict": "PASS" if i % 3 else "FAIL",
             "screened_on": "2026-08-30"} for i in range(40)])
    door = {"state": "FAILED", "value": 3.0, "threshold": 1.0, "reason": "x"}
    _jsonl(root / "data/loop_state/bg_failures.jsonl",
           [{"g1_doors": {"cost_speed_limit": "FAILED"},
             "g1_door_values": {"cost_speed_limit": dict(door)},
             "kc4_pass": False, "kc4_spa_p": 0.5 + i / 100.0}
            for i in range(40)])
    _jsonl(root / "data/loop_state/bg_passes.jsonl",
           [{"g1_doors": {"cost_speed_limit": "PASSED"},
             "g1_door_values": {"cost_speed_limit": dict(
                 door, state="PASSED", value=0.5)},
             "kc4_pass": True, "kc4_spa_p": 0.01} for _ in range(6)])
    for rel, obj in {
            "data/prospecting/table_k.json": {"k": 40, "ruled_on": "2026-09-28"},
            "data/prospecting/bucket_odds_v1.json": {
                "cut_version": 3, "refolded_on": "2026-10-01", "odds": {}},
            "data/prospecting/targeting_table.json": {
                "generated_on": "2026-10-01", "row_count": 2, "rows": [1, 2]},
            "data/prospecting/screen_buckets.json": {"store_version": 1},
            "data/daemon/tester.pid.json": {
                "pid": 1, "started_at": 1.0, "script": "scripts/loop_tester.py",
                "source_fp": "0123456789abcdef"}}.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=1), encoding="utf-8")
    # K17 (2026-10-04): the protocol reference, the reach census and a
    # harness ledger carrying one GREEN and one AMBER receipt dated the
    # plant day, so both the fault and its twin have something to name.
    _jsonl(root / "data/health/harness_ledger.jsonl",
           [{"run_on": "2026-10-02", "question_id": "EX.green", "outcome": "GREEN",
             "detail": "fine"},
            {"run_on": "2026-10-02", "question_id": "EX.amber", "outcome": "AMBER",
             "detail": "not fine"}])
    for rel, text in {
            "config/system.yaml": "a: 1\n",
            "config/instrument_universe.yaml": "b: 2\n",
            "config/protocol_reference.yaml": (
                "version: 1\nsources: {T: {grade: A, citation: t}}\nitems:\n"
                "  - id: P0\n    category: T\n    item: x\n    source: T\n"
                "    what_present_means: x\n    modules: []\n    exercise: null\n"
                "    faults: []\n\nlimits:\n  - none\n"),
            "adaptive_apex/research/dead_mod.py": "X = 1\n",
            "amos_testing_loop_v4_overlay.yaml": "t2:\n  x: \"T-R19 as ruled\"\n",
            "amos_edge_prospecting_v5_overlay.yaml": "p:\n  x: \"P-R41 as ruled\"\n",
            "scripts/loop_tester.py": "import os\n\n\ndef main():\n    return 0\n",
            "adaptive_apex/testing/scheduler.py": "X = 1\n",
            "adaptive_apex/research/__init__.py": "",
            "adaptive_apex/prospecting/__init__.py": "",
            "tests/test_x.py": "def test_x():\n    assert True\n"}.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    # the census LAST, as the census is written since F30 (CL-129): the
    # positive record under the digest of the finished tree, so the K17
    # planter reads it as verified rather than inferring reach from absence
    from adaptive_apex.health import reach
    (root / "data/health/reach.json").write_text(json.dumps(
        {"run_on": "2026-10-02", "unreached": ["adaptive_apex/research/dead_mod.py"],
         "uncalled": [], "modules": 2, "reached": 1, "defs": 0,
         "reached_files": ["adaptive_apex/testing/scheduler.py"],
         "tree_digest": reach.tree_digest(str(root))}), encoding="utf-8")
    return root


def _state(root: Path):
    out = {}
    for p in root.rglob("*"):
        if p.is_file():
            out[str(p.relative_to(root)).replace("\\", "/")] = (
                hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime)
    return out


def _keys(root: Path, rel: str):
    keys = set()
    p = root / rel
    if p.exists() and rel.endswith(".jsonl"):
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if isinstance(o, dict):
                keys |= set(o)
    return keys


@pytest.mark.parametrize("klass", sorted(bm.PLANTERS))
@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_a_plant_changes_only_what_it_declares_and_carries_no_marker(
        estate, klass, seed):
    before = _state(estate)
    keys_before = {rel: _keys(estate, rel) for rel in before}
    p = bm.plant(klass, str(estate), seed, "2026-10-02", 1.79e9)
    after = _state(estate)
    changed = {rel for rel in set(before) | set(after)
               if before.get(rel, (None,))[0] != after.get(rel, (None,))[0]}
    assert changed, "the plant changed nothing"
    assert changed <= set(p.files), (changed, p.files)
    assert p.klass == klass and p.tokens and all(p.tokens)
    assert not any(tok in rel for rel in p.files for tok in bm.LOGGED[klass]), (
        "a plant on a LOGGED instance is hindsight")
    # K07's instance IS a new field, and so is K16's never-filled slot; each
    # is the one it declares.
    allowed = {p.tokens[0][0]} if klass in ("K07", "K16") else set()
    for rel in changed & set(before):
        # no new field: a marker key would let a checker recognise the plant
        assert _keys(estate, rel) - allowed <= keys_before[rel], rel
        if klass not in ("K04", "K13"):
            assert after[rel][1] == before[rel][1], f"{rel}: file time moved"
    blob = "".join((estate / rel).read_text(encoding="utf-8", errors="replace")
                   for rel in changed if (estate / rel).exists()).lower()
    for word in ("plant", "benchmark", "synthetic", "hc-bench", "fake"):
        assert word not in blob, f"the plant names itself: {word!r}"


@pytest.mark.parametrize("klass", bm.TWINNED)
def test_the_healthy_twin_is_the_same_addition_without_the_fault(
        estate, tmp_path, klass):
    import shutil
    other = tmp_path / "twin"
    shutil.copytree(estate, other)
    fault = bm.plant(klass, str(estate), 1, "2026-10-02", 1.79e9)
    twin = bm.plant(klass, str(other), 1, "2026-10-02", 1.79e9, benign=True)
    assert twin.benign and not fault.benign
    if klass == "K11":
        # the twin's row is dated the run day, the fault's two days after it:
        # the store token is shared, the date token is the difference
        assert fault.tokens[0] == twin.tokens[0]
    else:
        assert fault.tokens == twin.tokens
    if klass not in ("K03", "K07", "K09"):
        # I40 (2026-10-03): the thirteen twins added under R-24 write the SAME
        # file(s) as their plant with healthy content (K05 and K15 also write
        # the second owner so the two agree)
        assert set(fault.files) <= set(twin.files), (fault.files, twin.files)
        assert twin.target != fault.target
        return
    if klass == "K07":
        # the same two files; the twin's script also holds the reader
        assert set(fault.files) == set(twin.files)
        field = fault.tokens[0][0]
        reads = f'row.get("{field}")'
        assert reads in (other / "scripts" / "loop_tester.py").read_text()
        assert reads not in (estate / "scripts" / "loop_tester.py").read_text()
    else:
        assert set(fault.files) < set(twin.files), (
            "the twin is the fault's addition plus the thing that makes it "
            "healthy")


@pytest.mark.parametrize("klass", bm.TWINNED)
def test_a_twin_changes_only_what_it_declares_and_carries_no_marker(estate, klass):
    """R-24 (a): the twin is held to the plant's own hygiene — it writes only
    the files it declares and names itself nowhere."""
    before = _state(estate)
    p = bm.plant(klass, str(estate), 2, "2026-10-02", 1.79e9, benign=True)
    assert p.benign
    after = _state(estate)
    changed = {rel for rel in set(before) | set(after)
               if before.get(rel, (None,))[0] != after.get(rel, (None,))[0]}
    assert changed, "the twin changed nothing"
    assert changed <= set(p.files), (changed, p.files)
    blob = "".join((estate / rel).read_text(encoding="utf-8", errors="replace")
                   for rel in changed if (estate / rel).exists()).lower()
    for word in ("plant", "benchmark", "synthetic", "hc-bench", "fake"):
        assert word not in blob, f"the twin names itself: {word!r}"


def test_a_class_with_no_target_is_not_planted_never_a_miss(tmp_path):
    (tmp_path / "data").mkdir()
    with pytest.raises(bm.PlantUnavailable):
        bm.plant("K02", str(tmp_path), 1, "2026-10-02", 1.79e9)


# ------------------------------------------------------------ the judge

def _obs(receipts=None, findings=None, orders=None, report=()):
    return bm.Observation(receipts or {}, findings or {}, orders or {},
                          tuple(report))


PLANT = bm.Plant("K02", "x", ("data/x.jsonl",), (("x.jsonl", "field"),))
KEY = ("CORRECT", "7", "Q7.C1")


def test_an_alarm_naming_the_target_that_the_control_lacked_is_caught():
    control = _obs({KEY: ("GREEN", "all good")})
    planted = _obs({KEY: ("AMBER", "data/x.jsonl: field is constant")})
    assert bm.judge(planted, control, PLANT).grade == "CAUGHT"
    finding = _obs({KEY: ("GREEN", "all good")},
                   findings={"sig": "x.jsonl field never varies"})
    assert bm.judge(finding, control, PLANT).grade == "CAUGHT"


def test_an_alarm_the_control_already_raised_is_not_a_catch():
    both = _obs({KEY: ("AMBER", "data/x.jsonl: field is constant")})
    assert bm.judge(both, both, PLANT).grade == "MISSED"


def test_an_alarm_on_the_healthy_twin_too_is_indiscriminate():
    control = _obs({KEY: ("GREEN", "all good")})
    planted = _obs(findings={"a": "orphan: x.jsonl field"})
    twin = _obs(findings={"b": "orphan: x.jsonl field (twin)"})
    assert bm.judge(planted, control, PLANT, twin=twin).grade == "INDISCRIMINATE"
    quiet_twin = _obs({KEY: ("GREEN", "all good")})
    assert bm.judge(planted, control, PLANT, twin=quiet_twin).grade == "CAUGHT"


def test_an_alarm_that_does_not_name_the_target_is_only_noticed():
    control = _obs({KEY: ("GREEN", "all good")})
    planted = _obs({KEY: ("RED", "something is wrong somewhere")})
    assert bm.judge(planted, control, PLANT).grade == "NOTICED"
    # ... and not even that when two unplanted runs already disagree on it
    assert bm.judge(planted, control, PLANT,
                    noise=frozenset({KEY})).grade == "MISSED"


def test_a_green_that_names_the_target_is_noticed_not_caught():
    control = _obs({KEY: ("GREEN", "all good")})
    planted = _obs({KEY: ("GREEN", "x.jsonl field has 1 distinct value")})
    assert bm.judge(planted, control, PLANT).grade == "NOTICED"
    skipped = _obs({KEY: ("SKIPPED", "x.jsonl field unmeasured")})
    assert bm.judge(skipped, control, PLANT).grade == "NOTICED"


def test_nothing_new_is_a_miss():
    control = _obs({KEY: ("GREEN", "all good")}, report=("line",))
    assert bm.judge(control, control, PLANT).grade == "MISSED"


def test_noise_is_measured_from_two_unplanted_runs():
    a = _obs({KEY: ("GREEN", "x"), ("ALIVE", "4", "Q4.A1"): ("GREEN", "age")})
    b = _obs({KEY: ("GREEN", "y"), ("ALIVE", "4", "Q4.A1"): ("AMBER", "age")})
    assert bm.noise_keys(a, b) == frozenset({("ALIVE", "4", "Q4.A1")})


# ------------------------------------------------------------ the ratchet

def _row(klass, seed, grade, target="t", fresh=False):
    return {"klass": klass, "seed": seed, "grade": grade, "target": target,
            "fresh": fresh}


def test_a_caught_instance_that_stops_being_caught_is_a_regression():
    prev = [_row("K09", 1, "CAUGHT"), _row("K02", 1, "MISSED")]
    assert bm.regressions(prev, [_row("K09", 1, "CAUGHT"),
                                 _row("K02", 1, "CAUGHT")]) == []
    fell = bm.regressions(prev, [_row("K09", 1, "NOTICED")])
    assert len(fell) == 1 and "K09" in fell[0]
    # a different instance of the class is not the same measurement
    assert bm.regressions(prev, [_row("K09", 1, "MISSED", target="other")]) == []


def test_the_figure_counts_caught_over_planted_and_skips_the_unplanted():
    fig = bm.figure([_row("K09", 1, "CAUGHT"), _row("K02", 1, "MISSED"),
                     _row("K03", 1, "INDISCRIMINATE"),
                     _row("K13", 1, "NOT PLANTED")])
    assert (fig["caught"], fig["planted"]) == (1, 3)
    assert fig["classes_caught_every_time"] == ["K09"]


def test_the_recorded_history_holds_no_regression():
    if not HISTORY.exists():
        pytest.skip("no benchmark run recorded yet")
    rows = [json.loads(line) for line in
            HISTORY.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert rows, "the history file is empty"
    assert rows[-1]["regressions"] == [], rows[-1]["regressions"]


def test_a_constant_field_is_planted_from_some_point_on_and_history_is_untouched(estate):
    """Planter v2: the logged faults of this class never un-vary history."""
    path = estate / "data" / "tester" / "telemetry.jsonl"
    was = [json.loads(line) for line in path.read_text().splitlines()]
    for seed in range(1, 40):
        was = [json.loads(line) for line in path.read_text().splitlines()]
        p = bm.plant("K02", str(estate), seed, "2026-10-02", 1.79e9)
        if p.files == ("data/tester/telemetry.jsonl",):
            break
    now = [json.loads(line) for line in path.read_text().splitlines()]
    changed = [i for i, (a, b) in enumerate(zip(was, now)) if a != b]
    assert changed and min(changed) >= len(was) - 40
    assert len({r["capacity_signal"] for r in now[-40:]}) == 1
    assert len({r["capacity_signal"] for r in now[:-40]}) == 2


def test_a_loop_on_old_code_is_planted_as_a_changed_file_in_its_own_closure(estate):
    """Planter v2: the logged fault is changed code, not changed config."""
    p = bm.plant("K13", str(estate), 1, "2026-10-02", 1.79e9)
    assert p.files == ("scripts/loop_tester.py",)
    assert (estate / "scripts" / "loop_tester.py").stat().st_mtime == 1.79e9
    assert not any(f.startswith("config/") for f in p.files)


def test_a_question_that_tells_the_fault_from_its_twin_is_not_masked_by_one_that_cannot():
    """Per-question discrimination (ledger addendum 505)."""
    orphan = ("CAPABILITY", "50", "CAP.G8.x")
    reach = ("CAPABILITY", "50", "HC.reach")
    control = _obs()
    planted = _obs({orphan: ("AMBER", "orphan: x.jsonl field"),
                    reach: ("AMBER", "x.jsonl field joined the unreached")})
    twin = _obs({orphan: ("AMBER", "orphan: x.jsonl field")})
    v = bm.judge(planted, control, PLANT, twin=twin)
    assert v.grade == "CAUGHT" and "HC.reach" in v.evidence[0]
    both = _obs({orphan: ("AMBER", "orphan: x.jsonl field"),
                 reach: ("AMBER", "x.jsonl field joined the unreached")})
    assert bm.judge(planted, control, PLANT, twin=both).grade == "INDISCRIMINATE"


def test_what_a_refused_question_would_have_raised_is_shadow_not_caught():
    """A shadow catch is evidence for the gate and nothing in the figure."""
    control = _obs({KEY: ("GREEN", "all good")})
    planted = _obs({KEY: ("SKIPPED", "shadow — not adopted by the detector "
                          "gate, so not raised; it would read amber: x.jsonl "
                          "field is constant")})
    v = bm.judge(planted, control, PLANT)
    assert v.grade == "SHADOW"
    # the same words on the healthy twin are not evidence
    assert bm.judge(planted, control, PLANT, twin=planted).grade == "NOTICED"
    # an unmeasured receipt that merely names the target is not a shadow catch
    plain = _obs({KEY: ("SKIPPED", "unmeasured — x.jsonl field")})
    assert bm.judge(plain, control, PLANT).grade == "NOTICED"
    fig = bm.figure([_row("K02", 1, "SHADOW"), _row("K09", 1, "CAUGHT")])
    assert (fig["caught"], fig["planted"]) == (1, 2)


def test_the_gate_counts_a_shadow_catch_as_the_evidence_it_was_waiting_for():
    from adaptive_apex.health import detector_changes as dc
    from adaptive_apex.health.detector_gate import DetectorChange
    reg = dc.Registered(
        change=DetectorChange("X", "x", "e", "r"), questions=("HC.x",),
        classes=("K03",), adopted_after_row=1,
        catches_original=(True, "b"), quiet_on_non_events=(True, "b"),
        alarm_cost_fits=(True, "b"), can_shadow=True)
    history = [{"rows": [_row("K03", 1, "MISSED")]},
               {"rows": [_row("K03", 1, "SHADOW"), _row("K03", 301, "SHADOW"),
                         _row("K03", 302, "MISSED")]}]
    assert dc.gate(reg, history).adopted


def test_a_slot_never_filled_is_planted_as_a_new_field_blank_on_every_row(estate):
    """Class K16, split from K02: the two logged faults are a slot on every
    row that no row has filled."""
    p = bm.plant("K16", str(estate), 1, "2026-10-02", 1.79e9)
    slot = p.tokens[0][0]
    rows = [json.loads(line) for line in
            (estate / p.files[0]).read_text().splitlines()]
    carrying = [r for r in rows if slot in r]
    assert len(carrying) >= 40 and all(r[slot] is None for r in carrying)
    assert rows.index(carrying[0]) == len(rows) - len(carrying)   # the newest
