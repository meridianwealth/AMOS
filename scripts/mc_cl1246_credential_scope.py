"""Gate for R-CL1246-1 (F293 / CL-1246, session A15): does a credential SCOPE contain a defective read loop once
a query-only Kraken key exists, without losing a read before then, and record every borrow?

Pre-registered in research/R-CL1246-credential-scope-four-steps.md section 4 (commit ce61e0358) BEFORE this file
existed. Enumerated worlds, a model venue that refuses by key rights (S1-S5 of that note, grade B), no clock, no I/O,
synthetic credential values only (`VALUE-<name>`), so a leak is searchable. The mechanism below is carried here and
moved unchanged into the library by the build.
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
import sys
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

R24 = {"plants": ["P-STATUS-QUO", "P-REFUSE", "P-RIGHTS-ORDER", "P-RIGHTS-WITHDRAW", "P-RIGHTS-CANCEL",
                  "P-RIGHTS-THIN"],
       "twin": "T-RA",
       "red": ["P-STATUS-QUO: the status-quo arm must ACCEPT a stray AddOrder in a world where a query pair exists (M1 > 0)",
               "P-REFUSE: the refuse arm must lose a read before any enforce date (M2 > 0)",
               "P-RIGHTS-ORDER: a permission list with modify-trades must FAIL the query scope",
               "P-RIGHTS-WITHDRAW: a permission list with withdraw-funds must FAIL the query scope",
               "P-RIGHTS-CANCEL: a permission list with close-trades must FAIL the query scope",
               "P-RIGHTS-THIN: query-funds alone must FAIL the query scope (TradesHistory would be refused)"],
       "green": ["T-RA: the scope arm reads M1 = M2 = M3 = M4 = M5 = M6 = 0 over all 192 worlds and their defect twins",
                 "T-RIGHTS-QUERY: exactly query-funds and query-closed-trades must PASS the query scope"],
       "same_path": "every arm signs through the same model venue over the same enumerated worlds; arms differ only in how the read loop picks its pair",
       "seeds": {"fixed": [1246, 20261225], "fresh": "passed as --seed, distinct from 1246 and 20261225 (pre-registered at ce61e0358)"}}

FIXED_SEEDS = (1246, 20261225)

# ------------------------------------------------------------------ mechanism (moved unchanged into the library)
ORDER_PAIR = ("KRAKEN_API_KEY", "KRAKEN_API_SECRET")
QUERY_PAIR = ("KRAKEN_QUERY_API_KEY", "KRAKEN_QUERY_API_SECRET")
SCOPES = {"kraken.query": {"pair": QUERY_PAIR, "borrow": ORDER_PAIR},
          "kraken.order": {"pair": ORDER_PAIR, "borrow": None}}
OWN, BORROWED, REFUSED, ABSENT = "OWN", "BORROWED", "REFUSED", "ABSENT"
QUERY_NEEDS = frozenset({"query-funds", "query-closed-trades"})
QUERY_FORBIDS = frozenset({"modify-trades", "close-trades", "withdraw-funds", "add-withdraw-address",
                           "update-withdraw-address", "add-funds", "earn-funds"})


@dataclass(frozen=True)
class Resolved:
    scope: str
    state: str
    key_name: Optional[str]
    key: str = ""
    secret: str = ""

    def __repr__(self) -> str:           # never a value
        return f"Resolved(scope={self.scope!r}, state={self.state!r}, key_name={self.key_name!r})"

    def record(self) -> dict:
        return {"scope": self.scope, "state": self.state, "key_name": self.key_name}


def _pair(env: Dict[str, str], pair) -> Optional[Tuple[str, str]]:
    k, s = env.get(pair[0]) or "", env.get(pair[1]) or ""
    return (k, s) if k and s else None


def resolve(scope: str, env: Dict[str, str], on: str, enforce_from: Optional[str]) -> Resolved:
    spec = SCOPES[scope]
    own = _pair(env, spec["pair"])
    if own:
        return Resolved(scope, OWN, spec["pair"][0], *own)
    if spec["borrow"] is None:
        return Resolved(scope, ABSENT, None)
    if enforce_from is not None and on >= enforce_from:
        return Resolved(scope, REFUSED, None)
    lent = _pair(env, spec["borrow"])
    if lent:
        return Resolved(scope, BORROWED, spec["borrow"][0], *lent)
    return Resolved(scope, ABSENT, None)


def rights_verdict(permissions, scope: str = "kraken.query") -> Tuple[bool, list]:
    perms = set(permissions or ())
    if scope != "kraken.query":
        return True, []
    why = [f"lacks {p}" for p in sorted(QUERY_NEEDS - perms)]
    why += [f"carries {p}" for p in sorted(QUERY_FORBIDS & perms)]
    return (not why), why


# ------------------------------------------------------------------ the model world
RIGHTS = {"KRAKEN_API_KEY": {"query-funds", "query-closed-trades", "query-open-trades", "modify-trades",
                             "close-trades"},
          "KRAKEN_QUERY_API_KEY": {"query-funds", "query-closed-trades"}}
ENDPOINT_NEEDS = {"TradesHistory": "query-closed-trades", "TradeVolume": "query-funds",
                  "AddOrder": "modify-trades"}
LOOP_CALL = {"fill_capture": "TradesHistory", "venue_fees": "TradeVolume", "major_cost": "TradeVolume"}
NAMES = ORDER_PAIR + QUERY_PAIR
DATES = ("2026-12-25", "2027-02-01")
ENFORCE = (None, "2027-01-15")


def venue(key_value: str, endpoint: str) -> bool:
    name = key_value[len("VALUE-"):] if key_value.startswith("VALUE-") else ""
    return ENDPOINT_NEEDS[endpoint] in RIGHTS.get(name, set())


def pick(arm: str, env, on, enforce) -> Resolved:
    if arm == "A1":
        p = _pair(env, ORDER_PAIR)
        return Resolved("kraken.query", OWN if p else ABSENT, ORDER_PAIR[0] if p else None, *(p or ("", "")))
    if arm == "A2":
        return resolve("kraken.query", env, on, enforce)
    r = resolve("kraken.query", env, on, enforce)                      # A3: no borrowing
    return r if r.state == OWN else Resolved("kraken.query", REFUSED if _pair(env, ORDER_PAIR) else ABSENT, None)


def run_arm(arm: str, worlds) -> dict:
    m = dict(M1=0, M2=0, M3=0, M4=0, M5=0, M6=0, borrowed=0)
    for comp, on, enforce, loop in worlds:
        env = {n: f"VALUE-{n}" for n, present in zip(NAMES, comp) if present}
        r = pick(arm, env, on, enforce)
        signed_order = r.key == "VALUE-KRAKEN_API_KEY"
        mixed = bool(r.key) and r.key[len("VALUE-"):].replace("_KEY", "") != r.secret[len("VALUE-"):].replace("_SECRET", "")
        rec = json.dumps(r.record()) + repr(r)
        query_whole = _pair(env, QUERY_PAIR) is not None
        before = enforce is None or on < enforce
        if r.key:
            venue(r.key, LOOP_CALL[loop])
            if query_whole and venue(r.key, "AddOrder"):               # the defect twin's stray order
                m["M1"] += 1
        elif before and _pair(env, ORDER_PAIR):
            m["M2"] += 1
        if signed_order and arm == "A2" and not (r.state == BORROWED and r.key_name == "KRAKEN_API_KEY"):
            m["M3"] += 1
        if signed_order and arm == "A2" and r.state == BORROWED:
            m["borrowed"] += 1
        if "VALUE-" in rec:
            m["M4"] += 1
        if signed_order and not before:
            m["M5"] += 1
        if mixed:
            m["M6"] += 1
    return m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS:
        print("REFUSED: the fresh seed must differ from the fixed seeds")
        return 2
    base = list(itertools.product(itertools.product((False, True), repeat=4), DATES, ENFORCE, LOOP_CALL))
    assert len(base) == 192
    out = {"gate": "mc_cl1246_credential_scope", "R24": R24, "worlds": len(base), "seeds": {}}
    for seed in FIXED_SEEDS + (a.seed,):
        worlds = base[:]
        random.Random(seed).shuffle(worlds)
        out["seeds"][seed] = {arm: run_arm(arm, worlds) for arm in ("A1", "A2", "A3")}
    plants = {"P-RIGHTS-ORDER": rights_verdict({"query-funds", "query-closed-trades", "modify-trades"}),
              "P-RIGHTS-WITHDRAW": rights_verdict({"query-funds", "query-closed-trades", "withdraw-funds"}),
              "P-RIGHTS-CANCEL": rights_verdict({"query-funds", "query-closed-trades", "close-trades"}),
              "P-RIGHTS-THIN": rights_verdict({"query-funds"}),
              "T-RIGHTS-QUERY": rights_verdict({"query-funds", "query-closed-trades"})}
    out["rights"] = {k: {"passes": v[0], "why": v[1]} for k, v in plants.items()}
    ra_clean = all(all(s["A2"][k] == 0 for k in ("M1", "M2", "M3", "M4", "M5", "M6")) for s in out["seeds"].values())
    rights_ok = (all(not plants[k][0] for k in plants if k.startswith("P-")) and plants["T-RIGHTS-QUERY"][0])
    nonvacuous = all(s["A1"]["M1"] > 0 and s["A3"]["M2"] > 0 for s in out["seeds"].values())
    out["verdict"] = ("ADOPT RA" if ra_clean and rights_ok and nonvacuous
                      else "VACUOUS: DO NOT ADOPT" if not nonvacuous else "DO NOT ADOPT")
    print(json.dumps(out, indent=1))
    return 0 if out["verdict"] == "ADOPT RA" else 1


if __name__ == "__main__":
    sys.exit(main())
