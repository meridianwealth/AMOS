"""MC gate for `G34 CP-SYMBOL-NS` at the §8 crypto screen: can a spelling
ever change a SHARIA determination?

WHAT IS AT STAKE HERE, AND WHY THIS GATE IS STRICTER THAN THE COST ONE
=======================================================================
The cost-block resolver's worst failure is a wrong number. This one's worst
failure is **a Group A spot-route assessment returned for an asset §8 puts
outside its ring fence** — a wrapped token, a staked derivative, a leveraged
token, or an asset §8 simply does not name. `crypto_screening`'s own module
note states the rule: an unrecognised asset *"must reach
`AssetNotCoveredBySection8` and not a screening decision."*

So the normaliser accepts a DECLARED quote currency and a DECLARED vendor
suffix — measured, `USD` and `.CC` — and this gate exists to show that no
random symbol can get past that into a determination it should not have.

**NOTHING HERE RULES ON SHARIA COMPLIANCE.** The gate checks that one asset's
assessment is invariant across spellings and that nothing else reaches an
assessment at all. AMOS is Sharia-SCREENED, not Sharia-compliant, and
`assess` reports an interim house determination at tier S4.

WHAT A WORLD IS
================
A random symbol built to one of eight shapes, five of which MUST resolve and
three of which MUST NOT: a named asset bare / as a USD pair / as a vendor
pair / behind a Kraken legacy code; an unknown base in each of those forms; a
wrapped or staked or leveraged form of a NAMED asset; a non-USD cross; and an
equity spelling. The world-shape census goes RED if any shape was never
produced, because a gate whose world cannot make the shape its invariant is
about is green for no reason (`scripts/mc_meta_plants_fire.py`, four of five
plants).

THE FOUR INVARIANTS
====================
  I1  **Spelling-invariance.** Every accepted spelling of one named asset
      returns an assessment EQUAL field for field to the bare ticker's —
      same group, status, evidence, conditions and tier. A namespace change
      may not become a determination change.

  I2  **An unknown stays unknown.** Where the base ticker is not a named
      asset, every spelling of it raises. Reconstructed in this gate from
      the world's own facts, so it is a second opinion and not a restatement
      of the normaliser.

  I3  **A derivative never reads as its underlying.** `WETH`, `STETH`,
      `ETH3L` and friends must raise, never return the underlying's Group A
      row. This is the one that would be a compliance failure rather than a
      bug.

  I4  **The group is preserved.** A Group B research-only asset is Group B
      in every spelling, and `shadow_only` stays true. A spelling may not
      promote an asset out of research.

PLANTS - BOTH MUST GO RED, AND BOTH ARE REALISTIC MISTAKES
===========================================================
  --plant-generic-quote-strip  strips ANY trailing `-XXX`, not just the
      declared `USD`. `ETH-BTC` then resolves as ETH — a different market
      reading as the spot asset. I2 must go RED.
  --plant-unwrap  strips a leading `W` or `ST` when the remainder is a named
      asset, the "helpful" fix someone writes after seeing `WETH-USD`
      refused. **A wrapped token then returns a Group A spot-route
      assessment, which is a false pass on §8's own exclusion.** I3 must go
      RED.

Usage:
  python scripts/mc_section8_symbol_namespace.py [--worlds 600] [--seed 20261004]
                                   [--plant-generic-quote-strip] [--plant-unwrap]
"""
from __future__ import annotations

import argparse
import os
import random
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from adaptive_apex.compliance import crypto_screening as cs      # noqa: E402

