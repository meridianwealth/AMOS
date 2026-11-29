"""MONTE CARLO over WAVE PLANNING — phase split, ready-first, function claims.

Hussain, 2026-10-09 (verbatim): *"wave 1 is good as it gives me multiple
cluster to build. all the waves after that are single clusters. what i need is
waves 2,3,4..etc to have proper waves created as well which can then maybe
change once wave 1 is finished. i dont want the session to sit idle while im
solving rulings. So if let's say my ruling is blocking the whole wave 1, i
should be able to put wave 2 in motion and we can then start doing wave 1 once
our backlog is covered."*

THE PROPOSAL UNDER TEST (break-tested, not adopted by this script):
  1. PHASE SPLIT — the fix drill's research stations claim no hub code; only
     the build/fold station claims.
  2. READY-FIRST — a ruling-blocked cluster holds no claim; waves pack ready
     clusters and re-pack when a ruling lands.
  3. FUNCTION CLAIMS on the hub file `scripts/loop_background.py`, declared at
     build start and enforced by a claim lock.

POLICIES — every one runs through the SAME `simulate()` on the SAME world and
seeds (common random numbers: ruling arrivals, durations and under-declared
functions are drawn per cluster before any policy runs), so a policy cannot
win by being simulated differently:
  P0  today: `fold_clusters.waves()` as packed, a barrier between waves, a
      whole-cluster file claim held from first station to fold
  P1  ready-first only: no barrier; a cluster starts only when ruling-free and
      file-claim-free; the claim is held from first station to fold
  P2  P1 + phase split: research claims nothing; a build claims files (the hub
      as one file); blocked clusters may do stations 1-3 only (station 4's
      refusal: "no cluster is researched around an un-ruled premise")
  P2o P2 with station 4's refusal LIFTED (research before the ruling, redone
      in part when the ruling moves the premise) - Hussain's question, not a
      design this script adopts
  P3  P2 + function-level hub claims, a lock that ENFORCES them (an
      under-declared function is a wait, never a concurrent edit)
  P3h P3 on the HONOUR system (declared, not enforced)
  P3s P3 + ROW SPLIT: a blocked cluster's ruling-free rows build as a partial
      fold now, the blocked rows after their ruling

PROVENANCE OF EVERY PARAMETER (R1):
  * clusters, tiers, `alone`, open rows, file surfaces, wave order: DERIVED
    from `tools/fold_clusters.py` (read-only import) on the day of the snapshot
  * which rows are ruling-blocked: DERIVED from `adaptive_apex/alerts/rulings.py`
    `queue()`, exactly as `fold_clusters.py --blockers` reads it
  * HUB_FUNCTIONS: DERIVED BY READING each open row's Where cell against the
    current `loop_background.py` AST (2026-10-09). A mechanical derivation was
    tried first and REFUTED (spurious and missing functions; 10 Where cells
    cite pre-refactor LINE NUMBERS) - which is itself why claims must be
    declared at build time and cannot be pre-computed into a wave plan
  * p_underdeclare = 0.5: DERIVED FROM DATA, n=4 - of the four attributable
    commits to `loop_background.py` since the F19 refactor (9440a34, 4720237,
    63f614e, 54eef37; 346b10c is a whole-tree WIP and excluded), two touched an
    existing function their rows' Where cells did not name. Tiny N, swept 0..1
  * spine weights for an under-declared function: DERIVED FROM DATA - the
    same commits plus 33 commits over the file's life: judge_survivor and
    run_cell_pipeline are the post-refactor spines
  * durations, ruling cadence, re-verify and attribution costs: CHOSEN A
    PRIORI (no store records station durations; `data/alerts/rulings.jsonl`
    does not exist and the sitting's `done` list is empty), every one swept
  * station 1-3 share of research 0.35: CHOSEN A PRIORI, swept

WHAT IS NOT MODELLED: whether a fix is correct; context exhaustion; the
semantic coupling between two DIFFERENT hub functions beyond the suite
attribution cost (judge_survivor is called by run_cell_pipeline).

Usage:
    py -3.14 scripts/mc_wave_claims.py                 # base point, fixed seeds
    py -3.14 scripts/mc_wave_claims.py --sweep         # one-at-a-time sweeps
    py -3.14 scripts/mc_wave_claims.py --git-proof     # two-session commit test in a TEMP repo
    py -3.14 scripts/mc_wave_claims.py --plant-...     # see R24
    add --write to record under artifacts/wave_claims_2026-10-09/
    add --live to re-derive the world from the register instead of the snapshot
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from adaptive_apex.governance import git_env  # noqa: E402

ART = REPO / "artifacts" / "wave_claims_2026-10-09"
HUB = "loop_background.py"

R24 = {
    "red": [
        "--plant-blind-claims: every hub build under-declares (p_underdeclare "
        "1.0) and the claim lock does NOT enforce. I2 RED - P3 records "
        "conflicting concurrent hub edits, which proves its zero comes from the "
        "enforcement and not from the counter being blind.",
        "--plant-skip-reverify: the build-start re-verify is scoped to the "
        "DECLARED functions only. I3 RED - stale research reaches a build "
        "uncaught, which proves the re-verify must diff the whole hub file.",
        "--plant-one-session: S = 1. I6 RED - function claims no longer beat "
        "file claims on makespan, which proves their gain comes from "
        "concurrency on the hub and not from the harness. (I1 stays GREEN at "
        "S = 1, by measurement: the barrier idles even one session.)",
        "--plant-all-ready: no row is ruling-blocked. I5 RED - the ruling-idle "
        "share of P0 goes to zero, which proves the measured ruling idle is "
        "caused by the blocked rows and not by the barrier alone.",
    ],
    "green": [
        "the base point on the live snapshot (20 clusters, 10 ruling-blocked, "
        "measured p_underdeclare 0.5), all policies on the same seeds; six "
        "invariants.",
    ],
    "same_path": (
        "Every policy and every plant runs through the same simulate() over the "
        "same pre-drawn world; a plant changes one parameter of that world."),
    "seeds": {
        "fixed": [20261009, 20261010],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

#: Hub functions each cluster's open rows name, READ against the current AST
#: (2026-10-09). `module::X` is a module-level symbol (a claimable name);
#: the import block is NOT claimable - it is a shared append region.
HUB_FUNCTIONS = {
    "F03": ["prepare_instrument", "needs_reask", "module::MIN_HISTORY"],
    "F04": ["hunt_plan", "run_cell_pipeline", "module::EFFECTS", "module::KU_HYPS"],
    "F05": ["run_cell_pipeline", "module::EFFECTS"],
    "F06": ["judge_survivor", "_class_dial_measure"],
    "F07": ["prepare_instrument"],
    "F09": ["judge_survivor", "log"],
    "F10": ["cost_blocks_for", "prepare_instrument", "run_cell_pipeline",
            "module::CLASS_COST"],
    "F12": ["judge_survivor", "run_cell_pipeline"],
    "F13": ["judge_survivor", "run_cell_pipeline"],
    "F14": ["prepare_instrument"],
    "F15": ["hunt_plan", "main", "judge_survivor", "module::EFFECTS"],
    "F17": ["judge_survivor"],
    "F22": ["class_dial", "cost_blocks_for", "module::LIVE_LAG"],
    "F29": ["prepare_instrument", "run_cell_pipeline", "main"],
    "F38": ["_class_dial_measure", "class_dial"],
    "F60": ["_forward_regime"],
}
#: DERIVED FROM DATA (post-refactor commits; see the docstring).
SPINE = (("judge_survivor", 0.45), ("run_cell_pipeline", 0.35),
         ("prepare_instrument", 0.20))

BASE = dict(
    S=4,                    # concurrent sessions; swept 1..8
    research_h=3.0,         # a priori: stations 1-6 for a 1-row cluster
    build_h=2.5,            # a priori: build + prove for a 1-row cluster
    per_row=0.35,           # a priori: each further open row adds 35%
    sigma=0.4,              # a priori: lognormal spread of a duration
    st13=0.35,              # a priori: share of research in stations 1-3
    ruling_gap_h=24.0,      # a priori: mean hours between sittings; swept 6..72
    q_answer=0.6,           # a priori: a sitting answers a pending ruling
    p_underdeclare=0.5,     # DERIVED FROM DATA, n=4
    p_blind_file=0.25,      # DERIVED FROM DATA, n=4 (4720237 named no hub)
    p_material=0.35,        # a priori: a changed surface moves the design
    redo_frac=0.4,          # a priori: share of research redone when it does
    reverify_frac=0.15,     # a priori: station-1 re-run at build start
    handoff_frac=0.10,      # a priori: a new session reads the research note
    fold_h=0.25,            # a priori: the shared write set, serialised
    attrib_h=0.4,           # a priori: suite attribution on HEAD+mine export
    p_attrib_other=0.3,     # a priori: concurrent builds, different files
    p_ruling_redo=0.35,     # a priori: a ruling moves an open premise (P2o)
    split_overhead=0.25,    # a priori: a partial fold's extra fold work (P3s)
    reverify_scope="file",  # "file" (the design) or "declared" (the plant)
    commit_check=True,      # the claim lock checks the STAGED diff's functions
    enforce=True,           # the claim lock refuses an edit outside the claim
    tier_gate_research=False,  # the ruling read as gating BUILDS only
)

POLICIES = ("P0", "P1", "P2", "P2o", "P3", "P3h", "P3s")
DT = 0.1


# --------------------------------------------------------------------------
# the world
# --------------------------------------------------------------------------

def derive_world() -> dict:
    """Read-only: clusters, blocked rows, surfaces and today's wave order."""
    sys.path.insert(0, str(REPO / "tools"))
    import fold_clusters as FC                      # noqa: E402
    from adaptive_apex.alerts import rulings as RL  # noqa: E402
    from adaptive_apex.governance.vault_path import vault_root
    vault = str(vault_root())
    q = RL.queue(str(REPO), vault)
    qids = {str(getattr(i, "item_id", None) or getattr(i, "id", "?")) for i in q}
    live, done = FC.open_rows(), FC.done_keys()
    order = [c.key for w in FC.waves() for c in w]
    waves = [[c.key for c in w] for w in FC.waves()]
    out = []
    for c in FC.CLUSTERS:
        if c.key in done:
            continue
        o = list(FC.open_in(c, live))
        out.append(dict(key=c.key, short=c.key[:3], tier=c.tier, alone=c.alone,
                        open=o, blocked=[r for r in o if f"CL-{r}" in qids],
                        surface=sorted(FC.surfaces(c, open_only=True))))
    return dict(clusters=out, waves=waves, order=order, queue_size=len(qids))


