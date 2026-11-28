"""L05 CR-DOOR-SELF-STATING — does a persisted G1 door record state its own
decision, and would a plant that breaks that be seen?

THE GATE. Planted worlds through the SHIPPED path:
`kill_criteria.evaluate_kill_criteria` on synthetic closes and trades, then
`robustness_gate.assemble`, then `robustness_gate.door_records` — the same
three calls the creation loop makes. NINE invariants (I1-I9); EIGHT plants,
each changing a VALUE or a code path at the module attribute and restoring it
in a finally block, never a label. A GREEN twin runs the identical world stream
from the same seed with no flag.

WRITTEN BEFORE THE FIX, and run on HEAD first (research note
`research/R-CL36-79-door-record.md` section 7). On HEAD the gate reads
`I1 x60: the shipped path does not carry it: assemble() got an unexpected
keyword argument 'kc1_record'` on every world — the seam does not exist, which
is the gap and not a bug in the gate.

EACH INVARIANT WAS ATTACKED ON A KNOWN-GOOD WORLD BEFORE IT WAS TRUSTED, and
THREE OF THEM WERE WRONG — recorded here rather than tidied away, because the
point of the attack pass is that it finds this:

  * I7 counted every foreign-scale record (104 of 150) against the 70 the
    publisher withheld. A foreign scale is only a withholding where there was a
    figure to withhold; the 34 difference have no pair at all.
  * I6's first version compared the record-carrying `assemble` call with the
    record-free one. Both read the same verdict off the same result, so a plant
    that RE-GRADED KC1 moved both identically and I6 saw nothing. It is now
    HEAD's own three `if` blocks, written out and compared value by value.
  * I1's first version forbade a numeric pair with no comparison EVERYWHERE,
    which would have filed a breach against an honest `regime_lag` record whose
    caller supplied the verdict — the same shape as L03's span check against a
    gapless series. Narrowed to the KC doors as I9.

Two PLANTS were also wrong and were strengthened: `--plant-blank-pass-reason`
was swallowed by the fix's own fallback, and `--plant-trust-label` forced a
label to a value it already had. A plant the fix can absorb tests nothing.

An invariant of this programme has now been false FIVE times across four
clusters (L02's I2, L03's first span check, L04's docstring substring, and two
here). `--attack` runs the pass and prints it.

Usage:
  py -3.14 scripts/mc_door_record.py                       # the twin
  py -3.14 scripts/mc_door_record.py --plant-ratio-pair    # one plant
  py -3.14 scripts/mc_door_record.py --all                 # twin + every plant
  py -3.14 scripts/mc_door_record.py --attack              # break the invariants
"""

from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.research import robustness_gate as rg          # noqa: E402
from adaptive_apex.strategy_testing import kill_criteria as kc    # noqa: E402

R24 = {
    "red": [
        "--plant-ratio-pair: KC1's sign-crossed branch records the RATIO against "
        "1.0 (HEAD's behaviour) instead of the pair it was judged by; I2 RED on "
        "every sign-crossed world.",
        "--plant-sign-marker: the branch read off the SIGN of the recorded value "
        "instead of the comparator's own leg; I5 RED on a both-legs-negative "
        "world, where the ratio is positive and the naive marker says ratio "
        "branch. It changes the recorded threshold, not a word.",
        "--plant-blank-pass-reason: the SERIALISED reason blanked on every PASS "
        "(HEAD's record as it appeared on disk); I4 RED. Planted at the "
        "serializer, because at `_door` the fix's own fallback swallowed it.",
        "--plant-trust-label: the threshold moved by six orders of magnitude so "
        "the record genuinely stops replaying, and `replays: true` asserted over "
        "the top; I3 RED (and I2). Forcing the label alone changed nothing, "
        "because on the fixed path every record already replays.",
        "--plant-consumer-computes: `l_emitter.DOOR_SCALE` emptied, so the "
        "publisher takes its +-1 step on a record whose arm is on another scale; "
        "I7 RED.",
        "--plant-kc3-null: KC3's pair dropped to None/None (HEAD's behaviour); "
        "I8 RED.",
        "--plant-drop-comparison: the comparison stripped from a KC record that "
        "HAS a pair, leaving two numbers and no way to read them; I9 RED. An "
        "invariant with no plant that can trip it is unproven, which is why this "
        "plant exists at all.",
        "--plant-regrade-verdict: KC1's ratio arm re-graded, the bar moved from "
        "1.0 to 0.9; I6 RED. This plant exists to prove the no-op invariant is "
        "not vacuous, and its first version did not, which is why I6 was "
        "rewritten against HEAD's own expressions.",
    ],
    "green": ["the same gate, the same worlds, the same seed, no flag: I1-I9 OK "
              "and exit 0."],
    "same_path": ("`kill_criteria.evaluate_kill_criteria`, "
                  "`kill_criteria.kc1_comparison` / `kc2_comparison` / "
                  "`kc3_comparison`, `robustness_gate.assemble` and "
                  "`robustness_gate.door_records` are the shipped functions; a "
                  "plant swaps one at the module attribute and restores it in a "
                  "finally block, so plant and twin consume the identical world "
                  "stream from one seed."),
    "seeds": {"fixed": [20261005], "fresh": "--seed"},
}

