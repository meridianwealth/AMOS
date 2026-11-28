"""MC gate for `G34 CP-SYMBOL-NS`: may a cost block ever be resolved for a
symbol WITHOUT the operator having declared the route?

THE DEFECT, AND THE TEMPTATION
===============================
The creation loop hunts the data-vendor spelling (`ACA-USD.CC`) and every
published block keys on the venue's own symbol (`ACA-USD`), so a direct lookup
found 38 of 148 published blocks and missed 110. The cheap fix is
`strip('.CC')`. **It is also the defect**: it crosses two namespaces on a
spelling coincidence, which is the *"a name match is not a reference"* failure
`scripts/mc_part_coverage.py` exists to catch.

`cost_coverage.resolve_block_for_symbol` instead READS the route from the
entry's own operator-ruled `trade_via` and CHECKS the venue it names against
the block's. This gate exists to prove that reading is the only way a block is
ever reached — over random symbols in both namespaces rather than over the
148 that happen to be published today.

WHAT A WORLD IS
================
A random universe entry and a random block map: a random base, a random
vendor suffix, a block published under the bare form or the vendor form or
both or neither, a venue that agrees or disagrees, and a `trade_via` that is
well-formed, malformed, absent, or pointing at nothing.

**THE WORLD-SHAPE GUARD, and it is here because of this estate's own
measurement.** `scripts/mc_meta_plants_fire.py` found four of five plants
were no-ops *"and in FOUR of the five the blind spot was the gate's WORLD and
not its check"*. So this gate COUNTS the branches its worlds reached and goes
RED if any of the five was never produced. A gate whose world cannot make the
shape its invariant is about is green for no reason.

THE FOUR INVARIANTS
====================
  I1  **The entry's own symbol wins.** Where a block exists under the exact
      symbol, that block is returned and the route reads `vendor_symbol`,
      whatever `trade_via` says. A declared route may not override an exact
      identity.

  I2  **NOTHING resolves without a declaration.** A block is returned only
      if the symbol matched exactly, or the `trade_via` instrument matched
      and its venue agreed. Reconstructed independently in this gate from
      the world's own facts, so it is a second opinion and not a restatement
      of the function. **This is the anti-stripping invariant.**

  I3  **A venue disagreement is REFUSED, and names both venues.** Never
      silently taken: a cost from the wrong venue is worse than no cost,
      because no cost is declared.

  I4  **Every absence says what was tried.** The reason is written into a
      judged cell's cost basis, so an absence that cannot name the symbol or
      the route it looked for is a silent fallback.

PLANTS - BOTH MUST GO RED
==========================
  --plant-strip-suffix  resolves a bare-form block for a vendor spelling
      with NO declared route, by stripping the suffix. **The cheap fix this
      row refused.** I2 must go RED.
  --plant-ignore-venue  takes the routed block whatever venue it is priced
      at. I2 and I3 must go RED.

Usage:
  python scripts/mc_cost_block_symbol_ns.py [--worlds 400] [--seed 20261003]
                                            [--plant-strip-suffix]
                                            [--plant-ignore-venue]
"""
from __future__ import annotations

import argparse
import os
import random
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from adaptive_apex.prospecting import cost_coverage as cc          # noqa: E402

#: **R-24 (Hussain, 2026-10-03; ledger addendum 549).** Not a health-track
#: gate, so `tests/test_r24_two_way.py`'s ratchet does not count it; declared
#: so the rule inherits no new non-conformer.
R24 = {
    "red": [
        "--plant-strip-suffix: resolves a bare-form block for a vendor "
        "spelling with no declared route. I2 goes RED. This is the cheap fix "
        "G34 refused, so the plant is the alternative design, not a typo.",
        "--plant-ignore-venue: accepts the routed block whatever venue it is "
        "priced at. I2 and I3 go RED together, which is the signature of a "
        "cost silently taken from the wrong venue.",
    ],
    "green": [
        "the same gate, same worlds, same seed, no flag: I1-I4 all OK, all "
        "five world shapes reached, exit 0. The twin differs from each plant "
        "only by `cc.resolve_block_for_symbol` being the shipped function.",
    ],
    "same_path": (
        "`adaptive_apex.prospecting.cost_coverage.resolve_block_for_symbol`, "
        "swapped at one module attribute and restored in a finally block. "
        "Plant and twin consume the identical world stream from the same "
        "seed and are judged by the same four invariants."
    ),
    "seeds": {"fixed": [20261003], "fresh": "--seed, any value the caller gives"},
}

#: Both namespaces' suffixes, plus one that belongs to neither so the gate
#: cannot be passing on a two-element coincidence.
VENDOR_SUFFIXES = (".CC", ".FOREX", ".US", ".XX", "")
VENUES = ("kraken", "ibkr", "binance", "Kraken", "")

