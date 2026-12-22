r"""F139 / CL-1251, CL-1252, CL-1329 gate: what the selector reaches, and what check T selects from.

THE GAPS (R3).
  CL-1251  a module the root package runs AT IMPORT (`token_owner.py`) selected only the tests that name it,
           though every process runs it: `import_graph._parents` leaves the root `__init__` out of every closure.
  CL-1252  a BARE import of a module below a root folder (`import prompt_pointers` after a sys.path insert into
           `tools/hooks`) was no edge: `bare()` read only top-level names.
  CL-1329  check T selected from the cluster's DECLARED claim while G read the fold's changed paths, so a file
           the fold changed outside its claim was closed with its tests unrun.

WHY A GATE AND NOT ONLY TESTS. The tests pin one tree each. The space is (import-time chain depth x function-body
imports x hooks named bare or not x fold paths inside, outside and in the bookkeeping set). Every world builds a
random tree on disk and runs the SHIPPED `test_select.Index`/`select` and `handoff_check.t_scope`, against an oracle
written from the rule's own words, and HEAD's selector (read from git, `git show HEAD:...`) for non-regression.

INVARIANTS (every world):
  I1  BOOT: every module on the root package's import-time chain selects the WHOLE suite; a module imported only
      inside a function body does not (unless a test reaches it otherwise).
  I2  BARE BELOW: a hook a test imports by its bare name selects that test; a hook named nowhere is unreached.
  I3  T SCOPE: every changed path outside the claim and outside the bookkeeping set is in T's closure input, so
      a test importing it is selected; a bookkeeping path is not in the closure input (one step only).
  I4  NON-REGRESSION: for every plain module (not boot, not a hook), the selection equals HEAD's selector's.
  I5  (CL-1504) GATE BOOT: every boot module selects exactly the gates that import the package
      (`release_gates.gate_index`/`select`); a gate that never imports it is never selected by one.

PLANTS (each must turn its invariant RED):
  --plant-no-boot         `test_select.boot` returns the markers only (HEAD's reach). I1 RED.
  --plant-no-below        `test_select.deep_names` returns nothing (HEAD's bare()). I2 RED.
  --plant-declared-only   T's closure input is the declared files alone (HEAD's T). I3 RED.
  --plant-no-gate-boot    `release_gates._with_boot` adds nothing (HEAD's gate index). I5 RED.

Seeds: fixed [139, 20261222]; fresh with --seed N (figures repeat exactly).
Run: py -3.14 scripts/mc_f139_select_scope.py [--worlds N] [--seed N] [--plant-...] [--out PATH]
Exit 0 GREEN, 1 RED.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.governance import handoff_check as HC  # noqa: E402
from adaptive_apex.governance import release_gates as RG  # noqa: E402
from adaptive_apex.governance import test_select as TS  # noqa: E402

R24 = {
    "red": [
        "--plant-no-boot: the boot set is the package markers alone (HEAD's reach). I1 RED - a module on the "
        "root package's import-time chain selects only the tests that name it.",
        "--plant-no-below: no file below a root folder is a bare name (HEAD's bare()). I2 RED - a hook a test "
        "imports bare selects nothing.",
        "--plant-declared-only: T selects from the declared claim alone (HEAD's T). I3 RED - a changed module "
        "outside the claim is never in T's input.",
        "--plant-no-gate-boot: the gate index adds no boot set (HEAD's). I5 RED - a boot module selects no gate.",
    ],
    "green": "the shipped selector and t_scope on every world: I1-I4 hold, at the fixed seeds and a fresh one",
    "same_path": ("Every world, healthy or planted, is one random tree written to a temporary folder and read by "
                  "the shipped test_select.Index/select and handoff_check.t_scope; a plant patches one function "
                  "(boot, deep_names or t_scope), never the world."),
    "seeds": {
        "fixed": [139, 20261222],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
    "basis": "chosen a priori from the three rows' own wording (CL-1251, CL-1252, CL-1329) and test_select's "
             "LIMITS paragraph; the oracle is the rule's words, not the code",
}
SEEDS = (139, 20261222)
PLANTS = ("no-boot", "no-below", "declared-only", "no-gate-boot")
BOOK = ("adaptive_apex/governance/id_registry.py",)


def _head_selector():
    src = subprocess.run(["git", "show", "HEAD:adaptive_apex/governance/test_select.py"], cwd=REPO,
                         capture_output=True).stdout
    d = tempfile.mkdtemp(prefix="f139_head_")
    p = Path(d) / "ts_head.py"
    p.write_bytes(src)
    spec = importlib.util.spec_from_file_location("ts_head", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, d


def _world(rng: random.Random, root: Path) -> dict:
    """A random tree: a boot chain, lazy modules, plain modules, hooks, tests; and a fold."""
    files = {}
    n_boot, n_lazy, n_plain, n_hook = rng.randint(1, 4), rng.randint(1, 3), rng.randint(2, 6), rng.randint(1, 4)
    boot = [f"boot{i}" for i in range(n_boot)]
    lazy = [f"lazy{i}" for i in range(n_lazy)]
    plain = [f"plain{i}" for i in range(n_plain)]
    hooks = [f"hook{i}" for i in range(n_hook)]
    files["adaptive_apex/__init__.py"] = f"from adaptive_apex import {boot[0]} as _b\n"
    for i, b in enumerate(boot):
        nxt = f"from adaptive_apex import {boot[i + 1]}\n" if i + 1 < n_boot else ""
        lz = rng.choice(lazy)
        files[f"adaptive_apex/{b}.py"] = f"{nxt}\n\ndef go():\n    from adaptive_apex import {lz}\n    return {lz}\n"
    for m in lazy + plain:
        files[f"adaptive_apex/{m}.py"] = "V = 1\n"
    files["adaptive_apex/governance/__init__.py"] = ""
    files[BOOK[0]] = "ROWS = {}\n"
    imported_hooks = set()
    tests = []
    pkg_gates = []
    for g in range(rng.randint(2, 4)):
        name = f"scripts/mc_w{g}.py"
        if rng.random() < 0.7:
            files[name] = f"from adaptive_apex import {rng.choice(plain)}\n\n\ndef main():\n    return 0\n"
            pkg_gates.append(name)
        else:
            files[name] = "import json\n\n\ndef main():\n    return 0\n"
    for t in range(rng.randint(3, 7)):
        body = []
        if rng.random() < 0.7:
            body.append(f"from adaptive_apex import {rng.choice(plain)}")
        if rng.random() < 0.5:
            h = rng.choice(hooks)
            imported_hooks.add(h)
            body += ["import sys", "sys.path.insert(0, 'tools/hooks')",
                     rng.choice([f"import {h}", f"from {h} import A"])]
        if rng.random() < 0.3:
            body.append("from adaptive_apex.governance import id_registry")
        name = f"tests/test_w{t}.py"
        files[name] = "\n".join(body) + "\n\n\ndef test_x():\n    assert True\n"
        tests.append(name)
    for h in hooks:
        files[f"tools/hooks/{h}.py"] = "A = 1\n"
    for rel, src in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(src, encoding="utf-8")
    declared = [f"adaptive_apex/{rng.choice(plain)}.py"]
    outside = [f"adaptive_apex/{m}.py" for m in plain if f"adaptive_apex/{m}.py" not in declared
               and rng.random() < 0.5]
    changed = sorted(set(declared + outside + list(BOOK)))
    return {"boot": [f"adaptive_apex/{b}.py" for b in boot], "lazy": [f"adaptive_apex/{m}.py" for m in lazy],
            "plain": [f"adaptive_apex/{m}.py" for m in plain], "hooks": hooks, "imported_hooks": imported_hooks,
            "tests": tests, "files": files, "pkg_gates": pkg_gates, "declared": declared, "outside": outside, "changed": changed}


def run(seed: int, worlds: int, plants: set, head_ts) -> dict:
    rng = random.Random(seed)
    breaches = {"I1": 0, "I2": 0, "I3": 0, "I4": 0, "I5": 0}
    counts = {"worlds": 0, "boot_checked": 0, "lazy_checked": 0, "hooks_checked": 0, "outside_checked": 0,
              "plain_checked": 0, "gate_boot_checked": 0}
    real_boot, real_deep, real_scope, real_wb = TS.boot, TS.deep_names, HC.t_scope, RG._with_boot
    if "no-gate-boot" in plants:
        RG._with_boot = lambda root, idx: idx
    if "no-boot" in plants:
        TS.boot = lambda root, text, below=None, seeds=None: (real_boot(root, text, below, seeds) if seeds is not None
                                                              else {f for f in TS.WHOLE_SUITE_FILES if f in text})
    if "no-below" in plants:
        TS.deep_names = lambda root: {}
    if "declared-only" in plants:
        def _decl(declared, changed, bookkeeping=None):
            s = real_scope(declared, changed, bookkeeping)
            return dict(s, closure=list(s["declared"]))
        HC.t_scope = _decl
    try:
        for _ in range(worlds):
            d = Path(tempfile.mkdtemp(prefix="f139_w_"))
            try:
                w = _world(rng, d)
                idx = TS.Index(d)
                head = head_ts.Index(d)
                counts["worlds"] += 1
                for b in w["boot"]:
                    counts["boot_checked"] += 1
                    s = TS.select([b], index=idx)
                    if s["whole_suite"] != [b] or sorted(s["tests"]) != sorted(w["tests"]):
                        breaches["I1"] += 1
                for m in w["lazy"]:
                    counts["lazy_checked"] += 1
                    if TS.select([m], index=idx)["whole_suite"]:
                        breaches["I1"] += 1
                for h in w["hooks"]:
                    counts["hooks_checked"] += 1
                    s = TS.select([f"tools/hooks/{h}.py"], index=idx)
                    users = {t for t in w["tests"] if f"import {h}" in w["files"][t] or f"from {h} " in w["files"][t]}
                    if h in w["imported_hooks"] and not users <= set(s["tests"]):
                        breaches["I2"] += 1
                    if h not in w["imported_hooks"] and s["unreached"] != [f"tools/hooks/{h}.py"]:
                        breaches["I2"] += 1
                scope = HC.t_scope(w["declared"], w["changed"], BOOK)
                for o in w["outside"]:
                    counts["outside_checked"] += 1
                    if o not in scope["closure"]:
                        breaches["I3"] += 1
                if set(BOOK) & set(scope["closure"]) or scope["bookkeeping"] != list(BOOK):
                    breaches["I3"] += 1
                gidx = RG.gate_index(d)
                for b in w["boot"]:
                    counts["gate_boot_checked"] += 1
                    if set(RG.select([b], gidx)["gates"]) != set(w["pkg_gates"]):
                        breaches["I5"] += 1
                for m in w["plain"]:
                    counts["plain_checked"] += 1
                    a, b = TS.select([m], index=idx), head_ts.select([m], index=head)
                    if (sorted(a["tests"]), a["whole_suite"]) != (sorted(b["tests"]), b["whole_suite"]):
                        breaches["I4"] += 1
            finally:
                shutil.rmtree(d, ignore_errors=True)
    finally:
        TS.boot, TS.deep_names, HC.t_scope, RG._with_boot = real_boot, real_deep, real_scope, real_wb
    return {"seed": seed, "counts": counts, "breaches": breaches,
            "verdict": "GREEN" if not any(breaches.values()) else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worlds", type=int, default=150)
    ap.add_argument("--seed", type=int, default=None)
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    plants = {p for p in PLANTS if getattr(a, f"plant_{p.replace('-', '_')}")}
    head_ts, tmp = _head_selector()
    try:
        seeds = (a.seed,) if a.seed is not None else SEEDS
        results = [run(s, a.worlds, plants, head_ts) for s in seeds]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for r in results:
        print(f"seed {r['seed']}: plants {sorted(plants) or 'none'} counts {r['counts']} "
              f"breaches {r['breaches']} -> {r['verdict']}")
    verdict = "GREEN" if all(r["verdict"] == "GREEN" for r in results) else "RED"
    print(f"VERDICT {verdict}")
    if a.out:
        from adaptive_apex.governance import gate_report
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        held = gate_report.write_record(json.dumps({"R24": R24, "plants": sorted(plants), "worlds": a.worlds,
                                                    "results": results, "verdict": verdict}, indent=1), a.out)
        print(f"record: {held}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
