"""CL-754 gate: a CACHED test selection equals an UNCACHED one, through edits, added and removed files.

Seeded worlds, each a small random repository (modules importing modules, tests importing modules and naming
tools and scripts in strings, a module scanning `scripts/` by glob). Each world runs a random sequence of steps:
edit a file's imports, add a module that a test already names, remove a module, or change nothing. After each
step it selects tests for a random changed set three ways and compares: no cache, and the cache read twice (the
write then the read). The healthy cache must equal the uncached selection in every world and step.

Plants, each run through the SAME selection path with the cache's key weakened:
  --plant-stale-text: an entry is served whatever the file's text (key by path only) -> RED on an edit
  --plant-no-universe: the universe digest ignores which files exist -> RED on an added or removed file

R1: the world sizes below are chosen a priori, large enough that every step kind occurs in most worlds.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import random
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import test_index_cache as TIC  # noqa: E402
from adaptive_apex.governance import test_scanners as TSC  # noqa: E402
from adaptive_apex.governance import test_select as TS  # noqa: E402

R24 = {
    "red": ["--plant-stale-text: entries keyed by path only -> RED (an edited file's old edges selected)",
            "--plant-no-universe: the digest ignores which files exist -> RED (an added or removed file's edge kept)"],
    "green": ["built: cached selection == uncached selection (closure and scanners) in every world and step; exit 0"],
    "same_path": "every arm calls test_select.select over test_select.Index and test_scanners.scanners, as the close does",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal"},
}
#: chosen a priori (R1): small enough for seconds per world, large enough for multi-hop closures
N_MODULES = 14
N_TESTS = 8
N_STEPS = 6


def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _module_text(rng: random.Random, i: int, n: int) -> str:
    deps = rng.sample(range(n), k=min(n, rng.randint(0, 3)))
    lines = [f"from adaptive_apex.pkg import m{d}" for d in deps if d != i]
    if rng.random() < 0.15:
        lines += ["from pathlib import Path", "def census(root):", "    return list(Path(root, 'scripts').glob('mc_*.py'))"]
    return "\n".join(lines) + "\n"


def _test_text(rng: random.Random, n: int, tools: list) -> str:
    lines = [f"from adaptive_apex.pkg import m{d}" for d in rng.sample(range(n), k=rng.randint(1, 3))]
    if tools and rng.random() < 0.5:
        lines.append(f"TOOL = 'tools/{rng.choice(tools)}.py'")
    if rng.random() < 0.3:
        lines.append("from adaptive_apex.pkg import m0\ndef test_c():\n    m0.census('.')")
    return "\n".join(lines) + "\n"


def build_world(root: Path, rng: random.Random) -> dict:
    _write(root, "conftest.py", "")
    _write(root, "adaptive_apex/__init__.py", "")
    _write(root, "adaptive_apex/pkg/__init__.py", "")
    for i in range(N_MODULES):
        _write(root, f"adaptive_apex/pkg/m{i}.py", _module_text(rng, i, N_MODULES))
    tools = [f"t{i}" for i in range(3)]
    for t in tools[:2]:
        _write(root, f"tools/{t}.py", "import adaptive_apex.pkg.m1\n")
    _write(root, "scripts/mc_a.py", "")
    for j in range(N_TESTS):
        _write(root, f"tests/test_w{j}.py", _test_text(rng, N_MODULES, tools))
    return {"tools": tools}


def step(root: Path, rng: random.Random, world: dict) -> str:
    kind = rng.choice(["edit", "add", "remove", "none"])
    if kind == "edit":
        i = rng.randrange(N_MODULES)
        _write(root, f"adaptive_apex/pkg/m{i}.py", _module_text(rng, i, N_MODULES))
    elif kind == "add":
        missing = [t for t in world["tools"] if not (root / f"tools/{t}.py").exists()]
        if missing:
            _write(root, f"tools/{missing[0]}.py", "")
        else:
            _write(root, f"adaptive_apex/pkg/m{rng.randrange(N_MODULES)}x.py", "")
    elif kind == "remove":
        present = [t for t in world["tools"] if (root / f"tools/{t}.py").exists()]
        if present:
            (root / f"tools/{rng.choice(present)}.py").unlink()
    return kind


def selection(root: Path, changed: list, directory) -> dict:
    cache = TIC.Cache(root, directory, use_default=False)
    idx = TS.Index(root, scanned=TS.scan(root, cache=cache))
    sel = TS.select(changed, index=idx)
    sc = TSC.scanners(changed, root, cache=TIC.Cache(root, directory, use_default=False))
    return {"tests": sel["tests"], "why": sel["why"], "scanners": sc}


def run(seed: int, worlds: int, plant: str = "") -> dict:
    rng = random.Random(seed)
    bad, steps, kinds = [], 0, {}
    real_sha, real_universe = TIC.text_sha, TIC.universe
    if plant == "stale-text":
        TIC.text_sha = lambda text: "same"
    elif plant == "no-universe":
        TIC.universe = lambda root: ([], [])
    try:
        for w in range(worlds):
            tmp = Path(tempfile.mkdtemp(prefix="mc754_"))
            try:
                root, cdir = tmp / "repo", tmp / "cache"
                world = build_world(root, rng)
                selection(root, ["adaptive_apex/pkg/m0.py"], cdir)          # warm the cache on the first tree
                for _ in range(N_STEPS):
                    kind = step(root, rng, world)
                    kinds[kind] = kinds.get(kind, 0) + 1
                    pool = [p.relative_to(root).as_posix() for p in root.rglob("*.py")] + ["scripts/mc_new.py"]
                    changed = sorted(rng.sample(pool, k=min(len(pool), rng.randint(1, 3))))
                    cold = selection(root, changed, None)
                    warm1 = selection(root, changed, cdir)
                    warm2 = selection(root, changed, cdir)
                    steps += 1
                    if not (cold == warm1 == warm2):
                        bad.append({"world": w, "kind": kind, "changed": changed})
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    finally:
        TIC.text_sha, TIC.universe = real_sha, real_universe
    return {"worlds": worlds, "steps": steps, "kinds": kinds, "mismatches": len(bad), "first": bad[:3],
            "verdict": "GREEN" if not bad else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--fresh", action="store_true", help="seed with the run day's ordinal")
    ap.add_argument("--worlds", type=int, default=40)
    ap.add_argument("--plant-stale-text", action="store_true")
    ap.add_argument("--plant-no-universe", action="store_true")
    a = ap.parse_args(argv)
    seed = _dt.date.today().toordinal() if a.fresh else a.seed
    plant = "stale-text" if a.plant_stale_text else ("no-universe" if a.plant_no_universe else "")
    res = run(seed, a.worlds, plant)
    print(json.dumps({"R24": R24, "seed": seed, "plant": plant or None, **res}, indent=1, sort_keys=True))
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
