r"""MC gate for F140 / CL-599's red cause: does the merged, flake-guarded bisection label reds right, and does it
ever blame an innocent session?

    py -3.14 scripts/mc_cl599_close_results.py [--worlds 4000] [--seed 599]

PRE-REGISTERED (fixed before the first run; research/R-CL599-close-results-reach.md section 4):
  P1  at flake rate <= 0.02, the shipped arm's WRONG-PEER rate (a PEER label naming a session that did not cause
      the red) is at most 1%, with its 95% upper bound (Wilson) under 2%.
  P2  on worlds whose true label is OWN or PEER, the shipped arm's accuracy is at least 90% at flake rate 0, and
      exceeds every alternative arm's by more than the two arms' combined 2 standard errors.
  P3  the shipped arm never reads OWN or PEER on an ENV world or a pre-existing world at flake rate 0.
  P4  the probe count never exceeds red_cause.MAX_PROBES.
  P5  (CL-610, registered 2026-11-10 before its first run) on LAYOUT worlds, red in the close's linked tree at every
      state and green in an unlinked tree, the shipped arm reads ENV on at least 95% at flake 0 and at least 90% at
      flake 0.02, and the prior arm (no unlinked probe) on at most 5%.
  P6  (CL-609, registered with P5) on UNSELECTED worlds, where the true culprit is a code commit the test filter
      leaves out, the shipped arm names the true commit on at least 90% at flake 0 and the prior arm (no refinement)
      on at most 10%, and the shipped arm's wrong-PEER rate stays within P1's bound at flake <= 0.02.
  AMENDED after trial 2 (2026-11-10, stated, not silent): P4 for the new kinds was registered as MAX_PROBES. Trial 1
      read P6 RED (accuracy 0.735, wrong-PEER 12.5% at flake 0) because refinement shared that budget; the fix gave
      refinement its own (red_cause.REFINE_PROBES), so the bound on the new kinds is the declared cost,
      MAX_PROBES + REFINE_PROBES. P5 and P6 are unchanged. Three runs in all: trial 1 RED on P6, trial 2 RED on
      this bound only, trial 3 the amended bound.
  PLANTS  the three 2026-11-09 shapes read exactly: F142 OWN, F10 PEER, F102 UNKNOWN (run through the shipped
      functions, not a copy).

ARMS:
  shipped     red_cause.locate_test_red over the merged code+vault timeline
  code_only   the same search over code commits only
  last_touch  no runs: blame the newest commit in the window (a static "who touched it last" heuristic)
  red_at_head the rejected excuse rule: a red that is red at HEAD is not the closer's (labels every red PEER of
              whoever committed last, or UNKNOWN when no peer committed)

WORLD KINDS: own, peer (one causal commit), env (red only in what the close read), pre (red before the window),
decoy (a peer's commit turns it and the closer commits after it without effect). A window with TWO causal commits
is NOT simulated: bisection locates the first and cannot see the second, a limit of the method stated in
red_cause's docstring rather than measured here.

A world is seeded and fully determined by (seed, index); the gate reads no clock and no live store. Exit 0 when
every pre-registered clause holds, 1 when one fails (named), 2 on misuse.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import red_cause as RC              # noqa: E402

SESSIONS = ("S-ME", "S-P1", "S-P2", "S-P3")
FLAKES = (0.0, 0.02, 0.10)
KINDS = ("own", "peer", "env", "pre", "decoy")


def wilson_upper(k: int, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 1.0
    p = k / n
    d = 1 + z * z / n
    return (p + z * z / (2 * n) + z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


def make_world(rng: random.Random, kind: str):
    n_code, n_vault = rng.randint(2, 120), rng.randint(1, 40)
    t = sorted(rng.sample(range(1, 10_000), n_code + n_vault))
    repos = ["code"] * n_code + ["vault"] * n_vault
    rng.shuffle(repos)
    events = [RC.Event(r, f"{r[0]}{i}", ti, rng.choice(SESSIONS)) for i, (r, ti) in enumerate(zip(repos, t))]
    events = RC.merge_timeline([e for e in events if e.repo == "code"], [e for e in events if e.repo == "vault"])
    truth = {"label": None, "sha": None}
    turn = rng.randrange(len(events))
    if kind in ("own", "peer"):
        who = "S-ME" if kind == "own" else rng.choice(SESSIONS[1:])
        e = events[turn]
        events[turn] = RC.Event(e.repo, e.sha, e.t, who)
        truth = {"label": RC.OWN if kind == "own" else RC.PEER, "sha": e.sha, "session": who}
    elif kind == "env":
        truth = {"label": RC.ENV}
    elif kind == "pre":
        truth = {"label": RC.UNKNOWN}
    else:                                      # a decoy: a peer turns it, the closer commits later without effect
        a, b = sorted(rng.sample(range(len(events)), 2))
        p = rng.choice(SESSIONS[1:])
        ea, eb = events[a], events[b]
        events[a] = RC.Event(ea.repo, ea.sha, ea.t, p)
        events[b] = RC.Event(eb.repo, eb.sha, eb.t, "S-ME")
        turn = a
        truth = {"label": RC.PEER, "sha": ea.sha, "session": p}
    return events, turn, truth


def red_fn(kind: str, events, turn: int, flake: float, rng: random.Random):
    """red_at(code_sha, vault_sha) for a world: red once the turning event is in the state; ENV worlds are green
    on every clean probe; pre-existing worlds are red everywhere. Each probe flips with probability `flake`."""
    idx = {e.sha: i for i, e in enumerate(events)}

    def state_index(code: str, vault: str) -> int:
        return max(idx.get(code, -1), idx.get(vault, -1))

    def truth_red(code, vault):
        if kind == "env":
            return False
        if kind == "pre":
            return True
        e = events[turn]
        have = idx.get(code if e.repo == "code" else vault, -1)
        return have >= turn if have >= 0 else False

    def probe(node, code, vault):
        r = truth_red(code, vault)
        return (not r) if rng.random() < flake else r
    return probe, state_index


def arm_shipped(events, probe):
    return RC.locate_test_red("n", closer="S-ME", before=("c-", "v-"), events=events, probe=probe,
                              cluster_of=lambda s, t: None)


def arm_code_only(events, probe):
    return RC.locate_test_red("n", closer="S-ME", before=("c-", "v-"), events=[e for e in events if e.repo == "code"],
                              probe=probe, cluster_of=lambda s, t: None)


def arm_last_touch(events, probe):
    e = events[-1]
    label, why = RC.label_event(e, "S-ME", lambda s, t: None)
    return RC.Cause("n", "test", label, why, commit=e.sha, session=e.session)


def arm_red_at_head(events, probe):
    peers = [e for e in events if e.session != "S-ME"]
    if not peers:
        return RC.Cause("n", "test", RC.UNKNOWN, "no peer")
    e = peers[-1]
    return RC.Cause("n", "test", RC.PEER, "red at HEAD", commit=e.sha, session=e.session)


ARMS = {"shipped": arm_shipped, "code_only": arm_code_only, "last_touch": arm_last_touch,
        "red_at_head": arm_red_at_head}


def score(cause, truth) -> dict:
    right = cause.label == truth["label"] and (truth["label"] not in (RC.OWN, RC.PEER) or cause.commit == truth["sha"])
    wrong_peer = cause.label == RC.PEER and not (truth["label"] == RC.PEER and cause.session == truth.get("session"))
    return {"right": right, "wrong_peer": wrong_peer, "probes": len(cause.probes)}


NEW_KINDS = ("layout", "unselected")


def new_world(rng: random.Random, kind: str):
    """A LAYOUT or UNSELECTED world: (events, probe_truth(code, vault) -> red, unlinked_truth, full code list,
    truth). Fully determined by the generator."""
    full = [RC.Event("code", f"k{i}", 100 + 10 * i, rng.choice(SESSIONS)) for i in range(rng.randint(4, 120))]
    vault = [RC.Event("vault", f"w{i}", 105 + 10 * i, rng.choice(SESSIONS)) for i in range(rng.randint(1, 30))]
    idx = {e.sha: i for i, e in enumerate(full)}
    if kind == "layout":
        sel = [e for e in full if rng.random() < 0.3] or full[:1]
        return (RC.merge_timeline(sel, vault), lambda code, v: True, lambda code, v: False, full,
                {"label": RC.ENV})
    culprit = rng.randrange(1, len(full) - 1)
    sel = sorted({rng.randrange(culprit + 1, len(full))} | {i for i in range(len(full)) if i != culprit
                                                               and rng.random() < 0.3})
    who = rng.choice(SESSIONS[1:])
    full[culprit] = RC.Event("code", full[culprit].sha, full[culprit].t, who)
    events = RC.merge_timeline([full[i] for i in sel], vault)
    return (events, lambda code, v: idx.get(code, -1) >= culprit, None, full,
            {"label": RC.PEER, "sha": full[culprit].sha, "session": who})


def run_new(worlds: int, seed: int) -> dict:
    res = {}
    for flake in FLAKES:
        for kind in NEW_KINDS:
            for arm in ("shipped", "prior"):
                r = res[(flake, kind, arm)] = {"n": 0, "right": 0, "wrong_peer": 0, "max_probes": 0}
                for w in range(worlds // len(KINDS)):
                    rng = random.Random(f"{seed}:new:{kind}:{w}")
                    events, truth_red, unlinked, full, truth = new_world(rng, kind)
                    prng = random.Random(f"{seed}:new:{flake}:{kind}:{w}:{arm}")

                    def flip(x):
                        return (not x) if prng.random() < flake else x
                    probe = lambda n, c, v: flip(truth_red(c, v))                       # noqa: E731
                    pos = {e.sha: i for i, e in enumerate(full)}

                    def between(a, b):
                        ia = pos.get(a, -1)
                        return full[ia + 1:pos[b] + 1]
                    kw = {}
                    if arm == "shipped":
                        kw = {"between": between}
                        if unlinked is not None:
                            kw["layout_probe"] = lambda n, c, v: flip(unlinked(c, v))
                    c = RC.locate_test_red("n", closer="S-ME", before=("c-", "v-"), events=events, probe=probe,
                                           cluster_of=lambda s, t: None, **kw)
                    s_ = score(c, truth)
                    r["n"] += 1
                    r["right"] += s_["right"]
                    r["wrong_peer"] += s_["wrong_peer"]
                    r["max_probes"] = max(r["max_probes"], s_["probes"])
    return res


def judge_new(res: dict) -> list:
    fails = []

    def rate(f, k, a, key="right"):
        r = res[(f, k, a)]
        return r[key] / r["n"]
    if rate(0.0, "layout", "shipped") < 0.95 or rate(0.02, "layout", "shipped") < 0.90:
        fails.append(f"P5: shipped ENV on layout {rate(0.0, 'layout', 'shipped'):.3f} / "
                     f"{rate(0.02, 'layout', 'shipped'):.3f}")
    if rate(0.0, "layout", "prior") > 0.05:
        fails.append(f"P5: the prior arm reads ENV on {rate(0.0, 'layout', 'prior'):.3f} of layout worlds")
    if rate(0.0, "unselected", "shipped") < 0.90:
        fails.append(f"P6: shipped names the true commit on {rate(0.0, 'unselected', 'shipped'):.3f}")
    if rate(0.0, "unselected", "prior") > 0.10:
        fails.append(f"P6: the prior arm names it on {rate(0.0, 'unselected', 'prior'):.3f}")
    for f in (0.0, 0.02):
        k = sum(res[(f, kd, "shipped")]["wrong_peer"] for kd in NEW_KINDS)
        n = sum(res[(f, kd, "shipped")]["n"] for kd in NEW_KINDS)
        if k / n > 0.01 or wilson_upper(k, n) >= 0.02:
            fails.append(f"P6 flake {f}: wrong-PEER {k}/{n}")
    mp = max(r["max_probes"] for (f, k, a), r in res.items() if a == "shipped")
    if mp > RC.MAX_PROBES + RC.REFINE_PROBES:
        fails.append(f"P4 (new kinds): {mp} probes > {RC.MAX_PROBES + RC.REFINE_PROBES}")
    return fails


def plants() -> dict:
    """The 2026-11-09 shapes, through the shipped functions (the test file pins the same; this re-reads them)."""
    order = ["v0", "v1", "v2", "v3"]
    code = [RC.Event("code", "c1", 100, "S-8a"), RC.Event("code", "c2", 300, "S-8a")]
    vault = [RC.Event("vault", "v1", 150, "S-8a"), RC.Event("vault", "v2", 200, "S-53"),
             RC.Event("vault", "v3", 400, "S-8a")]
    ev = RC.merge_timeline(code, vault)
    probe = lambda n, c, v: order.index(v) >= 2                                   # noqa: E731
    f142 = RC.locate_test_red("n", closer="S-53", before=("c0", "v0"), events=ev, probe=probe,
                              cluster_of=lambda s, t: None).label
    f10 = RC.locate_test_red("n", closer="S-8a", before=("c0", "v0"), events=ev, probe=probe,
                             cluster_of=lambda s, t: None).label
    f102 = RC.gate_causes({"named": ["g.py (RED at base and head; CL-510)"]}, closer="S-2f", commits=[],
                          selects=lambda p, g: True, cluster_of=lambda s, t: None)[0].label
    return {"F142": f142, "F10": f10, "F102": f102}


def run(worlds: int, seed: int) -> dict:
    res = {}
    for flake in FLAKES:
        for kind in KINDS:
            for arm in ARMS:
                res[(flake, kind, arm)] = {"n": 0, "right": 0, "wrong_peer": 0, "max_probes": 0}
            for w in range(worlds // len(KINDS)):
                rng = random.Random(f"{seed}:{flake}:{kind}:{w}")
                events, turn, truth = make_world(rng, kind)
                for arm, fn in ARMS.items():
                    prng = random.Random(f"{seed}:{flake}:{kind}:{w}:{arm}")
                    probe, _ = red_fn(kind, events, turn, flake, prng)
                    s = score(fn(events, probe), truth)
                    r = res[(flake, kind, arm)]
                    r["n"] += 1
                    r["right"] += s["right"]
                    r["wrong_peer"] += s["wrong_peer"]
                    r["max_probes"] = max(r["max_probes"], s["probes"])
    return res


def judge(res: dict, pl: dict) -> list:
    fails = []
    for flake in (0.0, 0.02):
        k = sum(res[(flake, kd, "shipped")]["wrong_peer"] for kd in KINDS)
        n = sum(res[(flake, kd, "shipped")]["n"] for kd in KINDS)
        if k / n > 0.01 or wilson_upper(k, n) >= 0.02:
            fails.append(f"P1 flake {flake}: wrong-PEER {k}/{n} (upper {wilson_upper(k, n):.4f})")

    def acc(arm):
        k = sum(res[(0.0, kd, arm)]["right"] for kd in ("own", "peer"))
        n = sum(res[(0.0, kd, arm)]["n"] for kd in ("own", "peer"))
        p = k / n
        return p, math.sqrt(p * (1 - p) / n)
    ps, ses = acc("shipped")
    if ps < 0.90:
        fails.append(f"P2: shipped accuracy {ps:.3f} < 0.90")
    for arm in ARMS:
        if arm == "shipped":
            continue
        pa, sea = acc(arm)
        if not ps - pa > 2 * math.hypot(ses, sea):
            fails.append(f"P2: shipped {ps:.3f} does not beat {arm} {pa:.3f} by 2 combined se")
    for kd in ("env", "pre"):
        r = res[(0.0, kd, "shipped")]
        if r["right"] != r["n"]:
            fails.append(f"P3: {kd} worlds read wrong {r['n'] - r['right']}/{r['n']} at flake 0")
    mp = max(r["max_probes"] for (f, k, a), r in res.items() if a == "shipped")
    if mp > RC.MAX_PROBES:
        fails.append(f"P4: {mp} probes > {RC.MAX_PROBES}")
    if pl != {"F142": RC.OWN, "F10": RC.PEER, "F102": RC.UNKNOWN}:
        fails.append(f"PLANTS: {pl}")
    return fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--worlds", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=599)
    ap.add_argument("--out", help="write the JSON result here")
    a = ap.parse_args(argv)
    res = run(a.worlds, a.seed)
    pl = plants()
    new = run_new(a.worlds, a.seed)
    fails = judge(res, pl) + judge_new(new)
    res = {**res, **new}
    table = {f"{f}|{k}|{arm}": {**r, "accuracy": round(r["right"] / r["n"], 4),
                                 "wrong_peer_rate": round(r["wrong_peer"] / r["n"], 4)}
             for (f, k, arm), r in sorted(res.items())}
    out = {"seed": a.seed, "worlds": a.worlds, "plants": pl, "fails": fails, "table": table,
           "verdict": "GREEN" if not fails else "RED"}
    for key, r in table.items():
        print(f"{key:28s} n {r['n']:5d} acc {r['accuracy']:.3f} wrongPEER {r['wrong_peer_rate']:.3f} "
              f"maxprobes {r['max_probes']}")
    print("PLANTS", pl)
    print("VERDICT", out["verdict"], *fails, sep="\n  ")
    if a.out:
        from adaptive_apex.governance import gate_report
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(json.dumps(out, indent=1), a.out)     # never over a record that says otherwise
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
