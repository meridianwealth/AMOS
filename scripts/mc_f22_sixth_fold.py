r"""F22 `HARNESS-HYGIENE`, the four rows of 2026-11-11 — CL-546, CL-644,
CL-659, CL-661 (research/R-F22-sixth-fold.md).

    py -3.14 scripts/mc_f22_sixth_fold.py [--seed N] [--worlds N] [--record]

Each arm draws seeded worlds and runs each world twice: through the FOLD's
code (this tree) and through the PRE-FOLD code (the same file read from
commit cfd9aad6 with `git show` and executed as a module). The fold must be
GREEN on every world; the pre-fold code must be RED on the worlds that plant
the row's fault and GREEN on its healthy twins (the twin is the same path,
healthy).

  A546  the tier line over a drawn estate: the paper registry present (n
        lines, n >= 0), empty, or absent; the T2 status present, absent, or
        malformed. Oracle: every figure is its record's count, or ABSENT
        naming the record; an absent record never reads as 0.
  A644  freshness over a drawn private repository (files, commits, a
        locator), healthy or with ONE git fault injected at a drawn call (a
        process that cannot start, a timeout, a git error with its own
        words), or with an inherited GIT_DIR naming a decoy repository.
        Oracle: healthy and decoy worlds read the TRUE verdict (computed with
        the scrubbed git the tests use); a fault world reads UNMEASURED and
        its reason carries the injected cause's own words.
  A659  the store freeze over a drawn store (5 to 40 MB, LF or CRLF), drawn
        openers (1 to 4, text or binary, each reading one line or 4 KiB),
        and a write that grows the store inside the freeze. Oracle: every
        read inside the freeze equals the store's first state as an UNFROZEN
        read would return it; the freeze's Python peak stays under FOUR
        COPY CHUNKS whatever the store's size; nothing is left of the
        snapshot after.
        ~~the freeze's Python peak stays under one eighth of the store~~
        (amended 2026-11-11 after the first recorded run, the research
        note's section 6: the fold's peak is a CONSTANT, about 2.4 MB, so an
        eighth of a 5 to 19 MB store was below it on 13 of 30 worlds while
        the pre-fold peak was 1 to 6 times the store on all 30. The criterion
        was the wrong shape, a fraction of the store where the mechanism's
        claim is independence from it; no world's reading changed.)
  A661  the pre-sample re-judge driver over a drawn run: no target, a
        refused target, or a target whose decision RAISES mid-run. Oracle:
        the temp folder holds nothing of the run after it, and the loop
        module's bindings are the ones it had before, however the run ended.

INVARIANTS, fixed 2026-11-11 before the gate's first run:
  I1  the fold is GREEN on every world of every arm (0 failing worlds)
  I2  the pre-fold A546 is RED on every world with an absent record and
      GREEN on every world without one
  I3  the pre-fold A644 is RED on every fault world and every decoy world,
      GREEN on every healthy world
  I4  the pre-fold A659 is RED on every world (its footprint is the store
      whole, per open) and its first-state reads agree with the fold's on
      every LF world (the fold changes footprint, not what an LF store reads)
  I5  the pre-fold A661 is RED on every world (its scratch stays)
  I6  the fold's verdicts are identical on a second run of the same seeds

Determinism: worlds are drawn from `random.Random(seed)`; nothing reads the
clock. Git object ids differ per run, so the oracles compare verdicts, never
ids. Writes: only under this run's own temp folder, which it removes.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile
import tracemalloc
import types

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.governance import git_env  # noqa: E402

PRE = "cfd9aad6"
#: the paper registry's path under a planted estate, named once so the census
#: declaration in gate_report names no store path (CL-395's void census reads one)
REGISTRY_REL = "data/tester/registry.jsonl"
FIXED_SEEDS = [546, 644, 659, 661]
R24 = {
    "red": [
        "A546 pre-fold: an absent paper registry or T2 status reads as the count 0",
        "A644 pre-fold: an injected git fault reads UNMEASURED with no cause, and an inherited GIT_DIR names a decoy repository's HEAD",
        "A659 pre-fold: the freeze holds each store whole, plus a decoded copy per text open",
        "A661 pre-fold: the driver leaves its loop scratch in the temp folder",
    ],
    "green": [
        "A546 twin: present records, the empty registry a true 0",
        "A644 twin: healthy repositories read their true verdict",
        "A659 twin: LF stores read their first state through the freeze",
        "A661 fold: no scratch left and the module restored, the run raising or not",
    ],
    "same_path": "each world runs the same module function twice, once from this tree and once "
                 "from commit cfd9aad6's copy of the same file; the plant worlds differ from "
                 "their twins only by the row's fault (an absent record, a git fault or decoy, "
                 "a large store, a run's scratch)",
    "seeds": {"fixed": [546, 644, 659, 661], "fresh": "--seed N (the gate's run takes the run day's integer)"},
}


def _pre_module(rel: str, name: str, file_hint: str):
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{PRE}:{rel}"], capture_output=True,
                         text=True, encoding="utf-8", check=True,
                         env=git_env.scrubbed()).stdout
    mod = types.ModuleType(name)
    mod.__file__ = str(REPO / file_hint)
    sys.modules[name] = mod
    exec(compile(src, f"{name}.py", "exec"), mod.__dict__)
    return mod


def _git(repo, *args):
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True,
                          check=True, env=git_env.scrubbed()).stdout.strip()


# ------------------------------------------------------------------ A546

def arm_546(rng, n, tmp):
    from adaptive_apex.reporting import l_emitter as fold
    pre = _pre_module("adaptive_apex/reporting/l_emitter.py", "l_emitter_pre",
                      "adaptive_apex/reporting/l_emitter.py")
    out = []
    for w in range(n):
        reg = rng.choice(["absent", "empty", "present"])
        t2 = rng.choice(["absent", "malformed", "present"])
        root = tmp / f"e546_{w}"
        (root / "data" / "tester").mkdir(parents=True)
        k = rng.randint(1, 60)
        if reg != "absent":
            (root / REGISTRY_REL).write_text(
                "".join(f'{{"i": {i}}}\n' for i in range(0 if reg == "empty" else k)), encoding="utf-8")
        states = [rng.choice(["HOLDING_AT_T1", "PROMOTED", "LIVE", "RAMPING", "REFUSED"])
                  for _ in range(rng.randint(0, 12))]
        if t2 == "present":
            (root / "data/tester/t2_status.json").write_text(json.dumps(
                {"status": {f"s{i}": {"state": s} for i, s in enumerate(states)}}), encoding="utf-8")
        elif t2 == "malformed":
            (root / "data/tester/t2_status.json").write_text("{not json", encoding="utf-8")
        want_reg = None if reg == "absent" else (0 if reg == "empty" else k)
        want_hold = sum(s == "HOLDING_AT_T1" for s in states) if t2 == "present" else None
        want_prom = sum(s in ("PROMOTED", "LIVE", "RAMPING") for s in states) if t2 == "present" else None

        def ok(s):
            parts = s.split(" · ")
            good = True
            for part, want, rec in ((parts[0], want_reg, "registry.jsonl"),
                                    (parts[1], want_hold, "t2_status.json"),
                                    (parts[2], want_prom, "t2_status.json")):
                if want is None:
                    good &= "ABSENT" in part and rec in part
                else:
                    good &= part.endswith(f" {want}")
            return good
        planted = reg == "absent" or t2 != "present"
        out.append({"world": w, "planted": planted,
                    "fold_ok": ok(fold._tiers(str(root))["survival"]),
                    "pre_ok": ok(pre._tiers(str(root))["survival"])})
    return out


# ------------------------------------------------------------------ A644

FAULTS = ("cannot-start", "timeout", "git-error")


def _inject(mod, at, kind):
    real = subprocess.run
    calls = {"n": 0}

    def run(args, **kw):
        calls["n"] += 1
        if calls["n"] == at:
            if kind == "cannot-start":
                raise OSError(1455, "The paging file is too small for this operation to complete")
            if kind == "timeout":
                raise subprocess.TimeoutExpired(args, kw.get("timeout"))
            return subprocess.CompletedProcess(args, 128, "", "fatal: unable to read tree 0123abc\n")
        return real(args, **kw)
    mod.subprocess = types.SimpleNamespace(run=run, TimeoutExpired=subprocess.TimeoutExpired,
                                           CompletedProcess=subprocess.CompletedProcess)
    return lambda: setattr(mod, "subprocess", subprocess)


CAUSE_WORDS = {"cannot-start": "paging file", "timeout": "timed out", "git-error": "unable to read tree"}


def arm_644(rng, n, tmp):
    import adaptive_apex.health.order_freshness as fold
    pre = _pre_module("adaptive_apex/health/order_freshness.py", "order_freshness_pre",
                      "adaptive_apex/health/order_freshness.py")
    decoy = tmp / "decoy"
    decoy.mkdir()
    _git(decoy, "init", "-q")
    (decoy / "d.py").write_text("d = 1\n")
    _git(decoy, "add", "d.py")
    _git(decoy, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "decoy")
    out = []
    for w in range(n):
        repo = tmp / f"r644_{w}"
        repo.mkdir()
        _git(repo, "init", "-q")
        names = [f"f{i}.py" for i in range(rng.randint(2, 5))]
        for nm in names:
            (repo / nm).write_text(f"{nm} = 0\n")
        _git(repo, "add", *names)
        _git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "one")
        old = _git(repo, "rev-parse", "--short", "HEAD")
        moved = rng.sample(names, rng.randint(0, len(names)))
        for nm in moved:
            (repo / nm).write_text(f"{nm} = 1\n")
        if moved:
            _git(repo, "add", *moved)
        _git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "two")
        head = _git(repo, "rev-parse", "--short", "HEAD")
        loc = [f"{nm}:{rng.randint(1, 9)}" for nm in rng.sample(names, rng.randint(1, len(names)))]
        truth = "STALE" if any(l.split(":")[0] in moved for l in loc) else "FRESH"
        mode = rng.choice(["healthy", "decoy"] + list(FAULTS) * 2)
        at = rng.randint(1, 2)          # the HEAD read, or the diff
        row = {"world": w, "mode": mode, "truth": truth, "at": at}
        for tag, mod in (("fold", fold), ("pre", pre)):
            env_before = os.environ.get("GIT_DIR")
            undo = lambda: None
            if mode == "decoy":
                os.environ["GIT_DIR"] = str(decoy / ".git")
            elif mode in FAULTS:
                undo = _inject(mod, at, mode)
            try:
                if hasattr(mod, "head_reading"):
                    h, why = mod.head_reading(str(repo))
                else:
                    h, why = mod.head_commit(str(repo)), ""
                state, reason = mod.freshness_of(old, loc, h, str(repo))
                if h is None:
                    reason = f"{reason}: {why}"
            finally:
                undo()
                if env_before is None:
                    os.environ.pop("GIT_DIR", None)
                else:
                    os.environ["GIT_DIR"] = env_before
            if mode in FAULTS:
                good = state == "UNMEASURED" and CAUSE_WORDS[mode] in reason
            else:
                good = h == head and state == truth
            row[f"{tag}_ok"] = bool(good)
            row[f"{tag}_reason"] = reason[:160]
        row["planted"] = mode != "healthy"
        out.append(row)
    return out


# ------------------------------------------------------------------ A659

def arm_659(rng, n, tmp):
    sys.path.insert(0, str(REPO / "tests"))
    import frozen_stores as fold
    pre = _pre_module("tests/frozen_stores.py", "frozen_stores_pre", "tests/frozen_stores.py")
    out = []
    for w in range(n):
        root = tmp / f"d659_{w}" / "data"
        root.mkdir(parents=True)
        f = root / "store.jsonl"
        eol = rng.choice(["\n", "\r\n"])
        size = rng.randint(5, 40) * 1_000_000
        line = '{"k": "' + "v" * rng.randint(40, 300) + '"}' + eol
        with open(f, "w", encoding="utf-8", newline="") as fh:
            fh.write(line * max(1, size // len(line)))
        size = f.stat().st_size
        openers = [rng.choice(["text-line", "bin-4k"]) for _ in range(rng.randint(1, 4))]

        def unfrozen(kind):
            if kind == "text-line":
                with open(f, encoding="utf-8") as fh:
                    return fh.readline()
            with open(f, "rb") as fh:
                return fh.read(4096)
        first = [unfrozen(k) for k in openers]
        row = {"world": w, "eol": "CRLF" if eol == "\r\n" else "LF", "mb": round(size / 1e6, 1),
               "openers": openers, "planted": True}
        for tag, mod in (("fold", fold), ("pre", pre)):
            mod.DATA = str(root) + os.sep
            tracemalloc.start()
            try:
                with mod.frozen_stores() as fz:
                    got = [unfrozen(k) for k in openers]
                    with open(f, "a", encoding="utf-8", newline="") as fh:
                        fh.write('{"late": 1}' + eol)
                    got2 = [unfrozen(k) for k in openers]
                    snap = getattr(fz, "snapshot_dir", None)
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            reads_ok = got == first and got2 == first
            row[f"{tag}_reads_ok"] = reads_ok
            row[f"{tag}_peak_over_size"] = round(peak / size, 3)
            row[f"{tag}_snapshot_left"] = bool(snap and os.path.exists(snap))
            bound = 4 * getattr(fold, "CHUNK", 1 << 20)
            row[f"{tag}_ok"] = (reads_ok and peak < bound and not row[f"{tag}_snapshot_left"])
            # undo the growth so the pre-fold run sees the same first state
            with open(f, "rb+") as fh:
                fh.truncate(size)
        out.append(row)
    return out


# ------------------------------------------------------------------ A661

def _loop(tmp, w):
    lb = types.ModuleType(f"loop_{w}")
    lb.REPO = tmp / f"estate661_{w}"
    (lb.REPO / "data" / "loop_state").mkdir(parents=True)
    lb.POOL = str(lb.REPO / "data" / "trials" / "kc4_pool.jsonl")
    lb.PROGRESS = lb.REPO / "data" / "loop_state" / "bg_progress.jsonl"
    lb.mark = "mark"
    return lb


def arm_661(rng, n, tmp):
    import run_presample_rejudge as fold
    pre = _pre_module("scripts/run_presample_rejudge.py", "run_presample_rejudge_pre",
                      "scripts/run_presample_rejudge.py")
    out = []
    for w in range(n):
        mode = rng.choice(["none", "refused", "raises"])
        row = {"world": w, "mode": mode, "planted": True}
        for tag, mod in (("fold", fold), ("pre", pre)):
            tdir = tmp / f"t661_{w}_{tag}"
            tdir.mkdir()
            saved_tempdir = tempfile.tempdir
            tempfile.tempdir = str(tdir)
            lb = _loop(tmp / tag, w)
            before = (lb.POOL, lb.PROGRESS, lb.mark, getattr(lb, "_cg", None))
            real_dec, real_brief = mod.pr.decision_for, mod._brief

            def dec(t):
                if mode == "raises":
                    raise RuntimeError("planted: the judge raised mid-run")
                return types.SimpleNamespace(may_judge=False, reason="refused")
            mod.pr.decision_for = dec
            mod._brief = lambda t: {"strategy_id": t["strategy_id"]}
            targets = [] if mode == "none" else [
                {"skip": None, "instrument": "X", "family": "f", "block": None, "strategy_id": "S"}]
            raised = False
            try:
                mod.run("2026-11-11", targets=targets, pool=str(tdir / "pool.jsonl"),
                        passes=str(tdir / "p.jsonl"), failures=str(tdir / "f.jsonl"),
                        state_dir=str(tdir), progress=[], universe={}, lb=lb)
            except RuntimeError:
                raised = True
            finally:
                mod.pr.decision_for, mod._brief = real_dec, real_brief
                tempfile.tempdir = saved_tempdir
            left = sorted(p.name for p in tdir.iterdir() if p.name.startswith("f70_presample_"))
            restored = (lb.POOL, lb.PROGRESS, lb.mark, getattr(lb, "_cg", None)) == before
            row[f"{tag}_left"] = len(left)
            row[f"{tag}_restored"] = restored
            row[f"{tag}_ok"] = (not left and restored and raised == (mode == "raises"))
        out.append(row)
    return out


ARMS = {"A546": arm_546, "A644": arm_644, "A659": arm_659, "A661": arm_661}


def run_seed(seed, worlds):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="mc_f22_sixth_"))
    try:
        res = {}
        for name, arm in ARMS.items():
            rng = random.Random(f"{seed}:{name}")
            n = max(2, worlds // 4) if name == "A659" else worlds
            (tmp / name).mkdir()
            res[name] = arm(rng, n, tmp / name)
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def invariants(runs):
    fails = {f"I{i}": 0 for i in range(1, 7)}
    for res in runs.values():
        for name, rows in res.items():
            fails["I1"] += sum(1 for r in rows if not r["fold_ok"])
        for r in res["A546"]:
            fails["I2"] += int(r["pre_ok"] == r["planted"])
        for r in res["A644"]:
            fails["I3"] += int(r["pre_ok"] == r["planted"])
        for r in res["A659"]:
            fails["I4"] += int(r["pre_ok"])
            if r["eol"] == "LF":
                fails["I4"] += int(r["pre_reads_ok"] != r["fold_reads_ok"])
        for r in res["A661"]:
            fails["I5"] += int(r["pre_ok"])
    return fails


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=24)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    seeds = a.seed or FIXED_SEEDS
    runs = {s: run_seed(s, a.worlds) for s in seeds}
    again = {s: run_seed(s, a.worlds) for s in seeds[:1]}
    fails = invariants(runs)

    def verdicts(res):
        return {k: [r["fold_ok"] for r in v] for k, v in res.items()}
    fails["I6"] = sum(int(verdicts(runs[s]) != verdicts(again[s])) for s in again)
    tally = {s: {k: {"worlds": len(v), "fold_green": sum(r["fold_ok"] for r in v),
                     "pre_red": sum(not r["pre_ok"] for r in v),
                     "planted": sum(r["planted"] for r in v)} for k, v in res.items()}
             for s, res in runs.items()}
    verdict = "GREEN" if all(v == 0 for v in fails.values()) else "RED"
    report = {"verdict": verdict, "invariant_fails": fails, "seeds": seeds, "tally": tally,
              "r24": R24, "pre_fold": PRE,
              "a659_peaks": [{k: r[k] for k in ("mb", "eol", "fold_peak_over_size", "pre_peak_over_size")}
                             for res in runs.values() for r in res["A659"]],
              "a644_modes": [{k: r[k] for k in ("mode", "fold_ok", "pre_ok", "pre_reason")}
                             for res in runs.values() for r in res["A644"]][:12]}
    print(json.dumps({"verdict": verdict, "invariant_fails": fails, "tally": tally}, indent=1))
    if a.record:
        from adaptive_apex.governance import gate_report
        name = f"run_2026-11-11_seeds_{'-'.join(map(str, seeds))}.json"
        print(gate_report.write_record(json.dumps(report, indent=1),
                                       REPO / "artifacts" / "mc_f22_sixth_fold" / name))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
