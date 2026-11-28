r"""CL-07 (F17 `CREATION-FEEDBACK-CIRCUIT`): the creation score's trial count and
variance, read from the programme's pool at the holdout's own length.

    py -3.14 scripts/mc_cl07_pool_deflation.py [--record]

THE ARMS, on planted worlds, all through the shipped `creation_score.compute`:

  CELL              N = max(K, 2), V = the cell's own grid variance. HEAD's scope.
  SHIPPED           `pool_deflation.read_pool` over Trial rows carrying the loop's
                    own summary text, then `variance_at(T)`.
  PLANT_DEV_LENGTH  the same N with V = the pool's variance AS MEASURED on the dev
                    length: the plain programme-wide fix, and the arm this gate
                    must refuse. Its first run lost 0.133 of AUC (SE 0.038).
  PSR               V = 0, the undeflated baseline, recorded.

WORLD: 300 cells of 6 grid members in 1..3 true clusters; dev 1,500 bars; holdout
250, 500 or 1,000 bars per cell; Student-t(5) returns at unit variance; a common
factor on half the cells; a share PI of cells with true per-bar Sharpe EDGE on
every member. Chosen a priori to sit near the estate's measured dev dispersion.
A cell is selected when the book member's holdout t reaches 2.0, a stand-in door.

INVARIANTS, fixed before this gate's first run (`research/R-F17-creation-feedback-
circuit.md` section 3), on seeds no earlier run used:

  I1  at every grid point SHIPPED's Brier against "true edge" is below CELL's by
      more than 2 SE, paired across worlds
  I2  at every grid point SHIPPED's AUC does not fall below CELL's by more than
      max(0.02, 2 SE)
  I3  PLANT_DEV_LENGTH breaks I2's clause at one grid point at least
  I4  selected null cells: SHIPPED's mean score is below 0.5, CELL's above 0.9
  I5  the reader: a later `as_of` never lowers the count; a re-judgement of a cell
      leaves it unchanged (a per-batch sum, the plant, raises it); a trial dated
      after `as_of` is not read
  I6  the real `judge_survivor`, on a seeded series in a scratch estate: the row
      says `g2_scope` programme, reads the loop's own trial text (dispersion
      trials above zero, the cell measured) and counts at least the pool; with the
      pool made unreadable the row says cell scope and the cell's count
  I7  those two judge runs agree on every verdict key: the score gates nothing

THE GATE'S FIRST RUN WAS RED, KEPT HERE. Base 20281104, 40 worlds: I1 and I3 failed,
both inside their standard error rather than against the arm. I1 at the richest world
read -0.0755 at SE 0.0382, 1.98 SE; I3's plant fell 0.0637, 0.0764 and 0.0569 of AUC at
thresholds 0.0694, 0.0772 and 0.0592. SHIPPED's AUC beat CELL's at all four points by
more than 2 SE. The clauses stand. The world count rose to 120 on base 20291104, fixed
before that run, because a clause at 2 SE cannot be read at the SE 40 worlds give.

Determinism: numpy generators and the judge's own seeds; nothing reads a clock.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import subprocess
import sys
import tempfile
from typing import List

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402

RECORD = REPO / "artifacts" / "mc_cl07_pool_deflation" / "run_2026-11-04.json"
SEED_BASE = 20291104
JUDGE_SEED = 20261104
RUN_ON = "2026-11-04"
CELLS, DEV_T, HOLD, WORLDS = 300, 1500, (250, 500, 1000), 120
GRID = ((0.05, 0.05, 0.0), (0.05, 0.05, 0.3), (0.02, 0.10, 0.3), (0.10, 0.05, 0.3))
ARMS = ("CELL", "SHIPPED", "PLANT_DEV_LENGTH", "PSR")
VERDICT_KEYS = ("g1_state", "judgement", "final_pass", "kc4_spa", "g4_correlation_to_book")

R24 = {
    "red": [
        "PLANT_DEV_LENGTH: the programme's count with the variance as measured on the dev "
        "length, the plain fix - must break the AUC clause",
        "PLANT_PER_BATCH: a count that sums every batch, so a re-judgement raises it",
    ],
    "green": ["SHIPPED: `pool_deflation.read_pool` and `variance_at` over the loop's own trial text"],
    "same_path": "every arm scores through the shipped creation_score.compute on the same "
                 "selected holdouts; the judge leg runs the real judge_survivor both ways",
    "seeds": {"fixed": [SEED_BASE, JUDGE_SEED], "fresh": "none: a redesign takes a new base"},
}


def _trial(tid, date, kind, *, family=None, ibs=None, summary=None, cluster=None):
    from adaptive_apex.research.trial_registry import Trial
    return Trial(trial_id=tid, date=date, trial_type=kind, basis="planted", family=family,
                 instrument_bar_size=ibs, result_summary=summary, cluster_id=cluster)


def _auc(pos, neg):
    import numpy as np
    if not len(pos) or not len(neg):
        return None
    p, n = np.asarray(pos)[:, None], np.asarray(neg)[None, :]
    return float((p > n).mean() + 0.5 * (p == n).mean())


def one_world(seed: int, pi: float, edge: float, rho: float) -> dict:
    import numpy as np
    from adaptive_apex.research.creation_score import CreationScoreMisuse, compute
    from adaptive_apex.research.pool_deflation import read_pool
    from adaptive_apex.research.trial_registry import TrialType
    rng = np.random.default_rng(seed)

    def draw(n):
        return rng.standard_t(5, n) / math.sqrt(5 / 3)

    total = DEV_T + max(HOLD)
    common = draw(total)
    trials, cells = [], []
    for c in range(CELLS):
        k = int(rng.integers(1, 4))
        has = rng.random() < pi
        load = math.sqrt(rho) if rng.random() < 0.5 else 0.0
        fac = [draw(total) for _ in range(k)]
        members = []
        for m in range(6):
            r = 0.97 * fac[m % k] + math.sqrt(1 - 0.97 ** 2) * draw(total)
            members.append(load * common + math.sqrt(1 - load ** 2) * r + (edge if has else 0.0))
        members = np.array(members)
        dev = members[:, :DEV_T]
        sh = dev.mean(1) / dev.std(1, ddof=1)
        for m in range(6):
            trials.append(_trial(
                f"SWEEP-{c}-{m}", RUN_ON, TrialType.SWEEP_VARIANT, family="planted",
                ibs=f"C{c}.US 1d",
                summary=f"dev Sharpe {sh[m]:.6f} over {DEV_T} bars",
                cluster=f"ONC:B{c}:{m % k + 1}/{k}"))
        cells.append((k, has, sh, members[0, DEV_T:DEV_T + int(rng.choice(HOLD))]))
    reading = read_pool(trials, as_of=RUN_ON, interval="1d")
    plain = float(np.var([x for _, _, s, _ in cells for x in s], ddof=1))
    rows = {a: [] for a in ARMS}
    truth = []
    for k, has, sh, held in cells:
        if held.mean() / held.std(ddof=1) * math.sqrt(len(held)) < 2.0:
            continue
        try:
            got = {
                "CELL": compute(held, effective_trials=max(k, 2),
                                trial_sr_variance=float(np.var(sh, ddof=1))),
                "SHIPPED": compute(held, effective_trials=reading.effective_trials,
                                   trial_sr_variance=reading.variance_at(len(held))),
                "PLANT_DEV_LENGTH": compute(held, effective_trials=reading.effective_trials,
                                            trial_sr_variance=plain),
                "PSR": compute(held, effective_trials=2, trial_sr_variance=0.0),
            }
        except CreationScoreMisuse:
            continue
        truth.append(has)
        for a, v in got.items():
            rows[a].append(v.deflated_sharpe)
    if not truth:
        return {}
    y = np.array(truth, dtype=float)
    out = {"selected": len(y), "n": reading.effective_trials}
    for a in ARMS:
        s = np.array(rows[a])
        out[a] = {"brier": float(((s - y) ** 2).mean()), "auc": _auc(s[y == 1], s[y == 0]),
                  "null_mean": float(s[y == 0].mean()) if (y == 0).any() else None}
    return out


def _paired(worlds, key, a, b):
    d = [w[a][key] - w[b][key] for w in worlds
         if w[a][key] is not None and w[b][key] is not None]
    m = sum(d) / len(d)
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1))
    return {"mean": m, "se": sd / math.sqrt(len(d)), "n": len(d)}


def mc_leg() -> dict:
    points = {}
    for g, (pi, edge, rho) in enumerate(GRID):
        worlds = [w for w in (one_world(SEED_BASE + 1000 * g + i, pi, edge, rho)
                              for i in range(WORLDS)) if w]
        rec = {"worlds": len(worlds), "selected_mean": sum(w["selected"] for w in worlds) / len(worlds)}
        for a in ARMS:
            nulls = [w[a]["null_mean"] for w in worlds if w[a]["null_mean"] is not None]
            aucs = [w[a]["auc"] for w in worlds if w[a]["auc"] is not None]
            rec[a] = {"brier": sum(w[a]["brier"] for w in worlds) / len(worlds),
                      "auc": sum(aucs) / len(aucs), "null_mean": sum(nulls) / len(nulls)}
        rec["SHIPPED_vs_CELL_brier"] = _paired(worlds, "brier", "SHIPPED", "CELL")
        rec["SHIPPED_vs_CELL_auc"] = _paired(worlds, "auc", "SHIPPED", "CELL")
        rec["PLANT_vs_CELL_auc"] = _paired(worlds, "auc", "PLANT_DEV_LENGTH", "CELL")
        points[f"pi{pi}_edge{edge}_rho{rho}"] = rec
    return points


def _auc_held(d) -> bool:
    return d["mean"] >= -max(0.02, 2 * d["se"])


def _per_batch_count(trials, as_of) -> int:
    """PLANT_PER_BATCH: every batch's clusters summed, so re-reads add."""
    from adaptive_apex.research.pool_deflation import _cell_of, _k_of
    seen = {}
    for t in trials:
        if t.date[:10] <= as_of and t.cluster_id and _cell_of(t):
            seen[(_cell_of(t), t.date[:10])] = _k_of(t.cluster_id)
    return sum(seen.values())


