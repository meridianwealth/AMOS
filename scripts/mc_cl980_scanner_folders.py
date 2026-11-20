r"""Simulation leg for F74 / CL-980 (research/R-CL980-scanner-package-folders.md, pre-registered there):
does the close's folder-scanner selection reach a test that globs a PACKAGE subfolder built at run time?

    py -3.14 scripts/mc_cl980_scanner_folders.py                 # fixed seeds, no plant
    py -3.14 scripts/mc_cl980_scanner_folders.py --fresh         # adds a seed drawn from the OS, printed
    py -3.14 scripts/mc_cl980_scanner_folders.py --plant-old-rule
    py -3.14 scripts/mc_cl980_scanner_folders.py --plant-any-string

S1  every historical arrival in decline_staleness.WATCHED selects tests/test_decline_staleness.py under the rule
    (and none under the old rule, read with PACKAGE_FOLDER_RULE = False, the rule's own one-word revert).
S2  no test the old rule selects for a probe in any package folder is lost.
S3  the rule adds at most 20 test files across the package-folder probes (a priori: twice the 10 measured).
S4  in WORLDS seeded synthetic packages, a test that uses a `PACKAGE / sub` scanner over a constant naming k of
    the subfolders is selected for a new file in exactly those k folders and in no other folder, decoys included
    (precision and recall 1.0).
Exit 0 when every S holds; 1 otherwise. A plant must turn at least one S red, or the run says NOT CAUGHT.
"""
from __future__ import annotations

import argparse
import random
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import test_scanners as TSC  # noqa: E402

R24 = {
    "red": [
        "--plant-old-rule: PACKAGE_FOLDER_RULE = False under the rule's name; S1 and S4 must fail",
        "--plant-any-string: every identifier string of the scanning function reads as a package folder; "
        "S4's precision must fail on the decoy folders",
    ],
    "green": ["no plant: S1 to S4 hold on every seed"],
    "same_path": "the same historical arrivals, the same package-folder probes and the same seeded synthetic "
                 "worlds, read by the same test_scanners.scanners; a plant changes only the folder rule",
    "seeds": {"fixed": [980, 20261120], "fresh": "--fresh (drawn from the operating system, printed)"},
}

WORLDS = 200                  # chosen a priori: enough synthetic packages that a 1-in-100 miss shows per seed
S3_CEILING = 20               # chosen a priori (pre-registration): twice the 10 tests measured on e058dd8a
TRIPWIRE = "tests/test_decline_staleness.py"


class NoCache:
    def get(self, *a):
        return None

    def put(self, *a):
        pass

    def save(self):
        pass


class _AnyString(frozenset):
    """--plant-any-string: every identifier-like string counts as a package folder."""

    def __contains__(self, s):
        return isinstance(s, str) and s.isidentifier()

    def __bool__(self):
        return True


def _rule(old: bool, any_string: bool):
    TSC.PACKAGE_FOLDER_RULE = not old
    if any_string:
        TSC.package_folders = lambda root: _AnyString()


