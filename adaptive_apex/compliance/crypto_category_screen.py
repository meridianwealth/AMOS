"""The crypto category screen — token-function screening for the top-50
expansion, operator-directed 2026-08-30.

WHAT STANDARD THIS ACTUALLY IS (R1, stated before anything is screened)
========================================================================
**AAOIFI has issued no token standard.** Standard No. 57 governs gold;
what exists for crypto is the practitioner framework the Sharia review
firms apply (Amanie Advisors, Shariyah Review Bureau, the boards behind
Wahed/CoinMENA and the screened-crypto lists): a token is screened by its
FUNCTION — what the protocol does and where its value accrues — because
tokens have no balance sheets for the equity ratio screens to read.
Grade B throughout, and labelled so. The category rules:

* **PASS** — payment networks, L1/L2 infrastructure, interoperability,
  oracles, storage, compute/AI networks, indexing, identity/DNS, IoT and
  gaming INFRASTRUCTURE (a game engine is not a casino): the token is a
  utility or a medium of exchange; nothing intrinsic pays interest.
* **FAIL** — interest-based lending/CDP protocols (riba is the revenue),
  derivatives/perpetuals platforms (the contract form §8 already refuses
  at venues), exchange tokens (margin and derivatives fee revenue),
  memecoins (no function at all — gharar in its plainest form).
* **NEEDS_LOOKTHROUGH** — spot-AMM DEX tokens (spot exchange is fine,
  attached lending arms vary by protocol), privacy coins (boards
  genuinely split), liquid-staking derivatives, fiat stablecoins (a
  payment instrument, but a zero-return asset is no strategy candidate
  either way). Recorded open, decided by neither default.

**§8 REMAINS SOVEREIGN.** The ratified Group A ten are the core of the
tradeable set and are not re-screened here; the ratified Group B four
(ICP, SUI, RENDER, DOGE) are RESEARCH-ONLY by ruling and this screen
cannot promote them — where the category verdict differs (ICP/SUI/RENDER
would pass on function), the row says so and the ratified status governs.

The RANK is a market-cap ORDERING snapshot (grade C, dated) used only to
choose which passing coins fill the 50 — never as a screen input.
"""

from __future__ import annotations

#: category -> (verdict, rule basis)
CATEGORY_RULES = {
    "PAYMENT": ("PASS", "medium of exchange; nothing intrinsic pays "
                        "interest"),
    "L1": ("PASS", "base-layer infrastructure; utility token"),
    "L2": ("PASS", "scaling infrastructure; utility token"),
    "INTEROP": ("PASS", "cross-chain infrastructure"),
    "ORACLE": ("PASS", "data infrastructure"),
    "STORAGE": ("PASS", "decentralised storage; fee-for-service"),
    "COMPUTE": ("PASS", "compute/AI network; fee-for-service"),
    "INDEXING": ("PASS", "query infrastructure"),
    "IDENTITY": ("PASS", "naming/identity infrastructure"),
    "IOT": ("PASS", "machine-network infrastructure"),
    "GAMING_INFRA": ("PASS", "game infrastructure — an engine, not a "
                             "casino; gambling would fail, building does "
                             "not"),
    "DEPIN": ("PASS", "physical-infrastructure network; fee-for-service"),
    "LENDING": ("FAIL", "interest-based lending is the protocol's "
                        "revenue (riba)"),
    "CDP": ("FAIL", "collateralised debt with stability fees — interest "
                    "in function"),
    "DERIVATIVES": ("FAIL", "perpetuals/derivatives platform — the "
                            "contract form §8 refuses at venues"),
    "EXCHANGE_TOKEN": ("FAIL", "value accrues from margin and "
                               "derivatives fee revenue"),
    "MEME": ("FAIL", "no function — gharar in its plainest form (the "
                     "reading under which §8 holds DOGE research-only)"),
    "DEX_SPOT": ("NEEDS_LOOKTHROUGH", "spot AMM exchange is widely held "
                 "permissible; attached lending arms vary by protocol"),
    "PRIVACY": ("NEEDS_LOOKTHROUGH", "boards genuinely split"),
    "STAKING_DERIV": ("NEEDS_LOOKTHROUGH", "liquid-staking wrapper; PoS "
                      "staking itself is accepted by several boards"),
    "STABLE": ("NEEDS_LOOKTHROUGH", "payment instrument to several "
               "boards, but a zero-return asset is no strategy "
               "candidate regardless"),
}

