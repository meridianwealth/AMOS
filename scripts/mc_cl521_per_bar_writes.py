"""The gate for R-CL521-1 (viii), per-bar writes (`adaptive_apex/testing/per_bar_writes.py`).

    py -3.14 scripts/mc_cl521_per_bar_writes.py                # fixed seeds
    py -3.14 scripts/mc_cl521_per_bar_writes.py --seed N       # plus a fresh seed
    py -3.14 scripts/mc_cl521_per_bar_writes.py --record       # write the record
    py -3.14 scripts/mc_cl521_per_bar_writes.py --plant-drop-zero-step   # RED is success

PRE-REGISTERED before the first run. Each world runs the SHIPPED `step_paper` and
`write_period` over one series twice, change-only and every-cycle, with a planted
rule that trades, through cycles that bring no bar, cycles that bring several, a
bar missing after a decision (the dropped order), and stretches long enough for a
leg to read STALE.

  I1  ENGINE     every cycle's step returns the same held, equity, last date,
                 pending and trades under both arms: the engine reads its own last
                 row, and a row not written must not change what it does next.
  I2  BAR READERS `bar_path`, `leg_bar_points`, `paper_daily_returns` and the last
                 row per strategy agree at the end of every world.
  I3  WORD READERS at EVERY cycle `latest_exposure` agrees, so a STALE is seen the
                 cycle it first reads; `one_per_period` agrees but for `cycle_words`.
  I4  EXPIRY     `carry_events` agree and every dropped order is on the record under
                 both arms.
  I5  REDUCTION  the change-only arm writes fewer state rows than cycles, and no
                 state row on a cycle with no bar, trade or dropped order.
  I6  REVERT     `every_cycle` writes one state row and one period row per cycle.
  I7  FAILS TOWARD A ROW  no prior, an unreadable store and a value JSON cannot
                 carry each write.
  I8  NOT VACUOUS  across the run a leg read STALE and an order was dropped.

AMENDMENT after the first run: I3 and I4 carried their no-vacuous-pass clauses, and
the world dropped a bar after the one an order rests on, so one order expired in 36
worlds and I4 read false under EVERY plant at 4 worlds: --plant-lose-expiry's RED
proved nothing. The world now drops the resting bar, and the clauses moved to I8, so
a plant is RED only on what it did. No criterion moved.

PLANTS, each RED on its named invariant:
  --plant-drop-zero-step  a row with no bar is never written (I3: prod-8a's warning,
                          the STALE hidden)
  --plant-lose-expiry     the row of a dropped order is not written (I4). Its first
                          form only unset the forcing clause and could not fire: an
                          expiry also clears `pending`, so that row differs anyway and
                          the clause is a backstop, kept for a row where it would not
  --plant-word-blind      a period row's exposure is left out of the comparison (I3)
  --plant-always-write    nothing is ever suppressed (I5)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import forward_exposure as fe  # noqa: E402
from adaptive_apex.testing import pending_carry as pc  # noqa: E402
from adaptive_apex.testing import per_bar_writes as pbw  # noqa: E402
from adaptive_apex.testing import t1_paper as tp  # noqa: E402
from adaptive_apex.testing import telemetry_store as ts  # noqa: E402
from adaptive_apex.testing.g3_resolution import paper_daily_returns  # noqa: E402

FIXED_SEEDS = (521, 1063, 545)
WORLDS = 12
OUT = REPO / "artifacts" / "mc_cl521_per_bar_writes"
TARGET = {"drop-zero-step": "I3", "lose-expiry": "I4", "word-blind": "I3",
          "always-write": "I5"}
PLANTS = tuple(TARGET)
SID = "S"
ENGINE_FIELDS = ("held", "hold_px", "equity", "last_date", "pending", "trades_this_step")


def _world(rng):
    """(series, signals, cycles). A cycle is (bars visible, as_of day, drop bar).
    The signals flip often, so a decision is usually resting when a bar goes
    missing; drop bar is an index left out of that cycle's series."""
    start = dt.date(2026, 1, 1)
    n, px, series = 90, 100.0, []
    for i in range(n):
        px *= 1 + rng.gauss(0, 0.01)
        series.append(((start + dt.timedelta(days=i)).isoformat(), round(px, 6)))
    signals, on = {}, 0
    for d, _ in series:
        if rng.random() < 0.3:
            on = 1 - on
        signals[d] = on
    cycles, seen, day = [], 12, 12
    while seen < n:
        r = rng.random()
        if r < 0.55:                               # a cycle that brings nothing
            cycles.append((seen, day, None))
        elif r < 0.85:
            seen = min(n, seen + rng.choice((1, 1, 2)))
            day = max(day, seen)
            cycles.append((seen, day, None))
        elif r < 0.93:                             # a stretch long enough to read STALE
            day += rng.randint(6, 9)
            for _ in range(rng.randint(2, 4)):
                cycles.append((seen, day, None))
        else:                                      # the bar the order rests on goes missing
            gone = seen - 1
            seen = min(n, seen + 2)
            day = max(day, seen)
            cycles.append((seen, day, gone))
        day += 1 if rng.random() < 0.3 else 0
    return series, signals, cycles