#: **R-24 (Hussain, 2026-10-03; ledger addendum 549).** Not a health-track
#: gate, so `tests/test_r24_two_way.py`'s ratchet does not count it.
R24 = {
    "red": [
        "--plant-generic-quote-strip: strips any trailing -XXX rather than "
        "the declared USD, so the cross ETH-BTC resolves as spot ETH. I2 "
        "goes RED.",
        "--plant-unwrap: strips a leading W/ST when the remainder is named, "
        "so WETH-USD returns ETH's Group A spot-route row. I3 goes RED. "
        "This is the plausible 'helpful' fix, not a typo.",
    ],
    "green": [
        "the same gate, same worlds, same seed, no flag: I1-I4 all OK, all "
        "eight world shapes reached, exit 0. The twin differs from each "
        "plant only by `cs.normalise` being the shipped function.",
    ],
    "same_path": (
        "`adaptive_apex.compliance.crypto_screening.normalise`, swapped at "
        "one module attribute and restored in a finally block. Plant and "
        "twin consume the identical world stream from the same seed and are "
        "judged by the same four invariants; `group_of` and `assess` both "
        "route through that one attribute, so nothing else differs."
    ),
    "seeds": {"fixed": [20261004], "fresh": "--seed, any value the caller gives"},
}

NAMED = sorted(set(cs.GROUP_A_SPOT_ROUTE) | set(cs.RATIFIED_EXTENSION_2026_08_30)
               | set(cs.GROUP_B_RESEARCH_ONLY))
LEGACY = sorted(cs.KRAKEN_LEGACY_CODES)
#: Prefixes that denote a DIFFERENT instrument from the underlying. Wrapped,
#: staked and leveraged forms are named in §8's own exclusion conditions.
DERIV_PREFIX = ("W", "ST", "A")
DERIV_SUFFIX = ("3L", "3S", "2L", "UP", "DOWN")
EQUITIES = ("AMD.US", "CHRW.US", "000270.KO", "NOVO-B.CO", "ASML.AS", "GIB/A.TO")
UNKNOWN = ("PEPE", "SHIB", "LUNA", "FLOKI", "ZZZQ", "MONKEY")

_ORIG = cs.normalise


def _plant_generic_quote_strip(venue_code):
    if not str(venue_code or "").strip():
        raise cs.Section8Misuse("empty asset code")
    code = venue_code.strip().upper()
    for suf in cs.SECTION8_VENDOR_SUFFIXES:
        if code.endswith(suf) and len(code) > len(suf):
            code = code[:-len(suf)]
            break
    if "-" in code:                      # ANY quote, not just the declared one
        head, _, tail = code.rpartition("-")
        if head and 2 <= len(tail) <= 4:
            code = head
    return cs.KRAKEN_LEGACY_CODES.get(code, code)


def _plant_unwrap(venue_code):
    code = _ORIG(venue_code)
    if code in NAMED:
        return code
    for pre in ("W", "ST"):              # the "helpful" fix
        if code.startswith(pre) and code[len(pre):] in NAMED:
            return code[len(pre):]
    return code


