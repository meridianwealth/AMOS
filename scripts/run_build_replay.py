"""RP-BUILD-1, the builder's replay (F149 / CL-616; the builder RULED "yes", dated note under addendum 1174).

A case is a real fixed fault from the SZZ-admitted set whose fix commit carries its own tests. The builder model is
given the tree as it stood BEFORE the fix (exported, the ledger, research/, artifacts/ and every Markdown file
stripped, no .git history), plus the fault row's redacted symptom, and must fix it. It runs at Windows LOW integrity
in that export (`adaptive_apex/governance/low_integrity.py`; the seal is scripts/mc_build_sandbox.py).

    --draw   pick and VALIDATE the cases, no model: a case is valid only when the fix's own test files FAIL on the
             tree before the fix and PASS on the tree after it (FAIL_TO_PASS exists). Writes the cases file.
    --live   run the builder on the first N valid cases and grade each (FAIL_TO_PASS with the hidden fix tests put
             back, PASS_TO_PASS on the case's other selected tests, and a new test of its own).

Spend is Hussain's: a 5-case pilot on Opus, approved at about USD 15 to 50, stopping before USD 50.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance.git_env import scrubbed          # noqa: E402
from adaptive_apex.governance import pytest_launch as PL       # noqa: E402

OUT_DIR = REPO / "artifacts" / "cl616_build_replay"
CASES_FILE = OUT_DIR / "RP-BUILD-1_cases.json"
SEED = 6164                 # a priori: the row number, then the replay's order
POOL_SRC = REPO / "artifacts" / "cl616_robust_szz" / "reviewer_cases_v2_2026-11-12.json"
STRIP_DIRS = ("research/", "artifacts/", ".claude/")
STRIP_FILES = ("MILESTONE_LEDGER.md", "STRATEGY_HISTORY.md")


def _git(args, cwd=REPO):
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=scrubbed())
    return r.returncode, r.stdout


def export(commit: str, dest: Path) -> Path:
    """The tree at `commit` with the record files stripped, but tests/ KEPT (a builder runs tests)."""
    tar = str(dest) + ".tar"
    subprocess.run(["git", "archive", "--format=tar", f"--output={tar}", commit], cwd=str(REPO), check=True,
                   env=scrubbed())
    import tarfile
    with tarfile.open(tar) as tf:
        tf.extractall(dest)
    os.remove(tar)
    for root, _dirs, files in os.walk(dest):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), dest).replace("\\", "/")
            if rel.endswith(".md") or rel in STRIP_FILES or any(rel.startswith(d) for d in STRIP_DIRS):
                os.remove(os.path.join(root, f))
    return dest


def fix_tests(fix: str) -> list:
    rc, out = _git(["show", "--name-only", "--format=", fix])
    return [f for f in out.split() if f.startswith("tests/") and f.endswith(".py")]


def run_tests(tree: Path, files) -> dict:
    present = [f for f in files if (tree / f).exists()]
    if not present:
        return {"rc": None, "tail": "no test file present"}
    with PL.by_file(present) as sel:           # F241 / CL-899: by file, any selection size
        r = subprocess.run([sys.executable, "-m", "pytest", *sel, "-q", "-p", "no:cacheprovider", "-x",
                            "--basetemp", str(tree / ".pt")], cwd=str(tree), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=900,
                           env=dict(scrubbed(), AMOS_NO_LIVE_CLAUDE="1"))
    return {"rc": r.returncode, "tail": (r.stdout or r.stderr).strip().splitlines()[-1:] or [""]}


def validate(fix: str) -> dict:
    """FAIL at the parent with the fix's tests put in, PASS at the fix commit."""
    tests = fix_tests(fix)
    if not tests:
        return {"fix": fix, "valid": False, "why": "the fix carries no test file"}
    work = Path(tempfile.mkdtemp(prefix="rpb_"))
    try:
        before = export(fix + "^", work / "before")
        for t in tests:
            rc, body = _git(["show", f"{fix}:{t}"])
            if rc == 0:
                (before / t).parent.mkdir(parents=True, exist_ok=True)
                (before / t).write_text(body, encoding="utf-8")
        b = run_tests(before, tests)
        after = export(fix, work / "after")
        a = run_tests(after, tests)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    valid = b["rc"] not in (0, None) and a["rc"] == 0
    return {"fix": fix, "tests": tests, "before": b, "after": a, "valid": valid,
            "why": "" if valid else ("the fix's tests do not fail before it" if b["rc"] == 0 else
                                     "the fix's tests do not pass after it" if a["rc"] != 0 else "no tests ran")}


def draw(n_valid: int = 8) -> dict:
    rec = json.loads(POOL_SRC.read_text(encoding="utf-8"))
    real = {x["cl"]: x for x in rec["real"]}
    pool = {}
    for cl, v in sorted(rec["cases"].items()):
        if v["state"] == "ADMITTED":
            pool.setdefault(real[cl]["fix_commit"], []).append(cl)
    order = sorted(pool)
    random.Random(SEED).shuffle(order)
    checked, valid = [], []
    for fix in order:
        if len(valid) >= n_valid:
            break
        v = validate(fix)
        v["cls"] = pool[fix]
        checked.append(v)
        print(f"{fix[:10]} {pool[fix]} valid={v['valid']} {v['why']}")
        if v["valid"]:
            valid.append(v)
    return {"replay_id": "RP-BUILD-1", "seed": SEED, "source": str(POOL_SRC.relative_to(REPO)).replace("\\", "/"),
            "checked": checked, "cases": valid}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draw", action="store_true")
    a = ap.parse_args(argv)
    if a.draw:
        rec = draw()
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", CASES_FILE)
        print(f"{len(rec['cases'])} valid of {len(rec['checked'])} checked")
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":                                      # pragma: no cover
    raise SystemExit(main())
