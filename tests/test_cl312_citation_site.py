"""CL-312 (F20-HEALTH-ESTATE) — the wired-reach checker read a station's NAME
in prose as the loop reaching it. Plants written BEFORE the fix and run on HEAD
to fail (the drill's step 12), each with a healthy twin on the same path.

The pre-registered rule (research/R-CL312-citation-site.md §0):
  * a SITE is a `reference` (an identifier the AST holds, the file's own stem,
    or a non-docstring string constant EXACTLY equal to the token) or a
    `citation` (a docstring, a comment, or a string that merely CONTAINS the
    token);
  * a name is DECLARED when it is a module stem or a def/class name under the
    code roots (never tests);
  * a declared name is reached only by a reference in the closure; an
    undeclared, prose-named node keeps the citation channel the checker's own
    docstring invites, and its row says so (`reach_basis: citation`).

Every world below is one planted repo: a creation spec with one station
(`ens_station`, DECLARED by `adaptive_apex/ens_station.py`) and one
prose-named node (`prose_remedy`, declared by nothing); the standing loop
`scripts/loop_background.py` imports `adaptive_apex/other.py`; a test file
references the station as an identifier; the creation ledger has two rows so a
reached requirement grades MEASURED.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from adaptive_apex.health import spec_requirements as sr

SPEC = """meta:
  version: v21
checklist_fields_by_station:   # R-EST-3w
  ens_station: "[E10 exit with volatility estimator named]"
nodes:
  - id: prose_remedy
    label: Data-shortfall remedy branch
    grade: ""
