"""F268 / CL-1301 — the quarterly kill drill and the drift survey have a scheduled caller.

THE FAULT (vault 05-build/open-items.md, CL-1301): the drill's hook
(`_maybe_quarterly_kill_drill`) and the drift survey's hook lived only in
`scripts/run_full_assurance.py`, which no loop runs; the nightly imports
`adaptive_apex.health.full_assurance` instead, so the drill due on 2026-12-15
(90 days after KD-2026-09-16-SHADOW, the only drill on record) never fires, and
the L report's calendar line says "never yet run" whatever the store holds.

Plants (RED before the build) and twins (GREEN before and after) on the same
paths. Every world writes under tmp_path; nothing reads or writes a live store.
Research: research/R-CL1301-kill-drill-schedule.md.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _sd():
    from adaptive_apex.health import scheduled_drills
    return scheduled_drills


def _estate(tmp_path: Path, drills=()) -> Path:
    """A tmp root carrying the real risk config and, optionally, drill rows."""
    (tmp_path / "config").mkdir()
    shutil.copy(ROOT / "config" / "system.yaml", tmp_path / "config" / "system.yaml")
    health = tmp_path / "data" / "health"
    health.mkdir(parents=True)
    if drills:
        (health / "adversarial_runs.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in drills), encoding="utf-8")
    return tmp_path


def _drill_row(run_on: str, outcome: str = "PASS") -> dict:
    return {"clazz": "kill_drill", "run_on": run_on, "mode": "SHADOW",
            "outcome": outcome, "run_id": f"KD-{run_on}-SHADOW"}


def _rows(root: Path, name: str) -> list:
    p = root / "data" / "health" / name
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


# --- plant 1: the nightly itself runs the hooks, before the assurance pass ----

def test_plant_the_nightly_calls_the_hooks_before_the_assurance_pass():
    src = (ROOT / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    main = src[src.index("def main()"):]
    assert "scheduled_drills" in main, "the nightly never calls the drill or survey hooks"
    assert main.index("run_nightly_hooks(") < main.index("run_full_assurance(run_on")


# --- plant 2: an overdue drill fires once, in SHADOW, through the real drill ----

def test_plant_an_overdue_drill_fires_in_shadow_and_appends_its_row(tmp_path):
    root = _estate(tmp_path, drills=[_drill_row("2026-09-16")])
    lines = _sd().run_nightly_hooks("2026-12-23", str(root))
    rows = [r for r in _rows(root, "adversarial_runs.jsonl") if r.get("clazz") == "kill_drill"]
    assert [r["run_on"] for r in rows] == ["2026-09-16", "2026-12-23"]
    assert rows[-1]["mode"] == "SHADOW" and rows[-1]["outcome"] == "PASS"
    assert any("kill drill" in ln and "PASS" in ln for ln in lines)


def test_plant_no_drill_on_record_is_due(tmp_path):
    root = _estate(tmp_path)
    due = _sd().drill_due(str(root), "2026-12-23")
    assert due["due"] is True and due["last"] is None


# --- plant: a drill inside the quarter is not repeated (the module is new: RED on HEAD) ---

def test_plant_a_drill_inside_the_quarter_is_not_repeated(tmp_path):
    root = _estate(tmp_path, drills=[_drill_row("2026-12-01")])
    seen = []
    lines = _sd().run_nightly_hooks("2026-12-23", str(root),
                                    drill=lambda *a, **k: seen.append(k),
                                    survey=lambda *a, **k: {"aligned": 0, "chains": 0})
    assert seen == []
    assert any("not due" in ln and "2027-03-01" in ln for ln in lines)


def test_plant_the_due_day_is_the_ninetieth(tmp_path):
    root = _estate(tmp_path, drills=[_drill_row("2026-09-16")])
    sd = _sd()
    assert sd.drill_due(str(root), "2026-12-14")["due"] is False
    assert sd.drill_due(str(root), "2026-12-15")["due"] is True
    assert sd.drill_due(str(root), "2026-12-14")["next_due"] == "2026-12-15"


def test_plant_an_unparseable_last_date_drills_anyway(tmp_path):
    root = _estate(tmp_path, drills=[_drill_row("not-a-date")])
    assert _sd().drill_due(str(root), "2026-12-23")["due"] is True


# --- plant 3: automation never arms the live switch ------------------------------

def test_plant_the_hook_never_asks_for_a_live_drill(tmp_path):
    root = _estate(tmp_path)
    seen = []

    def fake(r, **k):
        seen.append(k)
        return {"outcome": "PASS", "rcp": "rcp:x"}

    _sd().run_nightly_hooks("2026-12-23", str(root), drill=fake,
                            survey=lambda *a, **k: {"aligned": 0, "chains": 0})
    assert seen == [{"run_on": "2026-12-23", "live": False}]


# --- plant 4: a broken drill is named and never stops the survey or the night ----

def test_plant_a_raising_drill_is_named_and_the_survey_still_runs(tmp_path):
    root = _estate(tmp_path)
    ran = []

    def boom(*a, **k):
        raise RuntimeError("switch path unwritable")

    lines = _sd().run_nightly_hooks(
        "2026-12-23", str(root), drill=boom,
        survey=lambda *a, **k: ran.append(1) or {"aligned": 6, "chains": 6})
    assert ran == [1]
    assert any("kill drill hook error" in ln and "switch path unwritable" in ln for ln in lines)


def test_plant_a_failed_drill_is_said_on_the_nightly_line(tmp_path):
    root = _estate(tmp_path)
    lines = _sd().run_nightly_hooks(
        "2026-12-23", str(root),
        drill=lambda *a, **k: {"outcome": "FAIL", "rcp": "rcp:y",
                               "legs": {"fire": True, "latch": False}},
        survey=lambda *a, **k: {"aligned": 6, "chains": 6})
    assert any("FAIL" in ln and "latch" in ln for ln in lines)


# --- plant 5: the survey row names the caller that really ran it ----------------

def test_plant_the_survey_runs_nightly_and_its_row_names_its_caller(tmp_path):
    root = _estate(tmp_path, drills=[_drill_row("2026-12-20")])
    _sd().run_nightly_hooks("2026-12-23", str(root))
    rows = _rows(root, "drift_surveys.jsonl")
    assert [r["run_on"] for r in rows] == ["2026-12-23"]
    assert "scheduled_drills" in rows[0]["by"]


# --- plant 6: the one-touch script uses the same hooks ---------------------------

def test_plant_the_one_touch_script_uses_the_same_hooks():
    src = (ROOT / "scripts" / "run_full_assurance.py").read_text(encoding="utf-8")
    assert "scheduled_drills" in src and "run_nightly_hooks(" in src
    assert "def _maybe_quarterly_kill_drill" not in src, "a second copy of the due rule"


# --- plant 7: the L report's calendar line reads the store -----------------------

def test_plant_the_calendar_line_reads_the_last_drill(tmp_path):
    root = _estate(tmp_path, drills=[_drill_row("2026-09-16")])
    from adaptive_apex.reporting import l_emitter
    cal = l_emitter._cal(str(root))
    line = [c for c in cal if "kill drill" in c[1]]
    assert len(line) == 1
    assert "2026-09-16" in line[0][0] + line[0][1] and "2026-12-15" in line[0][0] + line[0][1]
    assert "never" not in line[0][0]


def test_twin_the_calendar_line_with_no_drill_says_none_on_record(tmp_path):
    root = _estate(tmp_path)
    from adaptive_apex.reporting import l_emitter
    line = [c for c in l_emitter._cal(str(root)) if "kill drill" in c[1]]
    assert len(line) == 1 and "no drill on record" in line[0][1]
