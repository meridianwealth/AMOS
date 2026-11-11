# R-CL527-CL528 — catalogue admission reads the row, not the spelling

F133-CATALOGUE-ADMITS-NON-SECURITIES. Session A5, worktree wt-A5, 2026-11-11.
Handed by Hussain at A5's terminal; hand recorded by amos-assistant.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/prospecting/catalogue_discovery.py`
admits US equities by spelling alone: `plain = _re.compile(r"^[A-Z]{1,6}$")` then
`sym = f"{t}.US"`, reading only `s.get("tickers", [])`; forex admits any six-letter
pair whose two halves are ruled currencies: `if len(pair) != 6 or pair[:3] not in ccys
or pair[3:] not in ccys: continue`, with no test that the halves differ.

1. **Our own cached data** answered it. `data/cache/catalogue_certified_spwo.json` carries
   a `holdings` list beside `tickers`, and thirteen rows read, e.g.,
   `{'ticker': 'CHF', 'name': 'SWISS FRANC', 'cusip': 'CASHCHF', 'weight_pct': 0.0}`.
   `data/cache/catalogue_forex.json` lists `USDUSD`, `EUREUR`, `GBPGBP`.
   `data/prospecting/instrument_universe_discovered.yaml` (discovered_on 2026-09-18)
   carries all sixteen.
2. **The failing thing's own docstring** says "EQUITIES — candidates from the
   certified-index holdings SNAPSHOT ... membership in a board-screened index IS the
   screen". A cash line is not a member of any index; the docstring's own premise is
   what the code fails to check.
3. **Provenance and its scope.** `adaptive_apex/prospecting/certified_holdings.py`
   filters `NON_SECURITY = {"CASH", "CASH&OTHER", "CASH & OTHER", "USD", "OTHER"}` by
   TICKER only, so `CHF`/`EUR`/... pass through as rows. Its scope never covered
   currency-coded cash lines.
4. **Who consumes the value.** `scripts/run_prospecting.py` turns each discovered
   `PASS-business+index` note into an APPROVED verdict in
   `data/prospecting/screen_buckets.json` (valid until 2026-12-31);
   `creation_universe_sync.build_synced_universe` files every approved ibkr verdict into
   `instrument_universe_synced.yaml`; `scripts/loop_background.py` merges hand + synced +
   discovered and hunts them.
5. **The store that records what happened.** `data/loop_state/bg_parked.jsonl` parks
   HKD.US 537 times, KVUE.US 248, EUREUR.FOREX 241, GBPGBP.FOREX 233, USDUSD.FOREX 212,
   SAR.US 169, JPY.US 89; `data/loop_state/bg_failures.jsonl` holds one judged trial on
   SAR.US (S-BG-15370, ts_momentum, g1 FAILED, 2026-09-24). No pass, no paper position.
6. **The ledger** has no ruling on non-security rows; addendum 229 (delegated
   admissions: "the SCREENS still decide, fail-closed") and addendum 231 govern.

The claim **survives**: the routing found no owner who explains the values.

## Differential

Two candidate gaps, and the evidence that separates them:

- **G1 — the parser keeps cash rows** (`certified_holdings.NON_SECURITY` is ticker-based).
  Fixing only the parser would leave the on-disk snapshots (fetched 2026-09-18) as they
  are until a refetch, would leave the self-pairs untouched, and would leave the thirteen
  APPROVED verdicts in the register until 2026-12-31. The parser is also right to keep
  the file faithful: Rule 6c-11 defines holdings to include "other positions".
- **G2 — admission never reads the row** (chosen). Discovery has the row
  (name, identifier, weight) in hand and reads only the ticker; it has the two legs of a
  pair and never compares them; and nothing withdraws an approval it gave on a basis it
  would now refuse.
- **G3 (rejected) — identity is the sentinel's job.** `sentinel.compute_sentinel` checks
  identity only against a venue reference price, and for equities no reference is
  supplied. But HKD.US (AMTD Digital, last bar 2026-11-10), SAR.US (Saratoga Investment,
  a lender, 2026-11-10) and JPY.US (an ETF, 2026-11-10) are LIVE series of the wrong
  issuer: a price-level identity check has no correct price to compare against, so the
  sentinel cannot be where this is caught. Separating evidence: the cache's last-bar dates.

## Gap

**What is missing:** a reading of the holdings ROW at admission (is this line a
security?), a reading of the venue's listing for the US spelling (is this ticker an
equity listed today?), a pair-is-a-pair test, and a withdrawal of approvals discovery
gave on a basis it now refuses.