"""


def _world(tmp_path: pathlib.Path, other_py: str, *, loop_imports_station=False,
           station_test=True) -> pathlib.Path:
    (tmp_path / "amos_creation_loop_v21.yaml").write_text(SPEC, encoding="utf-8")
    pkg = tmp_path / "adaptive_apex"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "ens_station.py").write_text(
        '"""The station proper. Nothing in the loop imports it unless the twin says so."""\n'
        "def run():\n    return 1\n", encoding="utf-8")
    (pkg / "other.py").write_text(other_py, encoding="utf-8")
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    loop = "from adaptive_apex import other\n"
    if loop_imports_station:
        loop += "from adaptive_apex.ens_station import run\n"
    (scripts / "loop_background.py").write_text(loop, encoding="utf-8")
    tests = tmp_path / "tests"
    tests.mkdir()
    if station_test:
        (tests / "test_ens.py").write_text(
            "from adaptive_apex.ens_station import run\n\ndef test_run():\n    assert run() == 1\n",
            encoding="utf-8")
    ledger = tmp_path / "data" / "loop_state"
    ledger.mkdir(parents=True)
    (ledger / "bg_progress.jsonl").write_text('{"a":1}\n{"a":2}\n', encoding="utf-8")
    return tmp_path


def _grades(repo: pathlib.Path):
    out = repo / "out" / "sr.json"
    _r, _f, meta = sr.requirements_report("2026-10-19", repo, out_path=out)
    rows = {r["req_id"]: r for r in json.loads(out.read_text(encoding="utf-8"))["requirements"]}
    return rows, meta


# ---------------------------------------------------------------- the plants

@pytest.mark.parametrize("other_py, site", [
    ('"""ens_station is applied by another module, not this one."""\n', "docstring"),
    ('BASIS = "the ens_station module exists and is not wired"\n', "sentence-string"),
    ('# ens_station: see the research note; nothing here calls it\nX = 1\n', "comment"),
])
def test_plant_a_station_named_only_in_closure_prose_is_not_reached(tmp_path, other_py, site):
    """RED on HEAD: before the fix each of these graded MEASURED, the two real
    instances being the docstring (`spawn.py`) and the sentence-string
    (`creation_route.py`) of 2026-10-17."""
    rows, meta = _grades(_world(tmp_path, other_py))
    row = rows["creation.station.ens_station"]
    assert row["grade"] == "TESTED", (site, row)
    assert row["reach_basis"] == "none"
    assert row["declared"] is True
    assert row["prose_in_closure"] == ["adaptive_apex/other.py:1"], (site, row)
    assert "creation.station.ens_station" in meta["unreached"]


def test_twin_an_import_from_the_loop_reaches_the_station(tmp_path):
    rows, _ = _grades(_world(tmp_path, '"""ens_station is applied by another module."""\n',
                             loop_imports_station=True))
    row = rows["creation.station.ens_station"]
    assert row["grade"] == "MEASURED"
    assert row["reach_basis"] == "reference"
    assert "adaptive_apex/ens_station.py:1" in row["reference_refs"]
    assert row["prose_in_closure"] == []


def test_twin_an_exact_key_string_in_the_closure_reaches_the_station(tmp_path):
    rows, _ = _grades(_world(tmp_path, 'STATION = "ens_station"\nRECORD = {"station": STATION}\n'))
    row = rows["creation.station.ens_station"]
    assert row["grade"] == "MEASURED"
    assert row["reach_basis"] == "reference"
    assert "adaptive_apex/other.py:1" in row["reference_refs"]
    assert row["prose_in_closure"] == []


def test_twin_a_prose_named_node_keeps_the_citation_channel_and_says_so(tmp_path):
    """`prose_remedy` is declared by nothing; the checker's own docstring invites
    the implementing module to cite it, and that citation is its reach."""
    rows, meta = _grades(_world(tmp_path,
                                '"""prose_remedy: this module is the remedy branch (routes 1-4)."""\n'))
    row = rows["creation.node.prose_remedy"]
    assert row["grade"] == "MEASURED"
    assert row["reach_basis"] == "citation"
    assert row["declared"] is False
    assert "creation.node.prose_remedy" in meta["citation_reached"]


def test_the_rule_is_by_declaration_not_by_kind(tmp_path):
    """The same prose node, once DECLARED by a module stem, stops being reached
    by its docstring citation — the rule turns on declaration, not on whether
    the requirement is a node or a station."""
    repo = _world(tmp_path, '"""prose_remedy: this module is the remedy branch."""\n')
    (repo / "adaptive_apex" / "prose_remedy.py").write_text("def route():\n    return 4\n",
                                                            encoding="utf-8")
    rows, _ = _grades(repo)
    row = rows["creation.node.prose_remedy"]
    assert row["declared"] is True
    assert row["grade"] == "PRESENT", row
    assert row["reach_basis"] == "none"
    assert row["prose_in_closure"] == ["adaptive_apex/other.py:1"]


def test_a_string_that_contains_the_token_among_other_words_is_a_citation(tmp_path):
    """The known limit, pinned in the permissive direction: an EXACT key is a
    reference; a sentence in a string is not, however the token sits in it."""
    rows, _ = _grades(_world(tmp_path, 'MSG = "skipping ens_station: not wired"\n'))
    row = rows["creation.station.ens_station"]
    assert row["grade"] == "TESTED"
    assert row["citation_refs"] == ["adaptive_apex/other.py:1"]
    assert "adaptive_apex/other.py:1" not in row["reference_refs"]
    assert row["prose_in_closure"] == ["adaptive_apex/other.py:1"]


def test_sites_classify_every_kind_the_rule_names(tmp_path):
    p = tmp_path / "m.py"
    p.write_text('"""doc mentions alpha."""\n'
                 'import beta.gamma as delta\n'
                 'from eps import zeta\n'
                 'def eta(theta, *, iota=1):\n'
                 '    return kappa.lam(mu="nu")  # comment xi\n'
                 'KEY = "omicron"\n'
                 'SENT = "pi and rho"\n', encoding="utf-8")
    kinds = sr.file_sites(p)
    ref = {t for k, _l, t in kinds if k == "reference"}
    keys = {t for k, _l, t in kinds if k == "key"}
    cit = " ".join(t for k, _l, t in kinds if k in ("citation", "string"))
    assert {k for k, _l, _t in kinds} <= set(sr.SITE_KINDS)
    assert ("string", 7, "pi and rho") in kinds
    assert {"m", "beta", "gamma", "delta", "eps", "zeta", "eta", "theta", "iota",
            "kappa", "lam", "mu"} <= ref
    assert "alpha" in cit and "xi" in cit and "pi and rho" in cit
    assert keys == {"nu", "omicron"}   # a string constant with no whitespace is a key
    assert "pi" not in ref and "rho" not in ref and "omicron" not in ref