_ORIG = cc.resolve_block_for_symbol


def _plant_strip_suffix(blocks, *, symbol, trade_via=None):
    """The cheap fix: when nothing else works, strip a known suffix."""
    out = _ORIG(blocks, symbol=symbol, trade_via=trade_via)
    if out.found:
        return out
    text = str(symbol or "")
    for suf in (".CC", ".FOREX", ".US", ".XX"):
        if text.endswith(suf):
            blk = blocks.get(text[:-len(suf)])
            if blk is not None:
                return cc.BlockRoute(blk, "trade_via",
                                     f"stripped {suf} from {text}")
    return out


def _plant_ignore_venue(blocks, *, symbol, trade_via=None):
    """Takes the routed block whatever venue it is priced at."""
    out = _ORIG(blocks, symbol=symbol, trade_via=trade_via)
    if out.found or not trade_via:
        return out
    inst = str(trade_via).partition("@")[0].strip()
    blk = blocks.get(inst)
    if blk is not None:
        return cc.BlockRoute(blk, "trade_via", f"routed to {inst}, venue "
                                               f"not checked")
    return out


def world(rng: random.Random) -> dict:
    base = "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(3))
    base = f"{base}-USD"
    suffix = rng.choice(VENDOR_SUFFIXES)
    symbol = base + suffix
    block_venue = rng.choice([v for v in VENUES if v]) or "kraken"

    blocks = {"__error__": {"reason": "sentinel"}}
    under_bare = rng.random() < 0.55
    under_vendor = rng.random() < 0.30
    if under_bare:
        blocks[base] = {"instrument": base, "venue": block_venue,
                        "round_trip": 0.01}
    if under_vendor:
        blocks[symbol] = {"instrument": symbol, "venue": block_venue,
                          "round_trip": 0.02}
    # a decoy so the map is never a one-entry map
    blocks["DECOY-USD"] = {"instrument": "DECOY-USD", "venue": "kraken",
                           "round_trip": 0.03}

    pick = rng.random()
    if pick < 0.20:
        trade_via = None
    elif pick < 0.30:
        trade_via = base                                   # no venue
    elif pick < 0.38:
        trade_via = f"@ {rng.choice(VENUES)}"              # no instrument
    elif pick < 0.50:
        trade_via = f"NOPE-{base} @ {rng.choice(VENUES)}"  # points at nothing
    else:
        trade_via = f"{base} @ {rng.choice(VENUES)}"
    return {"symbol": symbol, "base": base, "suffix": suffix,
            "blocks": blocks, "trade_via": trade_via,
            "block_venue": block_venue,
            "under_bare": under_bare, "under_vendor": under_vendor}


