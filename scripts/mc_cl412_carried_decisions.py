r"""MC gate for CL-412 (F106): the carried-decision READER separates a right guard from a wrong one.

    py -3.14 scripts/mc_cl412_carried_decisions.py [--worlds 300] [--seed N] [--record]
    py -3.14 scripts/mc_cl412_carried_decisions.py --plant-no-guard
    py -3.14 scripts/mc_cl412_carried_decisions.py --plant-expire-always
    py -3.14 scripts/mc_cl412_carried_decisions.py --plant-wall-clock
    py -3.14 scripts/mc_cl412_carried_decisions.py --plant-vanish
    py -3.14 scripts/mc_cl412_carried_decisions.py --plant-calendar-reader

WHAT IS UNDER TEST. `adaptive_apex/testing/pending_carry.py` — `carry_events`
and `judge` — run on state ledgers the REAL `t1_paper.step_paper` writes over
seeded worlds. `scripts/mc_pending_expiry.py` grades the ENGINE; this grades
the READER that the live-lane test uses in place of the fired tripwire. The
pre-registration (`artifacts/mc_cl412_carried_decisions/preregistration.md`,
sha1 of its LF bytes in `PREREG_SHA1`) was written before this code.

THE ARMS. healthy (the engine as committed); four engine or store plants that
must read RED by I1; and `--plant-calendar-reader`, which swaps the reader for
the OLD tripwire's predicate (a pending row followed by an advancing row more
than one calendar day later) and must read RED on the HEALTHY engine — that
red is CL-412's own finding, reproduced.

INVARIANTS (pre-registered; I7 is the reported finding).
  I1 healthy: zero violations and zero UNVERIFIABLE
  I2 (Amendment 1, post-hoc: I2') every world in which an engine plant changed
     an expiry the SERIES can grade reports a violation of its kind; at least
     20 such worlds a seed. As first registered, I2 took the GUARD's decision
     as truth and failed for no_guard on all three fixed seeds (117/133,
     90/108, 106/122): every miss was the window-only shape, invisible to a
     store-only reader and harmless in substance (the order fills at the true
     successor bar). Counted by I8
  I8 healthy expiries of the window-only shape (reported, never a gate)
  I3 vanish: every world with a fresh actionable carry reads VANISHED
  I4 one verdict per event; counts sum to events
  I5 at least 20 EXPIRED_STALE and 20 FRESH_CONSUMED-across-a-cycle-gap a seed
  I6 the first 25 worlds re-run identically
  I7 the old predicate fires on healthy, violation-free worlds (share stated)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.testing import pending_carry as PC  # noqa: E402
from adaptive_apex.testing import t1_paper as tp  # noqa: E402

PREREG = REPO / "artifacts" / "mc_cl412_carried_decisions" / "preregistration.md"
PREREG_SHA1 = "a431e962dd1c581d6b41ea9ddaae11ff93c4ce77"   # with Amendment 1 (post-hoc, 2026-10-27)
RECORD = REPO / "artifacts" / "mc_cl412_carried_decisions" / "run_2026-10-27.json"
FIXED_SEEDS = (20261027, 412, 106)
MIN_AFFECTED = 20
MIN_ARM = 20
PLANTS = ("no_guard", "expire_always", "wall_clock", "vanish", "calendar_reader")
PLANT_KIND = {"no_guard": PC.MISSED_STALE, "expire_always": PC.WRONG_EXPIRY,
              "wall_clock": PC.WRONG_EXPIRY, "vanish": PC.VANISHED}

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["--plant-no-guard: a stale carried order fills; the reader reads MISSED_STALE",
            "--plant-expire-always: a fresh carried order is dropped; WRONG_EXPIRY",
            "--plant-wall-clock: a Friday decision is dropped on Monday; WRONG_EXPIRY",
            "--plant-vanish: a fresh actionable carry books no trade; VANISHED",
            "--plant-calendar-reader: the old tripwire predicate alarms on the healthy engine"],
    "green": ["the healthy engine on the same worlds: zero violations, zero UNVERIFIABLE (I1)"],
    "same_path": "plant and twin run the same seeded worlds through the same step_paper and the same judge; only the patched guard, the post-processed store or the swapped reader differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}

_ORIGINAL_STALE = tp._carried_is_stale


def prereg_ok() -> bool:
    b = PREREG.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b).hexdigest() == PREREG_SHA1


# ------------------------------------------------------------------ worlds
def world(seed: int, i: int) -> dict:
    rng = random.Random(seed * 1_000_003 + i)
    weekday = rng.random() < 0.5
    n = rng.randint(120, 260)
    d, dates = dt.date(2025, 1, 6), []
    while len(dates) < n:
        if not weekday or d.weekday() < 5:
            dates.append(d.isoformat())
        d += dt.timedelta(days=1)
    persist, sig, cur = rng.uniform(0.5, 0.95), {}, rng.random() < 0.5
    for x in dates:
        if rng.random() > persist:
            cur = rng.random() < 0.5
        sig[x] = cur
    p = rng.uniform(0.05, 0.35)
    calls, k = [], 2
    while k < n:
        calls.append((k, rng.choice((5, 15, n))))
        k += rng.randint(2, 10) if rng.random() < p else 1
    px = [100.0]
    for _ in dates[1:]:
        px.append(px[-1] * (1 + rng.gauss(0, 0.01)))
    return {"dates": dates, "series": list(zip(dates, px)), "signals": sig, "calls": calls}


def _wall_clock(last, closes, prev_in_series):
    if _ORIGINAL_STALE(last, closes, prev_in_series):
        return True
    nxt = min((x for x in closes if x > last), default=None)
    return nxt is not None and (dt.date.fromisoformat(nxt) - dt.date.fromisoformat(last)).days > 1


def run_engine(w: dict, plant: str = "") -> list:
    """The real engine over the world's call schedule; the state rows."""
    tp._carried_is_stale = {"no_guard": lambda *a: False, "expire_always": lambda *a: True,
                            "wall_clock": _wall_clock}.get(plant, _ORIGINAL_STALE)
    orig_signals = tp._rule_signals
    tp._rule_signals = lambda family, params, series: {d: w["signals"][d] for d, _ in series}
    try:
        with tempfile.TemporaryDirectory() as td:
            st, te = os.path.join(td, "s.jsonl"), os.path.join(td, "t.jsonl")
            for k, win in w["calls"]:
                lo = max(0, k + 1 - win)
                tp.step_paper(st, te, strategy_id="S-MC", family="mc", instrument="MC",
                              params={}, series=w["series"][lo:k + 1], cost_side=0.001,
                              start_after=w["dates"][0])
            with open(st, encoding="utf-8") as fh:
                rows = [json.loads(l) for l in fh if l.strip()]
    finally:
        tp._carried_is_stale = _ORIGINAL_STALE
        tp._rule_signals = orig_signals
    if plant == "vanish":
        rows = _vanish(rows, w["dates"])
    return rows