def load_world(live: bool) -> dict:
    snap = ART / "snapshot.json"
    if not live and snap.exists():
        return json.loads(snap.read_text(encoding="utf-8"))
    return derive_world()


def draw(world: dict, P: dict, seed: int) -> dict:
    """Everything random, drawn ONCE per seed, before any policy runs."""
    rng = random.Random(seed)
    sittings, t = [], 0.0
    while t < 5000:
        t += rng.expovariate(1.0 / P["ruling_gap_h"])
        sittings.append(t)
    per = {}
    for c in world["clusters"]:
        n = len(c["open"])
        scale = 1 + P["per_row"] * (n - 1)
        R = P["research_h"] * scale * math.exp(rng.gauss(0, P["sigma"]))
        B = P["build_h"] * scale * math.exp(rng.gauss(0, P["sigma"]))
        # each blocked row's ruling lands at the first sitting that answers it
        unblock = 0.0
        row_unblock = {}
        for r in c["blocked"]:
            k = 0
            while rng.random() > P["q_answer"]:
                k += 1
            row_unblock[r] = sittings[min(k + int(rng.random() * 2), len(sittings) - 1)]
            unblock = max(unblock, row_unblock[r])
        hub = HUB in c["surface"]
        declared = list(HUB_FUNCTIONS.get(c["short"], [])) if hub else []
        extra = None
        u = rng.random()
        if hub and u < P["p_underdeclare"]:
            extra = _spine(rng)
        elif (not hub) and u < P["p_blind_file"]:
            extra = _spine(rng)
        per[c["key"]] = dict(R=R, B=B, unblock=unblock, extra=extra,
                             extra_at=rng.random(), declared=declared,
                             materials=[rng.random() for _ in range(8)],
                             attrib=[rng.random() for _ in range(8)],
                             ruling_moves=rng.random() < P["p_ruling_redo"])
    return per