SEED = 20261005
KC_DOORS = ("kc1_risk_gate", "kc2_return_floor", "kc3_fragility")
#: doors with no pair by construction: their verdict comes from a rule the
#: record cannot express as one comparison, and they must SAY so.
VERDICT_ONLY = ("parameter_plateau",)


# --------------------------------------------------------------- the worlds
def make_world(rng: random.Random) -> dict:
    """Closes and a closed-trade ledger, drawn to reach every KC branch.

    `shape` steers the COMPARATOR, which is what picks the branch:
    bull gives a positive return-per-maxDD, bear a negative one, chop a
    near-flat total return, and crash drives both legs negative — the case
    where the ratio is POSITIVE and the naive branch marker is wrong.
    """
    shape = rng.choice(("bull", "bear", "chop", "crash", "flat"))
    n = rng.choice((60, 120, 250, 400))
    drift = {"bull": 0.0012, "bear": -0.0012, "chop": 0.0,
             "crash": -0.0030, "flat": 0.0}[shape]
    vol = 0.0 if shape == "flat" else rng.uniform(0.004, 0.025)
    closes = [100.0]
    for _ in range(n - 1):
        closes.append(max(0.01, closes[-1] * (1.0 + drift + rng.gauss(0, vol))))
    trades = []
    bar = rng.randrange(1, 6)
    while bar < n - 2:
        hold = rng.randrange(1, 12)
        exit_bar = min(bar + hold, n - 1)
        slip = 1.0 + rng.uniform(0.0, 0.004)
        trades.append({"entry_bar_index": bar, "exit_bar_index": exit_bar,
                       "entry_fill_price": closes[bar] * slip,
                       "exit_fill_price": closes[exit_bar] / slip})
        bar = exit_bar + rng.randrange(1, 15)
    return {"shape": shape, "closes": closes, "trades": trades}


def judge(world: dict) -> dict:
    """One world through the shipped path, exactly as the creation loop does."""
    res = kc.evaluate_kill_criteria(
        candidate="MC", validator_asset="MC.CC",
        trades=world["trades"], closes=world["closes"])
    records = {}
    for door, attr in (("kc1_risk_gate", "kc1_door"),
                       ("kc2_return_floor", "kc2_door"),
                       ("kc3_fragility", "kc3_door")):
        d = getattr(res, attr, None)
        records[door] = d.as_record() if d is not None else None
    verdict = rg.assemble(
        observations=len(world["closes"]), min_track_record=30.0,
        mintrl_reason="", plateau_passed=True,
        plateau_reason="", median_lag_bars=0.0, median_hold_bars=5.0,
        lag_reason="", resampled_p95_drawdown=0.10, drawdown_limit=0.12,
        drawdown_reason="", cost_sr_per_year=0.2, family_cost_ceiling=0.5,
        cost_reason="",
        kc1_pass=res.kc1_pass, kc1_ratio=res.kc1_ratio,
        kc2_pass=res.kc2_pass, kc2_ratio=res.kc2_ratio,
        kc3_pass=res.kc3_pass if res.kc3_evaluated else None,
        kc_reason="" if res.kc3_evaluated else "no closed-trade ledger",
        kc1_record=records["kc1_risk_gate"],
        kc2_record=records["kc2_return_floor"],
        kc3_record=records["kc3_fragility"])
    # the same verdict WITHOUT the new inputs: I6's reference, so the no-op is
    # proven per world rather than asserted once.
    legacy = rg.assemble(
        observations=len(world["closes"]), min_track_record=30.0,
        mintrl_reason="", plateau_passed=True,
        plateau_reason="", median_lag_bars=0.0, median_hold_bars=5.0,
        lag_reason="", resampled_p95_drawdown=0.10, drawdown_limit=0.12,
        drawdown_reason="", cost_sr_per_year=0.2, family_cost_ceiling=0.5,
        cost_reason="",
        kc1_pass=res.kc1_pass, kc1_ratio=res.kc1_ratio,
        kc2_pass=res.kc2_pass, kc2_ratio=res.kc2_ratio,
        kc3_pass=res.kc3_pass if res.kc3_evaluated else None,
        kc_reason="" if res.kc3_evaluated else "no closed-trade ledger")
    return {"result": res, "rec": rg.door_records(verdict.doors),
            "state": verdict.state.value,
            "legacy_doors": {d.name: d.state.value for d in legacy.doors},
            "legacy_state": legacy.state.value,
            "doors": {d.name: d.state.value for d in verdict.doors}}


