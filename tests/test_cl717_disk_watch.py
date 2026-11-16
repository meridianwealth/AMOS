"""F182 / CL-717: the live disk's free space is watched, and a filling disk pages.

The RED plant replays the shape of the fall measured 2026-11-03..13 (about 234
GB a day on a 4,000 GB disk) and must page; its GREEN twin is the same disk,
same path, holding steady at the same level, and must not."""
from __future__ import annotations

import json
import os
from collections import namedtuple

from adaptive_apex.alerts import rules
from adaptive_apex.health import disk_watch as DW

GB = 10 ** 9
TOTAL = 4000 * GB
DAY = 86400.0
NOW = 1_800_000_000.0
U = namedtuple("U", "total used free")


def _rows(vol, frees, *, step=DW.SAMPLE_EVERY_S, end=NOW, roles=("live", "temp")):
    n = len(frees)
    return [{"at": end - (n - 1 - i) * step, "volume": vol, "roles": list(roles),
             "total": TOTAL, "free": int(f)} for i, f in enumerate(frees)]


def _falling(start_free, per_day, hours=36):      # the window plus the envelope
    n = int(hours * 3600 / DW.SAMPLE_EVERY_S) + 1
    return [start_free + per_day * (n - 1 - i) * DW.SAMPLE_EVERY_S / DAY for i in range(n)]


def _store(tmp_path, rows):
    p = tmp_path / DW.STORE_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return str(tmp_path)


def test_plant_a_disk_falling_like_november_pages_p1(tmp_path):
    root = _store(tmp_path, _rows("C:", _falling(1500 * GB, 234 * GB)))
    cands, _ = rules.disk_space(root, now=NOW)
    assert [c.tier for c in cands] == ["P1"]
    c = cands[0]
    assert c.key == "disk:C::P1" and c.title == "LIVE DISK FILLING"
    assert "falling 234.0 GB/day" in c.lines[0]
    assert any(c.key == "disk:C::P1" for c in rules.evaluate(root, now=NOW, day="2026-11-13")[0])


def test_twin_the_same_disk_holding_steady_does_not_page(tmp_path):
    root = _store(tmp_path, _rows("C:", [1500 * GB] * 97))
    cands, diags = rules.disk_space(root, now=NOW)
    assert cands == [] and diags == []
    r = DW.assess(DW.read(root), now=NOW)["C:"]
    assert r["tier"] is None and abs(r["rate_per_day"]) < 1


def test_a_falling_disk_above_the_gate_does_not_page(tmp_path):
    # 75 % free and falling 234 GB/day: fills inside a week of extrapolation
    # only beyond the gate, so it is the digest's, not a page (Red Hat 1632762)
    root = _store(tmp_path, _rows("C:", _falling(3000 * GB, 234 * GB)))
    assert rules.disk_space(root, now=NOW)[0] == []


def test_freeing_space_resolves_even_while_the_fitted_line_still_falls(tmp_path):
    frees = _falling(1500 * GB, 234 * GB)
    frees[-1] = 2000 * GB               # an operator cleanup above the 40 % gate
    root = _store(tmp_path, _rows("C:", frees))
    r = DW.assess(DW.read(root), now=NOW)["C:"]
    assert r["full_in_s"] is not None and r["tier"] is None


def test_p0_when_full_within_a_day_under_twenty_percent(tmp_path):
    root = _store(tmp_path, _rows("C:", _falling(500 * GB, 600 * GB)))
    assert [c.tier for c in rules.disk_space(root, now=NOW)[0]] == ["P0"]


def test_floors_page_without_any_trend(tmp_path):
    root = _store(tmp_path, [_rows("C:", [180 * GB])[0]])
    assert [c.tier for c in rules.disk_space(root, now=NOW)[0]] == ["P1"]
    root2 = _store(tmp_path / "b", [_rows("C:", [100 * GB])[0]])
    assert [c.tier for c in rules.disk_space(root2, now=NOW)[0]] == ["P0"]


def test_too_few_samples_is_a_diagnostic_not_quiet(tmp_path):
    root = _store(tmp_path, _rows("C:", [1500 * GB, 1400 * GB]))
    cands, diags = rules.disk_space(root, now=NOW)
    assert cands == [] and any("no fall rate yet" in d for d in diags)


def test_a_stale_record_is_a_diagnostic(tmp_path):
    root = _store(tmp_path, _rows("C:", _falling(500 * GB, 600 * GB), end=NOW - 3 * 3600))
    cands, diags = rules.disk_space(root, now=NOW)
    assert cands == [] and any("stale" in d for d in diags)


def test_no_record_is_a_diagnostic(tmp_path):
    cands, diags = rules.disk_space(str(tmp_path), now=NOW)
    assert cands == [] and diags == ["disk free record: none yet (the alerts loop writes it)"]


