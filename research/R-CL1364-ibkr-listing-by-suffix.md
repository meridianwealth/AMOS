# R-CL1364 — an IBKR contract must be on the listing its vendor suffix names, and a stored quote taken on another listing is not the instrument's (F90-METAL-CLASS-BY-SUFFIX, session A12, 2026-12-11)

One engineering row, handed direct by amos-assistant on 2026-12-11 (batch B-2026-12-11c). Built on 6916e7b4 in
`adaptive_apex/execution/ibkr_listing.py` (new: the one suffix-to-listing map and the one listing reader),
`scripts/ibkr_cost_preview.py` (`resolve_conid`), `adaptive_apex/execution/quote_coverage.py`
(`measured_spreads`) and `adaptive_apex/research/cell_cost.py` (`quote_record`). `scripts/ibkr_quote_spread.py`
calls the same `resolve_conid` and is fixed with it, unchanged.

## 1. Route (R4)

**The claim:** `scripts/ibkr_cost_preview.py` `resolve_conid` at 6916e7b4 strips the suffix,
`bare = symbol.split(".")[0]`, and after CL-352's exact-symbol and secType filter takes `first = rows[0]`
with no comparison of the row's exchange to anything; the vault row (open-items.md, CL-1364) quotes the same
two lines. `adaptive_apex/research/cell_cost.py` `quote_record` keeps a run when
`r.get("symbol") == held`, and `adaptive_apex/execution/quote_coverage.py` `measured_spreads` keys a row by
`spread_key(sym)`; neither reads `conid_source` or an exchange.

Step 1 (our own cached data) answers: `data/health/ibkr_quote_spreads.jsonl` (live tree, read-only) holds 21
rows, one of them `0700.HK` with `conid_source` `secdef search STK (FWB)`, conid 823072172, run_on 2026-10-20,
counted 0. FWB is Frankfurt; `.HK` names HKEX. Step 2 (the docstring): the CL-352 comment says *"A row is used
only when its own `symbol` is the one asked for and its own `sections` carry the secType asked for"*, so the
listing was never part of the rule; the docstring explains the gap, it does not excuse it. Step 3 (provenance
and scope): CL-352 closed the metal half of dossier case T13; the HKEX half has no row but this one. The claim
survives.

## 2. Differential

(G1) The search query is wrong (should send the exchange): the documented `secdef/search` takes `symbol`,
`secType` and `name`, no exchange filter, so the answer must be filtered after the fact. (G2) The row
filter lacks a listing check: confirmed by the fixture (FWB row first, SEHK second, FWB taken). (G3) The
readers lack a listing check: confirmed, they cannot tell an FWB-taken quote from an SEHK one. G2 and G3 are
both real and independent: fixing G2 stops new wrong rows, and only G3 keeps the existing FWB row (and any
row a future writer gets wrong) out of a cost figure. `fix_loop.py diagnose` was not run: this row was handed
direct, not taken from the queue.

## 3. Gap (R3)

**Missing:** a map from the vendor suffix to the IBKR exchange codes of that market, and a check, at the
resolver and at both store readers, that a contract or a stored quote is on one of them.
**What the system does today in its absence:** resolves a multi-listed name to whichever exact-symbol row the
venue lists first, records it, and lets both readers count a quote from that listing as the instrument's own.
**What the mechanism does that the check does not require:** it refuses an unmapped market by name before any
search (no guessing a listing), reads the exchange from `companyHeader` where `description` is null, and makes
the readers skip a positively other-listing row while keeping registered-conid rows.

## 4. Classification