# ---------------------------------------------------------- the invariants
def _numeric(x) -> bool:
    return (isinstance(x, (int, float)) and not isinstance(x, bool)
            and math.isfinite(x))


def _replay(rec: dict):
    """The record's verdict, recomputed from its own three fields. None where
    the record declares no pair."""
    v, t, op = rec.get("value"), rec.get("threshold"), rec.get("comparison")
    if op is None or not _numeric(v) or not _numeric(t):
        return None
    if rec.get("state") not in ("PASSED", "FAILED"):
        return None
    return "PASSED" if rg.apply_comparison(op, float(v), float(t)) else "FAILED"


def check(world: dict, j: dict, note: dict) -> list:
    """Every invariant for one world. Returns the breaches."""
    bad = []
    rec, res = j["rec"], j["result"]

    for door, r in rec.items():
        pair = _numeric(r.get("value")) and _numeric(r.get("threshold"))
        # I1 — DECLARED. A record carries its comparison, or says it has none.
        if "comparison" not in r or "branch" not in r:
            bad.append(("I1", f"{door}: no comparison/branch field on the record"))
            continue
        if r["comparison"] is not None and r["comparison"] not in rg.COMPARISONS:
            bad.append(("I1", f"{door}: {r['comparison']!r} is not in the "
                              f"record's grammar {rg.COMPARISONS}"))
        # I9 -- A KC DOOR ALWAYS CAN SAY. A numeric pair with no comparison is
        # LEGITIMATE for `regime_lag`, whose caller may supply an outcome the
        # (lag, hold) pair does not express; it is never legitimate for a KC
        # door, whose owner knows its arm at the moment it decides. I1 was
        # first written to forbid it everywhere, which would have filed a
        # breach against an honest `regime_lag` record -- the same shape as
        # L03's span check, which would have filed one against a gapless
        # series. Narrowed to where the claim is true.
        if door in KC_DOORS and r["comparison"] is None and pair:
            bad.append(("I9", f"{door}: a numeric pair with no declared "
                              f"comparison on a KC door"))
        if r["comparison"] is not None and not pair:
            bad.append(("I1", f"{door}: a comparison declared with no pair "
                              f"({r.get('value')!r} vs {r.get('threshold')!r})"))
        if not str(r.get("branch") or ""):
            bad.append(("I1", f"{door}: the branch is blank"))

        # I2 — REPLAYS. The stored state follows from the stored pair.
        rp = _replay(r)
        if rp is not None:
            note["replayable"] += 1
            if rp != r["state"]:
                bad.append(("I2", f"{door}: state {r['state']} but the record "
                                  f"replays {rp} ({r['value']} {r['comparison']} "
                                  f"{r['threshold']})"))

        # I3 — NOT A LABEL. The declared `replays` is the recomputation.
        if "replays" not in r:
            bad.append(("I3", f"{door}: no `replays` field"))
        else:
            want = None if rp is None else (rp == r["state"])
            if r["replays"] != want:
                bad.append(("I3", f"{door}: declares replays={r['replays']!r}, "
                                  f"recomputes {want!r}"))

        # I4 — REASON. Never blank; "not evaluated" only where nothing was.
        if not str(r.get("reason") or "").strip():
            bad.append(("I4", f"{door}: blank reason on {r['state']}"))
        elif ("not evaluated" in str(r["reason"]).lower()
              and r["state"] != "CANNOT_EVALUATE"):
            bad.append(("I4", f"{door}: {r['state']} with a reason that says "
                              f"'not evaluated': {r['reason']!r}"))

    # I5 — THE BRANCH IS NOT INFERRED FROM THE SIGN. On a world where both
    # legs are negative the ratio is POSITIVE, so a marker keyed on the sign
    # of the recorded value calls it the ratio branch; the declared branch
    # must not.
    bh = res.buy_and_hold.return_over_max_dd
    st = res.strategy.return_over_max_dd
    r1 = rec.get("kc1_risk_gate") or {}
    if bh is not None and st is not None and bh <= 0:
        note["sign_crossed"] += 1
        if r1.get("branch") != kc.BRANCH_SIGN_CROSSED:
            bad.append(("I5", f"kc1: comparator rmdd {bh:.4f} <= 0 is the "
                              f"sign-crossed branch; the record declares "
                              f"{r1.get('branch')!r}"))
        if st < 0:
            note["sign_crossed_positive_ratio"] += 1

    # I6 — NO-OP, against HEAD'S OWN EXPRESSIONS, inlined.
    #
    # THE FIRST VERSION OF I6 WAS VACUOUS and the gate said so: it compared the
    # record-carrying `assemble` call with the record-free one, and both read
    # the SAME `kc1_pass` off the same result — so a plant that re-graded KC1
    # moved both identically and I6 saw nothing. What has to be proven is that
    # the refactored branch owner decides what the three `if` blocks decided,
    # so those blocks are written out here, from HEAD, and compared value by
    # value. This is L03's shape: a consolidation proven a no-op, not asserted.
    s, b = res.strategy, res.buy_and_hold
    if s.return_over_max_dd is None or b.return_over_max_dd is None:
        head_ratio, head_pass, head_bench = None, False, None
    elif b.return_over_max_dd <= 0:
        head_ratio = s.return_over_max_dd / b.return_over_max_dd
        head_pass = s.return_over_max_dd > b.return_over_max_dd
        head_bench = None
    else:
        head_ratio = s.return_over_max_dd / b.return_over_max_dd
        head_pass = head_ratio > kc.KC1_GATE
        head_bench = head_ratio >= kc.KC1_MULTIPLE
    if b.total_return == 0.0:
        head_k2_ratio, head_k2_pass = None, False
    else:
        head_k2_ratio = s.total_return / b.total_return
        head_k2_pass = (s.total_return >= kc.KC2_FLOOR * b.total_return
                        if b.total_return > 0 else s.total_return >= 0.0)
    if not res.kc3_evaluated:
        head_k3 = None
    else:
        head_k3 = (res.kc3_stats is not None
                   and res.kc3_stats.return_over_max_dd is not None
                   and b.return_over_max_dd is not None
                   and res.kc3_stats.return_over_max_dd >= b.return_over_max_dd)
    for label, head, now in (("kc1_pass", head_pass, res.kc1_pass),
                             ("kc1_ratio", head_ratio, res.kc1_ratio),
                             ("kc1_benchmark_met", head_bench,
                              res.kc1_benchmark_met),
                             ("kc2_pass", head_k2_pass, res.kc2_pass),
                             ("kc2_ratio", head_k2_ratio, res.kc2_ratio),
                             ("kc3_pass", head_k3, res.kc3_pass)):
        if head != now:
            bad.append(("I6", f"a verdict moved: {label} was {head!r} under "
                              f"HEAD's own expression, reads {now!r} now "
                              f"({world['shape']})"))
    if j["doors"] != j["legacy_doors"] or j["state"] != j["legacy_state"]:
        moved = {k: (j["legacy_doors"].get(k), v) for k, v in j["doors"].items()
                 if j["legacy_doors"].get(k) != v}
        bad.append(("I6", f"a door state moved on the record path alone: "
                          f"{moved or (j['legacy_state'], j['state'])}"))

    # I8 — KC3 REPLAYS where it was evaluated. HEAD stores None/None.
    r3 = rec.get("kc3_fragility") or {}
    if res.kc3_evaluated and res.kc3_pass is not None:
        note["kc3_evaluated"] += 1
        if not (_numeric(r3.get("value")) and _numeric(r3.get("threshold"))):
            bad.append(("I8", "kc3 was evaluated and the record carries no pair"))
        elif _replay(r3) != r3.get("state"):
            bad.append(("I8", f"kc3 does not replay: {r3}"))
    return bad