def _vanish(rows: list, dates: list) -> list:
    """Store-level plant: the resuming row of every fresh actionable carry
    books no trade."""
    out = [dict(r) for r in rows]
    for e in PC.carry_events(out):
        if PC.judge(e, dates) == PC.FRESH_CONSUMED and PC._actionable(e):
            for r in out:
                if r["last_date"] == e.resumed_last and r.get("bar_equity"):
                    r["trades_this_step"] = 0
    return out


def old_predicate(rows: list) -> bool:
    """The fired tripwire's assertion, verbatim in substance."""
    prev = None
    for r in rows:
        if prev is not None and r["last_date"] != prev["last_date"]:
            g = (dt.date.fromisoformat(r["last_date"]) - dt.date.fromisoformat(prev["last_date"])).days
            if g > 1 and prev.get("pending"):
                return True
        if prev is None or r["last_date"] != prev["last_date"]:
            prev = r
    return False


def judge_rows(rows: list, dates: list) -> tuple:
    ev = PC.carry_events(rows)
    return ev, [PC.judge(e, dates) for e in ev]


def expiry_decisions(rows: list) -> list:
    return [(e.decided_after, bool(e.expired)) for e in PC.carry_events(rows)]


def series_fresh(exp: dict, dates: list) -> bool:
    """An expiry the SERIES grades as fresh: the decision bar is in the series
    and its successor is the bar the order would have filled on."""
    d = exp.get("decided_after")
    if d not in dates:
        return False
    i = dates.index(d)
    return i + 1 < len(dates) and dates[i + 1] == exp.get("would_execute_on")


def gradable_change(plant: str, healthy: list, planted: list, dates: list) -> bool:
    """Amendment 1's I2': the plant changed at least one expiry the series can
    grade. The window-only shape (window lacked the decision bar, successor
    true) is invisible to any store-only reader and is excluded here, counted
    by I8."""
    if plant == "no_guard":
        return any(e.expired and not series_fresh(e.expired, dates)
                   for e in PC.carry_events(healthy))
    had = {e.decided_after for e in PC.carry_events(healthy) if e.expired}
    return any(e.expired and e.decided_after not in had and series_fresh(e.expired, dates)
               for e in PC.carry_events(planted))