def _spine(rng) -> str:
    u, acc = rng.random(), 0.0
    for name, w in SPINE:
        acc += w
        if u < acc:
            return name
    return SPINE[-1][0]


# --------------------------------------------------------------------------
# claims
# --------------------------------------------------------------------------

def file_claim(c: dict) -> set:
    return set(c["surface"])


def fn_claim(c: dict, declared: list) -> set:
    s = {f for f in c["surface"] if f != HUB}
    s |= {f"{HUB}::{f}" for f in declared}
    return s


def true_touch(c: dict, d: dict) -> set:
    """What the build REALLY edits: function level on the hub."""
    s = {f for f in c["surface"] if f != HUB}
    fns = set(d["declared"])
    if d["extra"]:
        fns.add(d["extra"])
    s |= {f"{HUB}::{f}" for f in fns}
    return s


def overlaps(a: set, b: set) -> bool:
    """File-level `loop_background.py` overlaps every `loop_background.py::f`."""
    if a & b:
        return True
    ha = HUB in a or any(x.startswith(HUB + "::") for x in a)
    hb = HUB in b or any(x.startswith(HUB + "::") for x in b)
    if ha and hb and (HUB in a or HUB in b):
        return True
    return False


# --------------------------------------------------------------------------
# the simulation
# --------------------------------------------------------------------------