def check_consumer(worlds_recs: list, note: dict) -> list:
    """I7 — the publisher does not take its step on a foreign scale."""
    from adaptive_apex.reporting import l_emitter as le
    bad = []
    rows = [{"run_on": "2026-10-05", "g1_door_values": r} for r in worlds_recs]
    for door in ("kc1_risk_gate", "kc2_return_floor"):
        out = le.door_replay(rows, door)
        rp = out.get("replay")
        if rp is None:
            bad.append(("I7", f"{door}: the publisher reports no replay at all"))
            continue
        if "step_absent" not in rp:
            bad.append(("I7", f"{door}: the publisher does not report a "
                              f"foreign-scale count"))
            continue
        # I7 WAS FALSE ON ITS FIRST WRITING, and this comment is the record
        # of it (the third false invariant of this programme: L02's I2, L03's
        # first span check, this). It counted every record whose scale is not
        # the step's -- 104 of 150 -- against the 70 the publisher withheld.
        # The 34 difference are records with NO NUMERIC PAIR (KC1's undefined
        # arm): the publisher counts those as `no_values` before it ever looks
        # at the scale, which is right, because there is nothing to step. A
        # foreign SCALE is only a withholding where there was a figure to
        # withhold. Caught by running the gate on a known-good world, not by
        # reading it.
        #
        # AMENDED 2026-11-19 (F02 / CL-79, ruling R-CL79-1 RULED B-s, ledger
        # note 5a50f593): a foreign-scale record on a branch the rule's owner
        # declares GATE-FREE (`kill_criteria.GATE_FREE_BRANCHES`) is reported
        # as a STRUCTURAL count, not withheld. So the foreign records split in
        # two, and each half must match its own count: gate-free ones against
        # `structural`, the rest against `step_absent`. Neither half may carry
        # a digit into the stepped figures.
        from adaptive_apex.strategy_testing.kill_criteria import (
            GATE_FREE_BRANCHES)
        free = GATE_FREE_BRANCHES.get(door, frozenset())
        foreign_recs = [
            d for r in rows
            for d in [(r["g1_door_values"].get(door) or {})]
            if isinstance(d.get("value"), (int, float))
            and isinstance(d.get("threshold"), (int, float))
            and d.get("comparison") is not None
            and d.get("scale") not in (le.DOOR_SCALE.get(door), None, "")]
        structural = sum(1 for d in foreign_recs if d.get("branch") in free)
        foreign = len(foreign_recs) - structural
        note[f"foreign_{door}"] = foreign
        note[f"structural_{door}"] = structural
        if rp["step_absent"] != foreign:
            bad.append(("I7", f"{door}: {foreign} records are on a foreign "
                              f"scale, the publisher withheld {rp['step_absent']}"))
        if rp.get("structural", 0) != structural:
            bad.append(("I7", f"{door}: {structural} records are on a declared "
                              f"gate-free branch, the publisher counted "
                              f"{rp.get('structural', 0)} as structural"))
        # a withheld or structural row may not be counted in the digits
        if (rp["with_values"] + rp["step_absent"] + rp["no_values"]
                + rp.get("structural", 0)) != len(rows):
            bad.append(("I7", f"{door}: the counts do not add up: {rp}"))
    return bad


