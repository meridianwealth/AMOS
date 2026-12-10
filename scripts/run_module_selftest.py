"""C2 (charter build order, 2026-09-19; B-050): self-test ONE module, on
demand — pytest over the test files that IMPORT it.

The component lab's "Check" signed a receipt for "a sandbox check, fresh
seed 4471" that never ran. This is the runner that button's envelope
reaches through the executor (CMD-008). It finds every file under tests/
with a real import line naming the module (the C9 test-import rule: a
mention in a comment is not coverage), runs pytest on those files, and
writes a summary file (the executor's witness). A module no test imports
is reported UNTESTED — never passed. No seed is drawn: pytest here is
deterministic per the suite's own rules, and the summary says so.

Usage: python scripts/run_module_selftest.py --module health/watcher.py
       --run-on D [--root .] [--out-dir data/runs/selftests] [--timeout 600]

Exit 0 when the self-test RAN (its verdict is in the file); non-zero only
when it could not run (module absent or outside adaptive_apex/).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIRNAME = os.path.join("data", "runs", "selftests")
_SUMMARY_RE = re.compile(r"(\d+) passed|(\d+) failed|(\d+) error")


def tests_importing(root: str, module_rel: str) -> list:
    """Test files with an import LINE naming the module (dotted)."""
    dotted = "adaptive_apex." + module_rel[:-3].replace("/", ".")
    tdir = os.path.join(root, "tests")
    out = []
    try:
        names = sorted(os.listdir(tdir))
    except OSError:
        return out
    for fn in names:
        if not fn.endswith(".py"):
            continue
        try:
            with open(os.path.join(tdir, fn), encoding="utf-8",
                      errors="replace") as fh:
                for line in fh:
                    t = line.strip()
                    if not (t.startswith("import ") or t.startswith("from ")):
                        continue
                    if dotted in t or (t.startswith("from " + dotted.rsplit(".", 1)[0] + " import")
                                       and dotted.rsplit(".", 1)[1] in t):
                        out.append("tests/" + fn)
                        break
        except OSError:
            continue
    return out


def tests_reaching(root: str, module_rel: str) -> list:
    """F139 / CL-554: every test whose import closure holds the module, the same
    selector the close reads, plus the import-line scan it grew from. A test that
    reaches the module through a second import used to read as untested."""
    out = set(tests_importing(root, module_rel))
    # F200 / CL-1396: sys.path is put back exactly as found. The insert below
    # was never taken out, so an in-process caller (a test under xdist) kept
    # `root` first for the rest of its life, and a child spawned with that
    # sys.path resolved `adaptive_apex` from whatever tree `root` was.
    saved = list(sys.path)
    try:
        from pathlib import Path
        sys.path.insert(0, root)
        from adaptive_apex.governance import test_select as TS
        out |= set(TS.select(["adaptive_apex/" + module_rel], Path(root))["tests"])
    except Exception as exc:                            # noqa: BLE001
        print(f"closure not read ({type(exc).__name__}: {exc}); the import-line scan stands", flush=True)
    finally:
        sys.path[:] = saved
    return sorted(out)


def slug(module_rel: str) -> str:
    return module_rel.replace("/", "_")[:-3] if module_rel.endswith(".py") \
        else module_rel.replace("/", "_")


def selftest(module_rel: str, run_on: str, *, root: str, out_dir: str,
             timeout_s: int, python: str = sys.executable) -> dict:
    module_rel = module_rel.replace("\\", "/")
    if module_rel.startswith("adaptive_apex/"):
        module_rel = module_rel[len("adaptive_apex/"):]
    full = os.path.join(root, "adaptive_apex", module_rel)
    if ".." in module_rel or not module_rel.endswith(".py") or not os.path.isfile(full):
        raise SystemExit(f"module absent under adaptive_apex/: {module_rel}")
    tests = tests_reaching(root, module_rel)
    summary = {"module": "adaptive_apex/" + module_rel, "run_on": run_on,
               "tests": tests, "seed": None,
               "seed_note": "no seed is drawn — pytest runs the suite's own "
                            "deterministic tests"}
    if not tests:
        summary.update({"verdict": "untested", "rc": None, "passed": 0,
                        "failed": 0, "errors": 0,
                        "detail": "no test file imports this module — "
                                  "untested, which is not a pass"})
    else:
        argv = [python, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
        if len(tests) > 1:
            argv += ["-n", "8", "--dist", "worksteal"]          # CL-554, as the close's run
        argv += tests
        started = time.time()
        try:
            r = subprocess.run(argv, cwd=root, capture_output=True, text=True,
                               timeout=timeout_s, encoding="utf-8", errors="replace")
            rc, out = r.returncode, (r.stdout or "") + (r.stderr or "")
            timed_out = False
        except subprocess.TimeoutExpired as ex:
            rc, out, timed_out = None, str(ex.stdout or ""), True
        passed = failed = errors = 0
        for m in _SUMMARY_RE.finditer(out[-2000:]):
            if m.group(1):
                passed = int(m.group(1))
            if m.group(2):
                failed = int(m.group(2))
            if m.group(3):
                errors = int(m.group(3))
        verdict = ("timed out" if timed_out else
                   "passed" if rc == 0 else "failed")
        summary.update({"verdict": verdict, "rc": rc, "passed": passed,
                        "failed": failed, "errors": errors,
                        "dur_s": round(time.time() - started, 2),
                        "tail": out[-600:],
                        "detail": (f"{len(tests)} test file(s) reaching the module: "
                                   f"{passed} passed, {failed} failed, {errors} errors"
                                   + (" — TIMED OUT" if timed_out else ""))})
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{slug(module_rel)}_{run_on}.json")
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(path, json.dumps(summary, indent=1, sort_keys=True), encoding="utf-8")
    summary["path"] = path
    return summary


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", required=True)
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--root", default=REPO)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)
    out_dir = a.out_dir or os.path.join(a.root, OUT_DIRNAME)
    s = selftest(a.module, a.run_on, root=a.root, out_dir=out_dir,
                 timeout_s=a.timeout)
    print(f"{s['module']}: {s['verdict']} — {s['detail']} -> {s['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
