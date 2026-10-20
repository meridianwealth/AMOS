# R-F90 — a spot metal resolved to the wrong IBKR contract (CL-352)

Cluster F90-METAL-CLASS-BY-SUFFIX, recorded to prod-7a by amos-assistant on
2026-10-20. prod-7a found the defect during Hussain's read-only IBKR test.
CL-301 (the paper cost of a metal) is the cluster's other row and is ruling
R-F90-1, sent solved; this note covers CL-352.

## §0 Pre-registration (written before the build)

1. **Object.** `scripts/ibkr_cost_preview.py` `resolve_conid`, which
   `scripts/ibkr_quote_spread.py` reuses.
2. **Invariants:**
   - (P1) a spot metal is never searched as a stock;
   - (P2) a registered metal conid resolves to the CMDTY contract after it is
     checked against the contract's own definition;
   - (P3) a registered conid that is not the metal is refused by name;
   - (P4) a search row whose own symbol or secType is not the one asked for is
     refused by name;
   - (T1) an ETC name still resolves STK;
   - (T2) the exact row is chosen even when it is not first.
3. **What would refute it:** a working resolution broken (any of the 7 test
   files that touch the resolver going RED), or an ETC rerouted.
4. **Not changed:** the CASH route, the configured-first rule for searchable
   types, the what-if sizing (G38 is its own row), and every store write
   (prod-8a's F98).

## §1 Route (R4)

- **Step 5 (the record).** On 2026-10-20 the authenticated gateway resolved
  `XAUUSD.FOREX` by *"secdef search STK (OTC)"* to conid 58430358 and took
  30 snapshots with no quote (`data/health/ibkr_quote_spreads.jsonl`).
- **Step 3 (provenance and scope).** `SEC_TYPE_BY_CLASS` maps `"commodity":
  "STK"` with the comment *"our .COMM names are ETCs, which IBKR lists as
  stocks"*. That was true until CL-301 classed the four spot metals
  `commodity`. The ETCs (SGLN, PHAU) are classed `equity`. Clause (a): the
  class authority and the secType map disagree.
- **Step 4 (who consumes it).** `resolve_conid` took `rows[0]` for everything
  except an FX cross, so any near match was priced.

## §2 Sources, both ways

- **IBKR's own OpenAPI spec,** IB REST API 2.41.0
  (`https://api.ibkr.com/gw/api/v3/api-docs`, read 2026-10-20):
  `POST /iserver/secdef/search` takes `secType` from `["STK", "IND", "BOND"]`
  only, and its response rows carry `symbol` and `sections[].secType`.
  `GET /iserver/contract/{conid}/info` returns `instrument_type` and
  `symbol`. No documented route searches a CMDTY contract. *Grade A (the
  venue's own specification).*
- **Against: the estate's own measurement** that a CASH search works
  (CHF.ZAR, 2026-09-29), though the spec omits CASH. Undocumented filters can
  work, so CMDTY might too. That is not assumed: it would need a live read,
  which is Hussain's word, and it is not done here. *Grade D.*

| Grade | Source | Leg | Direction |
|---|---|---|---|
| A | IBKR OpenAPI 2.41.0 (secdef/search, contract info) | literature | for: no CMDTY search; a row carries symbol and sections |
| D | the 2026-10-20 authenticated read, `data/health/ibkr_quote_spreads.jsonl`, measured | own measurement | the wrong contract was resolved; EURUSD's CASH route worked |
| D | `tests/test_f90_metal_contract.py`, planted gateways (no simulation script: no figure moves) | simulation | P1-P4 RED on HEAD, green after; both twins green |

**Agreement:** the spec and the measurement agree that a stock search for a
metal finds the wrong thing. They disagree on whether an undocumented filter
might work (CASH did). The build never relies on one for CMDTY: it registers
the conid and verifies it.

## §3 Built

- `SEC_TYPE_BY_CLASS["commodity"] = "CMDTY"`, with the old premise struck in
  place.
- `SEARCHABLE_SEC_TYPES = ("STK", "CASH")`. A secType outside it is never
  searched: it resolves only from `ibkr.symbol_to_conid`, and that conid is
  checked by `_verify_registered_conid` (`instrument_type` and `symbol`)
  before use.
- Every search-resolved row must carry its own symbol and secType, or be
  refused by name with the near matches listed.
- Two test fixtures gain `symbol` and `sections`, the documented shape. Their
  assertions are unchanged.

## §4 What this does not do

- It does not register the four metals' conids. That needs an authenticated
  read, which waits for Hussain's word; until then a metal preview or sample
  refuses by name.
- It does not fix the what-if sizing of pence-quoted names (G38).