def arrivals() -> list:
    from adaptive_apex.scenarios import decline_staleness as DS
    out = subprocess.run(["git", "log", "--diff-filter=A", "--name-only", "--format=", "--"]
                         + [f"adaptive_apex/{w}" for w in DS.WATCHED],
                         cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    return sorted({p for p in out if p.endswith(".py") and not p.endswith("__init__.py")
                   and p.count("/") == 2})


def probes() -> list:
    pkg = REPO / TSC.PACKAGE
    return sorted(f"{TSC.PACKAGE}/{d.name}/zz_cl980_probe.py" for d in pkg.iterdir()
                  if d.is_dir() and d.name != "__pycache__")


SCANNER = '''
import pathlib

PACKAGE = pathlib.Path(__file__).resolve().parent.parent
WATCHED = {watched!r}
DECOY = {decoy!r}


def surface():
    out = []
    label = DECOY                      # a string in the SAME function as the glob that names no folder
    for sub in WATCHED:
        directory = PACKAGE / sub
        out += [p.name for p in directory.glob("*.py")]
    return out if label else out


def check():
    return surface()
'''


def world(rng: random.Random, root: Path):
    n = rng.randint(3, 8)
    subs = [f"s{i}_{rng.randrange(10**6)}" for i in range(n)]
    k = rng.randint(1, n - 1)
    watched = tuple(rng.sample(subs, k))
    decoy = f"decoy_{rng.randrange(10**6)}"
    for d in ["scanpkg", "tests"] + subs:
        (root / "adaptive_apex" / d if d != "tests" else root / "tests").mkdir(parents=True, exist_ok=True)
    (root / "adaptive_apex" / "__init__.py").write_text("", encoding="utf-8")
    (root / "adaptive_apex" / "scanpkg" / "__init__.py").write_text("", encoding="utf-8")
    for s in subs:
        (root / "adaptive_apex" / s / "existing.py").write_text("X = 1\n", encoding="utf-8")
    (root / "adaptive_apex" / "scanpkg" / "scan.py").write_text(
        SCANNER.format(watched=watched, decoy=decoy), encoding="utf-8")
    (root / "tests" / "test_scan.py").write_text(
        "from adaptive_apex.scanpkg import scan\n\ndef test_scan():\n    assert scan.check() is not None\n",
        encoding="utf-8")
    changed = [f"adaptive_apex/{s}/new_mod.py" for s in subs] + [f"adaptive_apex/{decoy}/new_mod.py"]
    want = {f"adaptive_apex/{s}/new_mod.py" for s in watched}
    return changed, want


def s4(seed: int) -> dict:
    rng = random.Random(seed)
    tp = fp = fn = 0
    for _ in range(WORLDS):
        with tempfile.TemporaryDirectory() as td:
            changed, want = world(rng, Path(td))
            got = set(TSC.scanners(changed, td, cache=NoCache()).get("tests/test_scan.py", []))
            tp += len(got & want)
            fp += len(got - want)
            fn += len(want - got)
    return {"seed": seed, "tp": tp, "fp": fp, "fn": fn, "ok": fp == 0 and fn == 0 and tp > 0}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--seed", type=int, action="append", default=[])
    ap.add_argument("--plant-old-rule", action="store_true")
    ap.add_argument("--plant-any-string", action="store_true")
    a = ap.parse_args()
    planted = a.plant_old_rule or a.plant_any_string
    seeds = list(R24["seeds"]["fixed"]) + a.seed
    if a.fresh:
        fresh = random.SystemRandom().randrange(2**31)
        print(f"fresh seed: {fresh}")
        seeds.append(fresh)

    arr, prb = arrivals(), probes()
    _rule(old=True, any_string=False)
    old_arr = TSC.scanners(arr, REPO, cache=NoCache()).get(TRIPWIRE, [])
    old_prb = TSC.scanners(prb, REPO, cache=NoCache())
    _rule(old=a.plant_old_rule, any_string=a.plant_any_string)
    new_arr = TSC.scanners(arr, REPO, cache=NoCache()).get(TRIPWIRE, [])
    new_prb = TSC.scanners(prb, REPO, cache=NoCache())

    r = {}
    r["S1"] = (len(old_arr) == 0 and sorted(new_arr) == arr,
               f"{len(arr)} arrivals; old rule selects the tripwire for {len(old_arr)}, the rule for {len(new_arr)}")
    lost = {t: sorted(set(v) - set(new_prb.get(t, []))) for t, v in old_prb.items()
            if set(v) - set(new_prb.get(t, []))}
    r["S2"] = (not lost, f"tests lost: {lost or 'none'}")
    added = sorted(t for t in new_prb if set(new_prb[t]) - set(old_prb.get(t, [])))
    r["S3"] = (len(added) <= S3_CEILING, f"{len(added)} test files added across {len(prb)} probes "
                                          f"(ceiling {S3_CEILING}): {', '.join(added)}")
    worlds = [s4(s) for s in seeds]
    r["S4"] = (all(w["ok"] for w in worlds), "; ".join(f"seed {w['seed']}: tp {w['tp']} fp {w['fp']} fn {w['fn']}"
                                                      for w in worlds))
    for k, (ok, why) in r.items():
        print(f"{k} {'MET' if ok else 'FAILED'}: {why}")
    green = all(ok for ok, _ in r.values())
    if planted:
        print("plant CAUGHT" if not green else "plant NOT CAUGHT")
        return 0 if not green else 1
    print("GREEN" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
