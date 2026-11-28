"""Kraken full-book categorisation batch — operator-ruled 2026-09-08.

RULING (operator, verbatim intent): "rule it then and have them sharia
screened" — the 587 queued Kraken listings categorised under the
board's existing function framework (crypto_category_screen's
CATEGORY_RULES, grade B throughout and labelled so), the same batch act
as the 2026-08-30 top-50 expansion at larger scale. Board admits PASS
categories automatically; operator review queued, never awaited
(2026-09-04 amendment); FAIL and NEEDS_LOOKTHROUGH never enter the
universe.

WHAT IS AND IS NOT IN THIS FILE (R1):
* Every entry is a symbol whose PROTOCOL FUNCTION the author could
  ground from widely documented sources (grade B: the same standard as
  the original candidate table — function is what the board screens,
  and these are the claims, auditable per row).
* Symbols whose function could NOT be confidently grounded — most of
  the venue's long tail — are DELIBERATELY ABSENT and remain queued
  AWAITING_CATEGORY (fail-closed). An invented category would be a
  fabricated Sharia claim; absence is the honest state.
* Two function classes the framework has NO category for are also left
  queued, flagged for a one-line operator ruling if wanted:
  gambling/prediction platforms (FUN, AUGUR — an obvious FAIL wanting
  its own category) and commodity-backed tokens (PAXG, XAUT — gold,
  where AAOIFI No. 57 conditions would need their own screen).
* rank 999 throughout: rank is a grade-C ordering input used only to
  sort passing coins, never a screen input; this batch does not rank.
"""

from __future__ import annotations

