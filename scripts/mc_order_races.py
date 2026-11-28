r"""MC gate for the order-race harness: every ordering, then thousands of timings.

    python scripts/mc_order_races.py                      # exhaustive to length 5 + 3000 sampled worlds
    python scripts/mc_order_races.py --max-len 6 --worlds 8000 --seed 20260930
    python scripts/mc_order_races.py --plant-forget-ambiguity
    python scripts/mc_order_races.py --plant-count-reconciler
    python scripts/mc_order_races.py --plant-no-lifecycle-gate
    python scripts/mc_order_races.py --all-plants         # every plant, each must go RED
    python scripts/mc_order_races.py --artifact artifacts/mc_order_races.json

WHAT IT MEASURES, AND WHAT IT DOES NOT
======================================
It measures how often the bot ends up with a WRONG PICTURE of what it owns
after a sequence of venue events, not how much money that costs. The picture
is judged after the schedule SETTLES (poll, then K reconciles each followed
by a poll, K = `account_sync.K_MISSES`), against the scripted venue's own
truth. Outcomes are the research's failure classes:

  DOUBLE_SEND       the venue accepted an order on top of exposure already
                    committed (a held position or another live order)
                    [CL-116, 2026-10-07: this read "the venue accepted two
                    orders for one position", and once F1 was fixed a
                    re-entry after an UNFILLED cancel read as one — 79
                    exhaustive schedules, none above one order's quantity]
  DIVERGED          local position != venue position after settling
  STUCK             the lifecycle waits on an order the venue ended unfilled
  REWOUND           the book read FILLED, then read non-terminal for the same order
  RECONCILER_BLIND  a divergence the wired reconciler called clean
  BLOCKED_FOREVER   settled, and the bot still cannot act (fail-closed, stuck)
  REFUSED           ReconciliationImpossibleError — a deliberate refusal
  CRASHED           any other exception — a state machine broken by an event
  CLEAN

TWO VENUES (CL-465)
===================
  kraken    `KrakenScriptedVenue` — the client id echoed and looked up, as the
            adapter the live bot trades through does. RED on any non-CLEAN
            outcome other than REFUSED: the rule is unchanged.
  no_echo   `ScriptedVenue` — the venue that cannot be asked by id (the IBKR
            shape). The same rule, with ONE named exception: a
            BLOCKED_FOREVER whose run carries CL-179's exact fail-closed
            signature (`order_race_harness.fail_closed_foreign`) is counted
            as KNOWN_CL179 and printed, never hidden. Any other
            BLOCKED_FOREVER is RED.
Both are gated because neither sees everything: on the Kraken venue the
lookup answers every lost submit first, so the ambiguity latch and the
reconciler bear no load there and their plants read CLEAN.

THREE MODES, ONE ALPHABET
=========================
  scenarios   the research's named race shapes as schedules
              (`order_race_harness.SCENARIOS`) — directed, twelve of them,
              each reproducible by name
  exhaustive  every schedule of length 1..max_len over the nine events (the
              first is TICK or LOST_SUBMIT). Complete: a race that needs at
              most max_len events is either found or provably absent.
  sampled     seeded schedules of length 6..16, for the orderings too long
              to enumerate. A count, not a proof.

THE VERDICT
===========
RED if either venue shows a reading its rule calls RED. The gate prints the
FIRST schedule that reaches each outcome, verbatim, so a RED is reproducible
with `run_schedule` and never argued from a count.

PLANTS — each must go RED, on the venue where its guard bears load
==================================================================
  --plant-forget-ambiguity   no_echo  DOUBLE_SEND
  --plant-count-reconciler   no_echo  RECONCILER_BLIND
  --plant-no-lifecycle-gate  kraken + no_echo  DOUBLE_SEND
  --plant-strip-echo         kraken   BLOCKED_FOREVER (the echo bears the load)
  --plant-forget-pending     kraken   BLOCKED_FOREVER (the pending record bears it)
  --plant-never-repair       no_echo  DIVERGED (the account sync's repair bears it)
  --plant-held-gate          no_echo  a BLOCKED_FOREVER that is NOT CL-179's
                                      signature (the exception cannot swallow it)
  --plant-short-settle       no_echo  DIVERGED (judged one reconcile short of K)

A plant that fails to go RED is a harness that cannot see, and the run exits
non-zero on that alone. The healthy twin of every plant is the same run with
the plant off: the live verdict.

RATES ARE NOT MEASURED — SAID PLAINLY
=====================================
The sampled mode draws every event with equal probability. That is not how
often Kraken loses a response or lags a lookup; nobody has measured those
rates on this account (six paper trades in twenty-two days, zero closed).
The sampled counts therefore rank outcomes by how EASY they are to reach,
never by how likely. The live drift meter (`runtime/reconcile_ledger.py`)
is what would eventually supply real rates.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.runtime import order_race_harness as h   # noqa: E402
from adaptive_apex.runtime.account_sync import K_MISSES     # noqa: E402

R24 = {
    "red": [
        "--plant-forget-ambiguity: the ambiguity latch forgotten after a lost submit — DOUBLE_SEND on the no_echo venue",
        "--plant-count-reconciler: the count-only reconciler wired — RECONCILER_BLIND on the no_echo venue",
        "--plant-no-lifecycle-gate: the one-position discipline removed — DOUBLE_SEND on both venues",
        "--plant-strip-echo: the Kraken venue loses its client-id echo and lookup — BLOCKED_FOREVER on the kraken venue",
        "--plant-forget-pending: a lost submit's pending client-id record dropped — BLOCKED_FOREVER on the kraken venue",
        "--plant-never-repair: the account sync never reaches its K-th miss — DIVERGED on the no_echo venue",
        "--plant-held-gate: the gate held after every reconcile — a BLOCKED_FOREVER outside CL-179's signature, RED",
        "--plant-short-settle: judged one reconcile short of K — DIVERGED on the no_echo venue",
    ],
    "green": [
        "live harness, kraken venue: every scenario, exhaustive and sampled schedule CLEAN or REFUSED",
        "live harness, no_echo venue: nothing RED; every BLOCKED_FOREVER carries CL-179's fail-closed signature",
    ],
    "same_path": "the real LiveBot through order_race_harness.run_schedule on the same schedules; each plant removes one guard at the harness level",
    "seeds": {"fixed": [20260930], "fresh": "the run day"},
}

VENUES = {"kraken": h.KrakenScriptedVenue, "no_echo": h.ScriptedVenue}

#: plant flag -> (venues it is judged on, the reading that must appear)
PLANT_EXPECTS = {
    "forget_ambiguity": (("no_echo",), h.DOUBLE_SEND),
    "count_reconciler": (("no_echo",), h.RECONCILER_BLIND),
    "no_lifecycle_gate": (("kraken", "no_echo"), h.DOUBLE_SEND),
    "strip_echo": (("kraken",), h.BLOCKED_FOREVER),
    "forget_pending": (("kraken",), h.BLOCKED_FOREVER),
    "never_repair": (("no_echo",), h.DIVERGED),
    "held_gate": (("no_echo",), "BLOCKED_FOREVER_UNATTRIBUTED"),
    "short_settle": (("no_echo",), h.DIVERGED),
}

#: R-CL465-1 (Hussain, addendum 1039): the exception's known gap is NAMED in
#: every run's output and closes with CL-179's fix, never by loosening the
#: gate. Measured 2026-11-03 under `--plant-held-gate`, exhaustive to length 5.
KNOWN_GAP = ("KNOWN GAP (R-CL465-1): on the no_echo venue a second cause that "
             "holds the gate on an ordering which ALSO carries CL-179's case reads "
             "KNOWN_CL179 - measured 1,564 of 14,762 orderings under the held-gate "
             "plant; the kraken venue reads the same defect RED. Closes with "
             "CL-179's fix, never by loosening this gate.")


def _reading(r, mode_venue: str) -> str:
    """The class a run reads AS for the verdict. Only the no_echo MODE's
    CL-179 signature is set apart, and it is named, never dropped. Keyed on
    the mode being judged, never on the venue the run ended on: a Kraken run
    that lost its echo is a Kraken failure, not CL-179 (the first run of this
    gate excused `--plant-strip-echo` exactly that way)."""
    if r.outcome == h.BLOCKED_FOREVER and mode_venue == "no_echo":
        return "KNOWN_CL179" if r.fail_closed_foreign else "BLOCKED_FOREVER_UNATTRIBUTED"
    return r.outcome


def _run_venue(venue: str, plants: h.Plants, *, max_len: int, worlds: int, seed: int,
               settle: tuple) -> dict:
    cls = VENUES[venue]
    out = {}
    for mode, scheds in (("scenarios", list(h.SCENARIOS.values())),
                         ("exhaustive", list(h.enumerate_schedules(max_len))),
                         ("sampled", list(h.sample_schedules(worlds, seed=seed)))):
        runs = [h.run_schedule(tuple(s) + settle, plants, settle=False, venue_cls=cls)
                for s in scheds]
        t = h.tally(runs)
        readings: dict = {}
        for r in runs:
            k = _reading(r, venue)
            readings[k] = readings.get(k, 0) + 1
        t["readings"] = readings
        out[mode] = t
    return out


def _red(res: dict) -> list[str]:
    seen = set()
    for v in res:
        for mode in res[v]:
            for k, n in res[v][mode]["readings"].items():
                if n and k not in (h.CLEAN, h.REFUSED, "KNOWN_CL179"):
                    seen.add(f"{v}:{k}")
    return sorted(seen)


def _fmt_first(first: dict) -> list[str]:
    out = []
    for outcome in h.OUTCOMES:
        r = first.get(outcome)
        if r is None or outcome == h.CLEAN:
            continue
        out.append(f"    {outcome:16s} <- {' '.join(r.schedule)}")
        out.append(f"    {'':16s}    {r.detail}")
    return out


def _plant_seen(name: str, *, max_len: int, worlds: int, seed: int) -> tuple[bool, dict]:
    venues, expect = PLANT_EXPECTS[name]
    if name == "short_settle":
        plants, settle = h.Plants(), (h.settle_for(K_MISSES - 1) if K_MISSES > 1 else ())
    else:
        plants, settle = h.Plants(**{name: True}), h.SETTLE
    seen = {}
    for v in venues:
        res = _run_venue(v, plants, max_len=max_len, worlds=worlds, seed=seed, settle=settle)
        seen[v] = any(res[m]["readings"].get(expect, 0) for m in res)
    return all(seen.values()), seen


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-len", type=int, default=5)
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=20260930)
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--all-plants", action="store_true")
    for name in PLANT_EXPECTS:
        ap.add_argument("--plant-" + name.replace("_", "-"), action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    active = list(PLANT_EXPECTS) if a.all_plants else [
        n for n in PLANT_EXPECTS if getattr(a, "plant_" + n)]
    if active:
        ok_all, lines = True, []
        for n in active:
            ok, seen = _plant_seen(n, max_len=a.max_len, worlds=a.worlds, seed=a.seed)
            ok_all = ok_all and ok
            venues, expect = PLANT_EXPECTS[n]
            lines.append(f"PLANT {n} expects {expect} on {','.join(venues)}: "
                         + ("RED (plant seen)" if ok else
                            f"GREEN — PLANT NOT SEEN, harness is blind {seen}"))
        lines.append(f"PLANTS: {len(active)} run, "
                     + ("every one RED" if ok_all else "NOT every one RED"))
        print("\n".join(lines))
        return 0 if ok_all else 2

    plants = h.Plants()
    res = {v: _run_venue(v, plants, max_len=a.max_len, worlds=a.worlds, seed=a.seed,
                         settle=h.SETTLE) for v in VENUES}

    lines = [f"SETTLE: {' '.join(h.SETTLE)}  (K_MISSES={K_MISSES})"]
    for v in VENUES:
        for mode in ("scenarios", "exhaustive", "sampled"):
            t = res[v][mode]
            lines.append(f"{v.upper()} {mode.upper()}: n={t['n']}  " + "  ".join(
                f"{k}={n}" for k, n in sorted(t["readings"].items()) if n))
            lines.extend(_fmt_first(t["first"]))

    red = _red(res)
    verdict = "RED" if red else "GREEN"
    lines.append(KNOWN_GAP)
    lines.append(f"VERDICT: {verdict}" + (f" — {', '.join(red)}" if red else ""))
    print("\n".join(lines))

    if a.artifact:
        payload = {"max_len": a.max_len, "worlds": a.worlds, "seed": a.seed,
                   "settle": list(h.SETTLE), "k_misses": K_MISSES,
                   "known_gap": KNOWN_GAP,
                   "verdict": verdict, "red_classes": red,
                   "venues": {v: {mode: {"n": res[v][mode]["n"],
                                         "counts": res[v][mode]["counts"],
                                         "readings": res[v][mode]["readings"]}
                                  for mode in res[v]} for v in VENUES},
                   "scenarios": {v: {name: {"schedule": list(r.schedule), "outcome": r.outcome,
                                            "detail": r.detail}
                                     for name, r in h.run_scenarios(
                                         plants, venue_cls=VENUES[v]).items()}
                                 for v in VENUES},
                   "first_schedule": {f"{v}:{o}": {"schedule": list(r.schedule),
                                                   "detail": r.detail}
                                      for v in VENUES for mode in res[v]
                                      for o, r in res[v][mode]["first"].items()
                                      if o != h.CLEAN}}
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True),
                                    encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