**What the system does today in its absence:** thirteen currencies and three constant
series are universe members with PASS-business+index / PASS-ratified-spot-conditions
verdicts; three of them hunt live series of unrelated, uncertified issuers (one a
lender); the data gate parks the rest cell by cell, forever, and folds them into data-gap
open items.

## Classification

Against the delegation interval: this touches **the universe and compliance**. It is
classified as the APPLICATION of an existing ruling, not a new admission act, and every
removal is in the FAIL-CLOSED direction:

- addendum 229: screens decide, fail-closed; addendum 236: "the board certifies the
  COMPANY". A cash line names no company, so it was never within the board's certificate.
- a self-pair names no exchange rate, so the addendum-137 spot-conditions ruling, which
  covers currency PAIRS, never covered it.
- the listing witness (R-CL527-2) refuses two real certified companies the vendor no
  longer lists (KVUE.US, last bar 2026-10-30; DFKUY.US, no vendor series at all). That is
  the one part that removes a real board-certified name, so it is self-resolved as a
  PROVISIONAL and routed to amos-assistant, not taken as settled.

No new number enters a decision path except `EQUITY_LISTING_TYPES = {"Common Stock"}`,
chosen a priori from the vendor's own vocabulary (basis in the constant's comment).

## Pre-mortem

Assume this fix failed in a month. Why?

1. A new fund file spells cash with a valid-looking identifier (a FIGI for a cash
   account). Answer: the listing witness is the second leg; the gate's I6 measures that a
   random 9-character string passes the CUSIP check digit 2.9% of the time, which is why
   the identifier test is a row-type test and never the only one.
2. The listing record goes stale and refuses a new IPO constituent. Answer:
   `listing_witnesses` refuses on absence only when the listing is as new as the holdings
   (gate I4, plant `--plant-stale-listing`).
3. A real security with a typo'd identifier is refused. Measured: 0 of 584 real rows in
   the two live snapshots fail; the refusal is named with the row, so a typo is visible.
4. The withdrawal reverses a ruled approval. Answer: hand-file and equity-table symbols
   are `protected` (gate I5).
5. A string satisfies two standards (found by the gate's first run: `BBG000BLNNH7`, a
   mistyped FIGI, is a valid ISIN with prefix BB). Harmless for a row-type test; recorded.

## Sources (graded)

