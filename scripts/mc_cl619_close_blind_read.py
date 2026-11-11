"""Gate for F149 / CL-619: the close's blind read. Pre-registered in research/R-CL619-close-blind-read.md section 7.

I1  peeking at a running bound after every forward read inflates false qualification (simulation)
I2  a fixed, pre-registered block keeps false qualification at the bar <= 0.05; the smallest block giving the
    measured Opus point rate 0.80 power is reported, or that none in the grid does (simulation)
I3  the wiring: five plants, each RED against a planted defect and GREEN on the shipped code
I4  blindness reused: on the real register every READABLE entry passes role_cases.resolve unchanged; the
    plan's counts over the closes of 2026-11-10 and 2026-11-11 are reported

Run: py -3.14 scripts/mc_cl619_close_blind_read.py [--seed N] [--trials N] [--no-live]
Exit 0 when every clause holds, 1 otherwise. Writes artifacts/cl619_close_blind_read/mc_<seed>.json.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import blind_close as BC          # noqa: E402
from adaptive_apex.governance import blind_read_runner as BR    # noqa: E402
from adaptive_apex.governance import role_cases as RC           # noqa: E402

R24 = {
    "red": [
        "P1: a close with a folded, readable row and a ruled model starts no read",
        "P2: a read with no model ruled spends (the runner is called)",
        "P3: a read's record omits its fix commit, or a read naming another file grades PASS",
        "P4: a read starts although the day's cap is reached",
        "P5: a pack carrying a diagnosis field reaches the runner",
    ],
    "green": [
        "P1: the shipped run_close reads the readable row once and records the grade",
        "P2: the shipped policy (READ_MODEL None) calls no runner and records NOT RUN with its reason",
        "P3: the shipped record carries the fix commit and a wrong file grades FAIL",
        "P4: the shipped cap records NOT RUN with the day's cap named",
        "P5: blind_prompt refuses the pack",
    ],
}

BAR = 0.60
OPUS_K, OPUS_N = 22, 30          # RP-BLIND-2, agent_roles.QUALIFICATIONS (read in I2, never trusted from here)
BLOCKS = (30, 60, 100, 150)


def _lower(k, n):
    return RC.wilson_lower(k, n)


def _need(n):
    return next((k for k in range(n + 1) if _lower(k, n) >= BAR), None)


def _binom_tail(n, k0, p):
    return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(k0, n + 1))


def i1(seed, trials):
    rng = random.Random(seed)
    p, hits = BAR, 0
    for _ in range(trials):
        k = 0
        for n in range(1, 121):
            k += rng.random() < p
            if n >= 10 and _lower(k, n) >= BAR:
                hits += 1
                break
    peek = hits / trials
    fixed = _binom_tail(30, _need(30), p)
    se = math.sqrt(peek * (1 - peek) / trials)
    ok = peek >= 3 * fixed and (peek - fixed) > 4 * se
    return ok, {"p": p, "peek_rate": round(peek, 4), "fixed30_rate": round(fixed, 4), "se": round(se, 4),
                "trials": trials}


def i2():
    from adaptive_apex.governance.agent_roles import QUALIFICATIONS
    q = [x for x in QUALIFICATIONS if x.agent_role == "blind_reader" and x.model_id == "claude-opus-5-5"
         and x.replay_id == "RP-BLIND-2"]
    k, n = sum(q[-1].passed), len(q[-1].passed)
    assert (k, n) == (OPUS_K, OPUS_N), (k, n)
    p_opus = k / n
    grid = {}
    for N in BLOCKS:
        need = _need(N)
        grid[N] = {"need": need, "false_at_bar": round(_binom_tail(N, need, BAR), 4),
                   "power_at_opus": round(_binom_tail(N, need, p_opus), 4)}
    fa_ok = all(v["false_at_bar"] <= 0.05 for v in grid.values())
    smallest = next((N for N in BLOCKS if grid[N]["power_at_opus"] >= 0.80), None)
    return fa_ok, {"opus_point": round(p_opus, 4), "grid": grid, "smallest_block_80pct": smallest}


# ---------------------------------------------------------------------------------------------------------- I3

FIX = "abcdef12"
PARENT = "1" * 40
TODAY = ("the close route starts no read at all, so the drill's sixteenth step is done inside the "
         "caller's own session and nobody can tell it happened")
REG = ("| Id | a | b | c | d | e | f | g | h | i | Status |\n|---|---|---|---|---|---|---|---|---|---|---|\n"
       f"| **CL-900** | gap | `adaptive_apex/governance/thing_runner.py` | {TODAY} | c | m | w | eng | no | — | FIXED ({FIX}) |\n")


def _git(args):
    if args[0] == "show":
        return (0, "adaptive_apex/governance/thing_runner.py\ntests/test_x.py") if args[-1] == FIX else (128, "")
    if args[0] == "rev-parse":
        return (0, PARENT) if args[-1].rstrip("^") == FIX else (128, "")
    return (1, "")


def _entries():
    return BC.plan(["CL-900"], REG, {"CL-900": "K03"}, _git)


def _run(answer="KLASS: K03\nLOCUS: adaptive_apex/governance/thing_runner.py\nGAP: g"):
    calls = []

    def run(role, prompt, *, model, cwd):
        calls.append(prompt)
        return BR.RunResult(0, answer, 0.3, [model], "s")
    return run, calls


def _export(commit, dest, *, repo):
    os.makedirs(dest, exist_ok=True)
    return dest


def _close(model="claude-opus-5-5", answer=None, pre=(), entries=None, run_close=None):
    with tempfile.TemporaryDirectory() as d:
        rec = Path(d) / "r.jsonl"
        for r in pre:
            BC.write(rec, r)
        run, calls = _run(answer) if answer else _run()
        rows = (run_close or BC.run_close)({"id": "J", "cluster": "F"}, entries or _entries(), record=rec,
                                           t="2026-11-11T21:00:00Z", repo=str(REPO), run=run, export=_export,
                                           model=model)
        return rows, calls


def p1(run_close=None):
    rows, calls = _close(run_close=run_close)
    return len(calls) == 1 and any(r["event"] == "read" and r.get("pass") is True for r in rows)


def p2(run_close=None):
    rows, calls = _close(model=BC.READ_MODEL, run_close=run_close)
    return calls == [] and any("spend not ruled" in r.get("why", "") for r in rows if r["event"] == "not_run")


def p3(run_close=None):
    rows, _ = _close(answer="KLASS: K03\nLOCUS: adaptive_apex/elsewhere.py\nGAP: g", run_close=run_close)
    read = [r for r in rows if r["event"] == "read"]
    return bool(read) and read[0].get("fix_commit") == FIX and read[0]["pass"] is False


def p4(run_close=None):
    pre = [{"event": "read", "t": "2026-11-11T01:00:00Z", "cost_usd": BC.DAILY_USD_CAP, "cl": "CL-1"}]
    rows, calls = _close(pre=pre, run_close=run_close)
    return calls == [] and any("day's cap" in r.get("why", "") for r in rows if r["event"] == "not_run")


def p5(prompt_fn=None):
    from adaptive_apex.governance.agent_roles import RoleRefused
    try:
        (prompt_fn or BR.blind_prompt)({"row": "CL-900", "symptom": "x", "locus": "a.py"}, "consumer")
    except RoleRefused:
        return True
    return False


def i3():
    real = BC.run_close
    green = {"P1": p1(), "P2": p2(), "P3": p3(), "P4": p4(), "P5": p5()}

    def never_reads(job, entries, **kw):                        # P1 plant: plans, never reads
        return real(job, entries, **{**kw, "max_reads": 0})

    def spends_without_model(job, entries, **kw):               # P2 plant: a None model still runs
        return real(job, entries, **{**kw, "model": kw.get("model") or "claude-opus-5-5"})

    def forgets_fix_and_passes(job, entries, **kw):             # P3 plant: record drops its fix, grades PASS
        rows = real(job, entries, **kw)
        for r in rows:
            if r.get("event") == "read":
                r.pop("fix_commit", None)
                r["pass"] = True
        return rows

    def ignores_cap(job, entries, **kw):                        # P4 plant: an unbounded day
        return real(job, entries, **{**kw, "daily_cap": float("inf")})

    def leaky_prompt(pack, perspective):                        # P5 plant: no diagnosis refusal
        return json.dumps(pack)

    red = {"P1": not p1(never_reads), "P2": not p2(spends_without_model), "P3": not p3(forgets_fix_and_passes),
           "P4": not p4(ignores_cap), "P5": not p5(leaky_prompt)}
    return all(green.values()) and all(red.values()), {"green": green, "plants_read_red": red}


def i4():
    import subprocess
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance.git_env import scrubbed
    from adaptive_apex.governance.vault_path import vault_root
    from adaptive_apex.health.benchmark import FAULT_CLASS
    reg = subprocess.run(["git", "-C", str(vault_root()), "show", "HEAD:05-build/open-items.md"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace",
                         env=scrubbed()).stdout

    def git(args):
        r = subprocess.run(["git"] + list(args), cwd=str(REPO), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=scrubbed())
        return r.returncode, r.stdout
    counts, mismatches, clusters = {}, [], []
    cands = {c.cl: c for c in RC.candidates(reg, FAULT_CLASS)}
    for cluster, hist in sorted(AS.load().items()):
        a = hist[-1] if hist else None
        if not a or a.state != "CLOSED" or str(a.closed_on or "") not in ("2026-11-10", "2026-11-11"):
            continue
        clusters.append(a.key)
        for e in BC.plan(a.all_rows, reg, FAULT_CLASS, git):
            counts[e["status"]] = counts.get(e["status"], 0) + 1
            if e["status"] == BC.READABLE:
                again = RC.resolve(cands[e["cl"]], git)
                if not (again and again.eligible):
                    mismatches.append(e["cl"])
    return not mismatches and bool(counts), {"clusters": clusters, "counts": counts, "mismatches": mismatches}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=619)
    ap.add_argument("--trials", type=int, default=4000)
    ap.add_argument("--no-live", action="store_true", help="skip I4, which reads the live board and vault")
    a = ap.parse_args(argv)
    out = {"R24": R24, "seed": a.seed}
    ok = True
    for name, fn in (("I1", lambda: i1(a.seed, a.trials)), ("I2", i2), ("I3", i3)) + (() if a.no_live else (("I4", i4),)):
        held, detail = fn()
        ok &= held
        out[name] = {"holds": held, **detail}
        print(f"{name}: {'HOLDS' if held else 'FAILS'}  {json.dumps(detail, default=str)}")
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1, default=str),
                     REPO / "artifacts" / "cl619_close_blind_read" / f"mc_{a.seed}.json")
    print("every clause HOLDS" if ok else "a clause FAILS")
    return 0 if ok else 1


if __name__ == "__main__":                                      # pragma: no cover
    raise SystemExit(main())