#: (symbol, category, rank) — same shape as CANDIDATES. Categories are
#: the board's ruled table; the assignment per row is this batch's claim.
BATCH_2026_09_08 = [
    # ---- PASS-category assignments (board admits; review queued) ----
    # L1 base layers
    ("BERA", "L1", 999), ("CHR", "L1", 999), ("CSPR", "L1", 999),
    ("DAG", "L1", 999), ("DYM", "L1", 999), ("FLR", "L1", 999),
    ("GNO", "L1", 999), ("INIT", "L1", 999), ("IP", "L1", 999),
    ("JUNO", "L1", 999), ("LUNA", "L1", 999), ("MANTRA", "L1", 999),
    ("MON", "L1", 999), ("MOVR", "L1", 999), ("NEO", "L1", 999),
    ("NTRN", "L1", 999), ("PI", "L1", 999), ("QTUM", "L1", 999),
    ("QUAI", "L1", 999), ("S", "L1", 999), ("SAGA", "L1", 999),
    ("SGB", "L1", 999), ("SOMI", "L1", 999), ("XION", "L1", 999),
    ("XPL", "L1", 999),
    # L2 / rollup / scaling
    ("ALT", "L2", 999), ("BOBA", "L2", 999), ("LINEA", "L2", 999),
    ("LSK", "L2", 999), ("MERL", "L2", 999), ("METIS", "L2", 999),
    ("MNT", "L2", 999), ("OMG", "L2", 999), ("PLUME", "L2", 999),
    ("STRK", "L2", 999), ("ZK", "L2", 999),
    # Interoperability / bridges
    ("ACX", "INTEROP", 999), ("CELR", "INTEROP", 999),
    ("DBR", "INTEROP", 999), ("MULTI", "INTEROP", 999),
    ("OMNI", "INTEROP", 999), ("PARTI", "INTEROP", 999),
    ("REN", "INTEROP", 999), ("STG", "INTEROP", 999),
    ("SYN", "INTEROP", 999), ("W", "INTEROP", 999),
    ("WAXL", "INTEROP", 999), ("ZETA", "INTEROP", 999),
    ("ZRO", "INTEROP", 999),
    # Oracles
    ("API3", "ORACLE", 999), ("BAND", "ORACLE", 999),
    ("RED", "ORACLE", 999), ("UMA", "ORACLE", 999),
    # Storage
    ("BLZ", "STORAGE", 999), ("BTT", "STORAGE", 999),
    ("SC", "STORAGE", 999), ("STORJ", "STORAGE", 999),
    ("WAL", "STORAGE", 999),
    # Compute / AI networks / dev-infrastructure
    ("0G", "COMPUTE", 999), ("ANKR", "COMPUTE", 999),
    ("ATH", "COMPUTE", 999), ("BICO", "COMPUTE", 999),
    ("CTSI", "COMPUTE", 999), ("FHE", "COMPUTE", 999),
    ("FLUX", "COMPUTE", 999), ("HOLO", "COMPUTE", 999),
    ("LAVA", "COMPUTE", 999), ("LPT", "COMPUTE", 999),
    ("NIL", "COMPUTE", 999), ("NOS", "COMPUTE", 999),
    ("PHA", "COMPUTE", 999), ("POND", "COMPUTE", 999),
    ("PROVE", "COMPUTE", 999), ("RAD", "COMPUTE", 999),
    ("RLC", "COMPUTE", 999), ("SAHARA", "COMPUTE", 999),
    ("SXT", "COMPUTE", 999), ("VIRTUAL", "COMPUTE", 999),
    ("ZAMA", "COMPUTE", 999),
    # Indexing / data
    ("ARKM", "INDEXING", 999), ("KAITO", "INDEXING", 999),
    ("OCEAN", "INDEXING", 999), ("TRAC", "INDEXING", 999),
    # Identity / naming / account infrastructure
    ("CVC", "IDENTITY", 999), ("CYBER", "IDENTITY", 999),
    ("LIT", "IDENTITY", 999), ("MOCA", "IDENTITY", 999),
    ("SAFE", "IDENTITY", 999), ("SIGN", "IDENTITY", 999),
    ("WCT", "IDENTITY", 999), ("WLD", "IDENTITY", 999),
    # IoT / machine networks
    ("JASMY", "IOT", 999), ("VTHO", "IOT", 999),
    # DePIN physical infrastructure
    ("AIOZ", "DEPIN", 999), ("DENT", "DEPIN", 999),
    ("EWT", "DEPIN", 999), ("GRASS", "DEPIN", 999),
    ("HONEY", "DEPIN", 999), ("OXT", "DEPIN", 999),
    ("PEAQ", "DEPIN", 999), ("POWR", "DEPIN", 999),
    ("WMTX", "DEPIN", 999), ("XYO", "DEPIN", 999),
    # Gaming infrastructure (engines, platforms — not casinos)
    ("ALICE", "GAMING_INFRA", 999), ("ATLAS", "GAMING_INFRA", 999),
    ("AXS", "GAMING_INFRA", 999), ("B3", "GAMING_INFRA", 999),
    ("BEAM", "GAMING_INFRA", 999), ("BIGTIME", "GAMING_INFRA", 999),
    ("CARV", "GAMING_INFRA", 999), ("CHZ", "GAMING_INFRA", 999),
    ("ENJ", "GAMING_INFRA", 999), ("GALA", "GAMING_INFRA", 999),
    ("GHST", "GAMING_INFRA", 999), ("GMT", "GAMING_INFRA", 999),
    ("GST", "GAMING_INFRA", 999), ("GUN", "GAMING_INFRA", 999),
    ("MANA", "GAMING_INFRA", 999), ("POLIS", "GAMING_INFRA", 999),
    ("PORTAL", "GAMING_INFRA", 999), ("SAND", "GAMING_INFRA", 999),
    ("SUPER", "GAMING_INFRA", 999), ("SWEAT", "GAMING_INFRA", 999),
    ("TLM", "GAMING_INFRA", 999), ("VANRY", "GAMING_INFRA", 999),
    ("WEMIX", "GAMING_INFRA", 999), ("XTER", "GAMING_INFRA", 999),
    ("YGG", "GAMING_INFRA", 999),
    # Payment / medium-of-exchange utilities
    ("ACH", "PAYMENT", 999), ("BAT", "PAYMENT", 999),
    ("COTI", "PAYMENT", 999), ("DCR", "PAYMENT", 999),
    ("GAS", "PAYMENT", 999), ("KIN", "PAYMENT", 999),
    ("NANO", "PAYMENT", 999), ("REQ", "PAYMENT", 999),
    ("TEL", "PAYMENT", 999), ("VELO", "PAYMENT", 999),
    # ---- FAIL-category assignments (recorded, never admitted) ----
    # Interest-based lending / credit / interest-bearing RWA
    ("ALCX", "LENDING", 999), ("CFG", "LENDING", 999),
    ("CPOOL", "LENDING", 999), ("CTC", "LENDING", 999),
    ("EUL", "LENDING", 999), ("GFI", "LENDING", 999),
    ("JST", "LENDING", 999), ("KAVA", "LENDING", 999),
    ("KMNO", "LENDING", 999), ("MORPHO", "LENDING", 999),
    ("ONDO", "LENDING", 999), ("QI", "LENDING", 999),
    ("SPELL", "LENDING", 999), ("SPK", "LENDING", 999),
    ("SYRUP", "LENDING", 999), ("TRU", "LENDING", 999),
    ("YFI", "LENDING", 999),
    # CDP / stability-fee debt
    ("DAI", "CDP", 999), ("FXS", "CDP", 999), ("LQTY", "CDP", 999),
    ("MIM", "CDP", 999), ("SKY", "CDP", 999),
    # Derivatives / perpetuals platforms
    ("AEVO", "DERIVATIVES", 999), ("ASTER", "DERIVATIVES", 999),
    ("DRIFT", "DERIVATIVES", 999), ("DRV", "DERIVATIVES", 999),
    ("ENA", "DERIVATIVES", 999), ("HYPE", "DERIVATIVES", 999),
    ("LIGHTER", "DERIVATIVES", 999), ("MIR", "DERIVATIVES", 999),
    ("MNGO", "DERIVATIVES", 999), ("MYX", "DERIVATIVES", 999),
    ("ORDER", "DERIVATIVES", 999), ("PENDLE", "DERIVATIVES", 999),
    ("PERP", "DERIVATIVES", 999), ("PRCL", "DERIVATIVES", 999),
    ("USDE", "DERIVATIVES", 999),
    # Exchange tokens
    ("BGB", "EXCHANGE_TOKEN", 999), ("HSK", "EXCHANGE_TOKEN", 999),
    ("NEX", "EXCHANGE_TOKEN", 999), ("WBT", "EXCHANGE_TOKEN", 999),
    ("WOO", "EXCHANGE_TOKEN", 999),
    # Memecoins (no function — gharar)
    ("AIXBT", "MEME", 999), ("ANIME", "MEME", 999),
    ("APU", "MEME", 999), ("BABYSHARK", "MEME", 999),
    ("BANANAS31", "MEME", 999), ("BASED", "MEME", 999),
    ("BERT", "MEME", 999), ("BILLY", "MEME", 999),
    ("BODEN", "MEME", 999), ("CAT", "MEME", 999),
    ("CHEEMS", "MEME", 999), ("CLANKER", "MEME", 999),
    ("COQ", "MEME", 999), ("DEGEN", "MEME", 999),
    ("DOG", "MEME", 999), ("DOGS", "MEME", 999),
    ("FARTCOIN", "MEME", 999), ("FIGHT", "MEME", 999),
    ("FWOG", "MEME", 999), ("GHIBLI", "MEME", 999),
    ("GIGA", "MEME", 999), ("GOAT", "MEME", 999),
    ("HIPPO", "MEME", 999), ("HPOS10I", "MEME", 999),
    ("JAILSTOOL", "MEME", 999), ("LOCKIN", "MEME", 999),
    ("MELANIA", "MEME", 999), ("MEME", "MEME", 999),
    ("MEW", "MEME", 999), ("MOG", "MEME", 999),
    ("MOODENG", "MEME", 999), ("MUBARAK", "MEME", 999),
    ("NEIRO", "MEME", 999), ("NOT", "MEME", 999),
    ("NPC", "MEME", 999), ("PENGU", "MEME", 999),
    ("PEPECOIN", "MEME", 999), ("PNUT", "MEME", 999),
    ("PONKE", "MEME", 999), ("POPCAT", "MEME", 999),
    ("PUMP", "MEME", 999), ("PUPS", "MEME", 999),
    ("SAMO", "MEME", 999), ("SNEK", "MEME", 999),
    ("SPX", "MEME", 999), ("SUNDOG", "MEME", 999),
    ("TOSHI", "MEME", 999), ("TREMP", "MEME", 999),
    ("TRUMP", "MEME", 999), ("TURBO", "MEME", 999),
    ("USELESS", "MEME", 999), ("VINE", "MEME", 999),
    ("WEN", "MEME", 999), ("ZEREBRO", "MEME", 999),
    # ---- NEEDS_LOOKTHROUGH assignments (recorded open, not admitted) ----
    # Spot DEX / AMM
    ("1INCH", "DEX_SPOT", 999), ("AERO", "DEX_SPOT", 999),
    ("BAL", "DEX_SPOT", 999), ("BNT", "DEX_SPOT", 999),
    ("COW", "DEX_SPOT", 999), ("DEEP", "DEX_SPOT", 999),
    ("HFT", "DEX_SPOT", 999), ("IDEX", "DEX_SPOT", 999),
    ("JOE", "DEX_SPOT", 999), ("KNC", "DEX_SPOT", 999),
    ("LRC", "DEX_SPOT", 999), ("ODOS", "DEX_SPOT", 999),
    ("ORCA", "DEX_SPOT", 999), ("OSMO", "DEX_SPOT", 999),
    ("RAY", "DEX_SPOT", 999), ("RUNE", "DEX_SPOT", 999),
    ("SAUCE", "DEX_SPOT", 999), ("SRM", "DEX_SPOT", 999),
    ("SUN", "DEX_SPOT", 999), ("VELODROME", "DEX_SPOT", 999),
    ("ZRX", "DEX_SPOT", 999),
    # Privacy
    ("ALEO", "PRIVACY", 999), ("NIGHT", "PRIVACY", 999),
    ("SCRT", "PRIVACY", 999),
    # Liquid staking / restaking wrappers and staking infrastructure
    ("BNC", "STAKING_DERIV", 999), ("EIGEN", "STAKING_DERIV", 999),
    ("ETHFI", "STAKING_DERIV", 999), ("FIS", "STAKING_DERIV", 999),
    ("JITOSOL", "STAKING_DERIV", 999), ("JTO", "STAKING_DERIV", 999),
    ("LAYER", "STAKING_DERIV", 999), ("LSETH", "STAKING_DERIV", 999),
    ("LSSOL", "STAKING_DERIV", 999), ("METH", "STAKING_DERIV", 999),
    ("MSOL", "STAKING_DERIV", 999), ("OBOL", "STAKING_DERIV", 999),
    ("PUFFER", "STAKING_DERIV", 999), ("REZ", "STAKING_DERIV", 999),
    ("RPL", "STAKING_DERIV", 999), ("SSV", "STAKING_DERIV", 999),
    ("SWELL", "STAKING_DERIV", 999),
    # Stablecoins and tokenised fiat (payment instruments; zero-return)
    ("AUD", "STABLE", 999), ("AUDX", "STABLE", 999),
    ("AUSD", "STABLE", 999), ("BRL1", "STABLE", 999),
    ("COPM", "STABLE", 999), ("EUR", "STABLE", 999),
    ("EURC", "STABLE", 999), ("EUROP", "STABLE", 999),
    ("EURQ", "STABLE", 999), ("EURR", "STABLE", 999),
    ("GBP", "STABLE", 999), ("MXNB", "STABLE", 999),
    ("PYUSD", "STABLE", 999), ("QCAD", "STABLE", 999),
    ("RLUSD", "STABLE", 999), ("RSR", "STABLE", 999),
    ("TGBP", "STABLE", 999), ("USD1", "STABLE", 999),
    ("USDD", "STABLE", 999), ("USDG", "STABLE", 999),
    ("USDQ", "STABLE", 999), ("USDR", "STABLE", 999),
    ("USDS", "STABLE", 999), ("USUAL", "STABLE", 999),
]