No money, venue order, universe or compliance change: the resolver feeds an operator-run read-only preview
and quote sampler; the readers feed creation's cost input and the T2 gate's measured-spread condition, and on
today's stores their output is unchanged (section 6). No §51 or §46.3 amendment, no append-only rewrite, no
external send (no gateway call in this build or its tests). No new number in a decision path: the map is
identity, not a figure. **Engineering's to build.** Two readings are engineering's own and stated in the code:
an unmapped suffix is refused (the cost registry's no-default rule), and a free-text `description` names no
listing (so CL-352's rule stands where the answer names none).

## 5. Pre-mortem

Assume it failed in a month. (a) A market's code in the map is wrong (grade E rows, section 7), so every name
there is refused: fails closed and names the codes seen; the first live resolve of each market confirms or
corrects it. (b) The venue returns `description` null and a header shape not parsed: the row names no listing,
CL-352's rule applies, and the label says `?`; the null-description plant covers both known header shapes.
(c) A US name's only row is on an exchange code not in `.US` (say a new ATS): refused by name; add the code.
(d) A reader skips a right row: only on positive evidence of another listing, never on silence.

## 6. Measured on this tree (own measurement leg)

Derived from data, live stores read-only at 6916e7b4: `ibkr_quote_spreads.jsonl` 21 rows, the new reader
flags exactly one, `('0700.HK', 'secdef search STK (FWB)', counted 0)`; `ibkr_cost_previews.jsonl` 20 rows,
none flagged. `measured_spreads` on the live root is identical at HEAD and after the fix
(`BTCUSD`, `CHFZAR`, `EURUSD`). So no number moves today, as the row predicted; the fix is latent protection
for the next multi-listed name sampled. Measured `.US` listings on our own records:
`artifacts/range_input_equities_2026-11-06/equity_range_broker_check.json` (SPY ARCA, AAPL NASDAQ, JPM NYSE,
TCEHY PINK) and the stores (NASDAQ, ARCA, PINK, LSEETF, OTC, FWB).

## 7. Sources (graded)

| Grade | Finding | Source |
|---|---|---|
| D | NASDAQ, NYSE, ARCA, PINK, OTC (.US); LSEETF (.LSE); FWB (Frankfurt) | our own stores and the 2026-11-06 probe artefact — own measurement |
| C | AMEX, BATS, IEX for .US | the 2026-11-06 probe's own US filter (equity_range_broker_check.py); elitetrader.com thread (C, "no guarantees") |
| B | LSE/LSEETF split, IBIS/IBIS2, FWB/FWB2, SBF, AEB, EBS, CPH | eupersonalfinance.eu/articles/ibkr-exchange-codes-europe; bankeronwheels.com/interactive-brokers-stock-exchanges-codes/ — both IBKR affiliates, paid per account opened |
| E | TSE (.TO), SEHK, ASX, KSE, SGX, TSEJ | IBKR FAQ 1112366071, seen as a search snippet only (interactivebrokers.com refused automated fetch, HTTP 403) — confirm on first live resolve |
| C | `description` is the primary exchange; `companyHeader` is "Name - Exchange" | docs.rs bezant-core ContractSummary (third-party client) |
| E | **Argues the other way:** IBKR's own sample row shows `description: null` with the exchange in `companyHeader` | IBKR docs, snippet only — the reason the header is read as a fallback |
| E | **Argues the other way:** VENTURE is TSX Venture, EODHD's `.V`, not `.TO` | IBKR FAQ snippet — VENTURE kept OUT of `.TO` |
| C | No currency field on a secdef/search row | bezant ContractSummary; our probe reads none — so the listing, not a currency, is checked |

Decided on D (the codes our names actually carry) and the structure of the response; B and E shaped the other
markets, each of which fails closed if wrong.

## 8. Reconciliation

Code: takes the first exact-symbol row. Vault: CL-1364 names the defect; CL-352 (ruled build, 0265d3be)
names "a different listing" among the near matches its comment refuses, but its filter only checks symbol and
secType, so the vault's intent was wider than the code (an unbuilt intent). Research: the response carries a
listing per row and no currency. Reconciled: check the listing, from `description` or the header, against the
suffix's market.

## 9. Simulation

No threshold, figure or policy moves (identity filter; section 6 shows no number moving on today's stores),
so the leg is a planted run.

**Simulation leg (planted run):** tests/test_cl1364_ibkr_listing.py

On 6916e7b4: 6 plants RED (FWB-first 0700.HK, MEXI-first AMD.US, FWB-only refusal, unmapped suffix refusal,
other-listing spread row, other-listing quote record), the 2 module unit tests RED (module absent), 6 twins
GREEN; the null-description plant, added after the research leg, RED against HEAD's resolver. Built: 15 of 15
pass, with tests/test_f90_metal_contract.py, test_ibkr_conid_resolution.py and test_cl331_quote_witness.py
(48 passed). The research's scenarios are covered: null description, header in both spellings, no suffix
(ISUS), registered conid rows, LSE ETF listing, VENTURE excluded.

## 10. Break-test before adopting

- Reused holdout / hindsight labels / small N per cell / uncounted trials: no fitted figure; n = 1 wrong row,
  used only as the fault's witness, never to estimate a rate.
- Cost differences: none today (section 6); the fix can only remove an other-listing row from a cost read.
- A settled ruling it re-opens: CL-352's rule is kept whole and narrowed further; no ruling re-opened.
- An existing module it duplicates: `bar_completeness.EQUITY_SUFFIX_VENUE` maps suffix to a CALENDAR venue,
  `catalogue_discovery.EXCHANGE_ROUTES` maps an exchange prefix to a suffix, `certified_holdings` maps a
  country to a prefix; none names an IBKR exchange code, and `capability_inventory --check` on five terms found
  nothing. New module, one map, cited by the coverage test against `EXCHANGE_ROUTES`.
- Regression found and fixed in the build: a stub row with company text in `description` was first read as a
  listing and refused (`test_ibkr_conid_resolution`); fixed by reading only a single exchange-code token.

**Agreement:** the code, the vault and the sources agree that a contract is one listing and that the search
answers with several; they disagree only on the exact codes of the markets we have never resolved (grade E),
where the map fails closed and the first live resolve settles them.

## 11. Limits and leftovers

- `configured[bare]` (config `symbol_to_conid`) is still keyed by the bare ticker, so a registered `0700`
  would answer for any `0700.X`; no such key exists today. LEFTOVER.
- Grade-E codes unconfirmed until a live resolve per market (no gateway call in this build).
- `ibkr_cost_previews.jsonl` has no reader that keys by symbol for a cost figure today; not filtered.
