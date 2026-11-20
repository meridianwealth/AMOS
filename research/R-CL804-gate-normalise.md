# R-CL804 — the prospecting gate reduces a crypto spelling through the one declared normaliser (F156-DISCOVERED-BASIS-MISATTRIBUTED, CL-804; register row G35, CP-GATE-NORMALISE)

Session A6, worktree wt-A6, 2026-11-20. Build: one line of `adaptive_apex/prospecting/screening_gate.py`
(`crypto_screener_v1`), plants and twins `tests/test_cl804_gate_normalise.py`.

## Route (R4)

The claim: *the screening gate reads a non-USD cross as its spot asset and approves it.*
FILE and QUOTE, at 6d2b44ea: `adaptive_apex/prospecting/screening_gate.py:513`,
`asset = instrument.split("-")[0].split(".")[0]`, then `crypto_screening.group_of(asset)`.

1. Own cached data: `data/prospecting/screen_buckets.json` (live) holds 556 crypto verdicts and every one is a
   `-USD` spelling, so the store shows no mis-screened cross. It cannot answer the claim; the claim is about a
   spelling the store has never held.
2. The failing thing's own docstring: `crypto_screener_v1` says nothing about how a spelling is reduced. The
   normaliser's does: `compliance/crypto_screening.py`, *"DECLARED SETS ... A generic 'drop everything after the
   dash' would rewrite a future asset whose own ticker contains one, and a generic vendor-suffix strip would let an
   EQUITY spelling into the §8 CRYPTO screen"*. Two owners disagree, and by clause (a) that is the finding.
3. Provenance and scope: `SECTION8_QUOTE_CURRENCIES = ("USD",)` and `SECTION8_VENDOR_SUFFIXES = (".CC",)` are
   *"measured rather than assumed"* on 2026-10-04 (addendum 563). Their scope is §8's screen. The gate is a §8
   screen and sits outside them.
4. Consumer: `scripts/run_prospecting.py:237` builds the gate's crypto screener; its verdicts are saved to
   `screen_buckets.json` and synced into the creation loop's universe. An approval here is an admission.
5. The store of what happened: as step 1, no cross has been screened.
6. The ledger: addendum 563 §6 found it by the normaliser's own plant and measured *"ETH-EUR -> bucket APPROVED"*,
   and left it: *"NOT FIXED IN THIS ACT, deliberately ... a behaviour change to an admission path and deserves its
   own measurement and its own row. G35 CP-GATE-NORMALISE."* CL-804 (A1, 2026-11-17) gave that row a fault id.
The claim is answered at step 6 as a KNOWN, LATENT defect, and reproduced at HEAD: `ETH-EUR`, `ETH-BTC`,
`BTC-USDT`, `ETH.US` and `UNI-EUR` all read `approved` (measured below).

## What exists (S3)

`tools/capability_inventory.py --check normalise`: 22 modules; the capability is
`compliance/crypto_screening.py` `normalise` (:179). Nothing is built here but the call.
A census of other own-strip sites (`split("-")[0]`, `replace("-USD"...)`, `rsplit("-"`) over `adaptive_apex/`,
`scripts/` and `tools/` finds one that feeds a §8 screening decision: this line. The others reduce a symbol for a
vendor fetch, a cost lookup or a scenario family id (`data_vendors/market_data.py:891`, `research/cell_cost.py:973`,
`scripts/measure_per_instrument_cost.py:232`), and none issues a bucket.

## Differential

- **G-a, the gate does not call the declared normaliser.** *Separating evidence:* with `cs.normalise` swapped for
  the generic-strip plant, the HEAD gate's verdict on `ETH-BTC` does not move (approved under both), so the gate
  is not reading the declared sets at all.
- **G-b, the declared sets are too narrow (EUR, USDT and others should be declared quotes).** Then the strip
  would be right by accident and the normaliser wrong. *Separated by:* 1,112 of 1,112 live spellings carry `USD`
  and no other quote (measured below), so no held instrument needs another quote; and widening
  `SECTION8_QUOTE_CURRENCIES` changes what §8's screen admits, which is a ruling (S10, S13). Not this row.
- **G-c, a refused spelling should be REJECTED rather than PENDING.** *Separated by:* the screener already has a
  path for *"named by neither §8 nor the screening board's table"* and it is PENDING, which admits nothing
  (`valid_until` None, no review row). A new bucket for it would be a new policy.
Chosen: **G-a**.

## Gap (R3)

**Missing:** the gate's use of the one declared normaliser. **Today, in its absence:** the gate drops any quote
and any dotted suffix before the §8 lookup, so a cross, a stablecoin-quoted pair or an equity-suffixed spelling of
a named asset is approved as the spot asset, with an approval window, and a board asset on a cross also writes an
operator-review row saying it was admitted.

