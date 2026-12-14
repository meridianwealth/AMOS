# CL-1201: every production EODHD read bypasses the vendor verification gate — four steps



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

## 2. Step 2 — research at each break, graded

Run 2026-12-14 by a research leg (WebSearch and WebFetch). **Every peer-reviewed row was read at ABSTRACT
depth only:** the full texts returned 403 or no readable text. No row's replication was checked, so the
A rows are A on their peer review alone, and that is stated. **No source measures EODHD outside the scope
already logged.**

| Grade | Source (what it sells) | Quote (read) | Bears on |
|---|---|---|---|
| A | Ince and Porter (2006), "Individual Equity Return Data From Thomson Datastream: Handle With Care!", J. Financial Research 29(4):463-479 (ideas.repec.org/a/bla/jfnres/v29y2006i4p463-479.html). Abstract only | *"naive use of TDS data can have a large impact on economic inferences"*; after screening, *"inferences drawn from TDS data are similar to those drawn from CRSP."* | the screens carried from the US to four European markets, but the benchmark check was possible only in the US, and screening still mattered in Europe. A vendor's data quality is a per-market question. Scope: Datastream, not EODHD |
| A | Alexander and Dakos (2020), "A critical investigation of cryptocurrency data and analysis", Quantitative Finance 20(2):173-188 (econpapers.repec.org/RePEc:taf:quantf:v:20:y:2020:i:2:p:173-188). One abstract sentence | *"Less than half the crytocurrency papers published since January 2017 employ correct data"* | crypto data quality depends on source and venue, so it is its own scope. Scope: crypto, about 2017-2019 |
| B | Schwenkler, Shah and Yang, "Aggregate Confusion in Crypto Market Data", Management Science, DOI 10.1287/mnsc.2025.00611. Abstract via an indexer; peer-reviewed but recent and not replicated, so graded below A (no seller) | *"We present one of the first systematic audits of cryptocurrency market data quality across leading vendors."* | large differences between crypto vendors (the abstract's summary). Whether EODHD is among them is unchecked |
| A | Brownlees and Gallo (2006), "Financial econometric analysis at ultra-high frequency: Data handling concerns", CSDA 51(4):2232-2245 (ideas.repec.org/p/fir/econom/wp2006_03.html). Abstract only | *"we examine the impact of data handling on statistical modeling"* | intraday data needs cleaning that daily data does not: a separate scope. Scope: NYSE TAQ ticks, not vendor bars |
| A | **Contrary, mildly.** Barndorff-Nielsen, Hansen, Lunde and Shephard (2009), "Realised kernels in practice: trades and quotes", Econometrics Journal 12:C1-C32. Abstract only | *"We compare the estimates based on trade and quote data for the same stock and find a remarkable level of agreement."* | two data kinds agreed once cleaned, but only inside one intraday scope. It does not carry across scopes |
| B | EODHD, "Our Data Sources and Data Partners" (eodhd.com/financial-apis/our-data-sources-and-data-partners/), fetched 2026-12-14. EODHD sells the data | *"All CFDs (stocks, indices, mutual funds, ETFs), and Forex are not provided by exchanges but rather by market makers"*; *"The data for companies with large and mid capitalizations for major exchanges we re-check manually by our team"* | **the vendor's own sources differ by scope**: US equities Nasdaq Cloud API, Europe Cboe Europe, Australia ASX, Canada Quotemedia, forex market makers. Its own manual re-check covers only large and mid caps on major exchanges. Crypto and intraday sources are not stated |
| C | **Contrary.** OCC Bulletin 2023-17, interagency third-party risk guidance (occ.gov/news-issuances/bulletins/2023/bulletin-2023-17.html). Regulator guidance; graded C here because it is not about market data | *"commensurate with the bank's risk profile and complexity"* | sizes due diligence by risk, not per data set, which allows a lighter vendor-level check. Not leaned on |

**Could not open:** BCBS 239's full text (no Principle 3 quote); the full texts of the A rows.

**What the research says at each step-1 break:**
- **O1** (a vendor-level record certifies every scope) is contradicted by the vendor itself: each scope has a different upstream source. Every scope-specific study finds quality is a per-scope question.
- **O2** (enforce per scope) is what the sources would support in principle. But no source measures the size of the error in an unsampled EODHD scope. Refusing a scope is therefore a cost with no measured benefit, and the contrary row (risk-proportionate checks) argues against paying it blind.
- **O3** (record per scope) states exactly what is known: one scope sampled, the rest not. It turns into O2 one scope at a time, as each scope's sample pull is logged.

**E, worth pre-registering:** compare each unsampled scope with a second independent source we already hold (the broker's own history, `runtime/broker_bars.py`, for IBKR- and Kraken-routed legs). This is R-CL1217-1's V2, and it would give the first measured error per scope.

## 3. Step 3 — the recommendation, refined from steps 1 and 2

### Recommend O3: a per-scope verification record in RECORD mode, on every EODHD path, PROVISIONAL

**What it does.**
1. **The record becomes data, not a memory.** `verification_gate.py` gains the logged verifications as a
   per-(vendor, scope) table. EODHD `us_eod` is VERIFIED on 2026-07-31, citing `STRATEGY_HISTORY.md` §19 and
   `artifacts/eodhd_sample_pull_verification_2026-08-21.md`. Every other scope is UNVERIFIED by absence,
   because no record exists for it. It also gains a `scope_of(symbol, interval)` reading. The scopes are:
   - `us_eod` (a `.US` daily or ohlcv read);
   - `us_intraday`;
   - `crypto` (`.CC`);
   - `forex` (`.FOREX`);
   - `non_us_equity` (any other exchange suffix);
   - `aux`.
2. **The bypass leaves production.** `market_data.get_daily`, `get_daily_ohlcv` and `aux_feeds` build the
   adapter with the production registry built from that record, not `bypass_verification_gate=True`. The
   adapter's vendor-level check now passes because a logged record exists, which is what its contract
   asks. The bypass stays only in the sample-pull script.
3. **Every EODHD sidecar names its scope's state.** The three sidecars the EODHD paths write
   (`market_data.py` around 1210 daily, 1278 ohlcv, 1445 intraday) carry `verification`: the scope, VERIFIED
   with its log ref, or UNVERIFIED. This covers the intraday path the adapter never sees. The state is said
   where each series is stored, and a reader of any cached series can see it.
4. **Enforce, one scope at a time.** `ENFORCED_SCOPES` is empty. A scope placed in it refuses its fetch
   when unverified, raising the gate's own `VendorVerificationAbsent`. The fetch reports a failed fetch,
   as any refused fetch does. Today nothing is refused.

**What it does that the check does not require.** The check asks only that the bypass go. This build:
- makes the record durable;
- says the per-scope truth that the vendor's own page and every scope study point to (step 2);
- reaches the intraday URL builders that no adapter flag could;
- gives each future sample pull a one-line way to move its scope to VERIFIED and then to ENFORCED.

**Each step-1 break, fixed:**
- O1's overclaim: the vendor-level pass is never shown alone; every series carries its scope's state.
- O2's halt: nothing is enforced until a scope is logged.
- The intraday blind spot: closed by the sidecar field.

**Stated limits.**
- RECORD mode refuses nothing, so unverified data still reaches T1, exactly as today, but is now NAMED.
  That is a declared gap (R4 (c)), never a reading that the data is fine.
- `binance_minutes` and the Binance paths are a different vendor and are out of this row's scope. Their
  sidecars are unchanged.
- The four scripts that pass the bypass keep it here; each is a one-off fetch tool. They are listed as a
  LIMIT, not silently left.

**What Hussain alone settles:** nothing in O3. Logging a sample pull for a scope, which moves it to
VERIFIED, is a human's verdict on returned data by the script's own rule. Choosing to ENFORCE a scope
changes what the loops can read, which is his.

**Rejected options:**
- O0: the contract is broken.
- O1: it certifies unsampled scopes.
- O2: it halts every non-US-EOD read for a benefit no source measures.

## 4. Step 4 — no figure moves; the planted run is the simulation leg (pre-registered before the build)

No figure, threshold or policy moves: RECORD mode changes no read, and `ENFORCED_SCOPES` is empty. As in
R-CL1217-1, there is no Monte Carlo. The planted run, written before the build and run on HEAD first:
- **P1.** A `.US` daily fetch (`get_daily`, vendor stubbed) writes a sidecar whose `verification` reads
  scope `us_eod`, VERIFIED, with the 2026-08-21 log ref.
- **P2.** A `.CC` daily fetch writes scope `crypto`, UNVERIFIED.
- **P3.** An intraday fetch writes scope `us_intraday`, UNVERIFIED.
- **P4.** The production adapters are built without `bypass_verification_gate=True` (no production
  library call site passes it).
- **P5.** A scope placed in `ENFORCED_SCOPES` while unverified refuses its fetch with
  `VendorVerificationAbsent`.
- **Twin T1.** With `ENFORCED_SCOPES` empty, every scope's fetch proceeds.
- **Twin T2.** A VERIFIED scope in `ENFORCED_SCOPES` proceeds.

**Decision rule (fixed now).** Build O3 if P1-P5 are RED on HEAD and every P and T is GREEN on the build.

## 5. Step 4 — results, against the pre-registration at 2b6ac9b2

`tests/test_cl1201_verification_scope.py`, written after the pre-registration and before the build:

| Node | On HEAD 2b6ac9b2 | On the build |
|---|---|---|
| P1 `.US` daily names `us_eod` VERIFIED with the 2026-08-21 log | RED (`KeyError: 'verification'`) | GREEN |
| P2 `.CC` daily names `crypto` UNVERIFIED | RED | GREEN |
| P3 intraday (`_eodhd_intraday`, urlopen stubbed) names `us_intraday` UNVERIFIED | RED (`KeyError`) | GREEN |
| P4 no production library call site passes the bypass | RED (`market_data.py` 1192 and 1267, `aux_feeds.py` 200) | GREEN |
| P5 an ENFORCED unverified scope refuses its fetch, and no file is written | RED (no `ENFORCED_SCOPES`) | GREEN |
| T1 nothing enforced: `.US`, `.CC`, `.FOREX` and `.LSE` all fetch, each adapter built with a registry | RED (no `ENFORCED_SCOPES`) | GREEN |
| T2 an ENFORCED VERIFIED scope still fetches | RED | GREEN |
| `scope_of` reads each scope | RED | GREEN |

**VERDICT by the rule fixed at 2b6ac9b2: BUILD O3.** P1-P5 were red on HEAD, and every node is green on
the build. The twins were also red on HEAD; they need the new names, which the rule did not require them
to have.

**Simulation leg (planted run):** tests/test_cl1201_verification_scope.py

## Differential

- **K1, the gate is unwired** (the row's reading). This predicts that the record exists and the callers
  pass the bypass. Confirmed: a record exists (§19), and seven call sites bypass.
- **K2, the gate was never meant for production reads.** This predicts that the adapter's contract
  permits a default bypass. Refuted by its own docstring: *"never as a silent default."*
- **K3, the record does not cover what the loops read.** This predicts that the record's scope is narrower
  than the reads. Confirmed (step 1): US end-of-day equity alone. **K1 and K3 are both true.** Wiring the
  gate on the record as it stands (O1) would certify unsampled scopes. That is why the build records scope,
  not just the vendor.

## Gap (R3)

**Missing:** a durable, per-scope record of which vendor data has been verified, consulted on every EODHD
read path. **What the system does in its absence:** every read bypasses the gate. Nothing says which
scopes were never sampled. The intraday path cannot be gated at all.

## Classification

Not a kept kind (no Sharia, live-order or money row, and not F203). RECORD mode changes no read. Moving a
scope to ENFORCED is a change to what the loops can read, which is Hussain's, and it is not done here. No
new number enters a decision path.

## Pre-mortem

Assume this failed in a month. Why?
- **A scope string drifts.** For example, a `.US` symbol read at `"daily"` is called intraday. `scope_of`
  takes the interval spellings the paths use: `1d`, `daily`, `ohlcv`, `d`, `eod`. The test pins each scope.
- **A caller catches `VendorVerificationAbsent` as a generic fetch error once a scope is enforced.** That
  is acceptable: an enforced refusal is a refused fetch, and nothing is enforced today.
- **Someone adds a RECORDED row without a logged sample pull.** The row cites a `log_ref`, and the
  comment above `RECORDED` says it is a human's verdict.
- **The aux sidecars still do not carry the state.** That is a stated LIMIT, below.

## Own measurement

Derived from data: the live cache's file names by scope (step 1, measured 2026-12-14). Of the files the
loops keep current, only the `us_eod` scope (741 daily and 340 ohlcv) is in the logged sample's scope.

## Reconciliation

- **Code.** The adapter contract and seven callers contradicted each other (clause (a)). The intraday path
  sat outside the adapter.
- **Vault.** CL-1201 says the gate "checks nothing".
- **Record.** §19 logged one scope and its own verdict line limits itself to the wave-1 rows.
- **Research.** The vendor sources each scope differently, and the scope studies treat quality as
  per-scope.
- **Where they disagree, and why.** The row's cure (drop the bypass) assumes one vendor-level record means
  verified. That is an assumption the vendor's own page and the scope studies overturn.

**Stated LIMITS.**
- RECORD mode refuses nothing.
- The aux sidecars carry no state yet.
- Four one-off fetch scripts keep the bypass (`fetch_and_screen_named_instruments.py`,
  `fetch_constituent_volume.py`, `fetch_crypto_universe.py`, `fetch_extended_panel.py`).
- Binance paths are another vendor and are out of scope.

**Agreement:** the code reading, the store measurement, the research and the planted run agree that
EODHD's verification covers one scope of the several the loops read, and that the honest state is that
scope VERIFIED and the rest UNVERIFIED and named. They disagree with the row's own cure, which would have
certified every scope from the one sample.