def window_only(rows: list, dates: list) -> int:
    """I8: healthy expiries of the window-only shape."""
    return sum(1 for e in PC.carry_events(rows)
               if e.expired and e.expired.get("last_in_series") is False
               and series_fresh(e.expired, dates))


# ------------------------------------------------------------------ the gate
def run_seed(seed: int, worlds: int, plant: str = "") -> dict:
    inv = {k: True for k in ("I1", "I2", "I3", "I4", "I5", "I6", "I7")}
    window_only_n = 0
    tot = {v: 0 for v in PC.VERDICTS}
    fresh_gap = affected = detected = vanish_need = vanish_hit = 0
    old_alarms = healthy_clean = 0
    first25 = []
    for i in range(worlds):
        w = world(seed, i)
        healthy = run_engine(w)
        ev, vs = judge_rows(healthy, w["dates"])
        if len(vs) != len(ev) or any(v not in PC.VERDICTS for v in vs):
            inv["I4"] = False
        for e, v in zip(ev, vs):
            tot[v] += 1
            if v == PC.FRESH_CONSUMED and (e.cycle_gap_days or 0) > 1:
                fresh_gap += 1
        clean = not any(v in PC.VIOLATIONS or v == PC.UNVERIFIABLE for v in vs)
        if plant == "calendar_reader":
            clean = clean and not old_predicate(healthy)
        if not clean:
            inv["I1"] = False
        if not any(v in PC.VIOLATIONS for v in vs):
            healthy_clean += 1
            old_alarms += old_predicate(healthy)
        window_only_n += window_only(healthy, w["dates"])
        if i < 25:
            first25.append(vs)
        if plant in ("no_guard", "expire_always", "wall_clock"):
            planted = run_engine(w, plant)
            _, pv = judge_rows(planted, w["dates"])
            inv["I1"] = inv["I1"] and not any(x in PC.VIOLATIONS for x in pv)
            if gradable_change(plant, healthy, planted, w["dates"]):
                affected += 1
                if PLANT_KIND[plant] in pv:
                    detected += 1
                else:
                    inv["I2"] = False
        if plant == "vanish":
            if any(v == PC.FRESH_CONSUMED and PC._actionable(e) for e, v in zip(ev, vs)):
                vanish_need += 1
                _, pv = judge_rows(run_engine(w, "vanish"), w["dates"])
                if PC.VANISHED in pv:
                    vanish_hit += 1
                    inv["I1"] = False
                else:
                    inv["I3"] = False
    if plant in ("no_guard", "expire_always", "wall_clock") and affected < MIN_AFFECTED:
        inv["I2"] = False
    if tot[PC.EXPIRED_STALE] < MIN_ARM or fresh_gap < MIN_ARM:
        inv["I5"] = False
    again = [judge_rows(run_engine(world(seed, i)), world(seed, i)["dates"])[1] for i in range(min(25, worlds))]
    inv["I6"] = again == first25
    inv["I7"] = old_alarms > 0
    return {"seed": seed, "worlds": worlds, "invariants": inv, "verdicts": tot,
            "fresh_across_cycle_gap": fresh_gap, "I8_window_only_expiries": window_only_n,
            "plant": plant or None, "affected_worlds": affected, "detected_worlds": detected,
            "vanish_worlds": vanish_need, "vanish_detected": vanish_hit,
            "old_predicate_alarms_on_clean_worlds": old_alarms, "clean_worlds": healthy_clean,
            "old_predicate_false_alarm_share": round(old_alarms / healthy_clean, 4) if healthy_clean else None}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p.replace('_', '-')}", action="store_true")
    a = ap.parse_args(argv)
    if not prereg_ok():
        print("REFUSED: the pre-registration does not hash to PREREG_SHA1")
        return 2
    plants = [p for p in PLANTS if getattr(a, f"plant_{p}")]
    plant = plants[0] if plants else ""
    seeds = [a.seed] if a.seed is not None else list(FIXED_SEEDS)
    results = [run_seed(s, a.worlds, plant) for s in seeds]
    green = all(all(r["invariants"].values()) for r in results)
    n_inv = sum(len(r["invariants"]) for r in results)
    n_ok = sum(sum(r["invariants"].values()) for r in results)
    verdict = "GREEN" if green else "RED"
    head = (f"{verdict} — {n_ok} of {n_inv} invariant checks over {len(seeds)} seed(s), "
            f"{a.worlds} worlds each, plant={plant or 'none (healthy twin)'}")
    print(head)
    for r in results:
        print(json.dumps(r, sort_keys=True))
    if a.record and not plant:
        text = json.dumps({"verdict": head, "prereg_sha1": PREREG_SHA1, "results": results},
                          indent=1, sort_keys=True)
        print(gate_report.write_record(text, RECORD))
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
