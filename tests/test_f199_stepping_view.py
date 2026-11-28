"""F199 / CL-851, RULED (a) (ledger note 93827a16, addendum 1321): every engine hands each rule a
STEPPING VIEW (`adaptive_apex/research/stepping_view.py`). The two causal whole-series caches are
the only declared readers of the underlying series, and a census keeps that list closed.

PLANTS (RED before this build, where every engine passed the whole series):
  * a rule reading the next bar RAISES `FutureRead` through the shipped engines (`rule_bench.positions`,
    `run_specifications.single_returns`);
  * a rule reading the END of the series (`s[-1]`) or normalising over it is NEUTRALISED: its
    positions equal its causal reference;
  * a third reader of the underlying series, or an unviewed stepping site in production code, is
    named by the census.
GREEN TWINS: every shipped family at its candidate gives identical positions under the view and
under the whole-series loop (CL-851's gate I1 covers every grid point, d4ae7816 and bc40ad9a).
"""
from __future__ import annotations

import ast
import math
import random
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import rule_bench as rb
from adaptive_apex.research import stepping_view as sv

REPO = Path(__file__).resolve().parents[1]


def _walk(n=900, seed=851):
    rng, px, out, d = random.Random(seed), 100.0, [], date(2018, 1, 1)
    for i in range(n):
        px *= math.exp(rng.gauss(0.0003, 0.012))
        out.append(((d + timedelta(days=i)).isoformat(), px))
    return out


def _whole(fn, s, p):
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = fn(s, i, p, pos)
        out.append(1 if pos else 0)
    return out


def _sliced(fn, s, p):
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = fn(s[:i + 1], i, p, pos)
        out.append(1 if pos else 0)
    return out


def next_bar(s, i, p, pos):
    return 1 if s[i + 1][1] > s[i][1] else 0


def end_read(s, i, p, pos):
    return 1 if s[-1][1] > s[i][1] else 0


def full_norm(s, i, p, pos):
    return 1 if s[i][1] / max(v for _, v in s) > 0.8 else 0


def test_plant_next_bar_read_raises_through_the_shipped_engines():
    s = _walk()
    from adaptive_apex.research import pit_replay as pr
    rs.SINGLE["f199_next_bar"] = next_bar
    try:
        with pytest.raises(sv.FutureRead):
            pr.judged_positions("f199_next_bar", {}, s)
    finally:
        rs.SINGLE.pop("f199_next_bar", None)
    rs.SINGLE["f199_next_bar"] = next_bar
    try:
        with pytest.raises(sv.FutureRead):
            rs.single_returns({"X": s}, "f199_next_bar", {}, 0.001)
    finally:
        rs.SINGLE.pop("f199_next_bar", None)


@pytest.mark.parametrize("rule", [end_read, full_norm])
def test_plant_end_reads_are_neutralised(rule):
    s = _walk()
    assert _whole(rule, s, {}) != _sliced(rule, s, {})          # the plant leaks without the view
    from adaptive_apex.research import pit_replay as pr
    rs.SINGLE["f199_plant"] = rule
    try:
        got = [1 if p else 0 for p in pr.judged_positions("f199_plant", {}, s)]
    finally:
        rs.SINGLE.pop("f199_plant", None)
    assert got == _sliced(rule, s, {})


def test_twin_every_shipped_family_is_identical_under_the_view():
    s = _walk(1200)
    bad = {}
    for fam in sorted(rs.SINGLE):
        g = rs.GRIDS.get(fam)
        p = dict(g[1]) if g else {}
        a = _whole(rs.SINGLE[fam], s, dict(p))
        from adaptive_apex.research import pit_replay as pr
        b = [1 if x else 0 for x in pr.judged_positions(fam, dict(p), s)]
        if a != b:
            bad[fam] = sum(1 for x, y in zip(a, b) if x != y)
    assert bad == {}


# ------------------------------------------------------------------ census
DECLARED_READERS = {("scripts/run_specifications.py", "_ema"),
                    ("scripts/run_specifications.py", "_vrp_path")}
#: (file, function) that step a rule on the WHOLE series ON PURPOSE, with the reason.
DECLARED_UNVIEWED = {
    "adaptive_apex/research/rule_bench.py":
        "positions(): the causality DETECTOR (rule_bench.causal, replay_proof) must see whether a rule "
        "WOULD read the future; viewing it would blind the check (CL-577's test pins that it catches)",
}
PROD = [p for p in list((REPO / "adaptive_apex").rglob("*.py")) + list((REPO / "scripts").glob("*.py"))
        + list((REPO / "tools").glob("*.py"))
        if not re.match(r"(mc_|measure_)", p.name) and "__pycache__" not in p.parts]
_STEP = re.compile(r"\bfn\((series|s|cut|ser|bars|closes|sub|window)\b[^,()]*, *i, ")


def unwrap_readers(src: str, rel: str):
    """(file, function) of every call of `base_of` / `_base_of` outside stepping_view itself."""
    out = set()
    tree = ast.parse(src)
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for node in ast.walk(fn):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                        and node.func.id in ("base_of", "_base_of")):
                    out.add((rel, fn.name))
    return out


def unviewed_sites(src: str, rel: str):
    sites = []
    for n, line in enumerate(src.splitlines(), 1):
        s = line.strip()
        if s.startswith("#") or "`" in line or s.startswith("def "):          # prose quotes a call in backticks
            continue
        if _STEP.search(line):
            sites.append(f"{rel}:{n}")
    return sites


def _rel(p):
    return p.relative_to(REPO).as_posix()


def test_census_only_the_two_declared_caches_read_the_underlying_series():
    found = set()
    for p in PROD:
        if p.name == "stepping_view.py":
            continue
        found |= unwrap_readers(p.read_text(encoding="utf-8"), _rel(p))
    assert found == DECLARED_READERS


def test_plant_census_names_a_third_reader_and_an_unviewed_site():
    src = "def _new_cache(s):\n    return _base_of(s)\n\ndef run(fn, series, p):\n    pos = fn(series, i, p, 0)\n"
    assert unwrap_readers(src, "x.py") == {("x.py", "_new_cache")}
    assert unviewed_sites(src, "x.py") == ["x.py:5"]


def test_census_no_production_engine_steps_a_rule_unviewed():
    bad = []
    for p in PROD:
        if _rel(p) in DECLARED_UNVIEWED:
            continue
        bad += unviewed_sites(p.read_text(encoding="utf-8"), _rel(p))
    assert bad == []
    for rel in DECLARED_UNVIEWED:                 # a declaration whose site is gone is stale
        assert unviewed_sites((REPO / rel).read_text(encoding="utf-8"), rel), rel