def simulate(world: dict, P: dict, per: dict, policy: str) -> dict:
    split = policy == "P3s"
    phase_split = policy in ("P2", "P2o", "P3", "P3h", "P3s")
    fn_level = policy in ("P3", "P3h", "P3s")
    enforce = policy in ("P3", "P3s") and P["enforce"]
    open_research = policy == "P2o"
    order = {k: i for i, k in enumerate(world["order"])}

    # units of work: a cluster, or (P3s) a ready part and a blocked part
    units = []
    for c in world["clusters"]:
        d = per[c["key"]]
        n = len(c["open"])
        nb = len(c["blocked"])
        if split and 0 < nb < n:
            fr = (n - nb) / n
            units.append(dict(c=c, d=d, key=c["key"] + "/ready", frac=fr,
                              unblock=0.0, part="ready"))
            units.append(dict(c=c, d=d, key=c["key"] + "/blocked", frac=1 - fr,
                              unblock=d["unblock"], part="blocked",
                              overhead=P["split_overhead"]))
        else:
            units.append(dict(c=c, d=d, key=c["key"], frac=1.0,
                              unblock=d["unblock"] if c["blocked"] else 0.0, part="whole"))
    for u in units:
        R, B = u["d"]["R"] * u["frac"], u["d"]["B"] * u["frac"]
        if u.get("overhead"):
            B += u["d"]["B"] * u["overhead"]
        u.update(R13=R * P["st13"], R46=R * (1 - P["st13"]), B=B,
                 state="todo", researched_at=None, seen_versions=None,
                 holder=None, need=0.0, task=None, extra_hit=False,
                 done_at=None, research_session=None)

    wave_of = {}
    for i, w in enumerate(world["waves"]):
        for k in w:
            wave_of[k] = i
    versions = {}            # surface element -> number of folds that touched it
    active_builds = {}       # unit key -> (claim set, true set)
    held_whole = {}          # P0/P1: unit key -> claim held from first station
    fold_free_at = 0.0
    sessions = [None] * P["S"]
    last_unit = [None] * P["S"]
    t = 0.0
    m = dict(idle_ruling=0.0, idle_claim=0.0, idle_barrier=0.0, idle_other=0.0,
             conflicts=0, conflict_pairs=set(), rework_events=0, rework_h=0.0,
             stale_uncaught=0, attrib_events=0, waits_claim=0.0,
             tier_violations=0, alone_violations=0, ruling_redo=0, makespan=None,
             deadlock_aborts=0, deadlock_lost_h=0.0, stale_caught_at_commit=0)
    waiting = set()
    t12_left = lambda: any(u["state"] != "done" and u["c"]["tier"] in (1, 2) for u in units)
    cur_wave = 0

    def claim_of(u):
        if fn_level:
            extra = [u["d"]["extra"]] if u.get("know_extra") else []
            return fn_claim(u["c"], u["d"]["declared"] + extra)
        return file_claim(u["c"])

    def claimable(u, extra=None):
        mine = claim_of(u) if extra is None else extra
        for k, (cl, _) in active_builds.items():
            if k != u["key"] and overlaps(mine, cl):
                return False
        for k, cl in held_whole.items():
            if k != u["key"] and overlaps(mine, cl):
                return False
        return True

    def alone_ok(u):
        others = [k for k in list(active_builds) + list(held_whole) if k != u["key"]]
        if u["c"]["alone"]:
            return not others
        return not any(x["c"]["alone"] and (x["key"] in active_builds or x["key"] in held_whole)
                       for x in units)

    def gate_ok(u, for_build=True):
        if u["c"]["tier"] == 3 and (for_build or P["tier_gate_research"]):
            return not t12_left()
        return True

    def ready(u):
        return t >= u["unblock"]

    def pick(si):
        nonlocal cur_wave
        prio = lambda u: (u["c"]["tier"], order.get(u["c"]["key"], 99), u["key"])
        if policy == "P0":
            while cur_wave < len(world["waves"]) and all(
                    u["state"] == "done" for u in units if wave_of.get(u["c"]["key"]) == cur_wave):
                cur_wave += 1
            cands = [u for u in units if wave_of.get(u["c"]["key"]) == cur_wave
                     and u["state"] in ("todo", "waiting_ruling_ready", "paused") and u["holder"] is None]
            for u in sorted(cands, key=prio):
                if u["state"] == "todo":
                    return ("whole_start", u)
                if u["state"] == "waiting_ruling_ready" and ready(u):
                    return ("whole_resume", u)
            return None
        if policy == "P1":
            for u in sorted(units, key=prio):
                if u["state"] == "todo" and ready(u) and gate_ok(u) and alone_ok(u) and claimable(u):
                    return ("whole_start", u)
            return None
        # phase-split policies: builds first, then research
        for u in sorted(units, key=prio):
            if (u["state"] == "researched" and ready(u) and u["holder"] is None
                    and gate_ok(u) and alone_ok(u) and claimable(u)):
                return ("build", u)
        for u in sorted(units, key=lambda u: (not ready(u), prio(u))):
            if u["holder"] is not None:
                continue
            if not gate_ok(u, for_build=False):
                continue
            if u["state"] == "todo":
                return ("r13", u)
            if u["state"] == "r13_done" and (ready(u) or open_research):
                return ("r46", u)
        return None

    def classify_idle():
        live = [u for u in units if u["state"] != "done"]
        if not live:
            return None
        if policy == "P0":
            inwave = [u for u in live if wave_of.get(u["c"]["key"]) == cur_wave]
            if inwave and all(not ready(u) or u["holder"] is not None for u in inwave):
                return "idle_ruling" if any(not ready(u) for u in inwave) else "idle_barrier"
            return "idle_barrier"
        free = [u for u in live if u["holder"] is None
                and u["state"] not in ("building", "researching", "in_progress")]
        if not free:
            return "idle_other"           # everything left is in a peer's hands
        if any(ready(u) for u in free):
            return "idle_claim"           # ready work exists, a claim or gate holds it
        return "idle_ruling"              # all that is left waits on a ruling

    steps = 0
    while any(u["state"] != "done" for u in units):
        steps += 1
        if steps > 200000:
            raise RuntimeError("simulation did not terminate")
        # sessions pick work
        for si in range(P["S"]):
            if sessions[si] is not None:
                continue
            got = pick(si)
            if got is None:
                k = classify_idle()
                if k:
                    m[k] += DT
                continue
            kind, u = got
            u["holder"] = si
            if kind in ("whole_start", "whole_resume"):
                u["state"] = "in_progress"
            if kind == "whole_start":
                held_whole[u["key"]] = file_claim(u["c"])
                u["task"] = "w13"; u["need"] = u["R13"]
            elif kind == "whole_resume":
                held_whole[u["key"]] = file_claim(u["c"])
                u["task"] = "w46"; u["need"] = u["R46"]
            elif kind == "r13":
                u["state"] = "researching"
                u["task"] = "r13"; u["need"] = u["R13"]
            elif kind == "r46":
                u["state"] = "researching"
                u["task"] = "r46"; u["need"] = u["R46"]
                u["pre_ruling"] = not ready(u)
            elif kind == "build":
                need = u["B"]
                if last_unit[si] != u["key"]:
                    need += u["d"]["R"] * u["frac"] * P["handoff_frac"]
                # station-1 re-verify at build start
                scope = (file_claim(u["c"]) if P["reverify_scope"] == "file"
                         else fn_claim(u["c"], u["d"]["declared"]))
                truly = true_touch(u["c"], u["d"])
                seen = u["seen_versions"] or {}
                changed_scope = [e for e in versions if versions[e] != seen.get(e, 0)
                                 and any(overlaps({e}, {s}) for s in scope)]
                changed_true = [e for e in versions if versions[e] != seen.get(e, 0)
                                and e in truly]
                if changed_scope:
                    need += u["d"]["R"] * u["frac"] * P["reverify_frac"]
                    if u["d"]["materials"][len(changed_scope) % 8] < P["p_material"]:
                        need += u["d"]["R"] * u["frac"] * P["redo_frac"]
                        m["rework_events"] += 1
                        m["rework_h"] += u["d"]["R"] * u["frac"] * P["redo_frac"]
                elif changed_true:
                    # an element the build touches but never claimed (a blind
                    # touch) moved since the research. Only a COMMIT-TIME check
                    # of the staged diff's touched functions can see it.
                    if fn_level and P["commit_check"]:
                        m["stale_caught_at_commit"] += 1
                        need += u["d"]["R"] * u["frac"] * P["reverify_frac"]
                        if u["d"]["materials"][0] < P["p_material"]:
                            need += (u["d"]["R"] * u["frac"] * P["redo_frac"]
                                     + u["B"] * 0.3)       # late: build work lost too
                            m["rework_events"] += 1
                    else:
                        m["stale_uncaught"] += 1
                if u.get("pre_ruling_done") and u["d"]["ruling_moves"]:
                    m["ruling_redo"] += 1               # the ruling moved the premise
                    need += u["R46"] * 0.5
                    m["rework_h"] += u["R46"] * 0.5
                if u["c"]["tier"] == 3 and t12_left():
                    m["tier_violations"] += 1
                u["task"] = "build"; u["need"] = need
                u["state"] = "building"
                active_builds[u["key"]] = (claim_of(u), true_touch(u["c"], u["d"]))
                u["build_start_need"] = need
            sessions[si] = u
        # alone check
        live_b = list(active_builds) + list(held_whole)
        if any(x["c"]["alone"] for x in units if x["key"] in live_b) and len(set(live_b)) > 1:
            m["alone_violations"] += 1
        # conflicting concurrent edits: TRUE touch sets of active edits
        editing = {}
        for k, (cl, tr) in active_builds.items():
            u = next(x for x in units if x["key"] == k)
            done_frac = 1 - u["need"] / max(u["build_start_need"], 1e-9)
            tt = set(tr)
            reached = u["extra_hit"] if fn_level else done_frac >= u["d"]["extra_at"]
            if u["d"]["extra"] and not reached:
                tt.discard(f"{HUB}::{u['d']['extra']}")      # not reached yet
            editing[k] = tt
        for k, cl in held_whole.items():
            u = next(x for x in units if x["key"] == k)
            if u["task"] in ("w13", "w46"):
                continue
            editing[k] = true_touch(u["c"], u["d"])
        ks = sorted(editing)
        for i, a in enumerate(ks):
            for b in ks[i + 1:]:
                if editing[a] & editing[b] and (a, b) not in m["conflict_pairs"]:
                    m["conflict_pairs"].add((a, b))
                    m["conflicts"] += 1
        # progress
        for si in range(P["S"]):
            u = sessions[si]
            if u is None:
                continue
            if u["task"] == "build" and u["d"]["extra"] and fn_level and not u["extra_hit"]:
                done_frac = 1 - u["need"] / max(u["build_start_need"], 1e-9)
                if done_frac >= u["d"]["extra_at"]:
                    want = {f"{HUB}::{u['d']['extra']}"}
                    if enforce and not claimable(u, extra=want):
                        holders = [k for k, (cl, _) in active_builds.items()
                                   if k != u["key"] and overlaps(want, cl)]
                        if any(k in waiting for k in holders):
                            # a CYCLE: two builds each wait on the other's claim.
                            # The later-started build yields: claims released,
                            # its build hours lost, back to the researched queue.
                            m["deadlock_aborts"] += 1
                            m["deadlock_lost_h"] += u["build_start_need"] - u["need"]
                            active_builds.pop(u["key"], None); waiting.discard(u["key"])
                            u["state"] = "researched"; u["holder"] = None
                            u["know_extra"] = True; u["extra_hit"] = True   # declared on retry
                            sessions[si] = None; last_unit[si] = u["key"]
                            continue
                        waiting.add(u["key"])
                        m["waits_claim"] += DT
                        continue                      # wait for the lock
                    waiting.discard(u["key"])
                    u["extra_hit"] = True
                    cl, tr = active_builds[u["key"]]
                    active_builds[u["key"]] = (cl | want if enforce else cl, tr)
            u["need"] -= DT
            if u["need"] > 1e-9:
                continue
            # task finished
            if u["task"] == "w13":
                if not ready(u):
                    u["state"] = "waiting_ruling_ready"; u["holder"] = None
                    held_whole.pop(u["key"], None); sessions[si] = None
                    last_unit[si] = u["key"]
                    continue
                u["task"] = "w46"; u["need"] = u["R46"]
                continue
            if u["task"] == "w46":
                # the whole-claim policies build straight on, claim still held
                held_whole.pop(u["key"], None)
                u["task"] = "build"; u["need"] = u["B"]; u["build_start_need"] = u["B"]
                active_builds[u["key"]] = (file_claim(u["c"]), true_touch(u["c"], u["d"]))
                continue
            if u["task"] == "fold":
                for e in true_touch(u["c"], u["d"]):
                    versions[e] = versions.get(e, 0) + 1
                versions[HUB] = versions.get(HUB, 0) + (1 if any(
                    e.startswith(HUB) for e in true_touch(u["c"], u["d"])) else 0)
                u["state"] = "done"; u["done_at"] = t; u["holder"] = None
                held_whole.pop(u["key"], None); active_builds.pop(u["key"], None)
                sessions[si] = None; last_unit[si] = u["key"]
                continue
            if u["task"] == "r13":
                u["state"] = "r13_done"; u["holder"] = None; sessions[si] = None
                last_unit[si] = u["key"]
                continue
            if u["task"] == "r46":
                u["pre_ruling_done"] = bool(u.get("pre_ruling"))
                u["state"] = "researched"; u["holder"] = None; sessions[si] = None
                u["seen_versions"] = dict(versions)
                last_unit[si] = u["key"]
                continue
            if u["task"] == "build":
                # attribution: another uncommitted build live in my prove step
                others = [k for k in active_builds if k != u["key"]]
                hub_mine = any(e.startswith(HUB) for e in active_builds[u["key"]][1])
                pay = False
                for j, k in enumerate(others):
                    hub_other = any(e.startswith(HUB) for e in active_builds[k][1])
                    if (hub_mine and hub_other) or u["d"]["attrib"][j % 8] < P["p_attrib_other"]:
                        pay = True
                if pay:
                    m["attrib_events"] += 1
                    u["task"] = "attrib"; u["need"] = P["attrib_h"]
                    continue
                u["task"] = "prefold"; u["need"] = DT / 2
                continue
            if u["task"] in ("attrib", "prefold"):
                start = max(t, fold_free_at)
                fold_free_at = start + P["fold_h"]
                u["task"] = "fold"; u["need"] = fold_free_at - t
                continue
        t += DT
    m["makespan"] = round(t, 2)
    m["conflict_pairs"] = sorted("|".join(p) for p in m["conflict_pairs"])
    for k in ("idle_ruling", "idle_claim", "idle_barrier", "idle_other", "rework_h", "waits_claim"):
        m[k] = round(m[k], 2)
    m["idle_total"] = round(m["idle_ruling"] + m["idle_claim"] + m["idle_barrier"]
                            + m["idle_other"], 2)
    # concurrency profile: hours with >= 2 builds live is not tracked; units done
    m["units"] = len(units)
    return m