| Grade | Source | Finding | Weight here |
|---|---|---|---|
| A | SEC Rule 6c-11, 17 CFR 270.6c-11 (a)(1) and (c)(1)(i), the rule's text (law.cornell.edu) | "Portfolio holdings means the securities, assets or other positions held"; each holding shows "CUSIP or other identifier", "Description of holding", "Percentage weight" | Decides: a holdings file legally carries non-security lines, and the identifier field is where a line says what it is |
| A | CUSIP Global Services, identifier structure (cusip.com) | 6-character issuer, 2-character issue, check digit computed over the previous 8 | Decides the CUSIP check |
| A | ISO 6166 (ISIN); LSEG SEDOL masterfile spec (weights 1 3 1 7 3 9, no vowels); OMG FIGI 1.0 | Each identifier is self-checking by its own digit | Decides the other three checks |
| A | CRSP share-code convention (codes 10/11 = ordinary common shares; ADRs 30/31, closed-end funds 14/15/24/44); used in Shumway-style sample construction | Universe construction filters by SECURITY TYPE, not by ticker | Shapes the listing-type witness. **Argues the other way** against an identifier-only rule: a valid identifier can be a fund, a warrant or a right |
| A | Shumway (1997), delisting bias (read in abstract, as CL-481's note records) | Dropping delisted names biases historical samples | **Argues the other way** against the listing refusal; reconciled below |
| B | SP Funds / Tidal holdings CSV (issuer-published; the issuer sells the funds) | 13 CASH<ccy> rows, weight 0.0 or -0.02 | Our input, not evidence about it |
| B | EODHD exchange-symbol-list (vendor; sells the data) | Types per ticker; HKD and SAR are real NYSE common stocks, JPY an ETF | The listing witness; its coverage is the vendor's |
| E | Pre-registered: the identifier and listing legs are complementary, neither sufficient | Tested in `scripts/mc_cl527_catalogue_admission.py` | Confirmed (see Simulation) |

## Reconciliation

- **Code** (what runs): admission by spelling; approvals cached to 2026-12-31; three loops
  consume the result.
- **Vault** (what was ruled): addendum 229 delegates admission to the screens, fail-closed;
  addendum 236 says the board certifies the company. Nothing ruled that a cash line or a
  self-pair is admissible: the code's behaviour is UNBUILT INTENT, not a ruling.
- **Research**: the regulation says holdings include non-securities and tags each line
  with an identifier; the CRSP convention says filter by type; Shumway says do not drop
  delisted names from a historical sample.

Where they disagree, why: the code predates the full holdings file (addendum 306 added
`holdings` rows on 2026-09-18; discovery was written 2026-09-09 against tickers-only
stubs), so it is a STALE ASSUMPTION about its input. Shumway's objection is about
historical samples; admission decides what is hunted forward, and the counted trials
(SAR.US's S-BG-15370) stay counted. A departure is RECORDED, not erased: KVUE.US leaving
is exactly the departure CL-481 found the estate had never recorded.

## Measurement on our stores

Measured on this tree, 2026-11-11, `discover` as built in this fold against the live
`config/instrument_universe.yaml` and `data/cache/`:

- SPWO 379 rows: SEDOL 206, CUSIP 160, none 13 (the 13 CASH rows). SPUS 219 rows: CUSIP
  217, FIGI 1 (TPG Inc), none 1 (an ABIOMED CVR, never admitted, now named).
- Equities 466 -> 451: dropped the 13 currencies, DFKUY.US, KVUE.US; added none.
- Forex 51 -> 48: dropped EUREUR, GBPGBP, USDUSD. Commodities unchanged.
- Admitted .US listing types before: Common Stock 333, absent 12, ETF 1 (346).
- End to end on a scratch copy of `screen_buckets.json`: 18 approvals withdrawn, the
  synced universe 700 -> 682 equities_singles, a second pass withdraws none.
- Live series of the wrong issuer: HKD.US, SAR.US, JPY.US all last-barred 2026-11-10.

## Simulation

`scripts/mc_cl527_catalogue_admission.py`, 300 worlds, the shipped `discover` and
`withdraw_refused`, with check digits from an independent reference implementation:

- fixed seed 20261111: GREEN — 0 of 4,398 real securities refused; 1,030 non-security rows,
  1,223 self-pairs, 504 witnessed spellings all refused; 96 stale-listing names kept;
  withdrawal exact and idempotent; I6 0.029.
- fresh seed 7319: GREEN — 0 of 4,428; 1,057; 1,218; 509; 91; I6 0.028.
- plants: `--plant-spelling-only` RED (694 of 1,030 admitted — the listing leg alone
  missed two thirds, including every currency code that is also a real listing);
  `--plant-self-pair` RED (1,223 of 1,223); `--plant-stale-listing` RED (96 of 96 refused).

Scenario coverage against the research: type-filtering (CRSP) is covered by I4;
non-security lines (6c-11) by I2; delisting (Shumway) by I4's stale arm and by keeping
counted trials; a right/CVR by I2's fifth form.

## Break test (before adopting)

- **Reused holdout / hindsight labels / small N per cell:** no estimate is fitted; the
  rules are categorical. The listing type set was chosen a priori from the vendor's
  vocabulary, before the live measurement.
- **Uncounted trials:** none run; SAR.US's existing trial stays in the pool.
- **Cost differences:** none; no charge moves.
- **A settled ruling it re-opens:** none re-opened; it applies 229/236 fail-closed. The
  listing refusal of two certified names is routed as R-CL527-2 rather than presumed.
- **An existing module it duplicates:** `tools/capability_inventory.py --check` for
  cusip, sedol, isin, identifier: no check-digit code exists in the estate.
  `certified_holdings.NON_SECURITY` is a ticker filter at parse time and is left as is
  (the file stays faithful to the issuer).
- **Broke and fixed:** the gate's first run found a mistyped FIGI that is a valid ISIN;
  the anchor test was corrected to "fails its own standard".

**Agreement:** all three legs agree that a holdings line is admissible only on its own
row's evidence, and that the identifier and listing legs are each insufficient alone (the
regulation and CRSP by argument, the live stores by HKD/SAR/JPY, the simulation by the
694 of 1,030). They disagree only on delisted names, where Shumway's objection is about
historical samples and is reconciled by recording the departure and keeping every
counted trial.

## Provisional rulings (self-resolved, break-tested, IN FORCE, AWAITING PRESENTATION)

- **R-CL527-1** — a holdings row whose identifier satisfies no security-identifier check
  digit is not admitted, and an approval discovery gave such a symbol is withdrawn to
  PENDING with the refusal as its basis. Application of addenda 229/236, fail-closed.
- **R-CL527-2** — a US spelling the venue's listing (fetched on or after the holdings
  date) files as anything but Common Stock, or does not list, is not admitted; today this
  removes KVUE.US (delisted) and DFKUY.US (no vendor series). A listing older than the
  holdings witnesses nothing.
- **R-CL528-1** — a vendor pair whose base equals its quote is not admitted, and its
  approval is withdrawn.
