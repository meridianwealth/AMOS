"""F20 / CL-92 (session A8, 2026-11-20): the pre-registered plants of research/R-CL92-reverse-drift.md
(pre-registration 1d2f5434), run as test nodes. A constant that contradicts a ruling WITHOUT citing it was seen
by no lens; `adaptive_apex/health/ruled_figures.py` declares which sites carry each ruled figure and reads the
binding both ways.

Pass, chosen a priori: the declared table (D) names 11 of 11 site plants, each by its own binding and no other,
and is silent on the three twins; it names each of the three register plants. Name-matching (N) is run on the
same plants and REPORTED, never graded.

Every state is PLANTED on a temporary copy of the site files and of the register rows; nothing here reads a
verdict from the live estate except the one pin that the real tree agrees with the real register today.
"""
from __future__ import annotations

import dataclasses
import re
import shutil
from pathlib import Path

import pytest

from adaptive_apex.governance.ruling_register import RULINGS, RulingStatus
from adaptive_apex.health import ruled_figures as rf

REPO = Path(__file__).resolve().parents[1]
SITES = [(b, s) for b in rf.BINDINGS for s in b.sites]
COLLISION = "adaptive_apex/series/series_clock.py"       # holds a constant named ALPHA that is not KC4's level


def _copy(tmp_path: Path) -> Path:
    root = tmp_path / "tree"
    for rel in sorted({s.path for _b, s in SITES} | {COLLISION}):
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, dst)
    return root


def _set(root: Path, site_path: str, name: str, new: str) -> str:
    """Rewrite ONE `name = number` (or `name: number`) line of a copied file; returns the old literal."""
    p = root / site_path
    src = p.read_text(encoding="utf-8")
    sep = ":" if site_path.endswith(".yaml") else "="
    rx = re.compile(rf"(?m)^(\s*{re.escape(name)}\s*(?::[^=\n]*)?{re.escape(sep)}\s*)([-+]?[\d_]+(?:\.\d+)?)")
    hits = rx.findall(src)
    assert len(hits) == 1, (site_path, name, hits)
    p.write_text(rx.sub(lambda m: m.group(1) + new, src, count=1), encoding="utf-8")
    return hits[0][1]


def _named(findings):
    return sorted((f.ruling_id, f.figure, f.site.path, f.site.name) for f in findings
                  if f.state != rf.AGREE and f.site is not None)


def _name_matching(root: Path):
    """Arm N, the baseline measured in the note: a module constant whose NAME stands in a ruling's text beside
    a value, compared with that value. Returns (ruling, path, name, held) for every disagreement."""
    out = []
    for r in RULINGS:
        for name, val in re.findall(r"\b([A-Z][A-Z0-9_]{3,})\s*=\s*([-+]?\d[\d,_]*(?:\.\d+)?)", r.text):
            want = float(val.replace(",", "").replace("_", ""))
            for p in sorted((root / "adaptive_apex").rglob("*.py")):
                for held in rf.py_constants(p.read_text(encoding="utf-8")).get(name, []):
                    if held != want:
                        out.append((r.ruling_id, p.relative_to(root).as_posix(), name, held))
    return out


# ------------------------------------------------------------------ the real tree, today

def test_the_real_tree_holds_every_bound_figure_and_every_quote_is_the_rulings_own_words():
    findings = rf.check(str(REPO))
    assert [f for f in findings if f.state != rf.AGREE] == []
    assert len(findings) == len(SITES) == 11
    assert len({b.ruling_id for b in rf.BINDINGS}) == 7


# ------------------------------------------------------------------ the eleven site plants

@pytest.mark.parametrize("binding,site", SITES, ids=[f"{b.ruling_id}:{s.name}@{Path(s.path).stem}" for b, s in SITES])
def test_plant_a_bound_site_that_contradicts_its_ruling_is_named_by_its_own_binding_only(tmp_path, binding, site):
    root = _copy(tmp_path)
    old = _set(root, site.path, site.name, "{:g}".format(binding.figure * 2))
    got = _named(rf.check(str(root)))
    assert got == [(binding.ruling_id, binding.figure, site.path, site.name)], (old, got)
    f = next(x for x in rf.check(str(root)) if x.state != rf.AGREE)
    assert f.state == rf.DIFFERS and binding.quote in f.detail and site.name in f.detail


def test_the_declared_table_names_eleven_of_eleven_and_name_matching_is_reported_beside_it(tmp_path):
    d_hits, n_hits, n_false = 0, 0, 0
    for i, (binding, site) in enumerate(SITES):
        root = _copy(tmp_path / f"p{i}")
        _set(root, site.path, site.name, "{:g}".format(binding.figure * 2))
        d_hits += _named(rf.check(str(root))) == [(binding.ruling_id, binding.figure, site.path, site.name)]
        n = _name_matching(root)
        n_hits += any(p == site.path and name == site.name for _r, p, name, _v in n)
        n_false += any(not (p == site.path and name == site.name) for _r, p, name, _v in n)
    assert d_hits == 11
    # REPORTED, never graded (the pre-registration): name-matching sees the two sites the rulings name, and
    # raises the same-named constant of another module on every run, the planted ones included
    assert (n_hits, n_false) == (2, 11), (n_hits, n_false)


# ------------------------------------------------------------------ the twins

def test_twin_the_untouched_copy_is_silent(tmp_path):
    assert _named(rf.check(str(_copy(tmp_path)))) == []


def test_twin_a_same_named_constant_that_is_not_the_ruled_one_is_silent(tmp_path):
    root = _copy(tmp_path)
    _set(root, COLLISION, "ALPHA", "0.5")
    assert _named(rf.check(str(root))) == []
    assert any(p == COLLISION for _r, p, _n, _v in _name_matching(root))     # the baseline alarms on it


