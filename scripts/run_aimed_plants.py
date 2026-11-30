"""CL-812 (F20): run the AIMED plants (`adaptive_apex/health/aimed_plants.py`) through the REAL nightly on an
estate copy, beside one unplanted CONTROL copy (the healthy twin), and score each family by the counts
pre-registered at ba1ecb9f (research/R-CL812-aimed-plants.md, section "Pre-registration"):
target flipped >= 1, other family ids flipped == 0, family ids alarming on the control == 0.

    py -3.14 scripts/run_aimed_plants.py --seeds 20261119,20261120 --prereg SHA [--families F,..]
                                          [--live PATH] [--run-on DATE] [--no-record] [--keep]

The copy is made from `--live` (default: this tree), read only (`benchmark.make_estate_copy`); its `data/`
comes from `benchmark.stores_root(--live)`, the live tree when run from a worktree (F20 / CL-993); each copy
gets its own git history (`git_env.private_clone`, CL-358). One row per (family, seed) is appended to
`artifacts/aimed_plants/history.jsonl` of THIS tree through `locked_append.append_line`, which
`question_proof` reads. `--run-on` is a parameter, never the clock inside the scoring (S8); its default
is today's UTC date, read once here at the edge.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env                  # noqa: E402
from adaptive_apex.governance.locked_append import append_line  # noqa: E402
from adaptive_apex.health import aimed_plants as ap            # noqa: E402
from adaptive_apex.health import benchmark as bm               # noqa: E402

NIGHTLY = os.path.join("scripts", "run_health_checker.py")
NIGHTLY_SEED = "7"            # the benchmark's own nightly seed (scripts/run_health_benchmark.py)
HISTORY = os.path.join(REPO, "artifacts", "aimed_plants", "history.jsonl")


def _remove(path: str) -> None:
    def retry(func, target, _exc):
        try:
            os.chmod(target, 0o700)
            func(target)
        except OSError:
            pass
    shutil.rmtree(path, onerror=retry)


def run_one(base: str, source: str, scratch: str, label: str, run_on: str, family=None, seed=None,
            keep=False) -> dict:
    work = os.path.join(scratch, label)
    bm.clone(base, work)
    git_env.private_clone(source, work)
    out = {"label": label, "family": family, "seed": seed}
    try:
        if family is not None:
            try:
                out["plant"] = ap.aim(family, work, seed, run_on)
            except ap.AimUnavailable as e:
                out["void"] = str(e)
                return out
        before = bm.store_lengths(work)
        t0 = time.time()
        env = git_env.scrubbed(GIT_OPTIONAL_LOCKS="0", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, NIGHTLY, "--run-on", run_on, "--seed", NIGHTLY_SEED], cwd=work,
                           env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        out.update(seconds=round(time.time() - t0, 1), rc=r.returncode, stderr_tail=r.stderr[-400:])
        out["obs"] = bm.observe(work, before)
        return out
    finally:
        if not keep:
            _remove(work)


def main(argv=None) -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--seeds", required=True)
    a.add_argument("--families", default=",".join(sorted(ap.AIMED)))
    a.add_argument("--live", default=REPO)
    a.add_argument("--run-on", default=_dt.datetime.now(_dt.timezone.utc).date().isoformat())
    a.add_argument("--no-record", action="store_true")
    a.add_argument("--keep", action="store_true")
    # CL-896: the pre-registration a run is scored under is SAID, never assumed. The first two runs' rows
    # read "ba1ecb9f" from a literal here, so run 2's rows named run 1's registration (results 649125e8).
    a.add_argument("--prereg", required=True, help="the commit of the pre-registration this run is scored under")
    args = a.parse_args(argv)
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    fams = [f for f in args.families.split(",") if f.strip()]
    scratch = tempfile.mkdtemp(prefix="aimed_")
    base = os.path.join(scratch, "base")
    rows = []
    try:
        t0 = time.time()
        bm.make_estate_copy(args.live, base)
        print(f"estate copied from {args.live} in {time.time() - t0:.0f}s", flush=True)
        ctl = run_one(base, args.live, scratch, "ctl", args.run_on, keep=args.keep)
        if ctl.get("rc") != 0:
            print("the nightly did not run cleanly in the unplanted copy; nothing scored\n" + ctl.get("stderr_tail", ""))
            return 3
        print(f"control: {ctl['seconds']}s, {len(ctl['obs'].receipts)} receipts", flush=True)
        for fam in fams:
            for seed in seeds:
                res = run_one(base, args.live, scratch, f"{fam.replace('.', '_')}_s{seed}", args.run_on, fam,
                              seed, keep=args.keep)
                row = {"run_on": args.run_on, "family": fam, "seed": seed, "prereg": args.prereg}
                if "void" in res:
                    row.update(verdict="VOID", reason=res["void"])
                elif res.get("rc") != 0:
                    row.update(verdict="ERROR", reason=res.get("stderr_tail", ""))
                else:
                    row.update(ap.score(fam, res["plant"].target, res["obs"], ctl["obs"]),
                               planted=res["plant"].target, files=list(res["plant"].files))
                rows.append(row)
                print(json.dumps(row, default=str), flush=True)
    finally:
        if not args.keep:
            _remove(scratch)
    if not args.no_record:
        os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
        for row in rows:
            append_line(HISTORY, json.dumps(row, sort_keys=True, default=str))
        print(f"recorded {len(rows)} row(s): {os.path.relpath(HISTORY, REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