def _arm(tmp, name, world, policy, plant):
    """Run one arm. Returns what each cycle's step and word readers said."""
    series, signals, cycles = world
    st, tel = Path(tmp) / f"{name}_state.jsonl", Path(tmp) / f"{name}_tel.jsonl"
    saved = (pbw.PER_BAR_WRITES, tp._rule_signals, tp.repeats_last, pbw.repeats_last,
             pbw.IGNORED)
    pbw.PER_BAR_WRITES = policy
    tp._rule_signals = lambda fam, params, s: signals
    if policy == pbw.CHANGE_ONLY:
        if plant == "drop-zero-step":
            def f(prior, row, shape):
                if isinstance(prior, dict) and shape == pbw.STATE:
                    return not (row.get("bars_this_step") or row.get("trades_this_step")
                                or row.get("pending_expired"))
                if isinstance(prior, dict) and shape == pbw.PERIOD:
                    # the period row of a step that saw no bar: the same row dropped
                    return (row.get("exposure") or {}).get("status") in (fe.WAITING, fe.STALE)
                return False
            pbw.repeats_last = tp.repeats_last = f
        elif plant == "lose-expiry":
            real = saved[3]
            def f(prior, row, shape):
                return bool(row.get("pending_expired")) or real(prior, row, shape)
            pbw.repeats_last = tp.repeats_last = f
        elif plant == "word-blind":
            pbw.IGNORED = dict(saved[4], **{pbw.PERIOD: frozenset({"release", "exposure"})})
        elif plant == "always-write":
            pbw.repeats_last = tp.repeats_last = lambda prior, row, shape: False
    steps, words, stale, expired = [], [], 0, 0
    start = dt.date(2026, 1, 1)
    try:
        for seen, day, drop in cycles:
            view = [b for i, b in enumerate(series[:seen]) if i != drop]
            r = tp.step_paper(st, tel, strategy_id=SID, family="planted", instrument="X",
                              params={}, series=view, cost_side=0.001,
                              start_after=series[9][0])
            steps.append({k: r.get(k) for k in ENGINE_FIELDS})
            as_of = (start + dt.timedelta(days=day)).isoformat()
            word, why = fe.classify_leg_step(r, as_of=as_of, asset_class="equity")
            stale += word == fe.STALE
            expired += bool(r.get("pending_expired"))
            written = pbw.last_written(tel)
            ts.write_period(tel, strategy_id=SID, period_end=r.get("last_date") or as_of,
                            stage="T1", running_score={"not_applicable": "gate"},
                            cusum_state={"not_applicable": "gate"},
                            dials_vs_f28={"not_applicable": "gate"}, capacity_signal="gate",
                            exposure=fe.period_exposure([(SID, word, why)], as_of=as_of),
                            prior=written.get((pbw.PERIOD, SID)))
            rows = _rows(tel)
            words.append(fe.latest_exposure(rows, SID))
    finally:
        pbw.PER_BAR_WRITES, tp._rule_signals, tp.repeats_last, pbw.repeats_last, pbw.IGNORED = saved
    return {"state": _rows(st), "tel": _rows(tel), "steps": steps, "words": words,
            "stale": stale, "expired": expired}