**What the mechanism does that the check does not require:** the row's check is `ETH-EUR`. The call also refuses
`BTC-USDT`, `ETH-USDC.CC`, `ETH.US` and `BTC-USD.US`; it writes the refused spelling WHOLE into the verdict's
basis, where the old line would have written `ETH`; it stops the review-queue row for a spelling that was not
admitted; and it puts the gate under the normaliser's own Monte Carlo gate, whose I2 plant now moves the
prospecting gate's verdict where before it could not (measured below).

## Classification

The row is tagged `[COMPLIANCE]` and the fix touches an admission path, so it was read against the delegation
interval rather than assumed inside it. It moves no money and no venue order. It is no §51 or §46.3 amendment and
no append-only rewrite, sends nothing outside, and puts **no new number in a decision path**. On the universe and
on compliance: it changes **no** verdict the estate holds (1,112 of 1,112 identical, measured below); it can only
REMOVE an approval, never add one; and it applies a declared set that addendum 563 already measured and recorded,
on a row whose register cell reads owner *engineering*, *Needs a ruling: no*, dispatched from batch B-7 (Hussain,
2026-11-19: "yes"). It decides nothing about whether a non-USD quote is permissible: that stays unruled, and is
named below as the one thing this build leaves for a ruling if a cross is ever wanted. Built, not parked.

## Pre-mortem

Assume this fix failed in a month. Why?
1. *A venue lists a pair the estate wants on a non-USD quote, and it sits pending with a basis that reads like a
   board backlog.* The basis names the whole spelling (`ETH-EUR: named by neither ...`), so the cause is legible;
   the cure is a ruling on the declared quote set.
2. *A vendor changes its suffix (not `.CC`) and every crypto spelling goes pending at once.* That is a loud
   failure in the right direction: approvals expire to pending, nothing is wrongly admitted. The old line would
   have hidden the change. Pinned by the twin over the tracked hand universe.
3. *A second strip appears elsewhere.* `test_the_gate_holds_no_shortening_rule_of_its_own` reads the screener's
   source. It does not cover a new module; the census above is the record that none exists today.
4. *The normaliser itself is loosened.* Its own gate (`scripts/mc_section8_symbol_namespace.py`, I2) goes RED,
   and since this build the prospecting gate inherits that protection.

## Sources, graded

Fetched 2026-11-20 by a research leg (extracts through a fetch tool, some quotes returned in segments: check the
wording at the URL before pinning any of it in a test or an ask). What was not opened is marked NOT USED.

