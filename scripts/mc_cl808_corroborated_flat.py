"""F16 / CL-808 (b) gate: a zero fill is confirmed FLAT only when the venue's
trade ledger agrees. Research: research/R-CL808-corroborated-flat-and-halt-page.md.

THE WORLD THE PLANT LIVES IN: the venue FILLS our entry (its trade ledger and
its balance hold it) while its ORDER RECORD reports the order CANCELLED with
nothing executed (the FIX forum's "CumQty zero on a Cancelled message",
grade C, the only report of such a venue). On HEAD the lifecycle confirms FLAT
on two reads of that record and the next tick enters again ON TOP of the
position the venue holds (`venue.overlapping_accepts`), which the reconcile
later adopts at double the size.

LEGS
  L1  every exhaustive schedule (length <= MAX_LEN over the harness alphabet)
      in which the FIRST fill is misreported: plant (HEAD's two-read rule)
      versus the fix. Harm = an accept on top of committed exposure.
  L2  the honest worlds do not move: the exhaustive tally of
      `order_race_harness.run_schedule` (both venue kinds) under the fix
      equals the tally with the ledger never asked (the plant).
  L3  the residual the research named (Deribit / Nautilus, grade B: a
      history query can lag its order record): the ledger answers EMPTY for
      its first LAG asks. Reported, not gated: an empty ledger is not proof.
  L4  seeded sampling (fixed seeds and the run day's seed), misreported first
      fill, lengths 6..12.

Usage: py -3.14 scripts/mc_cl808_corroborated_flat.py [--out artifacts/mc_cl808_corroborated_flat.json]
"""
from __future__ import annotations

import argparse
import collections
import datetime as _dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.runtime import order_race_harness as h          # noqa: E402
from adaptive_apex.runtime.live_bot import LiveBot                 # noqa: E402
from adaptive_apex.governance import gate_report                   # noqa: E402

MAX_LEN = 6
LAGS = (1, 2, 3)

R24 = {
    "red": [
        "--plant two_reads: HEAD's rule, the trade ledger never asked: a misreported fill is confirmed FLAT and the next tick enters on top of it (L1, L4)",
    ],
    "green": [
        "the fix on every misreported-first-fill world: 0 accepts on top of committed exposure, every such world ends ERROR (paged by CL-808 (c)) or holds the fill",
        "the honest worlds: the exhaustive outcome-by-state tally identical with and without the ledger read (L2)",
    ],
    "same_path": "the real LiveBot and LiveLifecycleManager on order_race_harness's ScriptedVenue and KrakenScriptedVenue, driven by run_schedule; the plant swaps only LiveBot._ledger_executions",
    "seeds": {"fixed": [20261014, 20260930], "fresh": "the run day"},
}


def _venue(base, *, lag: int = 0):
    class Misreporting(base):
        """The first fill is misreported by the order record; the ledger
        answers empty for its first `lag` asks about that order."""

        def __init__(self):
            super().__init__()
            self.misreported = None
            self.ledger_asks = 0

        def fill_newest(self):
            oid = super().fill_newest()
            if oid is not None and self.misreported is None:
                self.misreported = oid
            return oid

        def get_order_status(self, order_id):
            st = super().get_order_status(order_id)
            if order_id == self.misreported and st.get("status") == "FILLED":
                st = dict(st, status="CANCELLED", raw_status="canceled",
                          filled_quantity=0.0, avg_fill_price=0.0,
                          notional_cost=0.0, close_time=None,
                          remaining_quantity=st["requested_quantity"])
            return st

        def fill_executions(self, order_id, **kw):
            if order_id == self.misreported:
                self.ledger_asks += 1
                if self.ledger_asks <= lag:
                    return [], "found"
            return super().fill_executions(order_id, **kw)

    return Misreporting


class _Plant:
    """HEAD's rule: the ledger is never consulted, so it can never stop a
    FLAT (it answers "no execution" without asking)."""

    def __enter__(self):
        self.real = LiveBot._ledger_executions
        LiveBot._ledger_executions = lambda self, oid, st: 0.0
        return self

    def __exit__(self, *a):
        LiveBot._ledger_executions = self.real


def _score(schedules, base, *, lag=0):
    c = collections.Counter()
    for s in schedules:
        if h.FILL not in s:
            continue
        r = h.run_schedule(s, h.Plants(), venue_cls=_venue(base, lag=lag))
        c["worlds"] += 1
        if r.venue_overlapping > 0:
            c["on_top_of_exposure"] += 1
        if r.lifecycle_state == "FLAT" and r.venue_qty > r.local_qty + 1e-12:
            c["flat_while_venue_holds"] += 1
        c[f"end:{r.lifecycle_state}"] += 1
    return dict(c)


def _tally(base, n):
    c = collections.Counter()
    for s in h.enumerate_schedules(n):
        r = h.run_schedule(s, h.Plants(), venue_cls=base)
        c[f"{r.outcome}|{r.lifecycle_state}"] += 1
    return dict(sorted(c.items()))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="artifacts/mc_cl808_corroborated_flat.json")
    ap.add_argument("--max-len", type=int, default=MAX_LEN)
    a = ap.parse_args(argv)
    fresh = int(_dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%d"))
    seeds = list(R24["seeds"]["fixed"]) + [fresh]
    exhaustive = list(h.enumerate_schedules(a.max_len))
    res = {"R24": R24, "max_len": a.max_len, "seeds": seeds, "legs": {}}
    ok = True
    for name, base in (("no_echo", h.ScriptedVenue), ("kraken", h.KrakenScriptedVenue)):
        with _Plant():
            plant = _score(exhaustive, base)
        fixed = _score(exhaustive, base)
        sampled_plant, sampled_fixed = {}, {}
        for seed in seeds:
            ss = list(h.sample_schedules(4000, seed=seed, min_len=6, max_len=12))
            with _Plant():
                sampled_plant[seed] = _score(ss, base)
            sampled_fixed[seed] = _score(ss, base)
        lagged = {lag: _score(exhaustive, base, lag=lag) for lag in LAGS}
        with _Plant():
            honest_plant = _tally(base, a.max_len)
        honest_fixed = _tally(base, a.max_len)
        legs = {"L1_plant": plant, "L1_fixed": fixed,
                "L2_honest_identical": honest_plant == honest_fixed,
                "L2_honest_fixed": honest_fixed,
                "L3_ledger_lag": lagged,
                "L4_sampled_plant": sampled_plant, "L4_sampled_fixed": sampled_fixed}
        verdict = {
            "plant_red": plant.get("on_top_of_exposure", 0) > 0
                         and all(v.get("on_top_of_exposure", 0) > 0 for v in sampled_plant.values()),
            "fixed_green": fixed.get("on_top_of_exposure", 0) == 0
                           and fixed.get("flat_while_venue_holds", 0) == 0
                           and all(v.get("on_top_of_exposure", 0) == 0 for v in sampled_fixed.values()),
            "honest_unmoved": honest_plant == honest_fixed,
        }
        legs["verdict"] = verdict
        ok = ok and all(verdict.values())
        res["legs"][name] = legs
    res["GREEN"] = ok
    # through the record writer: an existing record is never overwritten
    gate_report.write_record(json.dumps(res, indent=1, sort_keys=True, default=str),
                             os.path.abspath(a.out))
    for name, legs in res["legs"].items():
        print(name, json.dumps({k: legs[k] for k in ("L1_plant", "L1_fixed", "verdict")}))
        print(name, "L3", json.dumps(legs["L3_ledger_lag"]))
    print("GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
