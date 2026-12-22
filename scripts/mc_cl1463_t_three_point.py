"""R-CL1463-1 gate: the close's T reading, four policies on seeded worlds of closes (F347 / CL-1463, session A12).


Pre-registration: research/R-CL1463-close-t-base-reading-four-steps.md, section "Step 4 — pre-registration".
This script is the gate under that pre-registration; its criteria are copied from it and never tuned here.

THE WORLD. A close is a fold whose selection carries reds at the run's tip. Each red has ONE true origin:
  OWN_CODE    the fold's code turned it (red at submitted head, green at base)
  OWN_VAULT   the fold's VAULT commit turned it (F142's case): the code at base is the same, so a reading that
              holds the vault at the LIVE copy reads it red at base; one that holds the vault at base reads green
  PRE         already red at the fold's base (red at base, at submitted head, at tip)
  POST        a peer turned it after the submit (green at base, green at submitted head, red at tip)
  ENV         the close's linked tree reads it red; a clean unlinked probe at the same commits reads green
  FLAKY_OWN   the fold's own red that fails with probability q on any single run (q drawn per red)
Mix per world drawn from the measured shares (research/cl1463/base_reading_since_2026-11-25.txt), a priori jitter.

THE POLICIES.
  K  as ratified: every red at the tip blocks (no exact-node rows in the world: the measured 99 of 138).
  B  the row's own: re-run at the fold's base (code at base, vault LIVE): red at base -> named; else blocks.
  W  three points, vault held at each point, clean unlinked worktree: blocks iff red at submitted head AND green at
     base; a red read green at the submitted head is re-run once there and must stay green, else it blocks.
  O  OWN-only: blocks iff the red is located OWN within a 4-red budget; unlocated reds pass.

THE MEASURES per policy: false pass (a close with any OWN_* or FLAKY_OWN red that the policy passes) and false
block (a close with no own red that the policy blocks), over all worlds.
"""
from __future__ import annotations

import argparse
import json
import random
import sys

R24 = "R-CL1463-1"

ORIGINS = ("OWN_CODE", "OWN_VAULT", "PRE", "POST", "ENV", "FLAKY_OWN")
OWN = {"OWN_CODE", "OWN_VAULT", "FLAKY_OWN"}
# a priori: measured T-only shares since 2026-11-25 (ENV 119, POST 111, unseen 110 split PRE/POST, PRE 19,
# PEER-in-window treated as POST 18, OWN 3 of 93 closes) rounded; jittered +-50% per world
BASE_SHARES = {"OWN_CODE": 0.03, "OWN_VAULT": 0.01, "PRE": 0.20, "POST": 0.38, "ENV": 0.33, "FLAKY_OWN": 0.05}
MAX_REDS = 4
POLICIES = ("K", "K325", "B", "W", "W2", "W3", "O")


def world(rng: random.Random, n_closes: int):
    w = {k: v * rng.uniform(0.5, 1.5) for k, v in BASE_SHARES.items()}
    tot = sum(w.values())
    keys, probs = list(w), [w[k] / tot for k in w]
    closes = []
    for _ in range(n_closes):
        k = rng.choice((1, 2, 3, 4, 4, 5, 8, 14))
        reds = []
        for _ in range(k):
            o = rng.choices(keys, probs)[0]
            reds.append({"origin": o, "q": rng.uniform(0.2, 0.9) if o == "FLAKY_OWN" else 1.0})
        closes.append(reds)
    return closes


def red_at(red, point: str, rng: random.Random, *, vault_live: bool, clean: bool) -> bool:
    o = red["origin"]
    if o == "ENV":
        return not clean
    if o == "FLAKY_OWN":
        return point != "base" and rng.random() < red["q"]
    if o == "OWN_CODE":
        return point != "base"
    if o == "OWN_VAULT":
        return point != "base" or vault_live
    if o == "PRE":
        return True
    if o == "POST":
        return point == "tip"
    raise ValueError(o)