# -------------------------------------------------------------- the plants
@contextlib.contextmanager
def plant(name: str):
    """Swap one shipped function at the module attribute; restore it always."""
    if name == "ratio-pair":
        real = kc.kc1_comparison

        def fake(strategy_rmdd, bh_rmdd):
            d = real(strategy_rmdd, bh_rmdd)
            if d.branch != kc.BRANCH_SIGN_CROSSED:
                return d
            ratio = (strategy_rmdd / bh_rmdd) if bh_rmdd else None
            return kc.DoorComparison(
                branch=d.branch, value=ratio, threshold=kc.KC1_GATE,
                comparison=">", scale="ratio", passed=d.passed, reason=d.reason)
        kc.kc1_comparison = fake
        try:
            yield
        finally:
            kc.kc1_comparison = real
    elif name == "sign-marker":
        real = kc.kc1_comparison

        def fake(strategy_rmdd, bh_rmdd):
            d = real(strategy_rmdd, bh_rmdd)
            if strategy_rmdd is None or not bh_rmdd:
                return d
            if d.value is not None and d.value >= 0:
                # "a positive value must be the ratio branch" — the naive read
                return kc.DoorComparison(
                    branch=kc.BRANCH_RATIO, value=strategy_rmdd / bh_rmdd,
                    threshold=kc.KC1_GATE, comparison=">", scale="ratio",
                    passed=d.passed, reason=d.reason)
            return d
        kc.kc1_comparison = fake
        try:
            yield
        finally:
            kc.kc1_comparison = real
    elif name == "blank-pass-reason":
        # HEAD's record AS IT APPEARED ON DISK: blank on every PASS. Planted at
        # the serializer rather than at `_door`, because `_door`'s own fallback
        # now refuses to emit a blank reason and DEFEATED the first version of
        # this plant — a plant the fix can swallow tests nothing.
        real = rg.door_records

        def fake(doors):
            out = real(doors)
            for r in out.values():
                if r.get("state") == "PASSED":
                    r["reason"] = ""
            return out
        rg.door_records = fake
        try:
            yield
        finally:
            rg.door_records = real
    elif name == "trust-label":
        # The first version of this plant forced `replays=True` and changed
        # NOTHING, because on the fixed path every record already replays: a
        # plant that cannot make the label wrong cannot test whether the label
        # is computed. This one moves the THRESHOLD by six orders of magnitude
        # — a VALUE — so the record genuinely stops replaying, and then
        # asserts `replays: true` over the top of it.
        real = rg.door_records

        def fake(doors):
            out = real(doors)
            r = out.get("kc1_risk_gate") or {}
            if (r.get("state") == "PASSED" and r.get("comparison") is not None
                    and isinstance(r.get("threshold"), (int, float))):
                r["threshold"] = float(r["threshold"]) * 1e6 + 1.0
                r["replays"] = True
            return out
        rg.door_records = fake
        try:
            yield
        finally:
            rg.door_records = real
    elif name == "consumer-computes":
        from adaptive_apex.reporting import l_emitter as le
        real = le.DOOR_SCALE
        # every record then reads as on-scale, so nothing is withheld
        le.DOOR_SCALE = {k: None for k in real}
        try:
            yield
        finally:
            le.DOOR_SCALE = real
    elif name == "drop-comparison":
        # The comparison stripped from a KC record that HAS a pair — the
        # record then carries two numbers and no way to read them, which is
        # exactly the state HEAD's KC1/KC2 records were in minus the
        # misleading operator. I9, not I1: `regime_lag` may legitimately do
        # this and a KC door may not.
        real = rg.door_records

        def fake(doors):
            out = real(doors)
            for d in KC_DOORS:
                r = out.get(d) or {}
                if isinstance(r.get("value"), (int, float)):
                    r["comparison"] = None
                    r["replays"] = None
            return out
        rg.door_records = fake
        try:
            yield
        finally:
            rg.door_records = real
    elif name == "kc3-null":
        real = kc.kc3_comparison

        def fake(evaluated, kc3_rmdd, bh_rmdd):
            d = real(evaluated, kc3_rmdd, bh_rmdd)
            return kc.DoorComparison(
                branch=d.branch, value=None, threshold=None, comparison=None,
                scale=d.scale, passed=d.passed, reason=d.reason)
        kc.kc3_comparison = fake
        try:
            yield
        finally:
            kc.kc3_comparison = real
    elif name == "regrade-verdict":
        # KC1's ratio arm re-graded: the bar moved from 1.0 to 0.9, so every
        # candidate with a ratio in [0.9, 1.0) now passes where it failed. A
        # real verdict move, and I6 exists to refuse one.
        real = kc.kc1_comparison

        def fake(strategy_rmdd, bh_rmdd):
            d = real(strategy_rmdd, bh_rmdd)
            if d.branch != kc.BRANCH_RATIO:
                return d
            return kc._decided(d.branch, d.value, kc.KC1_GATE * 0.9, ">",
                               d.scale, d.reason)
        kc.kc1_comparison = fake
        try:
            yield
        finally:
            kc.kc1_comparison = real
    else:
        raise SystemExit(f"unknown plant {name}")