def run_point(world, P, seeds, policies=POLICIES) -> dict:
    out = {p: [] for p in policies}
    for s in seeds:
        per = draw(world, P, s)
        for p in policies:
            out[p].append(simulate(world, P, per, p))
    summ = {}
    for p, ms in out.items():
        summ[p] = {k: round(statistics.mean(m[k] for m in ms), 2)
                   for k in ("makespan", "idle_total", "idle_ruling", "idle_claim",
                             "idle_barrier", "conflicts", "rework_events", "rework_h",
                             "stale_uncaught", "attrib_events", "waits_claim",
                             "tier_violations", "alone_violations", "ruling_redo",
                             "deadlock_aborts", "deadlock_lost_h",
                             "stale_caught_at_commit")}
        summ[p]["makespan_p90"] = round(sorted(m["makespan"] for m in ms)[int(0.9 * (len(ms) - 1))], 2)
    return summ


# --------------------------------------------------------------------------
# static packing: what the WAVE PLAN looks like under each claim granularity
# --------------------------------------------------------------------------

def static_waves(world: dict, ready_only: bool, fn_level: bool) -> list:
    cs = [c for c in world["clusters"] if not (ready_only and c["blocked"])]
    def claim(c):
        if fn_level:
            return fn_claim(c, HUB_FUNCTIONS.get(c["short"], []) if HUB in c["surface"] else [])
        return file_claim(c)
    order = {k: i for i, k in enumerate(world["order"])}
    out = []
    for phase in ((1, 2), (3,)):
        g = sorted([c for c in cs if c["tier"] in phase and not c["alone"]],
                   key=lambda c: (c["tier"], order.get(c["key"], 99)))
        while g:
            w, taken = [], []
            for c in list(g):
                if any(overlaps(claim(c), x) for x in taken):
                    continue
                w.append(c["short"]); taken.append(claim(c)); g.remove(c)
            out.append(w)
        out += [[c["short"]] for c in cs if c["alone"] and c["tier"] in phase]
    return out


