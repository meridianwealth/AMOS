r"""CL-462 gate - where can a vanishing directory still kill the F100 gate's pytest collection, and
where can it not? Research note `research/R-CL462-collection-boundary.md` (section 6 pre-registers
G1 to G5).

    py -3.14 scripts/mc_cl462_collection_boundary.py               # 40 worlds, seed 462
    py -3.14 scripts/mc_cl462_collection_boundary.py --seed 7 --worlds 60

WORLDS. Each world is a private layout X/{repo/{conftest.py, tests/test_reader.py},
mc_f100_probes_t/probes/test_f100_probe_routed.py}, with k decoy directories (k drawn 1..12) at ONE
level of the collection walk, drawn from: `parent` (beside the repository: system temp in a release
export, the worktrees' folder in the live tree), `probe_folder` (the gate's own probe folder),
`repo_top` (the repository's top level) and `tests` (the tests folder), plus `none` (no decoy, the
control). One decoy, drawn, is removed MID-COLLECTION by a plugin, at the moment pytest collects a
trigger directory sorted before it - after the listing, before the prune's lstat, which is CL-462's
race made deterministic. Each world runs twice: the harness's pre-CL-462 argv (`old`, no confcutdir)
and the gate's `_pytest_cmd` (`new`).

  G1  new survives every `parent` world                    (the fix)
  G2  old dies in every `parent` world                     (PLANT: the fault, seen to fire)
  G3  outside `parent`, new and old agree world by world   (the pin makes no level worse)
  G4  in every `none` world both pass with identical junit keys (the keys the gate parses)
  G5  every death reads VoidRun through the gate's own `_read_junit` (never judged)

Writes only under a tempfile root it removes.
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

REPO = Path(__file__).resolve().parents[1]
GATE = REPO / "scripts" / "mc_f100_vault_readers.py"
LEVELS = ("parent", "probe_folder", "repo_top", "tests", "none")

R24 = {
    "red": ["G2 the pre-CL-462 argv dies at collection in every world where a sibling of the "
            "repository vanishes mid-collection"],
    "green": ["G1 the gate's pinned argv survives every such world",
              "G3 elsewhere the two argvs agree world by world; G4 the junit keys are unchanged; "
              "G5 every death reads VoidRun"],
    "same_path": "both arms run the same layout, the same files, the same vanishing decoy; only "
                 "--confcutdir differs",
    "seeds": {"fixed": [462], "fresh": "--seed N draws a fresh set of worlds"},
}

PLUGIN = (
    "import os, shutil\n"
    "def pytest_collect_directory(path, parent):\n"
    "    if path.name == 'a_trig':\n"
    "        v = os.environ.get('CL462_VICTIM')\n"
    "        if v:\n"
    "            shutil.rmtree(v, ignore_errors=True)\n"
)


def _gate():
    spec = importlib.util.spec_from_file_location("mc_f100_vault_readers_cl462", GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _world(root: Path, level: str, k: int, rng: random.Random) -> dict:
    x = root / "X"
    repo = x / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "conftest.py").write_text("import os\nos.environ['CL462_CONFTEST'] = '1'\n")
    (repo / "tests" / "test_reader.py").write_text(
        "import os\ndef test_reads():\n    assert os.environ.get('CL462_CONFTEST') == '1'\n")
    probe_folder = x / "mc_f100_probes_t"
    (probe_folder / "probes").mkdir(parents=True)
    (probe_folder / "probes" / "test_f100_probe_routed.py").write_text("def test_routed():\n    pass\n")
    where = {"parent": x, "probe_folder": probe_folder, "repo_top": repo, "tests": repo / "tests"}.get(level)
    victim = None
    if where is not None:
        (where / "a_trig").mkdir()
        decoys = [where / f"b_v{i:02d}" for i in range(k)]
        for d in decoys:
            d.mkdir()
        victim = rng.choice(decoys)
    return {"repo": repo, "x": x, "victim": victim,
            "files": ["tests/test_reader.py", str(probe_folder / "probes" / "test_f100_probe_routed.py")]}


def _arm(G, w: dict, arm: str, root: Path, plug: Path) -> dict:
    out = root / f"{arm}.xml"
    cmd = G._pytest_cmd(w["files"], repo=w["repo"], basetemp=root / f"bt_{arm}", junit=out)
    if arm == "old":
        i = cmd.index("--confcutdir")
        del cmd[i:i + 2]
    env = dict(os.environ, PYTHONPATH=str(plug))
    env.pop("PYTEST_ADDOPTS", None)
    env["CL462_VICTIM"] = str(w["victim"]) if w["victim"] else ""
    r = subprocess.run(cmd + ["-p", "cl462_vanish"], cwd=str(w["repo"]), env=env, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    try:
        keys, void = G._read_junit(out), None
    except G.VoidRun as exc:
        keys, void = None, str(exc)[:160]
    return {"rc": r.returncode, "survived": r.returncode == 0, "void": void,
            "keys": sorted(keys) if keys else None}


def _restore(w: dict) -> None:
    if w["victim"] is not None:
        w["victim"].mkdir(exist_ok=True)


def run(worlds: int, seed: int) -> dict:
    G = _gate()
    rng = random.Random(seed)
    tmp = Path(tempfile.mkdtemp(prefix="mc_cl462_"))
    rows = []
    try:
        plug = tmp / "plug"
        plug.mkdir()
        (plug / "cl462_vanish.py").write_text(PLUGIN)
        # every level drawn at least once, the rest at random
        levels = list(LEVELS) + [rng.choice(LEVELS) for _ in range(max(0, worlds - len(LEVELS)))]
        for n, level in enumerate(levels):
            wroot = tmp / f"w{n:03d}"
            w = _world(wroot, level, rng.randint(1, 12), rng)
            row = {"world": n, "level": level}
            for arm in ("old", "new"):
                row[arm] = _arm(G, w, arm, wroot, plug)
                _restore(w)
            rows.append(row)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    by = lambda lv: [r for r in rows if r["level"] == lv]      # noqa: E731
    outside = [r for r in rows if r["level"] not in ("parent", "none")]
    deaths = [r[a] for r in rows for a in ("old", "new") if not r[a]["survived"]]
    inv = {
        "G1": all(r["new"]["survived"] for r in by("parent")),
        "G2": all(not r["old"]["survived"] for r in by("parent")),
        "G3": all(r["new"]["survived"] == r["old"]["survived"] for r in outside),
        "G4": all(r["old"]["survived"] and r["new"]["survived"] and r["old"]["keys"] == r["new"]["keys"]
                  for r in by("none")),
        "G5": all(d["void"] for d in deaths),
    }
    tally = {lv: {"worlds": len(by(lv)), "old_died": sum(not r["old"]["survived"] for r in by(lv)),
                  "new_died": sum(not r["new"]["survived"] for r in by(lv))} for lv in LEVELS}
    ok = all(inv.values())
    return {"seed": seed, "worlds": len(rows), "invariants": inv, "by_level": tally,
            "verdict": ("GREEN" if ok else "RED") + f" ({sum(inv.values())} of {len(inv)}; G2 is the plant)"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--worlds", type=int, default=40)
    ap.add_argument("--seed", type=int, default=462)
    a = ap.parse_args(argv)
    res = run(a.worlds, a.seed)
    print(json.dumps(res, indent=1, sort_keys=True))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
