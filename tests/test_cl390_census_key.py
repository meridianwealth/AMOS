"""CL-390: one declaration table, ONE reading of what each key names.

`gate_report.stale_site_declarations` read every slash-less `NON_RECORD_SITES`
key as `scripts/<key>`, while `_declared` (the widened census) read a root
file's declarations under its bare name, so a root-level writer's only
quieting key read as "the gate is gone". Both now derive from
`declaration_path`. The plant is the logged world (a root `conftest.py`
declared bare); the twin is the same site in a `scripts/mc_*` gate.
Gate: `scripts/mc_cl390_census_key.py`.
"""
from __future__ import annotations

import pytest

from adaptive_apex.governance import gate_report as g

SITE = 'Path("artifacts/x.json").write_text("{}")'
SRC = "from pathlib import Path\n" + SITE + "\n"


def _repo(tmp_path, rels):
    for rel in rels:
        p = tmp_path.joinpath(*rel.split("/"))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(SRC, encoding="utf-8")
    return tmp_path


def _quiet(rel):
    return rel not in g.record_writers(sources={rel: SRC})


@pytest.mark.parametrize("rel,key", [
    ("conftest.py", "conftest.py"),            # the CL-390 plant
    ("scripts/mc_x.py", "mc_x.py"),            # its twin: the legacy bare key
])
def test_a_bare_key_quiets_its_file_and_is_not_stale(monkeypatch, tmp_path, rel, key):
    monkeypatch.setattr(g, "NON_RECORD_SITES", {key: {SITE: "planted"}})
    assert _quiet(rel)
    assert g.stale_site_declarations(_repo(tmp_path, [rel])) == []


def test_undeclared_a_root_writer_is_a_census_finding(monkeypatch):
    monkeypatch.setattr(g, "NON_RECORD_SITES", {})
    assert not _quiet("conftest.py")


@pytest.mark.parametrize("key,rel", [
    ("conftest.py", "conftest.py"),
    ("mc_x.py", "scripts/mc_x.py"),
    ("./mc_x.py", "mc_x.py"),
    ("scripts/mc_x.py", "scripts/mc_x.py"),
    ("tools/w.py", "tools/w.py"),
])
def test_declaration_path_reads_each_spelling_once(key, rel):
    assert g.declaration_path(key) == (rel, "")


@pytest.mark.parametrize("key", [
    "", "/x.py", "C:/x.py", "a\\b.py", "../x.py", "scripts//a.py", "./", "./a/b.py",
    "tests/test_x.py", "legend/x.py", "legacy/x.py", "artifacts/x.py", "x.json",
])
def test_a_key_naming_no_census_file_is_refused_by_the_stale_reader(monkeypatch, tmp_path, key):
    assert g.declaration_path(key)[0] is None
    monkeypatch.setattr(g, "NON_RECORD_SITES", {key: {SITE: "planted"}})
    assert [x for x in g.stale_site_declarations(tmp_path) if x.startswith(f"{key}: ")]


def test_a_root_mc_file_is_declared_by_the_dot_anchor_not_the_legacy_key(monkeypatch, tmp_path):
    repo = _repo(tmp_path, ["mc_x.py"])
    monkeypatch.setattr(g, "NON_RECORD_SITES", {"mc_x.py": {SITE: "planted"}})
    assert not _quiet("mc_x.py")                               # the bare key is scripts/mc_x.py
    assert g.stale_site_declarations(repo) == ["mc_x.py: the gate is gone"]
    monkeypatch.setattr(g, "NON_RECORD_SITES", {"./mc_x.py": {SITE: "planted"}})
    assert _quiet("mc_x.py")
    assert g.stale_site_declarations(repo) == []


def test_a_bare_key_with_two_same_named_files_covers_the_root_one_only(monkeypatch, tmp_path):
    repo = _repo(tmp_path, ["w.py", "tools/w.py"])
    monkeypatch.setattr(g, "NON_RECORD_SITES", {"w.py": {SITE: "planted"}})
    assert _quiet("w.py") and not _quiet("tools/w.py")
    assert g.stale_site_declarations(repo) == []


def test_both_readers_derive_from_the_one_resolver():
    """`_declared(rel)` credits a key exactly when `declaration_path(key)` is
    `rel`, over the LIVE table: the two readers cannot name different files."""
    for key, sites in g.NON_RECORD_SITES.items():
        rel = g.declaration_path(key)[0]
        assert rel is not None, key
        assert set(sites) <= set(g._declared(rel)), key


def test_the_live_table_reads_no_stale_key():
    assert g.stale_site_declarations() == []
