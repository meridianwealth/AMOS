"""Monte Carlo / break-test gate for `L12 CR-FORWARD-EXPOSURE` — fault
cluster F16, rows CL-08 and CL-63 (research/R-F16-forward-exposure.md).

Every leg runs the PRE-L12 reader and the L12 reader over the SAME planted
world, whose truth is known by construction.

  A  SCORE     worlds of per-bar returns with a known annual Sharpe, written
               the way the T1 runner writes them: one snapshot per loop
               CYCLE (a random 1..92 per bar, mean ~46, the live store's
               measured ratio), some steps covering several bars. Readers:
               `paper_running_score` over every row (pre-L12) vs
               `running_score_record` (L12). Invariants:
                 A1 cadence  — the L12 score is identical whatever the cycle
                               count; the pre-L12 score moves with it
                 A2 floor    — L12 never scores a path under 20 bars; the
                               pre-L12 floor is met by repeats
                 A3 coverage — score +/- 1.96 se covers the true weighted
                               Sharpe in 0.92..0.98 of worlds at 120 bars
                 A4 calendar — q is within 5% of the true bars per year
  B  EXPOSURE  runs of a strategy whose engine is QUIET, STALE, BLOCKED or
               STUCK, plus WAITING (no bar due). Readers: "no trades" (what
               every forward consumer read before L12 — one class for all)
               vs `classify_leg_step`. B1: L12 recovers the planted class
               on every world.
  C  FADE      families whose scores do NOT fade, written per cycle, some
               with an engine fault on the latest period. Readers: the
               pre-L12 `member_trends` (raw rows, no exposure) vs L12's.
               C1: no verdict before 2*window distinct periods;
               C2: no fade read from a member whose engine is faulted now.
  D  LIFECYCLE the order-race harness's exhaustive enumeration (length 6)
               with and without `on_entry_ended`'s wiring. D1: STUCK = 0;
               D2: every schedule that changed class came FROM STUCK.

PLANTS (each must turn the verdict RED):
  --plant-rows        leg A scored over rows (the pre-L12 path)
  --plant-no-exposure leg B classifies every run QUIET
  --plant-raw-periods leg C trends over raw rows with no exposure
  --plant-no-lifecycle leg D with the terminal-unfilled set emptied

DETERMINISM: every world is drawn from `random.Random(seed)` with the seed
in the artifact; nothing reads the clock. Run twice and diff the artifact.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.testing import forward_exposure as fx           # noqa: E402
from adaptive_apex.testing.t1_paper import (                       # noqa: E402
    PAPER_WEIGHT, paper_running_score, running_score_record)
from adaptive_apex.research import family_fade as ff               # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-rows: leg A scored over every cycle row (pre-L12) -> RED (score moves with cadence, floor met by repeats)",
            "--plant-no-exposure: leg B reads every run as QUIET (pre-L12 'no trades') -> RED (faults read as quiet)",
            "--plant-raw-periods: leg C trends over raw cycle rows without exposure -> RED (premature and fault-read fades)",
            "--plant-no-lifecycle: leg D with TERMINAL_UNFILLED emptied -> RED (STUCK returns)"],
    "green": ["the unplanted run: A1-A4, B1, C1-C2, D1-D2 all hold on every world; exit 0"],
    "same_path": "each leg's two readers see the identical generated world",
    "seeds": {"fixed": [20261007], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_forward_exposure.json")


def _d(i: int) -> str:
    return str(date(2026, 1, 5) + timedelta(days=i))


# ------------------------------------------------------------------ leg A

def _world_a(rng, *, n_bars, sr_annual, per_week, cadence=None, merge=0.1):
    """Bar dates on a `per_week` calendar, returns with a known Sharpe, and
    the runner's rows: a snapshot per CYCLE; with prob `merge` a step
    covers 2-4 bars (recorded in `bar_equity`, as L12's engine writes)."""
    days, i = [], 0
    while len(days) < n_bars:
        if (date(2026, 1, 5) + timedelta(days=i)).weekday() < per_week:
            days.append(_d(i))
        i += 1
    bpy = 365.25 * per_week / 7.0
    sigma = 0.01
    mu = sr_annual * sigma / math.sqrt(bpy)
    eq, path = 1.0, []
    for d in days:
        eq *= 1.0 + mu + sigma * rng.gauss(0.0, 1.0)
        path.append((d, eq))
    rows, j = [], 0
    while j < len(path):
        span = rng.randint(2, 4) if rng.random() < merge else 1
        chunk = path[j:j + span]
        k = cadence if cadence is not None else rng.randint(1, 92)
        snap = {"strategy_id": "W", "last_date": chunk[-1][0],
                "equity": chunk[-1][1], "trades_this_step": 0,
                "bars_this_step": len(chunk),
                "bar_equity": [[d, e] for d, e in chunk]}
        rows.append(snap)
        for _ in range(k - 1):
            rows.append({**snap, "bars_this_step": 0, "bar_equity": []})
        j += span
    return rows, bpy


def _new_score(rows):
    return running_score_record(rows, "W")


def _old_score(rows):
    return paper_running_score([{"equity": r["equity"]} for r in rows])


def leg_a(seed: int, *, plant_rows: bool) -> dict:
    rng = random.Random(seed)
    score = (lambda rows: {"score": _old_score(rows), "se": None,
                           "n_points": len(rows), "returns_per_year": 252.0}
             ) if plant_rows else _new_score
    # A1 cadence: one path, written at cadence 1, 10, 46, 90
    a1_spread_new, a1_spread_old = [], []
    for _ in range(100):
        s = rng.randrange(1 << 30)
        vals_new, vals_old = [], []
        for k in (1, 10, 46, 90):
            rows, _ = _world_a(random.Random(s), n_bars=60, sr_annual=1.0,
                               per_week=5, cadence=k)
            vals_new.append(score(rows)["score"])
            vals_old.append(_old_score(rows))
        a1_spread_new.append(max(vals_new) - min(vals_new)
                             if None not in vals_new else float("inf"))
        a1_spread_old.append(max(vals_old) - min(vals_old))
    a1 = max(a1_spread_new) <= 1e-9
    # A2 floor: paths of 5..19 bars at the live cadence
    fooled_new = fooled_old = 0
    for _ in range(400):
        rows, _ = _world_a(rng, n_bars=rng.randint(5, 19), sr_annual=0.5,
                           per_week=rng.choice((5, 7)), merge=0.0)
        fooled_new += score(rows)["score"] is not None
        fooled_old += _old_score(rows) is not None
    a2 = fooled_new == 0
    # A3 coverage at 120 bars; A4 calendar
    cover, cover_old, q_err, n_w = 0, 0, [], 400
    for _ in range(n_w):
        sr = rng.choice((0.0, 0.5, 1.5))
        pw = rng.choice((5, 7))
        rows, bpy = _world_a(rng, n_bars=120, sr_annual=sr, per_week=pw,
                             merge=0.0)
        rec = score(rows)
        target = PAPER_WEIGHT * sr
        if rec["score"] is not None and rec["se"]:
            cover += abs(rec["score"] - target) <= 1.959964 * rec["se"]
        old = _old_score(rows)
        # the pre-L12 reader carried no se; give it Lo's at its own n, its
        # own claimed q of 252 — what a reader of its number would assume
        if old is not None:
            n_old = len(rows) - 1
            sr_p = old / (PAPER_WEIGHT * math.sqrt(252))
            se_old = PAPER_WEIGHT * math.sqrt(252) * math.sqrt(
                (1 + sr_p * sr_p / 2) / n_old)
            cover_old += abs(old - target) <= 1.959964 * se_old
        if rec.get("returns_per_year"):
            q_err.append(abs(rec["returns_per_year"] / bpy - 1.0))
    a3_rate = cover / n_w
    a3 = 0.92 <= a3_rate <= 0.98
    a4 = bool(q_err) and max(q_err) <= 0.05
    return {"A1_cadence_invariant": a1,
            "A1_max_spread_l12": max(a1_spread_new),
            "A1_median_spread_pre_l12": sorted(a1_spread_old)[50],
            "A2_floor_held": a2, "A2_l12_scored_under_20_bars": fooled_new,
            "A2_pre_l12_scored_under_20_bars": fooled_old, "A2_worlds": 400,
            "A3_coverage": a3, "A3_rate_l12": a3_rate,
            "A3_rate_pre_l12": cover_old / n_w, "A3_worlds": n_w,
            "A4_calendar": a4, "A4_max_rel_q_error": max(q_err) if q_err else None,
            "ok": a1 and a2 and a3 and a4}


# ------------------------------------------------------------------ leg B

def leg_b(seed: int, *, plant_no_exposure: bool) -> dict:
    rng = random.Random(seed + 1)
    wrong, n, by = 0, 0, {}
    for _ in range(2000):
        truth = rng.choice((fx.QUIET, fx.STALE, fx.BLOCKED, fx.STUCK,
                            fx.WAITING, fx.ACTIVE))
        cls = rng.choice(("crypto", "equity", "fx"))
        limit = fx.stale_after(cls)
        last = _d(100)
        step, blocked = None, None
        if truth == fx.QUIET:
            step = {"trades_this_step": 0, "bars_this_step": rng.randint(1, 3),
                    "last_date": last}
            as_of = last
        elif truth == fx.ACTIVE:
            step = {"trades_this_step": rng.randint(1, 2),
                    "bars_this_step": rng.randint(1, 3), "last_date": last}
            as_of = last
        elif truth == fx.WAITING:
            step = {"trades_this_step": 0, "bars_this_step": 0, "last_date": last}
            as_of = _d(100 + rng.randint(0, limit))
        elif truth == fx.STALE:
            step = {"trades_this_step": 0, "bars_this_step": 0, "last_date": last}
            as_of = _d(100 + rng.randint(limit + 1, limit + 30))
        elif truth == fx.BLOCKED:
            blocked, as_of = "class unresolved or cost absent", last
        else:
            step = {"trades_this_step": rng.randint(0, 1),
                    "bars_this_step": rng.randint(1, 3), "last_date": last,
                    "pending_expired": {"reason": "stale order dropped"}}
            as_of = last
        if plant_no_exposure:
            got = fx.QUIET
        else:
            got = fx.classify_leg_step(step, as_of=as_of, asset_class=cls,
                                       blocked_reason=blocked)[0]
        n += 1
        if got != truth:
            wrong += 1
            by[f"{truth}->{got}"] = by.get(f"{truth}->{got}", 0) + 1
    # what the pre-L12 record could say: one class, "no trades", for every
    # non-ACTIVE world — so every fault world is indistinguishable
    return {"B1_all_recovered": wrong == 0, "worlds": n, "wrong": wrong,
            "confusions": by,
            "pre_l12": "every non-ACTIVE world reads 'no trades': the four "
                       "fault and idle classes are one class on the record",
            "ok": wrong == 0}


# ------------------------------------------------------------------ leg C

def _old_member_trends(rows, window=5):
    """The pre-L12 reader, verbatim in effect: raw rows, no exposure."""
    by, out = {}, {}
    for r in rows:
        if r.get("shape") != "period":
            continue
        val, _ = ff._score(r.get("running_score"))
        if val is None:
            continue
        by.setdefault(r["strategy_id"], []).append((str(r["period_end"]), val))
    for sid, v in by.items():
        v = sorted(v)
        if len(v) < 2 * window:
            out[sid] = None
            continue
        early = sum(x for _, x in v[:window]) / window
        late = sum(x for _, x in v[-window:]) / window
        out[sid] = late < early - ff.DEFAULT_FALL_PP
    return out


def leg_c(seed: int, *, plant_raw: bool) -> dict:
    rng = random.Random(seed + 2)
    premature_new = premature_old = fault_read_new = fault_read_old = 0
    n_short = n_fault = 0
    for _ in range(600):
        periods = rng.randint(2, 30)
        fault_now = rng.random() < 0.4
        base = rng.uniform(0.2, 1.5)
        rows = []
        for p in range(periods):
            s = base + rng.gauss(0, 0.05)       # no fade, by construction
            if fault_now and p == periods - 1:
                s = base - 0.8                  # a frozen/broken late reading
            status = (fx.STALE if fault_now and p == periods - 1 else fx.QUIET)
            for _ in range(rng.randint(20, 60)):
                rows.append({"shape": "period", "strategy_id": "M",
                             "period_end": _d(p), "running_score": s,
                             "exposure": {"status": status}})
        old = _old_member_trends(rows)["M"]
        new = (old if plant_raw else ff.member_trends(rows)["M"].fell)
        if periods < 10:
            n_short += 1
            premature_old += old is not None
            premature_new += new is not None
        if fault_now:
            n_fault += 1
            fault_read_old += old is True
            fault_read_new += new is True
    c1, c2 = premature_new == 0, fault_read_new == 0
    return {"C1_no_premature_verdict": c1, "C1_worlds_under_10_periods": n_short,
            "C1_l12_verdicts": premature_new, "C1_pre_l12_verdicts": premature_old,
            "C2_no_fade_from_a_fault": c2, "C2_fault_worlds": n_fault,
            "C2_l12_fades_read": fault_read_new,
            "C2_pre_l12_fades_read": fault_read_old, "ok": c1 and c2}


# ------------------------------------------------------------------ leg D

def leg_d(*, plant_no_lifecycle: bool) -> dict:
    import adaptive_apex.runtime.live_bot as lb
    import adaptive_apex.runtime.order_race_harness as h
    scheds = list(h.enumerate_schedules(6))
    real = lb.TERMINAL_UNFILLED
    try:
        if plant_no_lifecycle:
            lb.TERMINAL_UNFILLED = frozenset()
        new = {s: h.run_schedule(s).outcome for s in scheds}
        lb.TERMINAL_UNFILLED = frozenset()
        old = {s: h.run_schedule(s).outcome for s in scheds}
    finally:
        lb.TERMINAL_UNFILLED = real
    moves = {}
    for s in scheds:
        if old[s] != new[s]:
            k = f"{old[s]}->{new[s]}"
            moves[k] = moves.get(k, 0) + 1
    stuck = sum(1 for v in new.values() if v == h.STUCK)
    from_stuck = all(k.startswith("STUCK->") for k in moves)
    return {"D1_no_stuck": stuck == 0, "stuck_l12": stuck,
            "stuck_pre_l12": sum(1 for v in old.values() if v == h.STUCK),
            "D2_every_move_from_stuck": from_stuck, "moves": moves,
            "schedules": len(scheds), "ok": stuck == 0 and from_stuck}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--plant-rows", action="store_true")
    ap.add_argument("--plant-no-exposure", action="store_true")
    ap.add_argument("--plant-raw-periods", action="store_true")
    ap.add_argument("--plant-no-lifecycle", action="store_true")
    a = ap.parse_args(argv)
    planted = [p for p in ("plant_rows", "plant_no_exposure",
                           "plant_raw_periods", "plant_no_lifecycle")
               if getattr(a, p)]
    res = {"seed": a.seed, "planted": planted,
           "A": leg_a(a.seed, plant_rows=a.plant_rows),
           "B": leg_b(a.seed, plant_no_exposure=a.plant_no_exposure),
           "C": leg_c(a.seed, plant_raw=a.plant_raw_periods),
           "D": leg_d(plant_no_lifecycle=a.plant_no_lifecycle)}
    red = [k for k in ("A", "B", "C", "D") if not res[k]["ok"]]
    res["verdict"] = "GREEN" if not red else "RED"
    res["red_legs"] = red
    for k in ("A", "B", "C", "D"):
        print(f"{k}: {'ok' if res[k]['ok'] else 'RED'}  "
              + json.dumps({x: y for x, y in res[k].items()
                            if x not in ("ok", "confusions", "moves")}))
    print(f"VERDICT: {res['verdict']}"
          + (f" — RED legs {red}" if red else "")
          + f" (seed {a.seed}; plants run: {len(planted)}"
          + (f" {planted}" if planted else "") + ")")
    out = a.artifact or (None if planted else OUT)
    if out:
        os.makedirs(os.path.dirname(os.path.join(REPO, out)), exist_ok=True)
        with open(os.path.join(REPO, out), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, sort_keys=True)
        print(f"artifact: {out}")
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