| Grade | Source | Verbatim | What it supports | Scope and limits |
|---|---|---|---|---|
| A | Kraken REST, Get Tradable Asset Pairs, https://docs.kraken.com/api/docs/rest-api/get-tradable-asset-pairs (the venue's own API documentation) | `base`: *"Asset ID of base component"*; `quote`: *"Asset ID of quote component"*; *"Pair keys use the internal format (`XXBTZUSD`)."* | The venue DECLARES base and quote per pair; its own pair key has no delimiter to split on | Says nothing of the `-USD` and `.CC` spellings, which are our vendor's |
| A | Kraken REST, Get Asset Info, https://docs.kraken.com/api/docs/rest-api/get-asset-info | *"Asset keys use legacy `X`/`Z`-prefixed format (`XXBT`, `ZUSD`)."* | The X/Z codes are a legacy list, which is why `KRAKEN_LEGACY_CODES` is a map | The spelling depends on a request parameter (`assetVersion`) |
| A | Kraken support, "Bitcoin currency code: XBT vs BTC", https://support.kraken.com/articles/360001206766-bitcoin-currency-code-xbt-vs-btc (venue support text, not the API spec) | *"not all assets that start with X and Z retain a Prefix"*; *"this list is subject to change"*; *"We recommend making use of our Asset Info endpoint"* | A prefix cannot be stripped by position; the venue points to reference data | The list itself was not retrieved |
| B | CCXT Manual, https://docs.ccxt.com/docs/manual (a practitioner library; what its maintainers sell was not retrieved, so the interest is UNNAMED and the row shapes, it does not decide) | *"Attempting to parse the symbol string is highly discouraged, one should not rely on the symbol format"*; *"HOT often stand for either `Holo` or `Hydro Protocol`."* | The most direct statement against delimiter parsing; one code, two coins | ARGUES THE OTHER WAY in part: the same manual says *"base is always before the slash, quote is always after the slash"* inside its own unified format. Position is defined within one declared format, not across formats |
| A | FIX 4.4 tags 55 and 48, read through OnixS's dictionary, https://www.onixs.biz/fix-dictionary/4.4/tagNum_55.html | Tag 55: *"Common, 'human understood' representation of the security."* Tag 48: *"Requires SecurityIDSource <22>."* | A standard separates a human symbol from an identifier whose scheme must be declared | A vendor's rendering of the standard; no statement that Symbol must not be parsed |
| B | CoinAPI blog, https://www.coinapi.io/blog/crypto-symbol-normalization-asset-id-vs-symbol-id (sells a market-data API with normalised symbols, the remedy it describes) | *"Ticker symbols aren't globally unique."* | Collisions (TON) and venue spellings (`XBTUSD`, `BTCUSD`) | No measurement or incident count |
| C | CoinDesk, "The Trouble With Ticker Symbols", 2021-09-05 | Paxos: *"It's common for projects to share tickers in the cryptocurrency space."* | A documented collision (USDP) | Anecdote; not a parser misreading a pair |
| A | Securities Commission Malaysia, Shariah Advisory Council resolution "Digital Assets from Shariah Perspective" (meetings of 29 June and 20 July 2020), https://www.sc.com.my/development/icm/shariah/resolutions-of-the-shariah-advisory-council-of-the-sc (a regulator's Shariah body; a formal resolution, one jurisdiction) | Unbacked: *"categorised as 'urudh and it is not a currency from Shariah perspective"*; *"not subject to the principle of bai` al-sarf"*. Backed by currency: *"it is categorised as a currency from Shariah perspective"*; *"subject to the principle of bai` al-sarf"* | THE OTHER WAY: for an unbacked asset the classification is the ASSET's, and exchange rules do not attach to trading it, so on this reading an ETH/EUR spot trade is ETH. AND the quote leg can matter: a currency-backed token is itself under sarf | Names no asset and no pair. Reading USDT as "backed by currency" is this note's reading, not the resolution's text |
| B | Islamic Finance Guru, "Cryptocurrency – Haram or Halal? Definitive Guide", https://www.islamicfinanceguru.com/articles/cryptocurrency-haram-or-halal-definitive-guide (sells courses, a book and investments through a sister company) | Mufti Faraz Adam: *"before investing in a specific cryptocurrency it is vital to screen it"*. Shaykh Joe Bradford: *"the Islamic principles of currency exchange must be applied to those dealing in these currencies."* | Screening is per asset; and, against that, the exchange itself is rule-bound | Second-hand for the scholars; on stablecoins, *"Our analysis is not complete"* |
| C | Decrypt, 2019-08-28, on Amanie Advisors' ether paper | *"because ether is a utility token ... the Shari'ah laws around currency don't apply"* | THE OTHER WAY, second-hand | The paper was not fetched; never leaned on |
| E | A documented incident of software misreading a base asset by delimiter parsing | none found (searched) | Would be our own experiment: it is the plant in `scripts/mc_section8_symbol_namespace.py` | Unestablished outside this estate |

NOT USED (not opened): AAOIFI Shari'ah Standard No. 1, Trading in Currencies (members only, scope page read);
ISO 4217's own text (403; a Wikipedia rendering was read and is not cited); the Amanie and Faraz Adam papers
themselves; SEC release 34-88477; Balashov and Nikiforov 2019 (abstract only, equities).

**What no source covers:** whether an ETH/EUR spot pair carries the ruling of ETH/USD. No fetched source names a
fiat quote currency as a factor either way; and none says what applies when an unbacked asset is exchanged against
a currency-backed stablecoin.

## Reconciliation

- **Code (what runs):** the gate strips generically; the §8 screen strips by declared set. Two rules for one
  question.
- **Vault (what was ruled):** G35's done cell: *"a non-USD cross is not bucketed as its spot asset; the gate holds
  NO symbol-shortening rule of its own but calls the one declared normaliser; and the bucket change for every
  instrument in the universe is measured and recorded before the swap, not after"*. Unbuilt intent since
  2026-10-04.
- **Research (what is known):** on symbology the venue (Kraken, grade A) declares base and quote as fields and calls its prefix list *"subject to change"*, which is the declared-set doctrine the normaliser already follows. On permissibility the one formal source (SC Malaysia, grade A) argues the other way for an unbacked asset: the classification is the asset's, so a EUR quote would not change it; the same resolution puts a currency-backed token under sarf, so a stablecoin quote might. No source settles the pair question. That is why the build admits no quote beyond the declared one and rejects none permanently: a refused spelling is PENDING, which a ruling on the declared set can lift.
- **Why they disagree:** an unbuilt intent, not a stale document and not an overturned assumption. Addendum 563
  held the swap back for its measurement; the measurement is the section below.

## Measured on our stores