def blocks(policy: str, red, rng: random.Random) -> bool:
    if policy == "K":
        return True
    if policy == "B":
        return not red_at(red, "base", rng, vault_live=True, clean=False)
    if policy == "W":
        if red_at(red, "base", rng, vault_live=False, clean=True):
            return False
        if red_at(red, "submitted", rng, vault_live=False, clean=True):
            return True
        return red_at(red, "submitted", rng, vault_live=False, clean=True)   # the confirming re-run
    if policy == "K325":
        # today: CL-325 re-runs each red once at HEAD (a linked worktree); green there drops it as LIVE_ONLY
        return red_at(red, "tip", rng, vault_live=True, clean=False)
    if policy == "W2":
        # 1. ENV: a clean unlinked probe at the tip, twice; green both times is named, never blocks
        if not red_at(red, "tip", rng, vault_live=False, clean=True) and                 not red_at(red, "tip", rng, vault_live=False, clean=True):
            return False
        # 2. PRE: red at the base (code and vault at base, clean) is named, never blocks
        if red_at(red, "base", rng, vault_live=False, clean=True):
            return False
        # 3. red at the submitted head blocks
        if red_at(red, "submitted", rng, vault_live=False, clean=True):
            return True
        # 4. green at the submitted head: excused only on a post-submit turn located AND confirmed
        #    (red at the turn, green at its parent, on a re-run); none located blocks (fails closed)
        if red["origin"] == "POST":
            return False
        q = red["q"]
        spurious = rng.random() < q and rng.random() < (1 - q)
        return not spurious
    if policy == "W3":
        # step 3's refinement: red at base (code AND vault at base, clean) with the same failure is named;
        # else red at the submitted head (clean) blocks; green there is re-run once more and must stay green,
        # then it is named as arrived after the submit; a red over the cap blocks (applied in close_blocks)
        if red_at(red, "base", rng, vault_live=False, clean=True):
            return False
        if red_at(red, "submitted", rng, vault_live=False, clean=True):
            return True
        return red_at(red, "submitted", rng, vault_live=False, clean=True)
    raise ValueError(policy)


def close_blocks(policy: str, reds, rng: random.Random) -> bool:
    if policy == "O":
        located = reds[:MAX_REDS]
        return any(r["origin"] in OWN for r in located)
    if not reds:
        return False
    if policy == "W3" and len(reds) > MAX_REDS:
        return True                                   # over the cap: fails closed
    if policy == "K":
        return True
    return any(blocks(policy, r, rng) for r in reds)


def run(seeds, n_worlds: int, n_closes: int):
    out = {p: {"false_pass": 0, "false_block": 0, "own_closes": 0, "clean_closes": 0} for p in POLICIES}
    for seed in seeds:
        rng = random.Random(seed)
        for _ in range(n_worlds):
            for reds in world(rng, n_closes):
                has_own = any(r["origin"] in OWN for r in reds)
                for p in POLICIES:
                    b = close_blocks(p, reds, rng)
                    if has_own:
                        out[p]["own_closes"] += 1
                        out[p]["false_pass"] += (not b)
                    else:
                        out[p]["clean_closes"] += 1
                        out[p]["false_block"] += b
    for p in out:
        d = out[p]
        d["false_pass_rate"] = round(d["false_pass"] / max(d["own_closes"], 1), 4)
        d["false_block_rate"] = round(d["false_block"] / max(d["clean_closes"], 1), 4)
    return out


def _close(*origins):
    return [{"origin": o, "q": 1.0} for o in origins]


#: The pre-registered plants: (name, close, policy that must PASS it, policy that must BLOCK it). None = not used.
PLANTS = (
    ("P1 OWN_VAULT (F142)", _close("OWN_VAULT"), "B", "W3"),
    ("P2 POST", _close("POST"), "W3", "B"),
    ("P3 PRE", _close("PRE"), "W3", "K325"),
    ("P4 OWN_CODE", _close("OWN_CODE"), None, "ALL"),
    ("P5 six PRE over the cap", _close(*["PRE"] * 6), None, "W3"),
    ("P6 ENV", _close("ENV"), "W3", "K325"),
)


def plants():
    rng = random.Random(0)
    out = []
    for name, reds, must_pass, must_block in PLANTS:
        ok = True
        if must_pass and close_blocks(must_pass, reds, rng):
            ok = False
        blockers = POLICIES if must_block == "ALL" else (must_block,)
        if not all(close_blocks(p, reds, rng) for p in blockers):
            ok = False
        out.append({"plant": name, "holds": ok})
    return out


def criteria(res):
    w3, k325, w = res["W3"], res["K325"], res["W"]
    return {
        "H1": w3["false_block_rate"] <= 0.40 and w3["false_block_rate"] <= k325["false_block_rate"] - 0.50,
        "H2": w3["false_pass_rate"] <= 0.08,
        "H3": w3["false_pass_rate"] <= w["false_pass_rate"],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="101-140")
    ap.add_argument("--worlds", type=int, default=50)
    ap.add_argument("--closes", type=int, default=40)
    ap.add_argument("--plants", action="store_true")
    a = ap.parse_args(argv)
    if a.plants:
        pl = plants()
        print(json.dumps({"R24": R24, "plants": pl, "verdict": "GREEN" if all(p["holds"] for p in pl) else "RED"},
                         indent=1))
        return 0
    lo, hi = (int(x) for x in a.seeds.split("-"))
    res = run(range(lo, hi + 1), a.worlds, a.closes)
    crit = criteria(res)
    print(json.dumps({"R24": R24, "seeds": a.seeds, "worlds": a.worlds, "closes": a.closes, "result": res,
                      "criteria": crit, "verdict": "GREEN" if all(crit.values()) else "RED"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