def test_observe_samples_each_volume_once_and_throttles(tmp_path):
    seen = []

    def usage(p):
        seen.append(p)
        return U(TOTAL, TOTAL - 900 * GB, 900 * GB)
    root = str(tmp_path)
    w = DW.observe(root, now=NOW, usage=usage, tempdir=str(tmp_path / "t"))
    assert len(w) == 1 and w[0]["roles"] == ["live", "temp"] and w[0]["free"] == 900 * GB
    assert DW.observe(root, now=NOW + 60, usage=usage) == []      # inside 15 min
    assert len(DW.observe(root, now=NOW + DW.SAMPLE_EVERY_S, usage=usage, tempdir=str(tmp_path))) == 1
    assert len(DW.read(root)) == 2 and len(seen) == 2


def test_observe_records_an_unreadable_volume(tmp_path):
    def usage(p):
        raise OSError("device not ready")
    w = DW.observe(str(tmp_path), now=NOW, usage=usage, tempdir=str(tmp_path))
    assert "device not ready" in w[0]["error"]
    _, diags = rules.disk_space(str(tmp_path), now=NOW)
    assert any("no readable sample" in d for d in diags)


def test_the_page_names_the_temp_census(tmp_path, monkeypatch):
    # CL-731 (2026-11-16): the page reads the read-only census module, which estate_copies re-exports
    from adaptive_apex.governance import estate_census as EC
    monkeypatch.setattr(EC, "census", lambda base=None: {
        EC.INVENTORY: {"folders": 483, "owned": 0, "unreadable": 15},
        EC.BASE: {"folders": 0, "owned": 0, "unreadable": 0}})
    root = _store(tmp_path, _rows("C:", _falling(1500 * GB, 234 * GB)))
    c = rules.disk_space(root, now=NOW)[0][0]
    assert any("483 release estate folder(s)" in l and "amos-release-inventory 483" in l for l in c.lines)


def test_digest_says_the_disk_every_day(tmp_path):
    root = _store(tmp_path, _rows("C:", [1500 * GB] * 20))
    lines, _ = rules.digest(root, day="2026-11-13")
    assert any(l.startswith("disk C: (live+temp): 1,500 GB free of 4,000 GB") for l in lines)
    lines, _ = rules.digest(str(tmp_path / "empty"), day="2026-11-13")
    assert "disk: no free-space record yet" in lines


def test_the_alerts_cycle_writes_the_sample_before_the_rules_read(tmp_path, monkeypatch):
    import importlib.util, sys
    calls = []
    monkeypatch.setattr(DW, "observe", lambda root, now: calls.append(("observe", now)))
    real = rules.evaluate
    monkeypatch.setattr(rules, "evaluate", lambda *a, **k: (calls.append(("evaluate", k["now"])), real(*a, **k))[1])
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("_la_cl717", os.path.join(here, "scripts", "loop_alerts.py"))
    la = importlib.util.module_from_spec(spec)
    sys.modules["_la_cl717"] = la
    spec.loader.exec_module(la)
    la.cycle(str(tmp_path), now=NOW, day="2026-11-13", hour=1, sender=lambda *a, **k: None,
             configured=False, sleep=lambda s: None, secrets=(), poll=False, liveness={},
             plants=False)
    assert [c[0] for c in calls[:2]] == ["observe", "evaluate"]


def test_a_busy_day_of_copies_removed_by_their_runs_does_not_page(tmp_path):
    # 25 % free, flat, then 105 copies of 2.5 GB made over the last 6 h (CL-537's
    # busiest measured day): a raw fit reads a week-to-full; the envelope does not
    frees = [1000 * GB] * 121
    for i in range(24):
        frees[-24 + i] = 1000 * GB - 262 * GB * (i + 1) / 24
    root = _store(tmp_path, _rows("C:", frees))
    r = DW.assess(DW.read(root), now=NOW)["C:"]
    assert r["tier"] is None and abs(r["rate_per_day"]) < 1 and r["churn_depth"] > 250 * GB


def test_measured_churn_deep_enough_to_fill_the_disk_pages_before_it_does(tmp_path):
    # a slow leak at 8 % free, with this disk's own bursts 300 GB deep: the leak
    # alone is weeks from full, the next burst is not
    base = _falling(320 * GB, 10 * GB, hours=36)
    for i in range(70, 90):
        base[i] -= 300 * GB * (1 - abs(i - 80) / 10)
    root = _store(tmp_path, _rows("C:", base))
    r = DW.assess(DW.read(root), now=NOW)["C:"]
    assert r["tier"] == "P1" and "less the measured churn" in r["reason"]
    assert 1.5 * DAY < r["full_in_s"] < 2.5 * DAY        # (320 - 300) GB at 10 GB a day