def test_twin_a_value_written_another_way_is_silent(tmp_path):
    root = _copy(tmp_path)
    assert _set(root, "adaptive_apex/research/regime_fit.py", "MIN_DIAGONAL", "0.8") == "0.80"
    assert _set(root, "adaptive_apex/research/hansen_spa.py", "KC4_RESAMPLES", "10000") == "10_000"
    assert _named(rf.check(str(root))) == []


# ------------------------------------------------------------------ the register direction

def _register(**changes):
    return [dataclasses.replace(r, **changes[r.ruling_id]) if r.ruling_id in changes else r for r in RULINGS]


def _states(findings):
    return sorted((f.ruling_id, f.state) for f in findings if f.state != rf.AGREE)


def test_plant_a_bound_ruling_that_is_superseded_is_named():
    got = rf.check(str(REPO), _register(**{"R-REG-3": {"status": RulingStatus.SUPERSEDED, "superseded_by": "R-REG-9"}}))
    assert _states(got) == [("R-REG-3", rf.NOT_IN_FORCE)]
    assert "R-REG-9" in next(f.detail for f in got if f.state == rf.NOT_IN_FORCE)


def test_plant_a_bound_ruling_whose_figure_was_re_ruled_is_named():
    r = next(r for r in RULINGS if r.ruling_id == "R-REG-2")
    got = rf.check(str(REPO), _register(**{"R-REG-2": {"text": r.text.replace("stands at 80", "stands at 120")}}))
    assert _states(got) == [("R-REG-2", rf.QUOTE_ABSENT)]


def test_plant_a_binding_whose_quote_is_not_the_rulings_words_is_named():
    made_up = rf.Binding("R-REG-3", 0.25, "The ICC ceiling is pinned at 0.2500",
                         (rf.Site("adaptive_apex/scenarios/gate_review.py", "PLANNING_ICC"),))
    got = rf.check(str(REPO), bindings=(made_up,))
    assert _states(got) == [("R-REG-3", rf.DIFFERS), ("R-REG-3", rf.QUOTE_ABSENT)]


def test_plant_a_binding_to_a_ruling_the_register_does_not_hold_is_named():
    ghost = rf.Binding("R-ZZZ-1", 1.0, "one", (rf.Site("adaptive_apex/scenarios/gate_review.py", "PLANNING_ICC"),))
    assert ("R-ZZZ-1", rf.RULING_MISSING) in _states(rf.check(str(REPO), bindings=(ghost,)))


def test_twin_an_unbound_ruling_that_changes_is_silent():
    other = next(r for r in RULINGS if r.ruling_id not in {b.ruling_id for b in rf.BINDINGS})
    assert _states(rf.check(str(REPO), _register(**{other.ruling_id: {"text": other.text + " 999"}}))) == []


# ------------------------------------------------------------------ a site that is gone, and the receipt

def test_plant_a_renamed_or_removed_site_is_named_never_read_as_agreeing(tmp_path):
    root = _copy(tmp_path)
    p = root / "adaptive_apex/research/hansen_spa.py"
    p.write_text(p.read_text(encoding="utf-8").replace("KC4_SEED = ", "KC4_SEED_OLD = "), encoding="utf-8")
    (root / "config/system.yaml").unlink()
    got = sorted((f.ruling_id, f.site.name, f.state) for f in rf.check(str(root)) if f.state != rf.AGREE)
    assert got == [("R-COV-9", "round_trip_cost_bps", rf.SITE_MISSING), ("R-KILL-4", "KC4_SEED", rf.SITE_MISSING)]


def test_two_sites_of_one_figure_cannot_drift_apart_silently(tmp_path):
    root = _copy(tmp_path)
    _set(root, "adaptive_apex/scenarios/gate_scorer.py", "MIN_EFFECTIVE_N", "60")
    assert _named(rf.check(str(root))) == [("R-REG-2", 80.0, "adaptive_apex/scenarios/gate_scorer.py", "MIN_EFFECTIVE_N")]


def test_the_receipt_is_amber_on_a_contradiction_green_without_and_skipped_in_shadow(tmp_path):
    root = _copy(tmp_path)
    clean = rf.receipt_from("2026-11-20", rf.check(str(root)), ["R-X-1"])
    assert clean.outcome == "GREEN" and clean.question_id == "HC.arch.ruled_figures"
    assert "11 of 11 bound sites" in clean.detail and "1 in-force ruling(s) carry a number and have NO binding" in clean.detail
    _set(root, "adaptive_apex/research/hansen_spa.py", "KC4_SIGNIFICANCE_LEVEL", "0.10")
    bad = rf.check(str(root))
    r = rf.receipt_from("2026-11-20", bad, [])
    assert r.outcome == "AMBER" and "KC4_SIGNIFICANCE_LEVEL = 0.1" in r.detail and "R-KILL-4 rules 0.05" in r.detail
    s = rf.receipt_from("2026-11-20", bad, [], shadow=True)
    assert s.outcome == "SKIPPED" and "would read AMBER" in s.detail


def test_the_unbound_count_leaves_out_dates_ids_and_list_numbering_and_every_bound_ruling():
    @dataclasses.dataclass
    class R:
        ruling_id: str
        text: str
        status: RulingStatus = RulingStatus.IN_FORCE

    rows = [R("R-A-1", "Ruled 2026-08-14 under addendum 41, option 2 of R-EST-3, see §46.2 and step 3."),
            R("R-A-2", "The floor is 250 bars."),
            R("R-A-3", "The floor is 250 bars.", RulingStatus.SUPERSEDED),
            R("R-REG-2", "The effective-N floor stands at 80")]
    assert rf.unbound(rows) == ["R-A-2"]