def expected(w) -> tuple:
    """I2's SECOND OPINION: what may legitimately resolve, reconstructed from
    the world's own facts without asking the function under test."""
    if w["symbol"] in w["blocks"]:
        return ("vendor_symbol", w["symbol"])
    tv = w["trade_via"]
    if not tv or "@" not in str(tv):
        return ("none", None)
    inst, _, venue = str(tv).partition("@")
    inst, venue = inst.strip(), venue.strip()
    if not inst or inst.startswith("__") or inst not in w["blocks"]:
        return ("none", None)
    bv = str(w["blocks"][inst].get("venue") or "").strip()
    if venue and bv and venue.casefold() != bv.casefold():
        return ("none", None)                 # the refusal
    return ("trade_via", inst)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--plant-strip-suffix", action="store_true")
    ap.add_argument("--plant-ignore-venue", action="store_true")
    args = ap.parse_args(argv)

    if args.plant_strip_suffix:
        cc.resolve_block_for_symbol = _plant_strip_suffix
    elif args.plant_ignore_venue:
        cc.resolve_block_for_symbol = _plant_ignore_venue

    # **A FLOOR, AND IT IS PRINTED.** The rarest world shape (a venue clash)
    # arises in roughly 8% of draws, so a handful of worlds cannot produce all
    # five and the shape guard below would go RED — reporting a world too
    # small as though it were a finding. The floor is stated rather than
    # silently applied: a gate that quietly ran more worlds than it was asked
    # for would be a figure whose basis is hidden, which is R1's own rule.
    WORLD_FLOOR = 60
    asked = max(args.worlds, 1)
    worlds = max(asked, WORLD_FLOOR)
    if worlds != asked:
        print(f"note: --worlds {asked} raised to {worlds}, the floor at which "
              f"all five world shapes are reachable; the shape guard would "
              f"otherwise read RED for being under-sampled rather than for a "
              f"defect")

    rng = random.Random(args.seed)
    i1, i2, i3, i4 = [], [], [], []
    shapes = {"exact_hit": 0, "routed_hit": 0, "venue_clash": 0,
              "no_route": 0, "route_to_nothing": 0}

    try:
        for _ in range(worlds):
            w = world(rng)
            want_route, want_inst = expected(w)
            got = cc.resolve_block_for_symbol(
                w["blocks"], symbol=w["symbol"], trade_via=w["trade_via"])

            # world-shape census
            if w["symbol"] in w["blocks"]:
                shapes["exact_hit"] += 1
            elif want_route == "trade_via":
                shapes["routed_hit"] += 1
            elif not w["trade_via"]:
                shapes["no_route"] += 1
            else:
                inst = str(w["trade_via"]).partition("@")[0].strip()
                venue = str(w["trade_via"]).partition("@")[2].strip()
                if (inst in w["blocks"] and venue
                        and venue.casefold() != str(
                            w["blocks"][inst].get("venue", "")).casefold()):
                    shapes["venue_clash"] += 1
                else:
                    shapes["route_to_nothing"] += 1

            # I1
            if w["symbol"] in w["blocks"] and not (
                    got.found and got.route == "vendor_symbol"
                    and got.block["instrument"] == w["symbol"]):
                i1.append((w["symbol"], got.route, got.found))

            # I2 - the second opinion
            if got.found:
                if want_route == "none":
                    i2.append((w["symbol"], w["trade_via"], got.route,
                               got.block.get("instrument"),
                               "resolved with NO declaration permitting it"))
                elif got.block.get("instrument") != want_inst:
                    i2.append((w["symbol"], w["trade_via"], got.route,
                               got.block.get("instrument"),
                               f"expected {want_inst}"))
            elif want_route != "none":
                i2.append((w["symbol"], w["trade_via"], got.route, None,
                           f"refused a legitimate {want_route} route"))

            # I3
            if w["symbol"] not in w["blocks"] and w["trade_via"] \
                    and "@" in str(w["trade_via"]):
                inst = str(w["trade_via"]).partition("@")[0].strip()
                venue = str(w["trade_via"]).partition("@")[2].strip()
                if inst in w["blocks"] and venue:
                    bv = str(w["blocks"][inst].get("venue") or "")
                    if venue.casefold() != bv.casefold():
                        if got.found:
                            i3.append((w["symbol"], venue, bv,
                                       "TOOK the block anyway"))
                        elif not ("REFUSED" in got.reason
                                  and venue in got.reason and bv in got.reason):
                            i3.append((w["symbol"], venue, bv,
                                       f"refused without naming both: "
                                       f"{got.reason[:70]}"))

            # I4
            if not got.found:
                r = got.reason or ""
                names_it = (w["symbol"] in r or "no symbol" in r
                            or "sentinel" in r
                            or (w["trade_via"] and str(
                                w["trade_via"]).partition("@")[0].strip()
                                and str(w["trade_via"]).partition(
                                    "@")[0].strip() in r))
                if not r.strip() or not names_it:
                    i4.append((w["symbol"], w["trade_via"], r[:80]))
    finally:
        cc.resolve_block_for_symbol = _ORIG

    n = worlds
    print(f"MC COST-BLOCK SYMBOL NAMESPACE - {n} worlds, seed {args.seed}")
    print("=" * 72)
    print(f"I1  the entry's own symbol wins         "
          f"{'OK' if not i1 else f'FAILED {len(i1)}x'}")
    print(f"I2  nothing resolves undeclared         "
          f"{'OK' if not i2 else f'FAILED {len(i2)}x'}")
    print(f"I3  a venue clash is refused, named     "
          f"{'OK' if not i3 else f'FAILED {len(i3)}x'}")
    print(f"I4  every absence says what was tried   "
          f"{'OK' if not i4 else f'FAILED {len(i4)}x'}")
    print()
    print("WORLD SHAPES REACHED (a shape never produced is a vacuous world):")
    for k, v in sorted(shapes.items()):
        print(f"    {k:18} {v}")

    reds = []
    for label, fails in (("I1", i1), ("I2", i2), ("I3", i3), ("I4", i4)):
        if fails:
            reds.append(f"{label}: {len(fails)} failure(s) (first: {fails[0]})")
    empty = [k for k, v in shapes.items() if v == 0]
    if empty:
        reds.append(f"VACUOUS WORLD: these shapes were never produced, so the "
                    f"invariants about them proved nothing: {empty}")

    print()
    if reds:
        print("RED")
        for r in reds:
            print(f"  - {r}")
        return 1
    print("GREEN - a block is reached only by an exact symbol or a declared, "
          "venue-checked route; every refusal and absence names itself")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