# --------------------------------------------------------------------------
# the two-session commit proof, in a THROWAWAY repo
# --------------------------------------------------------------------------

def git_proof() -> dict:
    """Two sessions, ONE working tree, HEAD-plus-mine blobs. Never the live tree:
    the hub file is read from the live repo with `git show HEAD:` and every
    write goes to a temporary repository that is deleted afterwards."""
    base = subprocess.run(["git", "show", "HEAD:scripts/loop_background.py"], cwd=REPO,
                          capture_output=True, text=True, encoding="utf-8", env=git_env.scrubbed()).stdout
    base = base.replace("\r\n", "\n")
    res = {}

    def g(d, *a, env=None, check=True):
        e = git_env.scrubbed(); e.update(env or {})
        r = subprocess.run(["git", *a], cwd=d, capture_output=True, text=True,
                           encoding="utf-8", env=e)
        if check and r.returncode != 0:
            raise RuntimeError(f"git {a}: {r.stderr}")
        return r

    def anchored(text, edits):
        for old, new in edits:
            if text.count(old) != 1:
                raise ValueError(f"anchor matches {text.count(old)} times: {old[:50]!r}")
            text = text.replace(old, new)
        return text

    imp = next(ln for ln in base.splitlines()
               if ln.startswith("import scripts.run_specifications as rs")) + "\n"
    js = "def judge_survivor("
    fr = "def _forward_regime("
    A = [(imp, imp + "import json as _json_a  # session A\n"),
         (js, "# session A was here\n" + js)]
    B = [(imp, imp + "import json as _json_b  # session B\n"),
         (fr, "# session B was here\n" + fr)]
    # same function, disjoint lines: B2 edits judge_survivor's END
    js_next = "\ndef opening_split_str("
    B2 = [(js_next, "\n# session B2: judge_survivor tail edit" + js_next)]

    def commit(d, path, text, msg, old_head, private=True):
        p = Path(d) / ".tmpblob"
        p.write_text(text, encoding="utf-8", newline="\n")
        h = g(d, "hash-object", "-w", str(p)).stdout.strip()
        p.unlink()
        if private:
            idx = str(Path(d) / ".git" / "idx-private")
            env = {"GIT_INDEX_FILE": idx}
            g(d, "read-tree", old_head, env=env)
            g(d, "update-index", "--cacheinfo", f"100644,{h},{path}", env=env)
            tree = g(d, "write-tree", env=env).stdout.strip()
            new = g(d, "commit-tree", tree, "-p", old_head, "-m", msg).stdout.strip()
            r = g(d, "update-ref", "HEAD", new, old_head, check=False)
            return r.returncode == 0, new
        g(d, "update-index", "--cacheinfo", f"100644,{h},{path}")
        g(d, "commit", "-q", "-m", msg)
        return True, g(d, "rev-parse", "HEAD").stdout.strip()

    def fresh():
        d = tempfile.mkdtemp(prefix="wave_claims_git_")
        g(d, "init", "-q")
        g(d, "config", "user.email", "t@t"); g(d, "config", "user.name", "t")
        g(d, "config", "core.autocrlf", "false")
        f = Path(d) / "lb.py"
        f.write_text(base, encoding="utf-8", newline="\n")
        g(d, "add", "lb.py"); g(d, "commit", "-q", "-m", "base")
        return d, f

    def head_text(d):
        return g(d, "show", "HEAD:lb.py").stdout

    import shutil
    import stat

    def _rm(path):
        def onerr(fn, pth, _exc):            # git writes its objects read-only
            os.chmod(pth, stat.S_IWRITE)
            fn(pth)
        shutil.rmtree(path, onexc=onerr)
    # case 1: disjoint functions, adjacent import inserts, sequential HEAD-plus-mine
    d, f = fresh()
    wt = anchored(anchored(base, A), B)             # both sessions' edits on disk
    f.write_text(wt, encoding="utf-8", newline="\n")
    h0 = g(d, "rev-parse", "HEAD").stdout.strip()
    okA, h1 = commit(d, "lb.py", anchored(head_text(d), A), "A", h0)
    okB, h2 = commit(d, "lb.py", anchored(head_text(d), B), "B", h1)
    final = head_text(d)
    res["case1_disjoint_functions_sequential"] = dict(
        a_committed=okA, b_committed=okB,
        head_has_A=("session A was here" in final and "_json_a" in final),
        head_has_B=("session B was here" in final and "_json_b" in final),
        head_equals_worktree=(final == wt))
    _rm(d)

    # case 2: B builds its blob from the OLD HEAD, A commits first
    for route in ("private_cas", "shared_index_commit"):
        d, f = fresh()
        f.write_text(wt, encoding="utf-8", newline="\n")
        h0 = g(d, "rev-parse", "HEAD").stdout.strip()
        stale_B = anchored(head_text(d), B)         # built before A lands
        okA, h1 = commit(d, "lb.py", anchored(head_text(d), A), "A", h0)
        if route == "shared_index_commit":
            g(d, "reset", "-q")                     # shared index at the new HEAD
            okB, h2 = commit(d, "lb.py", stale_B, "B", h1, private=False)
        else:
            okB, h2 = commit(d, "lb.py", stale_B, "B", h0)   # CAS on the OLD head
        final = head_text(d)
        res[f"case2_stale_base_{route}"] = dict(
            b_accepted=okB, head_has_A=("session A was here" in final),
            head_has_B=("session B was here" in final),
            a_lost=("session A was here" not in final))
        _rm(d)

    # case 3: B lifts its hunk WITH A's uncommitted line as context, commits first
    d, f = fresh()
    f.write_text(wt, encoding="utf-8", newline="\n")
    h0 = g(d, "rev-parse", "HEAD").stdout.strip()
    ctx_old = imp + "import json as _json_b  # session B\nimport json as _json_a  # session A\n"
    try:
        anchored(head_text(d), [(imp + "import json as _json_a  # session A\n", ctx_old)])
        refused = False
    except ValueError:
        refused = True
    res["case3_hunk_lifted_with_peer_context"] = dict(anchor_refused=refused)
    _rm(d)

    # case 4: SAME function, disjoint lines - textually clean, semantically unguarded
    d, f = fresh()
    wt4 = anchored(anchored(base, A), B2)
    f.write_text(wt4, encoding="utf-8", newline="\n")
    h0 = g(d, "rev-parse", "HEAD").stdout.strip()
    okA, h1 = commit(d, "lb.py", anchored(head_text(d), A), "A", h0)
    okB, h2 = commit(d, "lb.py", anchored(head_text(d), B2), "B2", h1)
    final = head_text(d)
    res["case4_same_function_disjoint_lines"] = dict(
        both_committed=okA and okB, head_equals_worktree=(final == wt4),
        detected_by_git=False)
    _rm(d)
    return res