def reader_leg() -> dict:
    from adaptive_apex.research.pool_deflation import read_pool
    from adaptive_apex.research.trial_registry import TrialType as TT

    def sweep(c, date, k=2):
        return [_trial(f"S-{c}-{m}-{date}", date, TT.SWEEP_VARIANT, family="f", ibs=f"{c}.US 1d",
                       summary=f"dev Sharpe 0.01{m} over 1000 bars",
                       cluster=f"ONC:B{c}{date}:{m % k + 1}/{k}") for m in range(4)]
    base = sweep("A", "2026-01-01") + sweep("B", "2026-02-01", 3)
    rejudged = base + sweep("A", "2026-03-01")
    future = rejudged + sweep("C", "2026-09-01")
    screens = future + [_trial("SCREEN-X.US 1D-E-2026-08-01-01", "2026-08-01", TT.EPISODE)
                        for _ in range(1)]
    n = lambda tr, d: read_pool(tr, as_of=d, interval="1d").effective_trials  # noqa: E731
    days = ("2026-01-15", "2026-02-15", "2026-03-15", "2026-08-15", "2026-09-15")
    series = [n(screens, d) for d in days]
    return {"counts": dict(zip(days, series)),
            "monotonic": series == sorted(series),
            "rejudged_unchanged": n(base, "2026-03-15") == n(rejudged, "2026-03-15"),
            "plant_per_batch_raises": _per_batch_count(rejudged, "2026-03-15") > _per_batch_count(base, "2026-03-15"),
            "future_not_read": n(future, "2026-03-15") == n(rejudged, "2026-03-15")}


