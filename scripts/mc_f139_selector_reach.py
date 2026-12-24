"""MC gate for F139 hand #2: what the selectors reach (CL-560's leftover, CL-574, CL-623).

R24: the harness arms and rules H1 to H4 were committed BEFORE any probe or replay, in
`research/R-F139-selector-reach.md` §6 (d26e88ed).

    py -3.14 scripts/mc_f139_selector_reach.py            # the gate: invariants, plants, the records on file
    py -3.14 scripts/mc_f139_selector_reach.py --probe    # H1: what a pytest session loads, four configurations
    py -3.14 scripts/mc_f139_selector_reach.py --nightly  # CL-625 §9.3: the nightly look's arms over every cluster

H1's probe copies `conftest.py`, `adaptive_apex/` and the `tests/` support files into a scratch folder.
It plants one passing and one failing test and runs pytest there with a plugin that records, at
every process's exit, the repo `.py` files that process loaded. The controller and each xdist worker
write their own record. It writes `artifacts/mc_f139_selector_reach/probe_<version>.json`.
H2 and H4 are CL-554's replay and dynamic sample at this selector version
(`scripts/mc_cl554_suite_time.py --replay` / `--dynamic`), read here from their records.

INVARIANTS, each on a small repository built here (no live store is read):
  I1 a module below a tools subpackage selects the tests that import it (CL-623)
  I2 a module only a called function reaches two hops out is not harness (CL-574)
  I3 what conftest and its called modules load is harness (the CL-574 twin)
  I4 a failing node is attributed through a relative import (CL-560's leftover)
  I5 the close does not select a test that names a changed file only in prose (CL-625)
  I6 the nightly's look selects one step out, not by prose and not the closure (CL-625)
PLANTS:
  P1 the subpackage resolver removed (CL-623's fault)   -> I1 RED
  P2 HARNESS_RULE = "static" (CL-574's fault)            -> I2 RED
  P3 the harness reads import-time edges only (H-A1)     -> I3 RED
  P4 attribution through the level-0 reader              -> I4 RED
  P5 REGEX_RETIRED = False (the regex beside the closure) -> I5 RED
  P6 NIGHTLY_ARM = "regex"                               -> I6 RED
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import import_graph as IG  # noqa: E402
from adaptive_apex.governance import release_gates as RG  # noqa: E402
from adaptive_apex.governance import test_select as TS  # noqa: E402

RECORD_DIR = REPO / "artifacts" / "mc_f139_selector_reach"
PREREG_COMMIT = "d26e88edfaef9a9c9f00c7061d6c1f3f02e2bb3e"
CL554_RECORDS = REPO / "artifacts" / "mc_cl554_suite_time"
#: H1's four configurations: (name, AMOS_SUITE_LANE or None, extra pytest arguments)
CONFIGS = (("hermetic", "hermetic", []), ("live", "live", []), ("unset", None, []),
           ("xdist2", "hermetic", ["-n", "2"]))
_PLUGIN = r'''
import atexit, json, os, sys
_REPO = os.path.normcase(os.path.abspath(os.environ["F139_PROBE_ROOT"]))
_OUT = os.environ["F139_PROBE_OUT"]
def _dump():
    mods = set()
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None)
        if f:
            p = os.path.normcase(os.path.abspath(f))
            if p.startswith(_REPO + os.sep):
                mods.add(os.path.relpath(p, _REPO).replace(os.sep, "/"))
    with open(os.path.join(_OUT, "%d.json" % os.getpid()), "x", encoding="utf-8") as fh:
        fh.write(json.dumps(sorted(mods)))
atexit.register(_dump)
'''
_PASS = "def test_f139_probe_passes():\n    assert True\n"
_FAIL = "def test_f139_probe_fails():\n    assert False, 'planted'\n"


def _tree(root: Path, files: dict) -> Path:
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "x", encoding="utf-8") as fh:      # a fresh temporary tree
            fh.write(text)
    return root


_BASE = {"adaptive_apex/__init__.py": "", "tests/__init__.py": "", "tools/__init__.py": "",
         "scripts/__init__.py": ""}


# ------------------------------------------------------------- H1, the probe
def _copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "xb") as fh:                         # the probe's own fresh temporary copy
        fh.write(src.read_bytes())


def _copy_harness(src: Path, dst: Path) -> None:
    _copy_file(src / "conftest.py", dst / "conftest.py")
    for f in (src / "adaptive_apex").rglob("*.py"):
        if "__pycache__" not in f.parts:
            _copy_file(f, dst / f.relative_to(src))
    for p in (src / "tests").iterdir():
        if p.is_file() and (p.suffix == ".json" or p.name == "__init__.py"):
            _copy_file(p, dst / "tests" / p.name)
    for name in ("pytest.ini", "pyproject.toml", "setup.cfg"):
        if (src / name).is_file():
            _copy_file(src / name, dst / name)


def probe(src: Path = REPO) -> dict:
    out: dict = {"selector_version": TS.VERSION, "prereg": PREREG_COMMIT, "configs": {}}
    with tempfile.TemporaryDirectory(prefix="f139p") as td:
        work = Path(td) / "tree"
        work.mkdir()
        _copy_harness(src, work)
        _tree(work, {"tests/test_f139_probe_pass.py": _PASS, "tests/test_f139_probe_fail.py": _FAIL})
        # the live lane keeps only DECLARED tests, so the probe's two are declared in the COPY's manifest for
        # that lane alone (found by running: undeclared, the live lane deselected both; declared for every
        # lane, the hermetic lane did)
        man = work / "tests" / "live_state_tests.json"
        plain = man.read_text(encoding="utf-8") if man.is_file() else json.dumps({"tests": {}})
        data = json.loads(plain)
        for n in ("tests/test_f139_probe_pass.py::test_f139_probe_passes",
                  "tests/test_f139_probe_fail.py::test_f139_probe_fails"):
            data["tests"][n] = {"reads": ["(none: the F139 probe)"], "reason": "kept in the live lane by the probe"}
        declared = json.dumps(data)
        plug = Path(td) / "plug"
        _tree(plug, {"f139probe.py": _PLUGIN})
        idx = TS.Index(work)
        arms = {rule: TS.harness(work, idx.imports, idx.text, rule=rule, graph=idx.graph)
                for rule in TS.HARNESS_RULES}
        arms["import-time"] = _import_time_only(work, idx)
        for name, lane, extra in CONFIGS:
            rec = Path(td) / f"rec_{name}"
            rec.mkdir()
            env = {k: v for k, v in os.environ.items() if k not in ("PYTEST_ADDOPTS", "AMOS_SUITE_LANE")}
            env.update({"F139_PROBE_ROOT": str(work), "F139_PROBE_OUT": str(rec),
                        "PYTHONPATH": os.pathsep.join([str(plug), str(work)])})
            if lane:
                env["AMOS_SUITE_LANE"] = lane
            man.unlink(missing_ok=True)
            with open(man, "x", encoding="utf-8") as fh:      # the probe's own temporary copy, fresh per configuration
                fh.write(declared if lane == "live" else plain)
            cmd = [sys.executable, "-m", "pytest", "tests/test_f139_probe_pass.py", "tests/test_f139_probe_fail.py",
                   "-q", "-p", "no:cacheprovider", "-p", "f139probe", f"--basetemp={Path(td) / ('bt_' + name)}", *extra]
            r = subprocess.run(cmd, cwd=str(work), capture_output=True, text=True, timeout=900,
                               env=git_env.scrubbed(env))
            loaded = set()
            files = sorted(rec.glob("*.json"))
            for f in files:
                loaded |= set(json.loads(f.read_text(encoding="utf-8")))
            loaded = {m for m in loaded if m.endswith(".py") and not m.startswith("tests/test_f139_probe")}
            loaded -= TS.WHOLE_SUITE_FILES
            tail = (r.stdout or "").strip().splitlines()[-1:] or [""]
            out["configs"][name] = {
                "rc": r.returncode, "processes": len(files), "summary": tail[0][:200],
                "loaded": sorted(loaded),
                "missed_by": {a: sorted(loaded - h) for a, h in arms.items()}}
        out["arms"] = {a: sorted(h) for a, h in arms.items()}
    adm = {a: all(not c["missed_by"][a] for c in out["configs"].values())
           and all(c["processes"] >= 1 and c["rc"] == 1 for c in out["configs"].values())
           for a in out["arms"]}
    out["admissible"] = adm
    return out


def _import_time_only(root: Path, idx) -> set:
    """H-A1: import-time edges from conftest's own import-time imports onward."""
    start = TS.import_time_edges(root, "conftest.py", idx.text["conftest.py"])
    eager = {f: TS.import_time_edges(root, f, t) for f, t in idx.text.items()}
    return IG.closure(start, eager) | {"conftest.py"}


