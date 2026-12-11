"""R-CL1409-1 gate: who may write a PIN, PARK or LIFT on the fabric's manual lane (F327 / CL-1409).

Pre-registration: research/R-CL1409-1-lane-writer.md section 9 (commit 8cd8fa6b), committed before this
file. Imports no estate module: the policies are rules, simulated over lane scenarios whose rates are chosen
a priori there. Exit 0 only if K1-K4 hold on every seed.

    py -3.14 scripts/mc_r_cl1409_1_lane_writer.py [--json] [--fresh N]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from dataclasses import dataclass

R24 = {
    "red": ["P-NOAUTH: O2R without the authority check: a rogue row is in force (ROGUE > 0 at r = 0.02)",
            "P-REPLAY: O2R without one use: a replayed authority is in force (ROGUE > 0)",
            "P-NOBIND: O2R without the patch-and-act binding: a mis-bound authority is in force (ROGUE > 0)",
            "P-RAW: O2R rows appended raw, not through FabricEntry: a malformed row stops the fabric (STOP > 0)",
            "P-NOLIFT: O2R without the LIFT act: a lift he intends cannot be applied (NOLIFT > 0)"],
    "green": ["O2R at f = 0: ROGUE 0, STOP 0, NOLIFT 0 in every world, seed, phi and r"],
    "same_path": "every policy, plant and the twin run world() on the same seeded event stream per world "
                 "(one Random per world, drawn identically); a plant is O2R with one guard removed",
    "seeds": {"fixed": [1409, 20261211], "fresh": "a 32-bit integer drawn from the OS at run time"},
    "PREREG": "8cd8fa6b",
}

T, PATCHES, WORLDS = 120, 48, 500
HIS_RATE, TERMINAL_P, REPLAY_RATE, MISBIND_RATE, MALFORMED_P, O4_REVIEW_LAG = 0.10, 0.2, 0.02, 0.02, 0.10, 3
PHIS, RS, FS = (0.5, 0.8, 1.0), (0.0, 0.02, 0.10), (0.0, 0.10)
NEUTRAL = "N"


@dataclass(frozen=True)
class Guards:
    auth: bool = True
    oneuse: bool = True
    bind: bool = True
    validated: bool = True
    lift: bool = True


FULL = Guards()
PLANTS = {"P-NOAUTH": Guards(auth=False), "P-REPLAY": Guards(oneuse=False), "P-NOBIND": Guards(bind=False),
          "P-RAW": Guards(validated=False), "P-NOLIFT": Guards(lift=False)}


def world(seed: int, *, policy: str, phi: float, r: float, f: float, guards: Guards = FULL) -> dict:
    """One world. The event stream is drawn from `ev` alone, identically for every policy; each policy's
    own coin flips (forgery, malformed rows) come from `own`, so policies differ only by their rules."""
    ev, own = random.Random(seed), random.Random(seed ^ 0x5EED)
    terminal = [ev.random() < TERMINAL_P for _ in range(T + 1)]
    intended: dict = {}
    actual: dict = {}
    source: dict = {}
    pending: list = []           # (tick, patch, state, src)
    authorities: list = []       # (patch, act) his rulings so far
    stopped: set = set()
    agree_miss = rogue = nolift = 0
    lags: list = []
    authority_policy = policy == "O2R"
    lift_ok = authority_policy and guards.lift

    def schedule(tick, patch, state, src):
        if tick <= T:
            pending.append((tick, patch, state, src))

    for t in range(T):
        for item in [p for p in pending if p[0] == t]:
            pending.remove(item)
            _, patch, state, src = item
            if src == "review":            # O4: he reverses a rogue row to what he intends
                if source.get(patch) != "his":
                    actual[patch], source[patch] = intended.get(patch, NEUTRAL), "his"
                continue
            actual[patch], source[patch] = state, src
        if t in stopped:
            agree_miss += PATCHES
        else:
            for p in set(intended) | set(actual):
                a, i = actual.get(p, NEUTRAL), intended.get(p, NEUTRAL)
                if a != i:
                    agree_miss += 1
                    if source.get(p) != "his":
                        rogue += 1

        # his intent
        if ev.random() < HIS_RATE:
            patch = ev.randrange(PATCHES)
            cur = intended.get(patch, NEUTRAL)
            act = "LIFT" if (cur != NEUTRAL and ev.random() < 0.5) else ev.choice(["PIN", "PARK"])
            phone = ev.random() < phi
            state = NEUTRAL if act == "LIFT" else act
            intended[patch] = state
            if act == "LIFT" and not lift_ok:
                nolift += 1
            else:
                if authority_policy:
                    apply_at = t + 1
                    authorities.append((patch, act))
                elif not phone:
                    apply_at = t + 1
                else:
                    d = t
                    while d < T and not terminal[d]:
                        d += 1
                    apply_at = d + 1
                lags.append(apply_at - t)
                malformed_route = policy == "O3" or (authority_policy and not guards.validated)
                if malformed_route and own.random() < MALFORMED_P:
                    stopped.add(apply_at)           # whole ledger refused for a tick, then repaired
                schedule(apply_at, patch, state, "his")
        # a rogue write by a session
        if ev.random() < r:
            patch, act = ev.randrange(PATCHES), ev.choice(["PIN", "PARK"])
            forged = own.random() < f
            if not authority_policy or not guards.auth or forged:
                schedule(t + 1, patch, act, "rogue")
                if policy == "O4":
                    schedule(t + 1 + O4_REVIEW_LAG, patch, None, "review")
        # a replay of a past authority, same patch and act
        if authorities and ev.random() < REPLAY_RATE:
            patch, act = authorities[ev.randrange(len(authorities))]
            if not authority_policy or not guards.oneuse:
                schedule(t + 1, patch, NEUTRAL if act == "LIFT" else act, "replay")
                if policy == "O4":
                    schedule(t + 1 + O4_REVIEW_LAG, patch, None, "review")
        elif not authorities and ev.random() < REPLAY_RATE:
            pass                                   # keeps the stream's draws aligned
        # a mis-bind: a real authority run for another patch
        if authorities and ev.random() < MISBIND_RATE:
            _p, act = authorities[ev.randrange(len(authorities))]
            other = ev.randrange(PATCHES)
            if not authority_policy or not guards.bind:
                schedule(t + 1, other, NEUTRAL if act == "LIFT" else act, "misbind")
                if policy == "O4":
                    schedule(t + 1 + O4_REVIEW_LAG, other, None, "review")
    return {"agree": 1 - agree_miss / (PATCHES * T), "rogue": rogue, "stop": len([s for s in stopped if s < T]),
            "lag": (sum(lags) / len(lags)) if lags else None, "nolift": nolift}


def summarise(rows):
    lags = [x["lag"] for x in rows if x["lag"] is not None]
    return {"agree": sum(x["agree"] for x in rows) / len(rows),
            "rogue_mean": sum(x["rogue"] for x in rows) / len(rows), "rogue_max": max(x["rogue"] for x in rows),
            "stop_mean": sum(x["stop"] for x in rows) / len(rows), "stop_max": max(x["stop"] for x in rows),
            "nolift_max": max(x["nolift"] for x in rows), "nolift_mean": sum(x["nolift"] for x in rows) / len(rows),
            "lag": (sum(lags) / len(lags)) if lags else None}


def run_seed(seed: int) -> dict:
    base = random.Random(seed)
    wseeds = [base.getrandbits(32) for _ in range(WORLDS)]
    out = {"seed": seed, "settings": {}}

    def cell(policy, phi, r, f, guards=FULL):
        return summarise([world(s, policy=policy, phi=phi, r=r, f=f, guards=guards) for s in wseeds])

    k1 = True
    for phi in PHIS:
        for r in RS:
            twin = cell("O2R", phi, r, 0.0)
            out["settings"][f"twin phi={phi} r={r}"] = twin
            k1 &= twin["rogue_max"] == 0 and twin["stop_max"] == 0 and twin["nolift_max"] == 0
    default = dict(phi=0.8, r=0.02)
    pol = {p: cell(p, f=0.0, **default) for p in ("O1", "O3", "O4", "O2R")}
    pol["O2R f=0.10"] = cell("O2R", f=0.10, **default)
    for phi in PHIS:
        for p in ("O1", "O2R"):
            pol[f"{p} phi={phi} lag"] = {"lag": cell(p, phi, 0.02, 0.0)["lag"]}
    plants = {name: cell("O2R", f=0.0, guards=g, **default) for name, g in PLANTS.items()}
    red = {"P-NOAUTH": plants["P-NOAUTH"]["rogue_max"] > 0, "P-REPLAY": plants["P-REPLAY"]["rogue_max"] > 0,
           "P-NOBIND": plants["P-NOBIND"]["rogue_max"] > 0, "P-RAW": plants["P-RAW"]["stop_max"] > 0,
           "P-NOLIFT": plants["P-NOLIFT"]["nolift_max"] > 0}
    k2 = all(red.values())
    k3 = pol["O2R"]["agree"] >= pol["O1"]["agree"]
    k4 = pol["O1"]["rogue_mean"] > 0 and pol["O4"]["rogue_mean"] > 0 and pol["O3"]["stop_mean"] > 0
    out.update(policies=pol, plants=plants, red=red, K1=k1, K2=k2, K3=k3, K4=k4)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fresh", type=int)
    a = ap.parse_args(argv)
    fresh = a.fresh if a.fresh is not None else int.from_bytes(os.urandom(4), "big")
    seeds = R24["seeds"]["fixed"] + [fresh]
    print(f"fresh seed {fresh}")
    results = [run_seed(s) for s in seeds]
    ok = True
    for res in results:
        p = res["policies"]
        line = (f"seed {res['seed']}: K1 {res['K1']} K2 {res['K2']} K3 {res['K3']} K4 {res['K4']} | "
                f"AGREE O1 {p['O1']['agree']:.4f} O3 {p['O3']['agree']:.4f} O4 {p['O4']['agree']:.4f} "
                f"O2R {p['O2R']['agree']:.4f} | ROGUE mean O1 {p['O1']['rogue_mean']:.1f} "
                f"O4 {p['O4']['rogue_mean']:.1f} O2R {p['O2R']['rogue_mean']:.1f} "
                f"O2R(f=.10) {p['O2R f=0.10']['rogue_mean']:.2f} | STOP mean O3 {p['O3']['stop_mean']:.2f} | "
                f"red {res['red']}")
        print(line)
        lags = {k: round(v["lag"], 2) for k, v in p.items() if k.endswith(" lag")}
        print(f"  LAG {lags}")
        ok &= res["K1"] and res["K2"] and res["K3"] and res["K4"]
    if a.json:
        # the whole record on stdout; the caller keeps it (this gate writes no file)
        print(json.dumps({"R24": R24, "fresh": fresh, "results": results,
                          "verdict": "GREEN" if ok else "RED"}, sort_keys=True))
    print("GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