def _rows(path):
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _opp(rows):
    out = []
    for r in fe.one_per_period(rows):
        e = r.get("exposure")
        out.append({**r, "exposure": {k: v for k, v in e.items() if k != "cycle_words"}}
                   if isinstance(e, dict) else r)
    return [{k: v for k, v in r.items() if k != "release"} for r in out]


def run(seeds, plant, n_worlds):
    inv = dict.fromkeys(("I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8"), True)
    tally = {"worlds": 0, "cycles": 0, "state_rows_change_only": 0, "state_rows_every_cycle": 0,
             "stale_read": 0, "dropped_orders": 0}
    for seed in seeds:
        for k in range(n_worlds):
            world = _world(random.Random(seed * 1000 + k))
            with tempfile.TemporaryDirectory(prefix="pb_") as tmp:
                a = _arm(tmp, "on", world, pbw.CHANGE_ONLY, plant)
                b = _arm(tmp, "off", world, pbw.EVERY_CYCLE, None)
            tally["worlds"] += 1
            tally["cycles"] += len(world[2])
            tally["state_rows_change_only"] += len(a["state"])
            tally["state_rows_every_cycle"] += len(b["state"])
            tally["stale_read"] += a["stale"]
            tally["dropped_orders"] += a["expired"]
            inv["I1"] &= a["steps"] == b["steps"]
            inv["I2"] &= (fe.bar_path(a["state"], SID) == fe.bar_path(b["state"], SID)
                          and fe.leg_bar_points(a["state"], SID) == fe.leg_bar_points(b["state"], SID)
                          and paper_daily_returns(a["state"], SID) == paper_daily_returns(b["state"], SID)
                          and pbw._core(a["state"][-1], pbw.STATE) == pbw._core(b["state"][-1], pbw.STATE))
            inv["I3"] &= a["words"] == b["words"] and _opp(a["tel"]) == _opp(b["tel"])
            lost = lambda rows: [r["pending_expired"] for r in rows if r.get("pending_expired")]
            inv["I4"] &= (pc.carry_events(a["state"]) == pc.carry_events(b["state"])
                          and lost(a["state"]) == lost(b["state"])
                          and len(lost(b["state"])) == b["expired"])
            nothing = sum(1 for s in b["state"] if not (
                s.get("bars_this_step") or s.get("trades_this_step") or s.get("pending_expired")))
            inv["I5"] &= len(a["state"]) < len(world[2]) and (
                len(a["state"]) <= len(b["state"]) - nothing + 1)
            inv["I6"] &= (len(b["state"]) == len(world[2])
                          and sum(r.get("shape") == "period" for r in b["tel"]) == len(world[2]))
    inv["I8"] &= tally["stale_read"] > 0 and tally["dropped_orders"] > 0
    row = {"strategy_id": SID, "x": 1}
    with tempfile.TemporaryDirectory(prefix="pb_") as tmp:
        bad = Path(tmp) / "absent.jsonl"
        inv["I7"] &= (not pbw.repeats_last(None, row, pbw.PERIOD)
                      and pbw.last_written(bad) == {}
                      and not pbw.repeats_last(row, {**row, "x": object()}, pbw.PERIOD)
                      and pbw.repeats_last(row, dict(row), pbw.PERIOD))
    return {"invariants": inv, "tally": tally}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append", default=[])
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, f"plant_{p.replace('-', '_')}")), None)
    seeds = list(FIXED_SEEDS) + args.seed
    res = run(seeds, plant, args.worlds)
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} ("
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {res['tally']})")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, sort_keys=True) + chr(10),
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    fired = not inv[TARGET[plant]]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {TARGET[plant]} "
          f"({len(seeds)} seeds x {args.worlds} worlds); {inv}")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