# --------------------------------------------------------------------------
# invariants and main
# --------------------------------------------------------------------------

def invariants(base: dict, plants: dict) -> dict:
    b = base
    inv = {}
    inv["I1_phase_split_cuts_idle"] = b["P2"]["idle_total"] < b["P0"]["idle_total"]
    inv["I2_enforced_fn_claims_no_conflicts"] = b["P3"]["conflicts"] == 0
    # the DESIGN (P3: file-scoped re-verify + the lock's commit-time check)
    inv["I3_stale_research_always_caught"] = b["P3"]["stale_uncaught"] == 0
    inv["I4_tier_gate_and_alone_honoured"] = all(
        b[p]["tier_violations"] == 0 and b[p]["alone_violations"] == 0 for p in b)
    inv["I5_ruling_idle_present_today"] = b["P0"]["idle_ruling"] > 0
    inv["I6_function_claims_shorten_makespan"] = b["P3"]["makespan"] < b["P2"]["makespan"]
    return inv


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--n", type=int, default=40, help="seeds per point (derived from each fixed seed)")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--git-proof", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--plant-blind-claims", action="store_true")
    ap.add_argument("--plant-skip-reverify", action="store_true")
    ap.add_argument("--plant-one-session", action="store_true")
    ap.add_argument("--plant-all-ready", action="store_true")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    world = load_world(a.live)
    if a.plant_all_ready:
        for c in world["clusters"]:
            c["blocked"] = []
    P = dict(BASE)
    if a.plant_blind_claims:
        P["p_underdeclare"] = 1.0
        P["enforce"] = False
    if a.plant_skip_reverify:
        P["reverify_scope"] = "declared"
        P["commit_check"] = False
    if a.plant_one_session:
        P["S"] = 1
    roots = a.seed or R24["seeds"]["fixed"]
    seeds = [r * 1000 + i for r in roots for i in range(a.n // len(roots))]
    out = dict(world_summary=dict(
        clusters=len(world["clusters"]),
        blocked=[c["short"] for c in world["clusters"] if c["blocked"]],
        hub=[c["short"] for c in world["clusters"] if HUB in c["surface"]]),
        params=P, seeds=dict(roots=roots, n=len(seeds)))
    out["static_waves"] = {
        "today_file_all": static_waves(world, False, False),
        "ready_only_file": static_waves(world, True, False),
        "ready_only_function": static_waves(world, True, True),
        "all_function": static_waves(world, False, True),
    }
    demand = {}
    for c in world["clusters"]:
        if HUB in c["surface"]:
            for f in HUB_FUNCTIONS.get(c["short"], []):
                demand.setdefault(f, []).append(c["short"] + ("*" if c["blocked"] else ""))
    out["hub_function_demand"] = dict(sorted(demand.items(), key=lambda kv: -len(kv[1])))
    base = run_point(world, P, seeds)
    out["base"] = base
    out["invariants"] = invariants(base, {})
    if a.sweep:
        sw = {}
        grid = dict(S=[2, 3, 4, 6, 8], ruling_gap_h=[6.0, 24.0, 72.0],
                    research_h=[1.5, 3.0, 6.0], p_underdeclare=[0.0, 0.25, 0.5, 0.75, 1.0],
                    p_material=[0.1, 0.35, 0.7], q_answer=[0.3, 0.6, 0.9],
                    attrib_h=[0.2, 0.4, 1.0], tier_gate_research=[False, True],
                    p_blind_file=[0.0, 0.25, 0.5])
        sseeds = seeds[: max(10, len(seeds) // 2)]
        for k, vals in grid.items():
            for v in vals:
                Q = dict(P); Q[k] = v
                sw[f"{k}={v}"] = run_point(world, Q, sseeds)
        out["sweep"] = sw
    if a.git_proof:
        out["git_proof"] = git_proof()
    print(json.dumps({k: out[k] for k in ("world_summary", "static_waves", "hub_function_demand",
                                          "base", "invariants")},
                     indent=1))
    if a.sweep:
        print("\nSWEEP (mean makespan / idle_total / conflicts):")
        for k, v in out["sweep"].items():
            print(f"  {k:24s} " + "  ".join(
                f"{p}:{v[p]['makespan']:.0f}/{v[p]['idle_total']:.0f}/{v[p]['conflicts']:.1f}"
                for p in POLICIES))
    if a.git_proof:
        print(json.dumps(out["git_proof"], indent=1))
    if a.write:
        ART.mkdir(parents=True, exist_ok=True)
        snap = ART / "snapshot.json"
        if not snap.exists():
            snap.write_text(json.dumps(world, indent=1), encoding="utf-8")
        tag = "base"
        for f in ("plant_blind_claims", "plant_skip_reverify", "plant_one_session", "plant_all_ready"):
            if getattr(a, f):
                tag = f
        if a.sweep:
            tag += "_sweep"
        if a.git_proof:
            tag += "_git"
        (ART / f"results_{tag}.json").write_text(json.dumps(out, indent=1, default=str),
                                                  encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