# ------------------------------------------------------------- invariants
def _promote():
    spec = importlib.util.spec_from_file_location("amos_tools_promote_mc_f139", REPO / "tools" / "promote.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def all_checks(modules_of=None) -> dict:
    res = {}
    with tempfile.TemporaryDirectory(prefix="f139i") as td:
        r1 = _tree(Path(td) / "r1", {**_BASE, "conftest.py": "", "tools/hooks/__init__.py": "",
                                     "tools/hooks/pre.py": "Y = 1\n",
                                     "tests/test_from.py": "from tools.hooks import pre\n",
                                     "tests/test_dotted.py": "import tools.hooks.pre\n",
                                     "tests/test_none.py": "Q = 1\n"})
        res["I1_subpackage"] = TS.select(["tools/hooks/pre.py"], r1)["tests"] == ["tests/test_dotted.py",
                                                                                   "tests/test_from.py"]
        r2 = _tree(Path(td) / "r2", {**_BASE,
                                     "conftest.py": "from adaptive_apex import ring\n\n"
                                                    "def pytest_sessionstart(session):\n    ring.go()\n",
                                     "adaptive_apex/ring.py": "def go():\n    from adaptive_apex import near\n"
                                                              "    near.f()\n",
                                     "adaptive_apex/near.py": "from adaptive_apex import eager\n\n"
                                                              "def f():\n    return 1\n\n"
                                                              "def later():\n    from adaptive_apex import far\n",
                                     "adaptive_apex/eager.py": "A = 1\n",
                                     "adaptive_apex/far.py": "C = 1\n",
                                     "tests/test_far.py": "from adaptive_apex import far\n",
                                     "tests/test_other.py": "Q = 1\n"})
        res["I2_not_harness"] = TS.select(["adaptive_apex/far.py"], r2)["whole_suite"] == []
        res["I3_harness"] = all(TS.select([m], r2)["whole_suite"] == [m]
                                for m in ("adaptive_apex/ring.py", "adaptive_apex/near.py", "adaptive_apex/eager.py"))
        r4 = _tree(Path(td) / "r4", {**_BASE, "conftest.py": "", "adaptive_apex/pkg/__init__.py": "",
                                     "adaptive_apex/pkg/front.py": "from .back import Y\n",
                                     "adaptive_apex/pkg/back.py": "Y = 1\n",
                                     "scripts/mc_rel.py": "from adaptive_apex.pkg import front\n"})
        P = _promote()
        one = (modules_of or P._modules_of)(r4)
        res["I4_attributed"] = "adaptive_apex/pkg/back.py" in one(P.P.GATE_PREFIX + "scripts/mc_rel.py")
    # CL-625, on the live tree's own index: a docstring-only mention against an importer
    from adaptive_apex.governance import handoff_check as HC
    loop, prose, imp = "scripts/loop_background.py", "tests/test_cost_block_publication.py", "tests/test_cell_cost.py"
    close = HC.select_tests([loop])
    night = HC.select_tests([loop], closure=False)
    res["I5_close_by_reach"] = prose not in close and imp in close
    res["I6_nightly_direct"] = prose not in night and imp in night and len(night) < len(close)
    return res


def _old_modules_of(root):
    graph = RG.module_graph(root)

    def one(node):
        f = node.split(":", 1)[1] if node.startswith("gate:") else node.split("::")[0]
        p = root / f
        if not p.is_file():
            return []
        return sorted(IG.closure(RG.gate_modules(root, p.read_text(encoding="utf-8")), graph) | {f})
    return one


def eager_only_harness(root, imports, text, rule=None, graph=None, below=None):
    """P3's plant: the harness with its one-hop ring removed (import-time edges only).

    F139 / CL-1659: it takes EVERY parameter `test_select.harness` takes, in the same order and
    with the same defaults, and passes `below` through as the real one does. The planted defect is
    the missing ring, never the call contract; when CL-1252 added `below` to the real harness this
    plant's narrower signature crashed the whole gate with a TypeError before it judged anything.
    `tests/test_cl1659_selector_reach_plant.py` holds the signature to the real harness's."""
    start = TS.import_time_edges(root, "conftest.py", text["conftest.py"], below)
    e = {f: TS.import_time_edges(root, f, t, below) for f, t in text.items()}
    return IG.closure(start, e) | {"conftest.py"}


def plants() -> dict:
    out = {}
    with mock.patch.object(TS, "ROOTS", ()):
        out["P1 subpackage resolver removed"] = all_checks()
    with mock.patch.object(TS, "HARNESS_RULE", "static"):
        out["P2 static harness"] = all_checks()
    real = TS.harness
    with mock.patch.object(TS, "harness", eager_only_harness):
        out["P3 import-time only"] = all_checks()
    assert TS.harness is real
    out["P4 level-0 attribution"] = all_checks(modules_of=_old_modules_of)
    from adaptive_apex.governance import handoff_check as HC
    with mock.patch.object(HC, "REGEX_RETIRED", False):
        out["P5 regex beside the closure"] = all_checks()
    with mock.patch.object(HC, "NIGHTLY_ARM", "regex"):
        out["P6 nightly by regex"] = all_checks()
    return out


# ------------------------------------------------------------- CL-625, the nightly arms (§9.3)
def nightly_arms(root: Path = REPO) -> dict:
    """N0 (the regex) against N1 (`test_select.direct`) over every cluster with files."""
    from adaptive_apex.governance import handoff_check as HC
    spec = importlib.util.spec_from_file_location("amos_fold_clusters_mc_f139", root / "tools" / "fold_clusters.py")
    FC = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = FC
    spec.loader.exec_module(FC)
    idx = TS.index_for(root)
    n0 = n1 = 0
    lost, per = [], []
    for c in FC.CLUSTERS:
        files = list(getattr(c, "files", ()) or ())
        if not files:
            continue
        r0 = set(HC._regex_tests(files, root / "tests"))
        r1 = set(TS.direct(files, idx))
        reach = set(TS.select(files, index=idx)["tests"])
        n0, n1 = n0 + len(r0), n1 + len(r1)
        lost += [[c.key, t] for t in sorted((r0 & reach) - r1) if any(f in idx.graph.get(t, ()) for f in files)]
        per.append([c.key, len(r0), len(r1)])
    return {"selector_version": TS.VERSION, "clusters": len(per), "N0_total": n0, "N1_total": n1,
            "budget_ok": n1 <= n0, "direct_lost": lost, "reach_ok": not lost, "per_cluster": per,
            "prereg": "research/R-F139-selector-reach.md section 9.3, commit 01744ddb"}


# ------------------------------------------------------------- the records
def read_records() -> list:
    """Reasons the records on file do not support the shipped selector; empty when they do."""
    why = []
    runs = sorted(RECORD_DIR.glob(f"probe_{TS.VERSION}_r*.json"), key=lambda q: int(q.stem.rsplit("_r", 1)[1]))
    p = runs[-1] if runs else RECORD_DIR / f"probe_{TS.VERSION}_r0.json"
    if not p.is_file():
        why.append("no H1 probe on record for this selector version: run --probe")
    else:
        rec = json.loads(p.read_text(encoding="utf-8"))
        if not rec.get("admissible", {}).get(TS.HARNESS_RULE):
            why.append(f"H1: the shipped harness rule {TS.HARNESS_RULE!r} misses a module a session loads")
    r = CL554_RECORDS / f"replay_{TS.VERSION}.json"
    if not r.is_file():
        why.append("no CL-554 replay on record for this selector version (H2)")
    else:
        rec = json.loads(r.read_text(encoding="utf-8"))
        lost = rec.get("harness_lost_events")
        if lost is None:
            why.append("the replay on record does not compare the harness rules (H2)")
        elif lost and TS.HARNESS_RULE != "static":
            why.append(f"H2: the narrowed harness loses {len(lost)} event(s) the static one hits")
        if (rec.get("shipped_recall") or 0) < 0.95:
            why.append(f"H2: shipped recall {rec.get('shipped_recall')} is below 0.95")
    nr = sorted(RECORD_DIR.glob(f"nightly_{TS.VERSION}_r*.json"), key=lambda q: int(q.stem.rsplit("_r", 1)[1]))
    if not nr:
        why.append("no CL-625 nightly-arm measurement on record for this selector version: run --nightly")
    else:
        rec = json.loads(nr[-1].read_text(encoding="utf-8"))
        from adaptive_apex.governance import handoff_check as HC
        chosen = "direct" if (rec.get("budget_ok") and rec.get("reach_ok")) else "regex"
        if chosen != HC.NIGHTLY_ARM:
            why.append(f"CL-625: the rule picks the nightly arm {chosen!r}, the close ships {HC.NIGHTLY_ARM!r}")
    d = CL554_RECORDS / f"dynamic_{TS.VERSION}.json"
    d0 = CL554_RECORDS / "dynamic_test-select-3.json"
    if not d.is_file():
        why.append("no CL-554 dynamic sample on record for this selector version (H4)")
    elif d0.is_file():
        new = json.loads(d.read_text(encoding="utf-8")).get("python_misses", {})
        old = json.loads(d0.read_text(encoding="utf-8")).get("python_misses", {})
        reg = sorted(t for t in new if t not in old)
        if reg:
            why.append(f"H4: new Python misses at {TS.VERSION}: {reg}")
    return why


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--nightly", action="store_true")
    a = ap.parse_args()
    from adaptive_apex.governance.gate_report import write_record
    if a.nightly:
        rec = nightly_arms()
        k = 1 + max([int(q.stem.rsplit("_r", 1)[1]) for q in RECORD_DIR.glob(f"nightly_{TS.VERSION}_r*.json")] or [0])
        write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", RECORD_DIR / f"nightly_{TS.VERSION}_r{k}.json")
        print({k_: v for k_, v in rec.items() if k_ != "per_cluster"})
        return 0
    if a.probe:
        rec = probe()
        # one numbered record per run, never overwritten; the newest is read. The unnumbered
        # probe_test-select-4.json is the first run, whose live lane deselected the probe (a defect of this gate)
        k = 1 + max([int(q.stem.rsplit("_r", 1)[1]) for q in RECORD_DIR.glob(f"probe_{TS.VERSION}_r*.json")] or [0])
        write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", RECORD_DIR / f"probe_{TS.VERSION}_r{k}.json")
        for name, c in rec["configs"].items():
            print(f"  {name}: rc {c['rc']}, {c['processes']} process(es), loaded {len(c['loaded'])}, "
                  f"missed by {{{', '.join(f'{k}: {len(v)}' for k, v in c['missed_by'].items())}}}  {c['summary']}")
        print(f"  arms: {{{', '.join(f'{k}: {len(v)}' for k, v in rec['arms'].items())}}}")
        print(f"  admissible: {rec['admissible']}")
        return 0
    healthy = all_checks()
    bad = [k for k, v in healthy.items() if not v]
    print(f"F139 selector-reach gate: {len(healthy)} invariant(s), failing: {bad or 'none'}")
    want = {"P1 subpackage resolver removed": "I1_subpackage", "P2 static harness": "I2_not_harness",
            "P3 import-time only": "I3_harness", "P4 level-0 attribution": "I4_attributed",
            "P5 regex beside the closure": "I5_close_by_reach", "P6 nightly by regex": "I6_nightly_direct"}
    unfired = []
    for name, res in plants().items():
        red = [k for k, v in res.items() if not v]
        fired = want[name] in red
        print(f"  plant {name}: {'RED' if fired else 'DID NOT FIRE'} {red}")
        if not fired:
            unfired.append(name)
    why = read_records()
    for w in why:
        print("  " + w)
    verdict = "GREEN" if not bad and not unfired and not why else "RED"
    print(f"F139 selector-reach gate: {verdict}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
