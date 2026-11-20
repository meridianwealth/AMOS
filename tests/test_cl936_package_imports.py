"""F255 / CL-936: every module of the `adaptive_apex` package imports, read standing.

`runtime/attribution.py` imported a class `trade_lifecycle` never defined and sat
broken from the initial commit to 2026-11-20, because the only import reader (the
commit route's, `landed_imports.check`) reads what a landing touches and prints a
HEAD failure as inherited. `landed_imports.census` imports EVERY package module in
the route's own isolated interpreter and names each failure with its exception.

Plants are RED, twins GREEN, on the same path (research/R-CL936-dead-attribution-import.md).
The real census costs about 20 s on this tree with `research/design_sims/` excluded
(those modules run simulations at import: 63 s measured), which is why it is the
one declared exclusion.
"""

from __future__ import annotations

import pathlib
import re

from adaptive_apex.governance import landed_imports as L

REPO = pathlib.Path(__file__).resolve().parents[1]


def _package(tmp_path, files):
    (tmp_path / "adaptive_apex").mkdir()
    (tmp_path / "adaptive_apex" / "__init__.py").write_text("")
    (tmp_path / "adaptive_apex" / "pkg").mkdir()
    (tmp_path / "adaptive_apex" / "pkg" / "__init__.py").write_text("")
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if not (p.parent / "__init__.py").exists():
            (p.parent / "__init__.py").write_text("")
        p.write_text(text, encoding="utf-8")
    return tmp_path


def test_plant_a_module_importing_a_name_its_source_never_defined_is_named(tmp_path):
    root = _package(tmp_path, {
        "adaptive_apex/pkg/lifecycle.py": "class Manager:\n    pass\n",
        "adaptive_apex/pkg/attribution.py":
            "from adaptive_apex.pkg.lifecycle import OpenPosition\n",
    })
    got = L.census(root)
    assert set(got) == {"adaptive_apex/pkg/attribution.py"}
    assert got["adaptive_apex/pkg/attribution.py"].startswith("ImportError")
    assert "OpenPosition" in got["adaptive_apex/pkg/attribution.py"]


def test_twin_the_same_module_with_the_name_defined_reads_clean(tmp_path):
    root = _package(tmp_path, {
        "adaptive_apex/pkg/lifecycle.py": "class Manager:\n    pass\nclass OpenPosition:\n    pass\n",
        "adaptive_apex/pkg/attribution.py":
            "from adaptive_apex.pkg.lifecycle import OpenPosition\n",
    })
    assert L.census(root) == {}


def test_plant_a_module_that_raises_at_import_is_named_with_its_exception(tmp_path):
    root = _package(tmp_path, {
        "adaptive_apex/pkg/reads_a_store.py": "open('no/such/store.jsonl').read()\n",
        "adaptive_apex/pkg/exits.py": "import sys\nsys.exit(3)\n",
    })
    got = L.census(root)
    assert got["adaptive_apex/pkg/reads_a_store.py"].startswith("FileNotFoundError")
    assert got["adaptive_apex/pkg/exits.py"].startswith("SystemExit")


def test_plant_a_batch_that_gives_no_reading_is_never_read_as_clean(tmp_path):
    root = _package(tmp_path, {
        "adaptive_apex/pkg/hangs.py": "import time\ntime.sleep(30)\n",
        "adaptive_apex/pkg/fine.py": "X = 1\n",
    })
    got = L.census(root, budget_s=3.0)
    # the whole batch timed out: every module in it is named, none is OK
    assert got["adaptive_apex/pkg/hangs.py"].startswith(L.TIMED_OUT)
    assert got["adaptive_apex/pkg/fine.py"].startswith(L.TIMED_OUT)


def test_more_modules_than_one_batch_are_all_read(tmp_path):
    files = {f"adaptive_apex/pkg/m{i:03d}.py": f"X = {i}\n" for i in range(L.CENSUS_BATCH + 5)}
    files["adaptive_apex/pkg/m999.py"] = "from adaptive_apex.pkg.m000 import Y\n"
    got = L.census(_package(tmp_path, files))
    assert set(got) == {"adaptive_apex/pkg/m999.py"}


def test_the_one_exclusion_is_declared_with_its_reason_and_skips_only_its_path(tmp_path):
    root = _package(tmp_path, {
        "adaptive_apex/research/design_sims/sim.py": "raise RuntimeError('a sim at import')\n",
        "adaptive_apex/research/other.py": "raise RuntimeError('not excluded')\n",
    })
    got = L.census(root)
    assert set(got) == {"adaptive_apex/research/other.py"}
    assert list(L.CENSUS_EXCLUDED) == ["adaptive_apex/research/design_sims/"]
    assert all(len(why) > 40 for why in L.CENSUS_EXCLUDED.values())


def test_every_package_module_imports_on_this_tree():
    """The standing reading. RED on d8509846: runtime/attribution.py."""
    got = L.census(REPO)
    assert got == {}, "package modules that do not import:\n" + "\n".join(
        f"  {rel}: {why}" for rel, why in sorted(got.items()))


def test_the_dead_attribution_scaffold_is_retired_and_nothing_imports_it():
    assert not (REPO / "adaptive_apex" / "runtime" / "attribution.py").exists()
    assert not (REPO / "throwaway_phase_eight.py").exists()
    # the repository root too: the row's first grep missed the root throwaway
    files = list(REPO.glob("*.py"))
    for sub in ("adaptive_apex", "scripts", "tools", "tests"):
        files += list((REPO / sub).rglob("*.py"))
    pat = re.compile(r"adaptive_apex\.runtime(\.attribution\b| import attribution\b)")
    hits = [p.relative_to(REPO).as_posix() for p in files
            if pat.search(p.read_text(encoding="utf-8", errors="replace"))]
    assert hits == []
