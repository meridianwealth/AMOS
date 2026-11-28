r"""MC: F09 `LOOP-RECORD-UNTIMED` (CL-49, CL-69, CL-87) — can the creation
loop's record say WHEN, WHICH and WHY, does the judged row carry what the
judge computed, and does nothing in it select?

    python scripts/mc_f09_loop_record.py                      # every invariant
    python scripts/mc_f09_loop_record.py --plant excess-kurtosis      # RED
    python scripts/mc_f09_loop_record.py --plant drawdown-no-start-peak  # RED
    python scripts/mc_f09_loop_record.py --plant recover-ignores-liveness  # RED
    python scripts/mc_f09_loop_record.py --plant recover-not-idempotent   # RED
    python scripts/mc_f09_loop_record.py --plant head-loop    # RED: HEAD's loop
    python scripts/mc_f09_loop_record.py --seed 7 --record artifacts/...json

THE INVARIANTS, stated before any arm was run
=============================================
  I1  ESTIMATORS. On seeded series, the profile's per-bar Sharpe equals the
      judge's own `sharpe` and its skewness and kurtosis equal the judge's own
      `moments` (the figures MinTRL consumes) to 1e-12. Kurtosis is RAW.
  I2  DRAWDOWN, exact. On hand-built paths the profile's drawdown and time
      under water equal their hand-computed values, the start counting as a
      peak.
  I3  DRAWDOWN, in law. Over 2,000 driftless Gaussian paths of T = 1,000 the
      mean largest fall of the log path sits within 3 standard errors of
      Broadie-Glasserman-Kou's discretely monitored expectation,
      sigma * (1.2533 * sqrt(T) - 0.5826) — Magdon-Ismail et al. 2004's
      sqrt(T) law, corrected for daily monitoring.
  I4  RECOVERY. Over planted journals: an intent of a DEAD run with no end is
      recorded abandoned exactly once (and a second recovery writes nothing);
      an intent of a LIVE run, or of a run whose liveness cannot be read, is
      never claimed; an intent that ended or raised is never claimed; the
      bound's lower edge is the dead run's LAST row, not its intent.
  I5  THE REAL LOOP, from disk alone. The loop's own `main()` over a seeded
      estate (the no-op gate's world), three runs in three child processes:
      run 1 is KILLED inside the judge (os._exit), run 2's judge RAISES, run 3
      is normal. Then the five troubleshooting questions of
      `scripts/mc_diagnosability.py` — WHAT, WHEN, WHICH, WHY, BEFORE — are
      answered for each incident by reading the stores only. Working tree:
      every answer present. HEAD's loop (the plant `head-loop`): none.
  I6  NOTHING SELECTS. The judged row's `performance` block says `gates`
      False, and `final` in the judge's source reads nothing named
      `_performance` (by AST). Beside it, the reason, measured on seeded null
      worlds: passing on ANY of four ratios at Spearman ~0.99, each at its
      own calibrated 5% bar, inflates the false-pass rate (Simmons, Nelson &
      Simonsohn 2011's mechanism) — reported, and required to be > 5%.

DETERMINISM. Fixed seeds; the journal's clock is the wall clock in the child
processes, and no invariant reads a time's VALUE — only its presence, its
order and its bound. A fresh seed is the `--seed` flag.
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import os
import pathlib
import random
import subprocess
import sys
import tempfile
from typing import Any, Dict, List

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import loop_record as lr          # noqa: E402
from adaptive_apex.research import performance_profile as pp  # noqa: E402

SEED = 20261013

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant excess-kurtosis: RED on I1",
        "--plant drawdown-no-start-peak: RED on I2",
        "--plant recover-ignores-liveness: RED on I4",
        "--plant recover-not-idempotent: RED on I4",
        "--plant head-loop: RED on I5",
    ],
    "green": ["the unplanted run over the gate's own worlds: exit 0"],
    "same_path": ("the gate's own worlds and the real loop's main() under the "
                  "working tree (green) and each planted rule (red)"),
    "seeds": {"fixed": [SEED], "fresh": "--seed 7 run on 2026-10-13"},
    "derived_by": "this session's runs of the gate, 2026-10-13, measured",
}
PLANTS = ("excess-kurtosis", "drawdown-no-start-peak",
          "recover-ignores-liveness", "recover-not-idempotent", "head-loop")


# ------------------------------------------------------------------ plants
def apply_plant(plant: str) -> None:
    if plant == "excess-kurtosis":
        orig = pp._moments

        def excess(xs):
            s, k = orig(xs)
            return s, (k - 3.0 if k is not None else None)
        pp._moments = excess
    elif plant == "drawdown-no-start-peak":
        def no_start_peak(returns):
            cum, peak, worst, run, longest = 0.0, None, 0.0, 0, 0
            for r in returns:
                cum += r
                if peak is None or cum >= peak:
                    peak, run = cum, 0
                    continue
                run += 1
                longest = max(longest, run)
                worst = max(worst, peak - cum)
            return {"max_drawdown": 1 - math.exp(-worst),
                    "max_drawdown_log": worst, "max_drawdown_bars": 0,
                    "time_under_water_bars": longest,
                    "under_water_at_end": run > 0}
        pp.drawdown_path = no_start_peak
    elif plant == "recover-ignores-liveness":
        orig_r = lr.recover

        def any_alive(rows, *, current_run_id, now_t, alive):
            return orig_r(rows, current_run_id=current_run_id, now_t=now_t,
                          alive=lambda _r: False)
        lr.recover = any_alive
    elif plant == "recover-not-idempotent":
        orig_r2 = lr.recover

        def forgetful(rows, *, current_run_id, now_t, alive):
            rows = [r for r in rows if r.get("event") != "judge_abandoned"]
            return orig_r2(rows, current_run_id=current_run_id, now_t=now_t,
                           alive=alive)
        lr.recover = forgetful


# --------------------------------------------------------------------- I1
def i1(seed: int) -> Dict[str, Any]:
    import loop_background as lb
    rng = random.Random(seed)
    worst = 0.0
    for k in range(200):
        n = rng.randint(30, 600)
        xs = [rng.gauss(0.0003, 0.01) * (3 if rng.random() < 0.05 else 1)
              for _ in range(n)]
        p = pp.profile(xs, bars_per_year=252)
        sk, ku = lb.moments(xs)
        worst = max(worst, abs(p["sharpe"] - lb.sharpe(xs)),
                    abs(p["skewness"] - sk), abs(p["kurtosis"] - ku))
    return {"ok": worst < 1e-12, "worst_abs_diff": worst, "series": 200}


# --------------------------------------------------------------------- I2
CASES = [
    ([-0.1, -0.1, 0.05], 0.2, 3, True),           # falls from the start
    ([0.1, -0.05, -0.05, 0.1], 0.1, 2, False),    # recovers
    ([0.05, 0.05], 0.0, 0, False),                # never under water
    ([0.1, -0.3, 0.1, 0.1, 0.1, -0.05], 0.3, 3, True),   # regains 0.1 at bar 5
]


def i2() -> Dict[str, Any]:
    bad = []
    for path, fall, tuw, end in CASES:
        d = pp.drawdown_path(path)
        if (abs(d["max_drawdown_log"] - fall) > 1e-12
                or d["time_under_water_bars"] != tuw
                or d["under_water_at_end"] != end):
            bad.append({"path": path, "got": d})
    return {"ok": not bad, "cases": len(CASES), "bad": bad}


# --------------------------------------------------------------------- I3
def i3(seed: int) -> Dict[str, Any]:
    import numpy as np
    rng = np.random.default_rng(seed)
    T, N, sigma = 1000, 2000, 0.01
    falls = np.array([pp.drawdown_path(list(rng.normal(0.0, sigma, T)))
                      ["max_drawdown_log"] for _ in range(N)])
    expect = sigma * (1.2533 * math.sqrt(T) - 0.5826)
    se = falls.std(ddof=1) / math.sqrt(N)
    z = (falls.mean() - expect) / se
    return {"ok": bool(abs(z) < 3.0), "mean": float(falls.mean()),
            "expected": expect, "z": float(z), "paths": N, "T": T}


# --------------------------------------------------------------------- I4
def _row(ev, run, seq, t, **kw):
    return {"event": ev, "run_id": run, "seq": seq, "t": t, **kw}


def i4() -> Dict[str, Any]:
    T = "2026-10-13T00:00:0{}.000Z"
    journal = [
        _row("run_start", "dead", 1, T.format(0), pid=1),
        _row("judge_start", "dead", 2, T.format(1), batch_id="BG-A"),
        _row("judge_start", "dead", 3, T.format(2), batch_id="BG-B"),
        _row("judge_end", "dead", 4, T.format(3), ref_seq=3, batch_id="BG-B"),
        _row("judge_start", "dead", 5, T.format(4), batch_id="BG-C"),
        _row("judge_raised", "dead", 6, T.format(5), ref_seq=5,
             batch_id="BG-C"),
        _row("sweep_start", "dead", 7, T.format(7)),
        _row("run_start", "live", 1, T.format(6), pid=2),
        _row("judge_start", "live", 2, T.format(8), batch_id="BG-D"),
        _row("run_start", "unknown", 1, T.format(6), pid=3),
        _row("judge_start", "unknown", 2, T.format(8), batch_id="BG-E"),
    ]
    alive = {"dead": False, "live": True, "unknown": None}
    fn = lambda rs: alive.get(rs.get("run_id") if rs else None)  # noqa: E731
    now = "2026-10-13T00:01:00.000Z"
    first = lr.recover(journal, current_run_id="me", now_t=now, alive=fn)
    claimed = sorted(a["batch_id"] for a in first)
    written = [_row("judge_abandoned", "me", i + 1, now, **a)
               for i, a in enumerate(first)]
    second = lr.recover(journal + written, current_run_id="me2", now_t=now,
                        alive=fn)
    bound_ok = all(a["bounded_between"][0] == T.format(7) for a in first)
    ok = claimed == ["BG-A"] and not second and bound_ok
    return {"ok": ok, "claimed": claimed, "second_pass": len(second),
            "lower_bound_is_last_row": bound_ok}


# --------------------------------------------------------------------- I5
def child(mode: str, root: str, which: str, seed: int) -> None:
    """One run of the REAL loop in THIS process, killed or raising on cue."""
    import mc_loop_stage_noop as noop
    rootp = pathlib.Path(root)
    if which == "head":
        src = noop.head_source()
    elif which == "working":
        src = noop.working_source()
    else:                    # a path: one exact version of the loop (a blob)
        src = pathlib.Path(which).read_text(encoding="utf-8")
    tag = which if which in ("head", "working") else "source"
    mod = noop.load_module(src, f"lb_{tag}_{mode}", rootp)
    if mode in ("kill", "raise"):
        real = mod.compute

        def planted(*a, **k):
            if mode == "kill":
                os._exit(9)                 # a process kill: no except, no atexit
            raise RuntimeError("planted judge fault (F09 gate)")
        mod.compute = planted
        _ = real
    noop.drive(mod, rootp, seed)


def _jsonl(p: pathlib.Path) -> List[dict]:
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()
            if x.strip()]


def score(root: pathlib.Path) -> Dict[str, Dict[str, bool]]:
    """The five questions per incident, from the STORES alone."""
    from adaptive_apex.research.trial_registry import read
    st = root / "data" / "loop_state"
    pool = {t.trial_id: t for t in read(root / "data" / "trials"
                                         / "kc4_pool.jsonl")}
    ev = _jsonl(st / lr.EVENTS_BASENAME)
    prog = _jsonl(st / "bg_progress.jsonl")
    judged = {r["batch_id"]: r for f in ("bg_failures.jsonl",
                                         "bg_passes.jsonl")
              for r in _jsonl(st / f)}
    open_b = sorted(b for b, t in pool.items()
                    if b.startswith("BG-") and not t.is_resolved)

    def starts_before(batch, run, seq):
        return any(e.get("event") == "judge_start" and e.get("batch_id") == batch
                   and e.get("run_id") == run and (seq is None or e["seq"] < seq)
                   for e in ev)

    out: Dict[str, Dict[str, bool]] = {}
    ab = next((e for e in ev if e.get("event") == "judge_abandoned"), None)
    out["killed_mid_judge"] = {
        "WHAT": ab is not None,
        "WHEN": bool(ab and ab.get("bounded_between")
                     and ab["bounded_between"][0] <= ab["bounded_between"][1]),
        "WHICH": bool(ab and ab.get("batch_id") in pool),
        "WHY": bool(ab and ab.get("basis") and any(
            e.get("event") == "run_start" and e.get("run_id") == ab["ref_run_id"]
            for e in ev)),
        "BEFORE": bool(ab and any(e.get("event") == "judge_start"
                                  and e.get("run_id") == ab["ref_run_id"]
                                  and e.get("seq") == ab["ref_seq"]
                                  for e in ev)),
    }
    rz = next((e for e in ev if e.get("event") == "judge_raised"), None)
    out["judge_raised"] = {
        "WHAT": rz is not None,
        "WHEN": bool(rz and rz.get("t")),
        "WHICH": bool(rz and rz.get("batch_id") in pool),
        "WHY": bool(rz and rz.get("exception.type") and rz.get(
            "exception.message") and (rz.get("inputs") or {}).get("instrument")),
        "BEFORE": bool(rz and starts_before(rz["batch_id"], rz["run_id"],
                                            rz["seq"])),
    }
    jm = next((r for r in prog if str(r.get("outcome", "")).startswith(
        "judged")), None)
    jr = judged.get((jm or {}).get("batch_id"))
    out["judged_cell"] = {
        "WHAT": jm is not None and jr is not None,
        "WHEN": bool(jm and jm.get("t") and jr and (jr.get("record") or {})
                     .get("t_end")),
        "WHICH": bool(jm and jm.get("batch_id") in pool and jr),
        "WHY": bool(jr and isinstance(jr.get("performance"), dict)
                    and jr["performance"].get("gates") is False),
        # the entity's own prior event: the judge INTENT for this batch, in
        # the same run, earlier in its seq — not any earlier row of the run
        "BEFORE": bool(jm and jm.get("run_id") and starts_before(
            jm.get("batch_id"), jm["run_id"], jm.get("seq"))),
    }
    out["_open_batches"] = {"n": len(open_b)}      # informative
    return out


def i5(seed: int, which: str) -> Dict[str, Any]:
    import mc_loop_stage_noop as noop
    with tempfile.TemporaryDirectory(prefix="f09_") as td:
        root = pathlib.Path(td)
        noop.build_world(root, seed)
        rcs, errs = [], []
        # A fresh world spends its first passes before any cell survives to
        # the judge, so the kill and the raise runs REPEAT until their
        # incident has happened — the kill until a child dies (exit 9), the
        # raise until the pool holds a second open batch — at most four
        # tries each; an incident that never fired is reported, not assumed.
        from adaptive_apex.research.trial_registry import read as _read

        def _open():
            return sum(1 for t in _read(root / "data" / "trials"
                                        / "kc4_pool.jsonl")
                       if t.trial_id.startswith("BG-") and not t.is_resolved)
        plan = [("kill", lambda rc: rc == 9),
                ("raise", lambda rc: _open() >= 2),
                ("normal", lambda rc: True)]
        fired = {}
        for mode, done in plan:
            for attempt in range(4):
                cp = subprocess.run(
                    [sys.executable, __file__, "--child", mode, "--root", td,
                     "--which", which, "--seed", str(seed)],
                    capture_output=True, text=True, timeout=900,
                    cwd=str(REPO))
                rcs.append(cp.returncode)
                if mode != "kill" and cp.returncode != 0:
                    # a child that failed for a reason of its OWN is named,
                    # never left as a bare RED nobody can diagnose
                    errs.append({"mode": mode,
                                 "stderr_tail": cp.stderr[-600:]})
                if done(cp.returncode):
                    fired[mode] = attempt + 1
                    break
        sc = score(root)
    qs = {k: v for k, v in sc.items() if not k.startswith("_")}
    answered = sum(v for d in qs.values() for v in d.values())
    total = sum(len(d) for d in qs.values())
    return {"ok": answered == total, "answered": answered, "of": total,
            "by_incident": qs, "child_exit_codes": rcs, "child_errors": errs,
            "incident_fired_on_try": fired,
            "open_batches": sc["_open_batches"]["n"], "loop": which}


# --------------------------------------------------------------------- I6
def i6(seed: int) -> Dict[str, Any]:
    import numpy as np
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
              and n.name == "judge_survivor")
    leaks = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "final"
                for t in node.targets):
            names = {n.id for n in ast.walk(node.value)
                     if isinstance(n, ast.Name)}
            if "_performance" in names or "_pp" in names:
                leaks.append(node.lineno)
    rec = pp.record(development={}, holdout={})
    rng = np.random.default_rng(seed)
    N, T = 4000, 500

    def ratios(x):
        m = x.mean(1); sd = x.std(1, ddof=1)
        down = np.sqrt((np.minimum(x, 0) ** 2).mean(1))
        cum = np.cumsum(x, 1)
        peak = np.maximum.accumulate(np.maximum(cum, 0), 1)
        mdd = (peak - cum).max(1)
        return [m / sd, m / down, m / np.maximum(mdd, 1e-12),
                np.maximum(x, 0).sum(1) / np.maximum(np.maximum(-x, 0).sum(1),
                                                     1e-12)]
    draw = lambda: rng.standard_t(4, size=(N, T)) * 0.007  # noqa: E731
    bars = [np.quantile(r, 0.95) for r in ratios(draw())]
    null = ratios(draw())
    anyp = np.zeros(N, bool)
    for r, b in zip(null, bars):
        anyp |= r > b
    rate = float(anyp.mean())
    return {"ok": not leaks and rec["gates"] is False and rate > 0.05,
            "final_reads_profile_at": leaks, "gates": rec["gates"],
            "any_of_four_null_pass_rate": rate, "single_bar": 0.05,
            "worlds": N, "T": T}


# ------------------------------------------------------------------- main
def run(seed: int, plant: str = "", source: str = "working") -> Dict[str, Any]:
    if plant and plant != "head-loop":
        apply_plant(plant)
    res = {"I1": i1(seed), "I2": i2(), "I3": i3(seed), "I4": i4(),
           "I5": i5(seed, "head" if plant == "head-loop" else source),
           "I6": i6(seed)}
    red = [k for k, v in res.items() if not v["ok"]]
    return {"seed": seed, "plant": plant or None, "red": red,
            "verdict": "GREEN" if not red else "RED", "invariants": res}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--plant", choices=PLANTS, default="")
    ap.add_argument("--record", default=None)
    ap.add_argument("--child", default=None)
    ap.add_argument("--root", default=None)
    ap.add_argument("--which", default="working")
    ap.add_argument("--source", default="working",
                    help="the loop version I5 drives: 'working' (the tree), "
                         "or a file path holding one exact version")
    a = ap.parse_args()
    if a.child:
        child(a.child, a.root, a.which, a.seed)
        return
    out = run(a.seed, a.plant, a.source)
    from adaptive_apex.governance.gate_report import write_report
    path = write_report(out, "mc_f09_loop_record.json", record=a.record)
    for k, v in out["invariants"].items():
        print(f"{k}: {'ok ' if v['ok'] else 'RED'} "
              + json.dumps({x: y for x, y in v.items()
                            if x not in ('ok', 'by_incident', 'bad')})[:260])
    if "I5" in out["invariants"]:
        print("I5 by incident:", json.dumps(out["invariants"]["I5"]
                                           ["by_incident"]))
    print(f"verdict {out['verdict']} (plant {out['plant']}); "
          f"invariants run {len(out['invariants'])}; report {path}")
    sys.exit(0 if out["verdict"] == "GREEN" else 1)


if __name__ == "__main__":
    main()