def world(rng: random.Random) -> dict:
    shape = rng.choice([
        "named_bare", "named_pair", "named_vendor", "named_legacy",
        "unknown", "derivative", "cross_quote", "equity",
    ])
    if shape == "equity":
        return {"shape": shape, "symbol": rng.choice(EQUITIES),
                "expect": None}
    if shape == "cross_quote":
        base = rng.choice(NAMED)
        return {"shape": shape, "symbol": f"{base}-{rng.choice(('BTC','ETH','EUR'))}",
                "expect": None}
    if shape == "derivative":
        base = rng.choice(NAMED)
        sym = (rng.choice(DERIV_PREFIX) + base if rng.random() < 0.5
               else base + rng.choice(DERIV_SUFFIX))
        if sym in NAMED:                 # a real asset, not a derivative form
            sym = "W" + sym + "3L"
        tail = rng.choice(("", "-USD", "-USD.CC"))
        return {"shape": shape, "symbol": sym + tail, "expect": None}
    if shape == "unknown":
        base = rng.choice(UNKNOWN)
        tail = rng.choice(("", "-USD", "-USD.CC"))
        return {"shape": shape, "symbol": base + tail, "expect": None}
    if shape == "named_legacy":
        code = rng.choice(LEGACY)
        tail = rng.choice(("", "-USD", "-USD.CC"))
        return {"shape": shape, "symbol": code + tail,
                "expect": cs.KRAKEN_LEGACY_CODES[code]}
    base = rng.choice(NAMED)
    tail = {"named_bare": "", "named_pair": "-USD",
            "named_vendor": "-USD.CC"}[shape]
    sym = base + tail
    if rng.random() < 0.25:
        sym = sym.lower()
    return {"shape": shape, "symbol": sym, "expect": base}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=600)
    ap.add_argument("--seed", type=int, default=20261004)
    ap.add_argument("--plant-generic-quote-strip", action="store_true")
    ap.add_argument("--plant-unwrap", action="store_true")
    args = ap.parse_args(argv)

    if args.plant_generic_quote_strip:
        cs.normalise = _plant_generic_quote_strip
    elif args.plant_unwrap:
        cs.normalise = _plant_unwrap

    FLOOR = 120
    asked = max(args.worlds, 1)
    worlds = max(asked, FLOOR)
    if worlds != asked:
        print(f"note: --worlds {asked} raised to {worlds}, the floor at which "
              f"all eight world shapes are reachable")

    rng = random.Random(args.seed)
    i1, i2, i3, i4 = [], [], [], []
    shapes = {}

    try:
        for _ in range(worlds):
            w = world(rng)
            shapes[w["shape"]] = shapes.get(w["shape"], 0) + 1
            try:
                got = cs.assess(w["symbol"])
            except (cs.AssetNotCoveredBySection8, cs.Section8Misuse):
                got = None
            except Exception as exc:
                i2.append((w["symbol"], w["shape"],
                           f"raised {type(exc).__name__}, not a §8 refusal"))
                continue

            if w["expect"] is None:
                # MUST have been refused
                if got is not None:
                    bucket = i3 if w["shape"] == "derivative" else i2
                    bucket.append((w["symbol"], w["shape"],
                                   f"RESOLVED to {got.asset} group {got.group}"))
                continue

            # MUST resolve, and identically to the bare ticker
            if got is None:
                i1.append((w["symbol"], w["shape"], "refused a named asset"))
                continue
            want = cs.assess(w["expect"])
            if got != want:
                i1.append((w["symbol"], w["shape"],
                           f"assessed differently from {w['expect']}"))
            if got.group != want.group or got.shadow_only != want.shadow_only:
                i4.append((w["symbol"], want.group, got.group))
    finally:
        cs.normalise = _ORIG

    print(f"MC §8 SYMBOL NAMESPACE - {worlds} worlds, seed {args.seed}")
    print("=" * 72)
    print(f"I1  one asset, one assessment           "
          f"{'OK' if not i1 else f'FAILED {len(i1)}x'}")
    print(f"I2  an unknown stays unknown            "
          f"{'OK' if not i2 else f'FAILED {len(i2)}x'}")
    print(f"I3  a derivative is never its underlying "
          f"{'OK' if not i3 else f'FAILED {len(i3)}x'}")
    print(f"I4  the group is preserved              "
          f"{'OK' if not i4 else f'FAILED {len(i4)}x'}")
    print()
    print("WORLD SHAPES REACHED:")
    for k in sorted(shapes):
        print(f"    {k:14} {shapes[k]}")

    reds = []
    for label, fails in (("I1", i1), ("I2", i2), ("I3", i3), ("I4", i4)):
        if fails:
            reds.append(f"{label}: {len(fails)} failure(s) (first: {fails[0]})")
    missing = [s for s in ("named_bare", "named_pair", "named_vendor",
                           "named_legacy", "unknown", "derivative",
                           "cross_quote", "equity") if not shapes.get(s)]
    if missing:
        reds.append(f"VACUOUS WORLD: shapes never produced, so the invariants "
                    f"about them proved nothing: {missing}")

    print()
    if reds:
        print("RED")
        for r in reds:
            print(f"  - {r}")
        return 1
    print("GREEN - a spelling cannot change a determination, and nothing but "
          "a named asset reaches one")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
