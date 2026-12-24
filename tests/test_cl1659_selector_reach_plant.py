"""F139 / CL-1659: the selector-reach gate's P3 plant must take every argument the real harness takes.

`scripts/mc_f139_selector_reach.py` P3 swaps `test_select.harness` for an import-time-only
harness. When CL-1252 (f03bd404) gave the real harness a `below` keyword and the Index began
passing it, the plant's narrower signature made the whole gate die with a TypeError before it
judged anything. A plant is the real function with ONE planted defect; its call contract is
not the defect. These tests hold the plant to the real harness's signature, so the next
keyword added to `harness` fails here in a second rather than in a 70 s gate run.
"""
from __future__ import annotations

import importlib.util
import inspect
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import test_select as TS  # noqa: E402


def _gate():
    spec = importlib.util.spec_from_file_location("amos_mc_f139_selector_reach_t1659",
                                                  REPO / "scripts" / "mc_f139_selector_reach.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _tiny(tmp_path: Path) -> Path:
    (tmp_path / "tests").mkdir()
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "pkg" / "a.py").write_text("import pkg.b\n", encoding="utf-8")
    (tmp_path / "pkg" / "b.py").write_text("X = 1\n", encoding="utf-8")
    (tmp_path / "conftest.py").write_text("import pkg.a\n", encoding="utf-8")
    return tmp_path


def test_plant_takes_every_parameter_the_real_harness_takes():
    """RED on fcbad6b2: the plant lacks `below`."""
    plant = _gate().eager_only_harness
    real = inspect.signature(TS.harness).parameters
    got = inspect.signature(plant).parameters
    assert list(got) == list(real), (list(got), list(real))
    for name, p in real.items():
        assert got[name].kind == p.kind and got[name].default == p.default, name


def test_plant_runs_under_the_index_call_shape(tmp_path):
    """RED on fcbad6b2 (TypeError). The plant is called exactly as `Index` calls the harness."""
    root = _tiny(tmp_path)
    text = {f: (root / f).read_text(encoding="utf-8") for f in ("conftest.py", "pkg/a.py", "pkg/b.py")}
    imports = {"conftest.py": {"pkg/a.py"}, "pkg/a.py": {"pkg/b.py"}, "pkg/b.py": set()}
    below = TS.deep_names(root)
    got = _gate().eager_only_harness(root, imports, text, graph=imports, below=below)
    assert "conftest.py" in got
    assert got <= TS.harness(root, imports, text, graph=imports, below=below) | {"conftest.py"}


def test_twin_real_harness_runs_under_the_same_call_shape(tmp_path):
    """GREEN twin: the same call on the real harness, so a red above is the plant, not the shape."""
    root = _tiny(tmp_path)
    text = {f: (root / f).read_text(encoding="utf-8") for f in ("conftest.py", "pkg/a.py", "pkg/b.py")}
    imports = {"conftest.py": {"pkg/a.py"}, "pkg/a.py": {"pkg/b.py"}, "pkg/b.py": set()}
    got = TS.harness(root, imports, text, graph=imports, below=TS.deep_names(root))
    assert "conftest.py" in got and "pkg/a.py" in got     # the one-hop ring the plant removes
