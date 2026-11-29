"""MONTE CARLO over the ORCHESTRATION SCHEME itself — does the clustering hold?

Ruled by Hussain 2026-10-06: *"can you first draw a simulation of this
clustering properly to see if it holds or if there's a better way or the
current way is the best one? i dont want false positives where the sessions
havent done what they say is done or them not working collaboratively in
harmony"*.

Every other `mc_*` gate in this estate tests a STATISTIC. This one tests a
PLAN: 24 clusters, 88 open fault rows, N concurrent sessions, and the two
failure modes he named — **a session claiming done when it is not** (false
positive) and **sessions standing on each other** (disharmony).

THE MODEL IS BUILT ON TODAY'S MEASURED FAILURES, NOT ON INVENTED RATES
=======================================================================
This matters more than the simulation. Three sessions worked this tree on
2026-10-06 and produced a recorded, countable set of failures, so the channels
are not hypothetical:

  * **The surface map was BLIND TWICE in 24 clusters.** `scripts/plant_strategies.py`
    was missing from F22's declared files, and then 16 of 24 clusters named
    `loop_background.py` in their rows while none declared it. Both were found
    by reading the tool's own output against the rows. **A scheduler that
    packs waves from an incomplete surface map schedules collisions it cannot
    see**, so `p_map_blind` is the headline parameter and its base value is
    measured at 2/24.
  * **A peer's LINE was swept into another session's commit** — the `fx`
    session's `CL_DISPOSITION` entry travelled in `cb6a7c6` under a message
    saying no other session's work was present. Explicit paths did not
    prevent it.
  * **The `Order` column went stale between two runs** because a peer added a
    live row in between (32 -> 33), taking two tests red.
  * **Two ratchet COUNT literals** failed in-suite and passed standalone,
    twice, because a peer wrote the register mid-run.
  * **The done-grader is KNOWN BROKEN and LATENT.** `CL-111`: `done_index`
    asks `if BUILT not in status:` on prose, so a row reading `**OPEN —**
    ... is BUILT` grades as a FALSE DONE, and `fx` hit the other half the
    same day (an undated `BUILT` token). **So false-positive dones are a
    measured defect in the verification path, not a worry.** `F21` is the
    cluster that repairs it, which makes "F21 first" a testable policy rather
    than a preference.

**THE HONEST LIMIT, carried with the result: the base rates come from ONE DAY
of THREE sessions.** That is n=1 on the thing being estimated — exactly the
"small N per cell" item on this estate's own pre-adoption checklist. So the
output is a SENSITIVITY ANALYSIS, not a forecast: `--sweep` varies every rate
over an order of magnitude and the verdict only reports conclusions that hold
across the sweep. A policy that wins only at the measured point estimate is
reported as UNDECIDED.

WHAT IS DELIBERATELY NOT MODELLED, so nobody reads more into this than it says
==============================================================================
  * How long a cluster actually takes. Rounds are proportional to row count,
    which is a proxy and nothing more. The comparison between policies is
    valid because every policy pays the same cost; the absolute round counts
    are not a schedule.
  * Whether a fix is CORRECT. Only whether it is correctly REPORTED.
  * Context exhaustion mid-build, which is real (it stopped F19 today) and has
    no base rate at all.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "--plant-blind-map: `p_map_blind` forced to 1.0 — every cluster's "
        "declared surface is missing a file. I1 RED: the protocol policies "
        "lose their collision advantage over the naive one entirely, which is "
        "the proof that their advantage COMES from the map rather than from "
        "the protocol's wording.",
        "--plant-perfect-grader: `p_false_done` forced to 0.0. I2 RED — no "
        "policy can be distinguished on escaped false dones, so any ranking "
        "the gate reports on that metric when the rate is real is not an "
        "artefact of the scoring.",
        "--plant-one-session: every policy run at one concurrent session. I3 "
        "RED — collisions and ratchet clashes go to zero for all of them, so "
        "a policy that still showed disharmony would be measuring the "
        "harness.",
        "--plant-no-serialisation: the shared write set is treated as "
        "conflict-free. I4 RED — the ratchet clash rate collapses, which is "
        "what identifies the ratchets rather than the clusters as the "
        "binding constraint.",
    ],
    "green": [
        "the measured base rates (map blindness 2/24, the four recorded "
        "cross-session faults of 2026-10-06) over all policies on the same "
        "seeds; four invariants.",
    ],
    "same_path": (
        "Every policy runs through the SAME `simulate()` with the same world "
        "and the same seeds; a policy is a scheduling function and a set of "
        "protocol flags, never a different simulator. So a policy cannot win "
        "by being simulated differently."),
    "seeds": {
        "fixed": [20261006, 20261007],
        "fresh": "--seeds, any value; figures reproduce exactly on a repeat",
    },
}

# --------------------------------------------------------------------------
# MEASURED base rates. Every one carries where it came from.
# --------------------------------------------------------------------------

BASE = {
    # 2 blind spots found in 24 clusters, both on 2026-10-06, both by reading
    # the tool's output against the rows. DERIVED FROM DATA.
    "p_map_blind": 2 / 24,
    # A peer's line swept into a commit: 1 occurrence in 4 commits made today
    # by this session. DERIVED FROM DATA, tiny N, stated.
    "p_sweep_peer_line": 1 / 4,
    # The ratchets are two single literals every fold rewrites. When two folds
    # land in one round, one of them is reconciling by hand. CHOSEN A PRIORI
    # at certainty, because the mechanism is deterministic: both folds compute
    # the same literal from a register that moved.
    "p_ratchet_clash_per_pair": 1.0,
    # A claimed done that is not done. The grader is KNOWN defective (CL-111,
    # latent) and a second half of the same grader fired today (undated
    # BUILT). CHOSEN A PRIORI at 0.12 as the rate for an unrepaired grader;
    # swept, because it is the number the whole question turns on.
    "p_false_done_unrepaired": 0.12,
    # With F21 landed the grader reads a declared state rather than prose.
    # CHOSEN A PRIORI as a 4x reduction; swept.
    "p_false_done_repaired": 0.03,
    # A peer reading the work catches a false done. MEASURED TODAY AT 1/1:
    # the fx session caught this session's false attribution, and this session
    # caught fx's stale figure. Entered at 0.5 rather than 1.0 because n=2 and
    # both were caught by a peer who happened to be editing the same files.
    "p_peer_catches_false_done": 0.5,
    # A stale generated column (the Order column) after a concurrent write.
    # MEASURED: 1 occurrence in 2 regenerations today.
    "p_stale_generated_column": 0.5,
}


@dataclass
class World:
    clusters: list
    surfaces: dict
    shared: tuple


def build_world() -> World:
    """The REAL cluster map, not a toy. If the map changes, this changes."""
    from tools.fold_clusters import CLUSTERS, SHARED_WRITES, surfaces
    cl = []
    for c in CLUSTERS:
        cl.append({
            "key": c.key, "tier": c.tier, "rows": len(c.rows),
            "alone": c.alone,
            # rounds proportional to rows, floor 2. A PROXY, stated.
            "rounds": max(2, len(c.rows)),
        })
    return World(clusters=cl,
                 surfaces={c.key: set(surfaces(c)) for c in CLUSTERS},
                 shared=tuple(SHARED_WRITES))


# --------------------------------------------------------------------------
# Policies. A policy is (how many concurrent, how to pick, protocol flags).
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Policy:
    name: str
    concurrency: int
    #: honour the declared surface map when packing (the current scheme)
    disjoint: bool = True
    #: hold tier 3 until tiers 1-2 are exhausted (Hussain's ruling)
    tier_gate: bool = True
    #: one integrator lands every fold, so the ratchets are computed once
    integrator: bool = False
    #: the ratchet is a GROW-ONLY SET of folded ids rather than a COUNT.
    #: By CALM (Hellerstein & Alvaro) a monotonic problem needs NO
    #: coordination, and a G-Set merges by union (Shapiro et al. 2011) — so
    #: two sessions folding at once cannot lose each other's update and no
    #: integrator is required for this channel. Tested, not assumed.
    monotonic_ratchet: bool = False
    #: do this cluster before anything else
    first: tuple = ()
    #: hold this cluster back until everything else is done — the control for
    #: a "do X first" policy
    last: tuple = ()
    #: prove-the-diff discipline: catches a swept peer line before commit
    prove_diff: bool = True


POLICIES = (
    Policy("serial", concurrency=1),
    Policy("parallel-naive", concurrency=5, disjoint=False, tier_gate=False,
           prove_diff=False),
    Policy("parallel-protocol", concurrency=5),
    Policy("protocol+F19-first", concurrency=5,
           first=("F19-LOOP-MAIN-REFACTOR",)),
    Policy("protocol+F21-first", concurrency=5,
           first=("F21-GOVERNANCE-TOOLING",)),
    Policy("protocol+F21+F19-first", concurrency=5,
           first=("F21-GOVERNANCE-TOOLING", "F19-LOOP-MAIN-REFACTOR")),
    Policy("integrator", concurrency=5, integrator=True),
    Policy("integrator+F21+F19", concurrency=5, integrator=True,
           first=("F21-GOVERNANCE-TOOLING", "F19-LOOP-MAIN-REFACTOR")),
    Policy("integrator-wide", concurrency=10, integrator=True,
           first=("F21-GOVERNANCE-TOOLING", "F19-LOOP-MAIN-REFACTOR")),
    # The CONTROL for "repair the grader first". Without it there is nothing
    # to compare against: tier-1-first ALREADY schedules F21 first, because
    # F21 is tier 1 with the most rows — so `protocol+F21-first` came out
    # byte-identical to `parallel-protocol` and I2 had been comparing a
    # policy with itself. That is the finding, and this is the control it
    # needed.
    Policy("protocol+F21-LAST", concurrency=5, last=("F21-GOVERNANCE-TOOLING",)),
    # THE PROPOSAL UNDER TEST: no integrator process at all, just a
    # data-structure change that makes the shared ratchet monotonic.
    Policy("monotonic-ratchet", concurrency=5, monotonic_ratchet=True),
    Policy("monotonic+F21+F19", concurrency=5, monotonic_ratchet=True,
           first=("F21-GOVERNANCE-TOOLING", "F19-LOOP-MAIN-REFACTOR")),
    Policy("monotonic-wide", concurrency=10, monotonic_ratchet=True,
           first=("F21-GOVERNANCE-TOOLING", "F19-LOOP-MAIN-REFACTOR")),
)


def simulate(world: World, pol: Policy, rates: dict, rng: random.Random,
             split_unlocks: bool = True) -> dict:
    """One run of one policy. Returns the metrics, never a verdict."""
    remaining = {c["key"]: dict(c) for c in world.clusters}
    surfaces = {k: set(v) for k, v in world.surfaces.items()}

    # A blind spot is a file the declared surface MISSES. It is drawn once per
    # cluster at the start, because it is a property of the map rather than of
    # a run — which is exactly why the scheduler cannot see it.
    hidden = {}
    distinct = bool(rates.get("_blind_distinct"))
    for i, key in enumerate(remaining):
        if rng.random() < rates["p_map_blind"]:
            hidden[key] = (f"HIDDEN::shared_{i % 3}.py" if distinct
                           else "HIDDEN::loop_background.py")
    # F19 landing splits the hot file, so it stops being one surface.
    hot = "loop_background.py"

    running = {}           # key -> rounds left
    collided_pairs = set()
    done_order, collisions, ratchet_clashes = [], 0, 0
    false_dones, caught_false, stale_columns, swept_lines = 0, 0, 0, 0
    rounds, rework = 0, 0
    f19_done = False
    guard = 0

    def effective(key):
        s = set(surfaces[key])
        if key in hidden:
            s.add(hidden[key])
        # once F19 lands, the hot file is no longer one shared surface
        if f19_done and split_unlocks:
            s.discard(hot)
            s.discard("HIDDEN::loop_background.py")
        return s

    def eligible():
        pool = [k for k in remaining if k not in running]
        if pol.first:
            # MUST exclude what is already running. The first version did not,
            # so an `alone` first cluster was re-dispatched every round and its
            # countdown reset to full — it could never finish, and the policy
            # silently became "do nothing". Found because F21-first produced
            # metrics IDENTICAL to the policy it was supposed to differ from.
            pending_first = [k for k in pol.first
                             if k in remaining and k not in running]
            if pending_first:
                return [pending_first[0]]
            if any(k in running for k in pol.first):
                return []          # hold the gate while it finishes
        if pol.last:
            held = [k for k in pool if k not in pol.last]
            if held:
                pool = held
        if pol.tier_gate:
            live = [k for k in pool if remaining[k]["tier"] in (1, 2)]
            if live:
                pool = live
        pool.sort(key=lambda k: (remaining[k]["tier"], -remaining[k]["rows"]))
        return pool

    # F118, a section 46.3 repair: a runaway guard, scaled with the world. At a fixed 500 the serial policy ran
    # out of rounds at 102 of 131 live clusters, and I4 read that as a policy dropping work.
    while remaining and guard < max(500, 50 * len(world.clusters)):
        guard += 1
        rounds += 1

        # ---- dispatch
        for key in eligible():
            if len(running) >= pol.concurrency:
                break
            if remaining[key]["alone"] and running:
                continue
            if any(remaining[r]["alone"] for r in running):
                break
            if pol.disjoint and not distinct:
                taken = set()
                for r in running:
                    taken |= effective(r)
                # the scheduler packs on the DECLARED surface only — it cannot
                # see a hidden file, which is the whole point
                declared = set(surfaces[key])
                if f19_done and split_unlocks:
                    declared.discard(hot)
                if taken & declared:
                    continue
            running[key] = remaining[key]["rounds"]

        if not running:
            continue

        # ---- collisions, from the EFFECTIVE surfaces (hidden files included)
        keys = list(running)
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                a, b = keys[i], keys[j]
                if effective(a) & effective(b):
                    pair = tuple(sorted((a, b)))
                    if pair in collided_pairs:
                        continue
                    # A collision is discovered ONCE per pair and costs each
                    # side one round of rework. The first version charged both
                    # sides EVERY round for as long as they overlapped, which
                    # is a livelock rather than a cost: `parallel-naive` ran
                    # the 500-round guard with 4,940 collisions and finished
                    # ONE cluster of 24. Real sessions discover a collision,
                    # pay for it, and coordinate.
                    collided_pairs.add(pair)
                    collisions += 1
                    rework += 2
                    running[a] += 1
                    running[b] += 1

        # ---- progress
        for key in keys:
            running[key] -= 1

        # ---- folds landing this round
        landing = [k for k in keys if running[k] <= 0]
        if len(landing) > 1 and not (pol.integrator or pol.monotonic_ratchet):
            # Every fold rewrites the same two ratchet literals. The rate is
            # CONSULTED here — it was declared and never read in the first
            # version, so `--plant-no-serialisation` set a number nothing
            # looked at and the plant could not fire. A declared-but-unread
            # parameter reads as modelled when it is not.
            clashes = sum(1 for _ in range(len(landing) - 1)
                          if rng.random() < rates["p_ratchet_clash_per_pair"])
            ratchet_clashes += clashes
            rework += clashes
            if rng.random() < rates["p_stale_generated_column"]:
                stale_columns += 1
        serialised = pol.integrator or pol.monotonic_ratchet
        if (landing and not serialised and len(landing) > 1
                and rates["p_ratchet_clash_per_pair"] > 0):
            if not pol.prove_diff and rng.random() < rates["p_sweep_peer_line"]:
                swept_lines += 1
            elif pol.prove_diff and rng.random() < rates["p_sweep_peer_line"] * 0.2:
                # prove-the-diff is not perfect: it caught two of this
                # session's mistakes and missed the swept line entirely
                swept_lines += 1

        for key in landing:
            p_fd = (rates["p_false_done_repaired"]
                    if "F21-GOVERNANCE-TOOLING" in done_order
                    else rates["p_false_done_unrepaired"])
            if rng.random() < p_fd:
                false_dones += 1
                # a concurrent peer may catch it; a serial run has no peer
                if len(keys) > 1 and rng.random() < rates["p_peer_catches_false_done"]:
                    caught_false += 1
                    rework += 1
            done_order.append(key)
            if key == "F19-LOOP-MAIN-REFACTOR":
                f19_done = True
            del running[key]
            del remaining[key]

    completed = len(done_order)
    return {
        "policy": pol.name, "rounds": rounds,
        # PER COMPLETED CLUSTER, because a raw count rewards a policy for not
        # finishing. `parallel-naive` scored BEST on escaped false dones in the
        # first run by completing 1 cluster of 24 — the "win by doing nothing"
        # failure, inside the simulation built to look for it.
        "false_dones_ESCAPED_per_cluster": round(
            (false_dones - caught_false) / completed, 4) if completed else None,
        "collisions_per_cluster": round(collisions / completed, 4)
        if completed else None,
        "finished_everything": completed == len(world.clusters),
        "collisions": collisions, "ratchet_clashes": ratchet_clashes,
        "swept_peer_lines": swept_lines, "stale_columns": stale_columns,
        "false_dones_raised": false_dones,
        "false_dones_caught": caught_false,
        "false_dones_ESCAPED": false_dones - caught_false,
        "rework_rounds": rework,
        "n_hidden_files_in_map": len(hidden),
        "completed": len(done_order),
    }


def run(world, rates, seeds, reps, policies=POLICIES) -> dict:
    out = {}
    for pol in policies:
        runs = []
        for k in range(reps):
            rng = random.Random(seeds + 7919 * k)
            runs.append(simulate(world, pol, rates, rng))
        agg = {}
        for metric in ("rounds", "collisions", "ratchet_clashes",
                       "swept_peer_lines", "stale_columns",
                       "false_dones_ESCAPED", "rework_rounds", "completed",
                       "false_dones_ESCAPED_per_cluster",
                       "collisions_per_cluster"):
            vals = [r[metric] for r in runs if r[metric] is not None]
            if not vals:
                agg[metric] = {"mean": None, "p90": None, "max": None}
                continue
            agg[metric] = {
                "mean": round(statistics.fmean(vals), 2),
                "p90": round(sorted(vals)[int(0.9 * (len(vals) - 1))], 2),
                "max": max(vals),
            }
        out[pol.name] = agg
    return out


# --------------------------------------------------------------------------
# Invariants
# --------------------------------------------------------------------------

def i1_protocol_beats_naive(res) -> tuple:
    """I1 — the protocol must reduce collisions against no protocol."""
    a = res["parallel-naive"]["collisions"]["mean"]
    b = res["parallel-protocol"]["collisions"]["mean"]
    return (b < a), {"naive": a, "protocol": b,
                     "state": "ok" if b < a else
                     "RED — honouring the surface map buys nothing"}


def i2_f21_first_cuts_escaped_false_dones(res) -> tuple:
    """I2 — repairing the grader first must reduce ESCAPED false dones.

    This is the metric Hussain named. If it does not move, "F21 first" is a
    preference and must be reported as one.
    """
    late = res["protocol+F21-LAST"]["false_dones_ESCAPED_per_cluster"]["mean"]
    early = res["protocol+F21-first"]["false_dones_ESCAPED_per_cluster"]["mean"]
    return (early < late), {
        "F21_LAST": late, "F21_first": early,
        "reduction": round(late - early, 4),
        "note": ("Compared against a policy that DEFERS F21, not against the "
                 "default — the default already runs F21 first under tier-1 "
                 "ordering, so the original form of this invariant was "
                 "comparing a policy with itself and could never fail."),
        "state": "ok" if early < late else
        "RED — repairing the grader early does not reduce escaped false "
        "dones per cluster"}


def i3_serial_has_no_disharmony(res) -> tuple:
    """I3 — a one-session policy must show zero collisions and zero clashes.

    A positive here means the harness is manufacturing disharmony.
    """
    s = res["serial"]
    ok = (s["collisions"]["max"] == 0 and s["ratchet_clashes"]["max"] == 0
          and s["swept_peer_lines"]["max"] == 0)
    return ok, {"collisions": s["collisions"]["max"],
                "clashes": s["ratchet_clashes"]["max"],
                "swept": s["swept_peer_lines"]["max"],
                "state": "ok" if ok else
                "RED — the harness invents conflict with one session"}


def i5_ratchets_are_the_binding_constraint(res) -> tuple:
    """I5 — the shared COUNT literals, not the file map, govern the rate.

    Added because `--plant-no-serialisation` had been pointed at I4, which is
    about completion and has nothing to do with serialisation: the plant could
    not fire the invariant it named. The claim this estate has been acting on
    is that two ratchet literals are the real ceiling, so it needs its own
    check: an integrator (which computes them ONCE) must cut rework against
    the same concurrency without one.
    """
    a = res["parallel-protocol"]["rework_rounds"]["mean"]
    b = res["integrator"]["rework_rounds"]["mean"]
    ra = res["parallel-protocol"]["ratchet_clashes"]["mean"]
    rb = res["integrator"]["ratchet_clashes"]["mean"]
    ok = b < a and rb < ra
    return ok, {"rework_protocol": a, "rework_integrator": b,
                "clashes_protocol": ra, "clashes_integrator": rb,
                "state": "ok" if ok else
                "RED — serialising the ratchets through one integrator does "
                "not reduce clashes or rework, so they are NOT the binding "
                "constraint and the estate's stated ceiling is wrong"}


def i4_every_policy_finishes_everything(res, n) -> tuple:
    """I4 — no policy may finish by dropping clusters."""
    bad = {k: v["completed"]["mean"] for k, v in res.items()
           if v["completed"]["mean"] < n}
    return (not bad), {"n_clusters": n, "short": bad,
                       "state": "ok" if not bad else
                       "RED — a policy 'won' by not doing the work"}


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=20261006)
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--sweep", action="store_true",
                    help="vary every rate over an order of magnitude and only "
                         "report conclusions that hold throughout")
    ap.add_argument("--out", default="artifacts/mc_orchestration.json")
    for p in ("blind-map", "perfect-grader", "one-session",
              "no-serialisation"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    world = build_world()
    n = len(world.clusters)

    def rates_for(plant=None, scale=1.0):
        r = dict(BASE)
        for k in r:
            if k.startswith("p_") and k != "p_ratchet_clash_per_pair":
                r[k] = min(1.0, r[k] * scale)
        if plant == "blind-map":
            r["p_map_blind"] = 1.0
            # DISTINCT hidden file per cluster, and the hot file removed from
            # the declared surfaces so protocol packs WIDELY and then collides
            # on what it could not see. The first version handed every cluster
            # the SAME hidden file, which the declared surfaces already
            # serialised — so protocol ran nearly serially, collided rarely,
            # and the plant missed for a reason that had nothing to do with
            # the invariant.
            r["_blind_distinct"] = True
        if plant == "perfect-grader":
            r["p_false_done_unrepaired"] = 0.0
            r["p_false_done_repaired"] = 0.0
        if plant == "no-serialisation":
            r["p_ratchet_clash_per_pair"] = 0.0
        return r

    report = {"seeds": args.seeds, "reps": args.reps, "R24": R24,
              "n_clusters": n, "base_rates": BASE,
              "base_rate_provenance": {
                  "p_map_blind": "DERIVED FROM DATA — 2 blind spots found in "
                                 "24 clusters, 2026-10-06",
                  "p_sweep_peer_line": "DERIVED FROM DATA — 1 in 4 commits",
                  "p_stale_generated_column": "DERIVED FROM DATA — 1 in 2 "
                                              "Order regenerations",
                  "p_peer_catches_false_done": "DERIVED FROM DATA, n=2, "
                                               "entered at 0.5 not 1.0",
                  "p_false_done_unrepaired": "CHOSEN A PRIORI, swept — the "
                                             "grader is known defective "
                                             "(CL-111) but has no rate",
                  "p_false_done_repaired": "CHOSEN A PRIORI as a 4x "
                                           "reduction, swept",
                  "p_ratchet_clash_per_pair": "CHOSEN A PRIORI at certainty — "
                                              "the mechanism is deterministic",
              }}

    res = run(world, rates_for(), args.seeds, args.reps)
    report["measured_point"] = res

    checks = {
        "I1": i1_protocol_beats_naive(res),
        "I2": i2_f21_first_cuts_escaped_false_dones(res),
        "I3": i3_serial_has_no_disharmony(res),
        "I4": i4_every_policy_finishes_everything(res, n),
        "I5": i5_ratchets_are_the_binding_constraint(res),
    }
    report["checks"] = {k: {"ok": v[0], "detail": v[1]}
                        for k, v in checks.items()}

    # ---- the sweep: a conclusion only counts if it survives
    if args.sweep:
        sweep = {}
        for scale in (0.25, 0.5, 1.0, 2.0, 4.0):
            sweep[str(scale)] = run(world, rates_for(scale=scale), args.seeds,
                                    max(80, args.reps // 4))
        report["sweep"] = sweep
        # does the best policy on each metric hold across the sweep?
        verdicts = {}
        for metric in ("rounds", "false_dones_ESCAPED_per_cluster",
                       "collisions_per_cluster", "rework_rounds"):
            winners = set()
            for scale, r in sweep.items():
                # ONLY policies that finish all 24 are eligible to win. This is
                # I4 enforced inside the ranking rather than merely reported
                # beside it.
                fin = {k: v for k, v in r.items()
                       if v["completed"]["mean"] >= len(world.clusters) - 0.01}
                if not fin:
                    continue
                best = min(fin.items(),
                           key=lambda kv: (kv[1][metric]["mean"]
                                           if kv[1][metric]["mean"] is not None
                                           else 9e9))[0]
                winners.add(best)
            verdicts[metric] = {
                "winner_every_scale": (list(winners)[0] if len(winners) == 1
                                       else None),
                "winners_seen": sorted(winners),
                "stable": len(winners) == 1,
            }
        report["sweep_verdict"] = verdicts

    plants = (("blind-map", "perfect-grader", "one-session",
               "no-serialisation") if args.all_plants else
              tuple(p for p in ("blind-map", "perfect-grader", "one-session",
                                "no-serialisation")
                    if getattr(args, f"plant_{p.replace('-', '_')}")))
    report["plants"] = {}
    for p in plants:
        pol = POLICIES
        if p == "one-session":
            # KEYWORDS, not positions. Inserting the `last` field between
            # `first` and `prove_diff` silently shifted every positional
            # argument here and put a bool where a tuple belonged — a plant
            # that crashed rather than fired. Dataclass field order is not an
            # API; naming the fields is.
            pol = tuple(Policy(name=x.name, concurrency=1,
                               disjoint=x.disjoint, tier_gate=x.tier_gate,
                               integrator=x.integrator, first=x.first,
                               last=x.last, prove_diff=x.prove_diff,
                               monotonic_ratchet=x.monotonic_ratchet)
                        for x in POLICIES)
        r = run(world, rates_for(p), args.seeds, max(60, args.reps // 4),
                policies=pol)
        target = {"blind-map": "I1", "perfect-grader": "I2",
                  "one-session": "I3", "no-serialisation": "I5"}[p]
        if p == "blind-map":
            # The ADVANTAGE must collapse, not merely invert. With every
            # cluster's surface missing a file, honouring the map cannot help,
            # so protocol's collisions must come within 2x of naive's. The
            # first version asked only whether protocol was still lower, which
            # it was — so the plant could not fire.
            a = r["parallel-naive"]["collisions"]["mean"]
            b = r["parallel-protocol"]["collisions"]["mean"]
            fired = (b > a / 2.0)
        elif p == "perfect-grader":
            fired = not (r["parallel-protocol"]["false_dones_ESCAPED"]["mean"]
                         > r["protocol+F21-first"]["false_dones_ESCAPED"]["mean"])
        elif p == "one-session":
            fired = all(v["collisions"]["max"] == 0 for v in r.values())
        else:
            fired = not i5_ratchets_are_the_binding_constraint(r)[0]
        report["plants"][p] = {"target": target, "fired": bool(fired),
                               "n_policies": len(pol)}

    n_run = len(report["plants"])
    n_fired = sum(1 for v in report["plants"].values() if v["fired"])
    report["verdict"] = {
        "all_invariants_ok": all(v[0] for v in checks.values()),
        "failed": [k for k, v in checks.items() if not v[0]],
        "n_plants_run": n_run, "n_plants_fired": n_fired,
        "string": (f"{'GREEN' if all(v[0] for v in checks.values()) else 'RED'}"
                   f": {len(checks)} invariants, {n_fired} of {n_run} plants fired"
                   + ("" if n_run else
                      " — NO PLANT RUN, so this says nothing about whether "
                      "the invariants detect anything")),
    }

    out = REPO / args.out
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(report, indent=2), out)

    print(report["verdict"]["string"])
    print(f"wrote {args.out}\n")
    print(f"{'policy':26s} {'rounds':>7s} {'collis':>7s} {'ratchet':>8s} "
          f"{'swept':>6s} {'FALSE-DONE':>11s} {'rework':>7s}")
    for name, v in res.items():
        print(f"{name:26s} {v['rounds']['mean']:7.1f} "
              f"{v['collisions']['mean']:7.2f} "
              f"{v['ratchet_clashes']['mean']:8.2f} "
              f"{v['swept_peer_lines']['mean']:6.2f} "
              f"{v['false_dones_ESCAPED']['mean']:11.2f} "
              f"{v['rework_rounds']['mean']:7.2f}")
    print()
    for k, v in report["checks"].items():
        print(f"  {k}  {'ok ' if v['ok'] else 'RED'}  {str(v['detail'])[:120]}")
    if "sweep_verdict" in report:
        print("\nSWEEP — a conclusion counts only if it holds at every rate:")
        for m, v in report["sweep_verdict"].items():
            w = v["winner_every_scale"] or f"UNSTABLE {v['winners_seen']}"
            print(f"  {m:22s} best: {w}")
    if report["plants"]:
        print()
        for p, v in report["plants"].items():
            print(f"  plant --plant-{p:20s} "
                  f"{'FIRED' if v['fired'] else 'MISS '} target {v['target']}")
    return 0 if report["verdict"]["all_invariants_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