Measured on this tree against the live stores on 2026-11-20 (live root
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, read-only), the fix applied in wt-A6 and HEAD's module loaded
beside it from `git show HEAD:adaptive_apex/prospecting/screening_gate.py`:

| What | Count | Source |
|---|---|---|
| Crypto spellings, all stores | 1,112 | every `universe_u-*.json` snapshot (crypto nodes), `screen_buckets.json` (verdicts whose basis is §8's or the board's), `config/instrument_universe.yaml` and `instrument_universe_synced.yaml` (symbols and `trade_via`), `targeting_table.json` |
| of which quote `USD` | 1,112 | the same |
| of which suffix `.CC` / none | 556 / 556 | the same |
| Old strip and `normalise` give a different asset | 0 | the same |
| HEAD screener and fixed screener give a different verdict (any of instrument, venue, bucket, basis, screened_on, valid_until) | 0 of 1,112 | both screeners run on each spelling |
| Stored crypto verdicts | 556: 552 approved, 4 pending | `screen_buckets.json` |

The same two screeners on spellings the estate does not hold:

| Spelling | HEAD | Fixed | Fixed basis |
|---|---|---|---|
| `ETH-EUR` | approved | pending_screen | `ETH-EUR: named by neither §8 nor the screening board's table` |
| `ETH-BTC` | approved | pending_screen | the same form |
| `BTC-USDT` | approved | pending_screen | the same form |
| `ETH.US` | approved | pending_screen | the same form |
| `UNI-EUR` | approved (and a review row) | pending_screen (no review row) | the same form |
| `XETH-USD` | approved, basis `(XETH)` | approved, basis `(ETH)` | `§8 Group A spot-route (ETH)` |

The last row is the one visible change on an ACCEPTED spelling: a Kraken legacy code now prints §8's plain asset
name in the basis. No legacy-coded spelling is in any store (0 of 1,112 differ).

A first run of the comparison printed *"identical verdicts 0"*. That was my error, not a finding: it compared a
`ScreenVerdict` of HEAD's module with one of the fixed module, two different classes, which are never equal. The
figures above compare the six fields.

## Simulation

No figure, threshold or policy moves, so no new `mc_` script is owed. The mechanism this build calls already has
its gate, `scripts/mc_section8_symbol_namespace.py` (addendum 563; four invariants, two plants, worlds of eight
spelling shapes). Run on this tree, 2026-11-20: bare, **GREEN**; `--plant-generic-quote-strip`, **RED**, *"I2: 80
failure(s) (first: ('EGLD-EUR', 'cross_quote', 'RESOLVED to EGLD group A'))"*. That plant is the mistake the
prospecting gate carried. Traced through both screeners on `ETH-BTC`:

| `cs.normalise` is | HEAD gate | Fixed gate |
|---|---|---|
| the declared function | approved | pending_screen |
| the generic-strip plant | approved | approved |

HEAD's gate is blind to the normaliser (wrong either way). The fixed gate follows it, so the scenario the research
covered, a cross read as spot, is now covered at the gate by I2 and by this build's plants.
The build's own plants: `tests/test_cl804_gate_normalise.py`, 19 collected; on HEAD's gate 9 failed and 10 passed
(every plant red, every twin green), with the fix 19 passed.

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell, uncounted trials: none applies; nothing is fitted or scored.
- Cost differences: none; no cost path reads the screener's asset name.
- **A settled ruling it re-opens:** none. Addenda 216 and 217 (lookthrough and stables admitted) are untouched:
  `UNI-USD`, `USDT-USD` and `XMR-USD` approve as before (`tests/test_lookthrough_admissions.py`, in the focused
  set). `USDT-USD` is USDT as the ASSET on the declared quote; `BTC-USDT` is USDT as an undeclared QUOTE, and only
  the second is refused.
- **An existing module it duplicates:** none; it removes a duplicate.
- Broke on first reading and fixed: the plant list first held only dash crosses. The old line also cut at the
  first DOT, so `ETH.US` and `BTC-USD.US` were added, and both were red on HEAD.

**Agreement:** the three legs agree. The code leg shows two rules for one question; the measurement shows the swap
moves 0 of 1,112 held verdicts and refuses five of five unheld spellings the old line approved; the simulation leg
shows the old gate could not see the normaliser's plant and the fixed one does. They DISAGREE with the research in
one place, stated in the reconciliation: whether a non-USD quote is itself impermissible is not something this
build decides or the sources settle, and the build takes no side. It refuses what is undeclared.

## Left for a ruling, not built

If a non-USD-quoted crypto pair is ever wanted, the act is an entry in `SECTION8_QUOTE_CURRENCIES` with its own
basis, which is Hussain's (S10, S13). Nothing asks for one today: no store holds such a spelling.