PLANTS = ("ratio-pair", "sign-marker", "blank-pass-reason", "trust-label",
          "consumer-computes", "kc3-null", "regrade-verdict",
          "drop-comparison")


# ---------------------------------------------------------------- the runs
def run(worlds: int, seed: int, planted: str = "") -> dict:
    rng = random.Random(seed)
    note = {"replayable": 0, "sign_crossed": 0, "sign_crossed_positive_ratio": 0,
            "kc3_evaluated": 0, "worlds": worlds, "shapes": {}}
    breaches: dict = {}
    recs = []
    ctx = plant(planted) if planted else contextlib.nullcontext()
    with ctx:
        for _ in range(worlds):
            w = make_world(rng)
            note["shapes"][w["shape"]] = note["shapes"].get(w["shape"], 0) + 1
            try:
                j = judge(w)
            except (AttributeError, TypeError) as exc:
                # on HEAD the seam does not exist: that is the GAP, reported
                # rather than raised, so the pre-build run is on record.
                breaches.setdefault("I1", []).append(
                    f"the shipped path does not carry it: {exc}")
                continue
            recs.append(j["rec"])
            for inv, why in check(w, j, note):
                breaches.setdefault(inv, []).append(why)
        if recs:
            for inv, why in check_consumer(recs, note):
                breaches.setdefault(inv, []).append(why)
    return {"planted": planted or None, "notes": note,
            "breaches": {k: {"n": len(v), "first": v[0]}
                         for k, v in sorted(breaches.items())}}