def judge_child(mode: str) -> dict:
    """One real `judge_survivor` on a seeded series in a scratch estate."""
    import scripts.loop_background as lb
    import scripts.run_specifications as rs
    from adaptive_apex.research import pool_deflation as pd
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    rng = random.Random(JUDGE_SEED)
    px, series = 100.0, []
    import datetime as dt
    day = dt.date(2012, 1, 2)
    for _ in range(3200):
        day += dt.timedelta(days=1)
        if day.weekday() >= 5:
            continue
        px *= math.exp(0.0006 + 0.012 * rng.gauss(0, 1))
        series.append((day.isoformat(), px))
    fam, sym = "ts_momentum", "PLANT-CL07.US"
    grid, cand = rs.GRIDS[fam]
    fn = rs.SINGLE[fam]
    pos = flips = n = 0
    for i in range(rs.WARMUP, len(series)):
        nxt = fn(series, i, cand, pos)
        flips += nxt != pos
        pos, n = nxt, n + 1
    scratch = pathlib.Path(tempfile.mkdtemp(prefix="cl07_"))
    redirect_loop_paths(lb, scratch)
    lb.POOL = scratch / "kc4_pool.jsonl"
    lb.STATE = scratch
    if mode == "cell":
        def refused(*a, **k):
            raise RuntimeError("the gate's unreadable pool")
        pd.read_pool = refused
    labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
    final, row = lb.judge_survivor(
        "S-PLANT-CL07", fam, sym, series, labels, lb.DEFAULT_COST, flips / n, cand,
        RUN_ON, set(), "planted control", interval="1d", bars_per_year=252,
        capture_per_trip_bps=None)
    keep = ("g2_scope", "g2_pool", "effective_trials", "cell_effective_trials",
            "g2_creation_score", "g2_cell_score", "g2_inputs") + VERDICT_KEYS
    return {k: row.get(k) for k in keep}


