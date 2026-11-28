"""CL-255 (F66): the in-place census's REACH - every directory, the write forms
`_WRITES` misses, a record path from the command line, and a gate whose record
is its stdout redirected by hand. `adaptive_apex/governance/gate_report.py`
`record_writers` / `redirect_records`; research note
`research/R-CL255-census-reach.md`; gate `scripts/mc_cl255_census_reach.py`.

Each axis has a plant that must be counted and a twin that must not, written
as sources handed to the census (no tree is read except where a test says so).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import gate_report as g

REPO = Path(__file__).resolve().parents[1]
PARSER = "import argparse\nap = argparse.ArgumentParser()\nap.add_argument('--out')\na = ap.parse_args()\n"


def counted(rel, src) -> bool:
    return rel in g.record_writers(sources={rel: src})


# -------------------------------------------------------------- backlogs --

def test_the_widened_backlog_only_shrinks_and_names_no_migrated_writer():
    """A new source anywhere that can write a record in place fails here: use
    `gate_report.write_record`, or read the site and declare it in
    `NON_RECORD_SITES` (repo-relative key). One that left must leave the set."""
    now = set(g.record_writers(REPO))
    grown = sorted(now - g.LEGACY_RECORD_WRITERS)
    stale = sorted(g.LEGACY_RECORD_WRITERS - now)
    assert not grown, f"new record writers (use gate_report.write_record or declare the site): {grown}"
    assert not stale, f"no longer record writers, remove from LEGACY_RECORD_WRITERS: {stale}"


def test_the_redirect_backlog_only_shrinks():
    now = set(g.redirect_records(REPO))
    assert not sorted(now - g.LEGACY_REDIRECT_RECORDS), "a new gate whose record is redirected stdout: " \
        "give it a --record through gate_report.write_record"
    assert not sorted(g.LEGACY_REDIRECT_RECORDS - now), "left the redirect backlog: remove it"


def test_the_old_census_is_inside_the_new_one():
    old = {"scripts/" + n for n in g.in_place_writers(REPO)}
    assert old <= set(g.record_writers(REPO))


def test_no_declaration_is_stale():
    assert g.stale_site_declarations(REPO) == []


# ----------------------------------------------------------------- reach --

@pytest.mark.parametrize("rel", ["tools/x.py", "adaptive_apex/health/x.py", "scripts/run_x.py"])
def test_a_writer_outside_scripts_mc_is_counted(rel):
    assert counted(rel, 'open("artifacts/x_2026-10-15.json", "w").write("x")\n')


@pytest.mark.parametrize("rel", ["tests/test_x.py", "artifacts/f60/sim.py", "legend/x.py"])
def test_tests_records_and_legend_are_out_of_scope(rel):
    assert not counted(rel, 'open("artifacts/x.json", "w").write("x")\n')


# ----------------------------------------------------------------- verbs --

@pytest.mark.parametrize("src", [
    'from pathlib import Path\nwith Path("artifacts/x.json").open("w") as f:\n    f.write("x")\n',
    'import shutil\nshutil.copy("t.json", "artifacts/x.json")\n',
    'import shutil\nshutil.move("t.json", "artifacts/x.json")\n',
    'import os\nOUT = "artifacts/x.json"\nos.replace("t.part", OUT)\n',
    'import os\nD = "artifacts/f"\nopen(os.path.join(D, f"{1}.json"), "w").write("x")\n',
])
def test_a_replacing_form_the_line_pattern_misses_is_counted(src):
    assert counted("tools/x.py", src)


@pytest.mark.parametrize("src", [
    'open("artifacts/log.jsonl", "a").write("x\\n")\n',
    'open("artifacts/x.json", "x").write("x")\n',
    '# was: open("artifacts/x.json", "w") - struck\n',
])
def test_append_exclusive_create_and_a_struck_comment_are_not_sites(src):
    assert not counted("tools/x.py", src)


# ------------------------------------------------------------------ argv --

@pytest.mark.parametrize("tail", [
    'open(a.out, "w").write("x")\n',
    'from pathlib import Path\nbase = Path(a.out)\np = base / "r.json"\np.write_text("x")\n',
    'import os, json\nwith open(os.path.join(a.out, f"{1}.json"), "w") as fh:\n    json.dump({}, fh)\n',
    'class C: pass\ncfg = C()\ncfg.p = a.out\nopen(cfg.p, "w").write("x")\n',
])
def test_a_record_path_from_argparse_is_counted_where_the_folder_is_never_named(tail):
    src = PARSER + tail
    assert "artifacts" not in src and counted("scripts/measure_x.py", src)


def test_a_path_from_sys_argv_is_counted():
    assert counted("tools/x.py", 'import json, sys\njson.dump({}, open(sys.argv[1], "w"))\n')


@pytest.mark.parametrize("tail", [
    'import json\njson.dump({"seed": a.out}, open("data/x.json", "w"))\n',
    'open(a.out, "x").write("x")\n',
    'from adaptive_apex.governance.gate_report import write_record\nwrite_record("x", a.out)\n',
])
def test_an_argv_value_as_data_an_exclusive_create_and_a_routed_write_are_not_counted(tail):
    assert not counted("tools/x.py", PARSER + tail)


def test_the_measured_limits_a_returned_path_and_a_namespace_parameter_are_not_followed():
    """Pinned as LIMITS (research note section 1: no instance on the tree). If a
    change starts following them, this fails and the limit is retired on purpose."""
    ret = PARSER + 'def where():\n    return a.out\nopen(where(), "w").write("x")\n'
    par = ('import argparse\ndef run(o):\n    open(o.out, "w").write("x")\n'
           'ap = argparse.ArgumentParser()\nap.add_argument("--out")\nrun(ap.parse_args())\n')
    assert not counted("tools/r.py", ret) and not counted("tools/p.py", par)


# ------------------------------------------------------------- elsewhere --

def test_a_path_that_provably_resolves_elsewhere_is_not_a_site():
    src = ('"""Cites artifacts/x.json as evidence."""\nimport os\nfrom pathlib import Path\n'
           'REPO = Path(__file__).resolve().parents[1]\nOUT = REPO / "data" / "x.json"\n'
           'with open(OUT, "w", encoding="utf-8") as fh:\n    import json\n    json.dump({}, fh)\n'
           'VAULT = Path(os.path.expanduser("~")) / "vault" / "x.md"\nVAULT.write_bytes(b"x")\n')
    assert not counted("tools/fold_pending/x.py", src)


@pytest.mark.parametrize("src", [
    'from pathlib import Path\nREPO = Path(__file__).resolve().parents[1]\nOUT = REPO / "artifacts" / "x"\n'
    '(OUT / "r.json").write_text("x")\n',
    '# names artifacts\nfrom somewhere import OUT\nopen(OUT, "w").write("x")\n',
    '# names artifacts\ndef f(path):\n    open(path, "w").write("x")\n',
])
def test_a_path_into_the_folder_or_one_not_resolved_is_counted(src):
    assert counted("tools/x.py", src)


# -------------------------------------------------------------- redirect --

@pytest.mark.parametrize("doc", ["Output: artifacts/x_2026-10-15.json.", "Writes artifacts/x.json.",
                                 "py -3.14 x.py > artifacts/x.json"])
def test_a_redirect_only_gate_is_listed(doc):
    src = f'"""A gate. {doc}"""\nimport json, sys\njson.dump({{}}, sys.stdout)\n'
    assert g.redirect_records(sources={"scripts/mc_x.py": src}) == ["scripts/mc_x.py"]


@pytest.mark.parametrize("src", [
    '"""A report printed to the terminal."""\nimport json\nprint(json.dumps({}))\n',
    '"""On the record: artifacts/panel.csv is read."""\nimport json\nprint(json.dumps({}))\n',
    '"""Output: artifacts/x.json."""\nimport json, sys\nfrom adaptive_apex.governance import gate_report\n'
    'print(json.dumps({}))\ngate_report.write_record("x", "artifacts/x.json")\n',
])
def test_a_plain_report_prose_and_a_routed_gate_are_not_redirect_records(src):
    assert g.redirect_records(sources={"scripts/mc_x.py": src}) == []


# ---------------------------------------------------------- declarations --

def test_a_repo_relative_declaration_quiets_its_site_and_a_stale_one_is_refused(monkeypatch, tmp_path):
    src = 'open("artifacts/x.json", "w").write("x")\n'
    monkeypatch.setitem(g.NON_RECORD_SITES, "tools/declared_x.py",
                        {'open("artifacts/x.json", "w").write("x")': "planted"})
    assert not counted("tools/declared_x.py", src)
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "declared_x.py").write_text("x = 1\n", encoding="utf-8")
    assert any(x.startswith("tools/declared_x.py:") for x in g.stale_site_declarations(tmp_path))


def test_a_bare_name_declaration_still_covers_its_scripts_mc_gate(monkeypatch):
    src = 'open("artifacts/x.json", "w").write("x")\n'
    monkeypatch.setitem(g.NON_RECORD_SITES, "mc_declared_x.py",
                        {'open("artifacts/x.json", "w").write("x")': "planted"})
    assert not counted("scripts/mc_declared_x.py", src)
    assert counted("tools/mc_declared_x.py", src)          # the bare key covers scripts/ only


# --------------------------------------------------------------- history --

def test_the_two_writers_the_old_census_missed_are_counted_on_their_own_commits():
    def show(sha, rel):
        r = subprocess.run(["git", "show", f"{sha}:{rel}"], cwd=REPO, capture_output=True)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
    cases = {"scripts/cost_sensitivity_weekly.py": "6868339", "scripts/mc_f70_data_acts.py": "ad56d74"}
    blobs = {rel: show(sha, rel) for rel, sha in cases.items()}
    if any(b is None for b in blobs.values()):
        pytest.skip("history not present in this clone")
    for rel, s in blobs.items():
        assert counted(rel, s), rel