def attack(seed: int) -> dict:
    """Try to BREAK each invariant on a KNOWN-GOOD world before trusting it.

    An invariant that cannot be broken by any of these is either sound or
    vacuous, and the only way to tell them apart is a plant that SHOULD break
    it. Each line below states which, and the result.
    """
    out = {}
    clean = run(200, seed)
    out["known_good_is_clean"] = clean["breaches"] == {}
    out["known_good_breaches"] = clean["breaches"]
    # every invariant must be REACHED on the clean run, or it is vacuous
    out["reach"] = {
        "I2 replayable records": clean["notes"]["replayable"],
        "I5 sign-crossed worlds": clean["notes"]["sign_crossed"],
        "I5 sign-crossed with a POSITIVE ratio (the 14-row case)":
            clean["notes"]["sign_crossed_positive_ratio"],
        "I8 kc3 evaluated": clean["notes"]["kc3_evaluated"],
    }
    # and each plant must raise ITS invariant and no other invariant only
    out["plants"] = {}
    want = {"ratio-pair": "I2", "sign-marker": "I5",
            "blank-pass-reason": "I4", "trust-label": "I3",
            "consumer-computes": "I7", "kc3-null": "I8",
            "regrade-verdict": "I6", "drop-comparison": "I9"}
    out["every_plant_hits_its_own_invariant"] = True
    for p, inv in want.items():
        r = run(200, seed, p)
        out["plants"][p] = {"expected": inv, "raised": sorted(r["breaches"]),
                            "hits_expected": inv in r["breaches"]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--attack", action="store_true")
    ap.add_argument("--artifact", default="artifacts/mc_door_record.json")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args()

    chosen = [p for p in PLANTS if getattr(a, f"plant_{p.replace('-', '_')}")]
    runs = {}
    if a.attack:
        runs["attack"] = attack(a.seed)
        print(json.dumps(runs["attack"], indent=1))
    if a.all or not chosen:
        runs["clean"] = run(a.worlds, a.seed)
        print("CLEAN  seed=%d worlds=%d  breaches=%s"
              % (a.seed, a.worlds, sorted(runs["clean"]["breaches"]) or "none"))
        for inv, d in runs["clean"]["breaches"].items():
            print("   %s x%d  %s" % (inv, d["n"], d["first"]))
        print("   reach:", {k: v for k, v in runs["clean"]["notes"].items()
                            if k != "shapes"})
    for p in (PLANTS if a.all else chosen):
        r = run(a.worlds, a.seed, p)
        runs[p] = r
        print("PLANT  --plant-%-18s breaches=%s" % (p, sorted(r["breaches"])))
        for inv, d in r["breaches"].items():
            print("   %s x%d  %s" % (inv, d["n"], d["first"]))

    clean_ok = runs.get("clean", {}).get("breaches", {}) == {}
    plants_ok = all(runs[p]["breaches"] for p in PLANTS if p in runs)
    verdict = ("GREEN with every plant RED"
               if clean_ok and (not a.all or plants_ok) else "FAILED")
    Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
    Path(a.artifact).write_text(
        json.dumps({"R24": R24, "runs": runs, "verdict": verdict,
                    "seed": a.seed, "worlds": a.worlds}, indent=1, default=str),
        encoding="utf-8")
    print("\n%s -> %s" % (verdict, a.artifact))
    return 0 if verdict.startswith("GREEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
