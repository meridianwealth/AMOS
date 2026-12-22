"""F182 / CL-1467: the machine's commit charge is watched, and a commit near its limit pages.

The RED plant is a commit of 80 % of the limit (the leak of 2026-12-10..17 ran
commit to exhaustion with nothing reading it) and must page; its GREEN twin is
the same path at the measured healthy peak, about 31.6 %, and must not. The
leak rule (trials 1 and 2 NOT ADOPTED) runs in SHADOW: computed, recorded and
shown in the digest, never paged (amos-assistant's word on R-CL1467-1,
2026-12-22, option (a))."""
from __future__ import annotations

import json
import os

from adaptive_apex.alerts import rules
from adaptive_apex.health import resource_watch as RW

GB = 10 ** 9
LIMIT = 200 * GB
NOW = 1_800_000_000.0
STEP = RW.SAMPLE_EVERY_S


def _rows(*, commit_pct=30.0, n=49, leak_per_h=0.0, procs=600):
    out = []
    for i in range(n):
        at = NOW - (n - 1 - i) * STEP
        h = (at - (NOW - (n - 1) * STEP)) / 3600.0
        leaked = int(leak_per_h * h)
        out.append({"at": at, "commit": int(LIMIT * commit_pct / 100.0), "commit_limit": LIMIT,
                    "processes": procs + leaked, "threads": 9000, "handles": 200000,
                    "images": {"python.exe": 120 + leaked, "chrome.exe": 80, "svchost.exe": 90}})
    return out


def _store(tmp_path, rows):
    p = tmp_path / RW.STORE_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return str(tmp_path)


def _machine(root):
    return [c for c in rules.evaluate(root, now=NOW, day="2026-12-22")[0] if c.key.startswith("machine:")]


def test_plant_commit_at_eighty_percent_pages_p1(tmp_path):
    root = _store(tmp_path, _rows(commit_pct=80.0))
    got = _machine(root)
    assert [c.key for c in got] == ["machine:commit:P1"]
    assert got[0].tier == rules.P1


def test_twin_the_same_machine_at_its_healthy_peak_does_not_page(tmp_path):
    root = _store(tmp_path, _rows(commit_pct=31.6))
    assert _machine(root) == []


def test_commit_at_ninety_percent_pages_p0(tmp_path):
    root = _store(tmp_path, _rows(commit_pct=92.0))
    assert [c.key for c in _machine(root)] == ["machine:commit:P0"]


def test_the_floors_page_from_one_sample_without_any_trend(tmp_path):
    root = _store(tmp_path, _rows(commit_pct=80.0, n=1))
    assert [c.key for c in _machine(root)] == ["machine:commit:P1"]


def test_a_leak_the_rule_sees_is_shadow_never_paged(tmp_path):
    rows = _rows(commit_pct=30.0, leak_per_h=60.0)
    res = RW.assess(rows, now=NOW)
    assert res["tier"] == "P1" and res["leaking_image"] == "python.exe"   # the full rule sees it
    assert RW.page(res) == (None, None)                                  # and it does not page
    assert RW.page(res, shadow=False)[0] == "P1"                         # the switch is the only gate
    root = _store(tmp_path, rows)
    assert _machine(root) == []
    lines, _ = rules.digest(root, day="2026-12-22")
    line = [l for l in lines if l.startswith("machine:")]
    assert len(line) == 1 and "shadow, not paged: P1" in line[0] and "python.exe" in line[0]


def test_a_floor_beside_a_shadow_leak_pages_only_the_floor(tmp_path):
    res = RW.assess(_rows(commit_pct=80.0, leak_per_h=60.0), now=NOW)
    tier, reason = RW.page(res)
    assert tier == "P1" and reason.startswith("commit 80.0% of the limit")
    assert "python.exe" not in reason


def test_the_shipped_switch_is_shadow():
    assert RW.LEAK_SHADOW is True


def test_digest_says_the_machine_every_day(tmp_path):
    root = _store(tmp_path, _rows(commit_pct=30.0))
    lines, _ = rules.digest(root, day="2026-12-22")
    assert any(l.startswith("machine: 600 processes") and "(30.0%)" in l for l in lines)
    lines, _ = rules.digest(str(tmp_path / "empty"), day="2026-12-22")
    assert "machine: no resource record yet" in lines


def test_a_stale_or_missing_record_is_a_diagnostic_not_quiet(tmp_path):
    root = _store(tmp_path, [dict(r, at=r["at"] - 3 * 3600) for r in _rows()])
    cands, diags = rules.machine_resources(root, now=NOW)
    assert cands == [] and any("stale" in d for d in diags)
    cands, diags = rules.machine_resources(str(tmp_path / "empty"), now=NOW)
    assert cands == [] and any("no readable sample" in d for d in diags)


def test_observe_records_a_failed_read_as_an_error_row(tmp_path):
    def bad():
        raise OSError("GetPerformanceInfo failed: 5")
    got = RW.observe(str(tmp_path), now=NOW, perf=bad, images=lambda: {"a.exe": 1})
    assert got and "error" in got[0]
    assert "error" in RW.read(str(tmp_path))[-1]


def test_observe_throttles_to_one_sample_per_interval(tmp_path):
    perf = lambda: {"commit": 1, "commit_limit": 10, "processes": 5, "threads": 1, "handles": 1}
    assert RW.observe(str(tmp_path), now=NOW, perf=perf, images=lambda: {})
    assert RW.observe(str(tmp_path), now=NOW + STEP - 1, perf=perf, images=lambda: {}) == []
    assert RW.observe(str(tmp_path), now=NOW + STEP, perf=perf, images=lambda: {})
    assert len(RW.read(str(tmp_path))) == 2


def test_off_windows_nothing_is_sampled(tmp_path, monkeypatch):
    monkeypatch.setattr(RW.sys, "platform", "linux")
    assert RW.observe(str(tmp_path), now=NOW) == []
    assert not os.path.exists(os.path.join(str(tmp_path), RW.STORE_REL))


def test_the_alerts_cycle_samples_the_machine_before_the_rules_read(tmp_path, monkeypatch):
    import importlib.util
    import sys
    calls = []
    monkeypatch.setattr(RW, "observe", lambda root, now: calls.append(("observe", now)))
    real = rules.evaluate
    monkeypatch.setattr(rules, "evaluate", lambda *a, **k: (calls.append(("evaluate", k["now"])), real(*a, **k))[1])
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("_la_cl1467", os.path.join(here, "scripts", "loop_alerts.py"))
    la = importlib.util.module_from_spec(spec)
    sys.modules["_la_cl1467"] = la
    spec.loader.exec_module(la)
    la.cycle(str(tmp_path), now=NOW, day="2026-12-22", hour=1, sender=lambda *a, **k: None,
             configured=False, sleep=lambda s: None, secrets=(), poll=False, liveness={},
             plants=False)
    assert [c[0] for c in calls[:2]] == ["observe", "evaluate"]