def judge_leg() -> dict:
    out = {}
    for mode in ("programme", "cell"):
        p = subprocess.run([sys.executable, str(pathlib.Path(__file__)), "--judge", mode],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           cwd=str(REPO))
        lines = [ln for ln in p.stdout.splitlines() if ln.strip()]
        try:
            out[mode] = json.loads(lines[-1])
        except (IndexError, json.JSONDecodeError):
            out[mode] = {"raised": (p.stderr or p.stdout)[-800:]}
    return out


def run() -> dict:
    pts = mc_leg()
    reader = reader_leg()
    judge = judge_leg()
    prog, cell = judge.get("programme", {}), judge.get("cell", {})
    pool = prog.get("g2_pool") or {}
    inv = {
        "I1": all(p["SHIPPED_vs_CELL_brier"]["mean"] < -2 * p["SHIPPED_vs_CELL_brier"]["se"] for p in pts.values()),
        "I2": all(_auc_held(p["SHIPPED_vs_CELL_auc"]) for p in pts.values()),
        "I3": any(not _auc_held(p["PLANT_vs_CELL_auc"]) for p in pts.values()),
        "I4": all(p["SHIPPED"]["null_mean"] < 0.5 and p["CELL"]["null_mean"] > 0.9 for p in pts.values()),
        "I5": (reader["monotonic"] and reader["rejudged_unchanged"]
               and reader["plant_per_batch_raises"] and reader["future_not_read"]),
        "I6": (prog.get("g2_scope") == "programme" and pool.get("dispersion_trials", 0) > 0
               and pool.get("cells_measured", 0) >= 1
               and prog.get("effective_trials", 0) >= pool.get("pool_effective_trials", 10 ** 9)
               and cell.get("g2_scope") == "cell"
               and cell.get("effective_trials") == cell.get("cell_effective_trials")),
        "I7": bool(prog) and bool(cell) and "raised" not in prog and "raised" not in cell
              and all(prog.get(k) == cell.get(k) for k in VERDICT_KEYS),
    }
    bad = sorted(k for k, v in inv.items() if not v)
    return {"verdict": "GREEN" if not bad else "RED " + ",".join(bad), "invariants": inv,
            "points": pts, "reader": reader, "judge": judge, "r24": R24,
            "seed_base": SEED_BASE}


def main(argv: List[str] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--record", action="store_true",
                    help="write the run as the dated record (refused if it exists)")
    ap.add_argument("--judge", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--reader-only", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if a.judge:
        print(json.dumps(judge_child(a.judge), default=str))
        return 0
    if a.reader_only:
        print(json.dumps(reader_leg()))
        print(json.dumps(judge_leg(), default=str)[:3000])
        return 0
    res = run()
    text = json.dumps(res, indent=1, sort_keys=True, default=str)
    print(json.dumps({"verdict": res["verdict"], "invariants": res["invariants"],
                      "points": res["points"]}, indent=1))
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
