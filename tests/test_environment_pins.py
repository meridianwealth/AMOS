"""F108 ENVIRONMENT-PINS (CL-379): the release records its interpreter and
packages, the declared closure is pinned in requirements.lock, a plain adopt
refuses a moved interpreter or locked package, and the nightly asks."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import environment as E
from adaptive_apex.governance import live_root as LR
from adaptive_apex.governance import release as R

REPO = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ plants
def _dist(version, requires=(), site="system"):
    return {"name": "x", "version": version, "location": "/s", "site": site,
            "requires": list(requires), "requires_unevaluated": False,
            "installer": "pip", "direct_url": False}


def planted(**over) -> dict:
    """A planted snapshot: numpy, requests -> urllib3, pyyaml, and one
    package nothing declared (unrelated)."""
    raw = {
        "interpreter": {"implementation": "cpython", "version": "3.14.3", "hexversion": 1,
                        "build": "b", "compiler": "c", "platform": "win32", "machine": "AMD64",
                        "executable": "/py/python.exe", "prefix": "/py", "base_prefix": "/py",
                        "in_venv": False, "user_site": "/u", "user_site_enabled": True,
                        "site_packages": ["/py/site"]},
        "site_variables": {k: None for k in E.SITE_VARIABLES},
        "markers_evaluated": True,
        "distributions": {"numpy": _dist("2.4.2"), "requests": _dist("2.32.5", ["urllib3"]),
                          "urllib3": _dist("2.5.0"), "pyyaml": _dist("6.0.3"),
                          "unrelated": _dist("1.0")},
        "shadowed": [], "nameless": [],
    }
    for k, v in over.items():
        raw[k] = v
    return E.finish(raw)


ROOTS = ["numpy", "requests", "pyyaml", "hmmlearn"]


def _bump(snap, name, version):
    s = copy.deepcopy(snap)
    s["distributions"][name]["version"] = version
    return E.finish(s)


def _lock(snap, tmp_path) -> E.Lock:
    p = tmp_path / E.LOCK_NAME
    p.write_text(E.render_lock(snap, ROOTS), encoding="utf-8")
    return E.read_lock(p)


# ------------------------------------------------------------------ the lock
def test_the_lock_pins_the_installed_closure_and_names_what_is_not_installed(tmp_path):
    s = planted()
    lk = _lock(s, tmp_path)
    assert lk.pins == {"numpy": "2.4.2", "requests": "2.32.5", "urllib3": "2.5.0", "pyyaml": "6.0.3"}
    assert "unrelated" not in lk.pins                       # outside the declared closure
    assert lk.not_installed == ["hmmlearn"]
    assert lk.interpreter == "cpython 3.14.3"
    assert E.lock_reading(lk, s).status == E.HELD


@pytest.mark.parametrize("change", ["upgrade", "downgrade", "removed", "transitive", "interpreter",
                                    "new_dependency"])
def test_plant_every_way_a_pin_breaks_reads_broken(tmp_path, change):
    s = planted()
    lk = _lock(s, tmp_path)
    if change == "upgrade":
        now = _bump(s, "numpy", "2.5.0")
    elif change == "downgrade":
        now = _bump(s, "numpy", "2.3.5")
    elif change == "removed":
        now = copy.deepcopy(s); del now["distributions"]["pyyaml"]; now = E.finish(now)
    elif change == "transitive":
        now = _bump(s, "urllib3", "3.0.0")
    elif change == "interpreter":
        now = copy.deepcopy(s); now["interpreter"]["version"] = "3.14.4"; now = E.finish(now)
    else:  # an upgrade pulled in a dependency the lock does not pin
        now = copy.deepcopy(s)
        now["distributions"]["requests"]["requires"].append("unrelated")
        now = E.finish(now)
    r = E.lock_reading(lk, now)
    assert r.status == E.BROKEN, change
    assert r.summary() != "every pin is what is installed"


def test_twin_an_unrelated_package_moving_leaves_the_lock_held(tmp_path):
    s = planted()
    lk = _lock(s, tmp_path)
    assert E.lock_reading(lk, _bump(s, "unrelated", "9.9")).status == E.HELD


def test_a_lock_line_that_is_not_an_exact_pin_is_refused(tmp_path):
    p = tmp_path / E.LOCK_NAME
    p.write_text("numpy>=2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        E.read_lock(p)


# ------------------------------------------------------------------ comparison
def test_no_record_reads_unrecorded_never_same():
    assert E.compare(None, E.stamp_record(planted())).status == E.UNRECORDED
    assert E.compare({}, E.stamp_record(planted())).status == E.UNRECORDED


def test_same_environment_reads_same_and_digests_are_stable():
    a, b = planted(), planted()
    assert a["distributions_digest"] == b["distributions_digest"]
    assert a["interpreter_digest"] == b["interpreter_digest"]
    assert E.compare(E.stamp_record(a), E.stamp_record(b)).status == E.SAME


def test_drift_is_classified_inside_and_outside_the_lock(tmp_path):
    s = planted()
    lk = _lock(s, tmp_path)
    r = E.compare(E.stamp_record(s), E.stamp_record(_bump(s, "unrelated", "2.0")), lock=lk)
    assert r.status == E.DRIFT and r.in_lock() == [] and r.changed == {"unrelated": ("1.0", "2.0")}
    r = E.compare(E.stamp_record(s), E.stamp_record(_bump(s, "urllib3", "3.0.0")), lock=lk)
    assert r.status == E.DRIFT and r.in_lock() == ["urllib3"]


def test_plant_a_site_variable_or_a_disabled_user_site_is_an_interpreter_change():
    s = planted()
    t = copy.deepcopy(s); t["site_variables"]["PYTHONNOUSERSITE"] = "1"
    r = E.compare(E.stamp_record(s), E.stamp_record(E.finish(t)))
    assert r.status == E.DRIFT and "env PYTHONNOUSERSITE" in r.interpreter_changed
    t = copy.deepcopy(s); t["interpreter"]["user_site_enabled"] = False
    assert E.compare(E.stamp_record(s), E.stamp_record(E.finish(t))).interpreter_changed


def test_plant_a_shadowed_copy_appearing_is_drift_even_with_versions_unchanged():
    s = planted()
    t = copy.deepcopy(s)
    t["shadowed"] = [{"key": "numpy", "name": "numpy", "version": "1.26.4", "site": "user", "location": "/u"}]
    r = E.compare(E.stamp_record(s), E.stamp_record(E.finish(t)))
    assert r.status == E.DRIFT and r.shadowing_changed


def test_the_closure_follows_requirements_and_names_missing_roots():
    inside, missing = E.closure(planted(), ROOTS)
    assert inside == {"numpy", "requests", "urllib3", "pyyaml"}
    assert missing == {"hmmlearn"}


# ------------------------------------------------------------------ the stamp and adopt
def _release(tmp_path, env):
    live = tmp_path / "live"; rd = tmp_path / "releases"; rel = rd / "r20261023-abcdef0"
    rel.mkdir(parents=True); (live / "data" / "governance").mkdir(parents=True)
    st = {"release_id": rel.name, "commit": "abcdef0" * 5, "live_root": str(live)}
    if env is not None:
        st[R.ENVIRONMENT_KEY] = env
    (rel / LR.STAMP).write_text(json.dumps(st), encoding="utf-8")
    (rel / E.LOCK_NAME).write_text(E.render_lock(planted(), ROOTS), encoding="utf-8")
    LR.write_release_state(live, {"current": rel.name, "previous": None, "history": [],
                                  "releases_dir": str(rd)})
    return live, rel


def _tool():
    sys.path.insert(0, str(REPO / "tools"))
    try:
        import release as T                       # tools/release.py
    finally:
        sys.path.pop(0)
    return T


@pytest.mark.parametrize("now,refuses", [
    ("same", False), ("unrelated", False), ("locked", True), ("interpreter", True), ("unrecorded", True)])
def test_adopt_refuses_a_moved_interpreter_or_locked_package_and_only_those(tmp_path, now, refuses):
    s = planted()
    env = None if now == "unrecorded" else E.stamp_record(s)
    _, rel = _release(tmp_path, env)
    if now == "unrelated":
        n = _bump(s, "unrelated", "2.0")
    elif now == "locked":
        n = _bump(s, "numpy", "2.5.0")
    elif now == "interpreter":
        n = copy.deepcopy(s); n["interpreter"]["version"] = "3.14.4"; n = E.finish(n)
    else:
        n = s
    reading = R.environment_reading(rel, now=E.stamp_record(n))
    assert bool(_tool()._env_refuses(reading)) is refuses, (now, reading.summary())


def test_plant_the_two_holes_the_gate_found_now_refuse(tmp_path):
    """Found by scripts/mc_f108_environment_pins.py on its first run (200 of
    1,100 worlds a seed): a NEW shadowed copy of a locked name, and a name an
    upgrade pulled INTO the closure, each refused nothing."""
    s = planted()
    lk = _lock(s, tmp_path)
    t = copy.deepcopy(s)
    t["shadowed"] = [{"key": "urllib3", "name": "urllib3", "version": "0.1", "site": "user", "location": "/u"}]
    r = E.compare(E.stamp_record(s), E.finish(t), lock=lk)
    assert r.in_lock() == ["urllib3"] and _tool()._env_refuses(r)
    t = copy.deepcopy(s)
    t["distributions"]["newdep"] = _dist("1.0")
    t["distributions"]["requests"]["requires"].append("newdep")
    r = E.compare(E.stamp_record(s), E.finish(t), lock=lk)
    assert "newdep" in r.in_lock() and _tool()._env_refuses(r)
    # twin: the same addition NOT required by anything locked stays quiet
    t = copy.deepcopy(s)
    t["distributions"]["newdep"] = _dist("1.0")
    r = E.compare(E.stamp_record(s), E.finish(t), lock=lk)
    assert r.status == E.DRIFT and not _tool()._env_refuses(r)


def test_record_environment_writes_the_stamp_and_reads_back_same(tmp_path):
    live, rel = _release(tmp_path, None)
    rec = R.record_environment(rel)                  # this interpreter, really asked
    assert rec and rec["distributions"].get("numpy")
    assert LR.stamp(rel)[R.ENVIRONMENT_KEY]["distributions_digest"] == rec["distributions_digest"]
    assert R.environment_reading(rel).status == E.SAME


def test_an_interpreter_that_cannot_be_asked_records_nothing_and_never_reads_same(tmp_path):
    live, rel = _release(tmp_path, None)
    assert R.record_environment(rel, str(tmp_path / "no_python.exe")) is None
    st = LR.stamp(rel)
    assert st[R.ENVIRONMENT_KEY] is None and st["environment_error"]
    assert R.environment_reading(rel).status == E.UNRECORDED


# ------------------------------------------------------------------ the nightly question
@pytest.mark.parametrize("case,outcome", [
    ("same", "GREEN"), ("unrelated", "GREEN"), ("locked", "AMBER"), ("unrecorded", "AMBER"),
    ("no_current", "SKIPPED")])
def test_the_nightly_question_on_planted_releases(tmp_path, case, outcome):
    from adaptive_apex.health.environment_pins import environment_receipt
    s = planted()
    live, rel = _release(tmp_path, None if case == "unrecorded" else E.stamp_record(s))
    if case == "no_current":
        LR.write_release_state(live, {"current": None, "previous": None, "history": []})
    n = {"locked": _bump(s, "numpy", "2.5.0"), "unrelated": _bump(s, "unrelated", "2.0")}.get(case, s)
    rc = environment_receipt("2026-10-23", str(live), now=n)
    assert rc.outcome == outcome, rc.detail
    assert rc.question_id == "HC.release.environment"
    if outcome == "AMBER":
        assert environment_receipt("2026-10-23", str(live), shadow=True, now=n).outcome == "SKIPPED"


# ------------------------------------------------------------------ the estate's own files
def test_requirements_txt_declares_names_only_and_applies_the_lock():
    text = (REPO / "requirements.txt").read_text(encoding="utf-8")
    assert "-c requirements.lock" in text.splitlines()
    for line in text.splitlines():
        s = line.split("#", 1)[0].strip()
        if s and not s.startswith("-"):
            assert not any(op in s for op in ("==", ">=", "<=", "~=", "!=", "<", ">")), s


def test_the_committed_lock_covers_exactly_the_declared_names():
    lk = E.read_lock(REPO / E.LOCK_NAME)
    assert lk is not None and lk.pins
    declared = sorted({n for names in E.declared(REPO).values() for n in names})
    assert lk.roots == declared, "regenerate with `tools/environment.py lock --write`"
    for n in declared:
        assert n in lk.pins or n in lk.not_installed, n


def test_every_third_party_import_is_declared():
    """A distribution imported under adaptive_apex/, scripts/, tools/ or tests/
    and declared in no requirements file fails here (four were, until F108)."""
    c = E.declaration_census(REPO, E.snapshot(sys.executable))
    assert c.undeclared == {}, {k: v[:3] for k, v in c.undeclared.items()}


def test_the_live_interpreter_is_read_by_itself_and_deterministically():
    a, b = E.snapshot(sys.executable), E.snapshot(sys.executable)
    assert a["distributions_digest"] == b["distributions_digest"]
    assert a["interpreter"]["version"] == ".".join(map(str, sys.version_info[:3]))
    assert "numpy" in a["distributions"]


# ------------------------------------------------------------------ CL-734: a dependency loaded as DATA
def _tree(tmp_path, reqs):
    (tmp_path / "adaptive_apex").mkdir()
    (tmp_path / "adaptive_apex" / "clock.py").write_text(
        "from zoneinfo import ZoneInfo\nNY = ZoneInfo('America/New_York')\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("\n".join(reqs) + "\n", encoding="utf-8")
    return tmp_path


def test_plant_cl734_a_stdlib_module_that_loads_an_undeclared_distribution_is_undeclared(tmp_path):
    """CL-734 RED plant: `zoneinfo` reads the `tzdata` distribution as data
    on a platform with no system time-zone database (Windows), so no
    `import tzdata` exists for the census to see. A tree using zoneinfo with
    tzdata undeclared must read UNDECLARED, naming the file."""
    root = _tree(tmp_path, ["numpy"])
    c = E.declaration_census(root, planted(), roots=("adaptive_apex",))
    assert "zoneinfo" in c.undeclared, c
    assert c.undeclared["zoneinfo"] == ["adaptive_apex/clock.py"]


def test_twin_cl734_the_same_tree_with_tzdata_declared_reads_clean(tmp_path):
    """CL-734 GREEN twin: the same tree, tzdata declared, nothing undeclared,
    and tzdata counts as used (never reported as declared-and-unused)."""
    root = _tree(tmp_path, ["numpy", "tzdata"])
    c = E.declaration_census(root, planted(), roots=("adaptive_apex",))
    assert c.undeclared == {}, c
    assert "tzdata" not in c.unused
