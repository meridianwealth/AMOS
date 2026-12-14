# CL-1201: every production EODHD read bypasses the vendor verification gate — four steps

**Four-step: step 1 of 4**

Cluster F14-VENDOR-FETCH-AND-TIME, hand #16. Session A10, worktree wt-A10, 2026-12-14. The row is
engineering (`eng`), and the fix's default is self-resolved and built PROVISIONAL under the hand's routing.
It is not a kept kind. Changing a read path that feeds T1 is the live loops' data, so the four steps
come first.

## Route (R4, with file and quote)

The claim (vault `05-build/open-items.md`, CL-1201): *"Every production EODHD fetch passes
`bypass_verification_gate=True`, although the adapter's own contract says the bypass exists ONLY for the
sample-pull verification script and 'never as a silent default'."*

- **Step 2, the docstring.** `adaptive_apex/data_vendors/eodhd_adapter.py` `__init__`: *"The bypass exists
  only for the sample-pull verification script itself, which IS the verification and cannot be gated
  behind its own not-yet-existing result — it must be passed deliberately, never as a silent default."*
  `verification_gate.py`: *"A vendor is verified only because a human called `register_verified` after
  the real sample-pull log entry already exists."*
- **Step 3, the provenance AND ITS SCOPE.** A record exists: `STRATEGY_HISTORY.md` §19 (2026-07-31) and
  `artifacts/eodhd_sample_pull_verification_2026-08-21.md`. Its scope is three samples, all US end-of-day
  equity:
  - LEH.US 2007-2008, delisted coverage;
  - JCP.US 2019-2020, delisted coverage;
  - AAPL.US 2020, adjusted-close scaling.

  §19's verdict line limits it to *"EODHD, 11 non-commodity wave-1 rows"*.
- **Step 4, who consumes.** The registry is in-memory only: `VendorVerificationRegistry()` holds nothing
  until a caller registers. One production caller builds one: `scripts/rebuild_breadth_pit.py` `adapter()`
  registers `"eodhd"` from the 2026-08-21 log. Every other path passes the bypass:
  - `market_data.py:1191` and `:1266`, `get_daily` and `get_daily_ohlcv`;
  - `aux_feeds.py:200`;
  - `scripts/fetch_and_screen_named_instruments.py:140`, `fetch_constituent_volume.py:69`,
    `fetch_crypto_universe.py:76` and `fetch_extended_panel.py:63`;
  - `scripts/eodhd_sample_pull_verification.py:127`, the one sanctioned use.
- **Clause (a).** The adapter and its callers contradict each other. That is the finding.

## 1. Step 1 — each option broken alone, measured on our stores

**Measured on this tree, 2026-12-14** (derived from data: the live `data/cache/` file names, read-only, by
exchange suffix and interval). These are the scopes the loops read and keep current:

| Scope | Cache files | In the logged sample's scope? |
|---|---|---|
| US end-of-day (`_US_daily`, `_US_ohlcv`) | 741 + 340 | **yes**: LEH, JCP, AAPL |
| US intraday (`_US_1h`, `_US_15m`) | 431 + 431 | no |
| crypto (`_CC_*`) | 355 daily, 53 ohlcv, 269 1h, 270 15m | no |
| forex (`_FOREX_*`) | 157 daily, 153 15m, 152 1h | no |
| non-US equity (TO, HK, SW, LSE and others) | tens per exchange, daily and intraday | no |
| aux feeds (`aux_feeds.py`) | the aux caches | no |

**A second measurement, from the code.** Intraday reads do not pass through the adapter at all.
`market_data.py` builds the `https://eodhd.com/api/intraday/` URL itself and calls `urllib.request.urlopen`
(lines 896, 1384, 1559). The row's own cure, dropping the bypass flag, would gate no intraday read: 1,606
of the cache files above.

The options, each broken alone:

| Option | What it does | Where it breaks, measured |
|---|---|---|
| **O0**, HEAD | every production adapter passes the bypass | the gate checks nothing; the contract's "never as a silent default" is broken at 7 call sites |
| **O1**, register from the record | production adapters build a registry from the logged 2026-08-21 record, so the gate passes | **a vendor-level record would certify scopes it never sampled**: crypto, forex, intraday, non-US and aux, the majority of the files above. That is R4 clause (c) in reverse: it would turn the absence of a measurement into a claim |
| **O2**, scope-level registry, ENFORCE | a record per (vendor, scope); an unrecorded scope is refused | every crypto, forex, intraday, non-US and aux refresh stops at once. T1's crypto and FX legs and every intraday cell go stale, and CL-1374's new grade would then read them AMBER. This changes what the loops can read, which is close to a universe change (FIX_DRILL step 6). Not honest as a default |
| **O3**, scope-level registry, RECORD | the same per-scope record. Reads proceed, but each fetch path names its scope's verification state: VERIFIED (with the log ref) or UNVERIFIED (named, never a zero). A health line lists the unverified scopes the loops read. One word per scope turns on ENFORCE once a sample pull for it is logged | reads unverified data exactly as today, but it is now said. It covers intraday only if the URL builders consult the same registry, so it must be wired there too, not only in the adapter |

**What no option does by itself:** produce a verification for the unsampled scopes. That is a data act
(`scripts/eodhd_sample_pull_verification.py` extended per scope) whose verdict, by the script's own rule,
*"belongs to a human reviewing the actual returned data"*. It is not this build's to tick.