#: (symbol, category, approx market-cap rank snapshot).
#: R1 — rank is a GRADE-C ordering snapshot (public rankings as of the
#: assistant's knowledge, early 2026), used only to order passing coins;
#: category assignments are the screen's own claims, auditable per row.
CANDIDATES = (
    ("TRX", "L1", 11), ("TON", "L1", 13), ("LTC", "PAYMENT", 14),
    ("SHIB", "MEME", 15), ("BCH", "PAYMENT", 16), ("UNI", "DEX_SPOT", 18),
    ("NEAR", "L1", 19), ("APT", "L1", 20), ("PEPE", "MEME", 21),
    ("XMR", "PRIVACY", 22), ("ETC", "L1", 23), ("POL", "L2", 24),
    ("KAS", "L1", 25), ("ALGO", "L1", 26), ("VET", "IOT", 27),
    ("STX", "L2", 28), ("ARB", "L2", 29), ("OP", "L2", 30),
    ("FIL", "STORAGE", 31), ("HBAR", "L1", 32), ("MKR", "CDP", 33),
    ("WIF", "MEME", 34), ("INJ", "DERIVATIVES", 35),
    ("IMX", "GAMING_INFRA", 36), ("GRT", "INDEXING", 37),
    ("BONK", "MEME", 38), ("AAVE", "LENDING", 39), ("FLOKI", "MEME", 40),
    ("TAO", "COMPUTE", 41), ("FET", "COMPUTE", 42), ("SEI", "L1", 43),
    ("TIA", "L1", 44), ("LDO", "STAKING_DERIV", 45), ("THETA", "L1", 46),
    ("JUP", "DEX_SPOT", 47), ("PYTH", "ORACLE", 48), ("AR", "STORAGE", 49),
    ("EOS", "L1", 50), ("FLOW", "L1", 51), ("EGLD", "L1", 52),
    ("XTZ", "L1", 53), ("QNT", "INTEROP", 54), ("HNT", "DEPIN", 55),
    ("CRV", "LENDING", 56), ("ENS", "IDENTITY", 57), ("ZEC", "PRIVACY", 58),
    ("IOTA", "IOT", 59), ("MINA", "L1", 60), ("XDC", "L1", 61),
    ("DASH", "PAYMENT", 62), ("CFX", "L1", 63), ("AKT", "COMPUTE", 64),
    ("CKB", "L1", 65), ("ASTR", "L1", 66), ("GLMR", "L1", 67),
    ("CELO", "L1", 68), ("ONE", "L1", 69), ("KSM", "L1", 70),
    ("GMX", "DERIVATIVES", 71), ("DYDX", "DERIVATIVES", 72),
    ("COMP", "LENDING", 73), ("SUSHI", "DEX_SPOT", 74),
    ("CAKE", "DEX_SPOT", 75), ("BNB", "EXCHANGE_TOKEN", 76),
    ("CRO", "EXCHANGE_TOKEN", 77), ("OKB", "EXCHANGE_TOKEN", 78),
    ("USDT", "STABLE", 79), ("USDC", "STABLE", 80),
)


def classify(symbol: str):
    """(verdict, category, basis) for one candidate, from the table."""
    for sym, cat, rank in CANDIDATES:
        if sym == symbol.upper():
            verdict, rule = CATEGORY_RULES[cat]
            return verdict, cat, rule, rank
    return None
