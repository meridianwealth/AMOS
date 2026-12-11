# R-CL1431 — creation's attention hand-off matches only the table's crypto rows (F336 / CL-1431)

Session A11, worktree wt-A11, 2026-12-11. Cluster F336-CREATION-OFF-TABLE-SOURCE. Row CL-1431
(eng, no ruling) was logged by this session during F336 / CL-1416 step 1 (door lines 919d10a7,
vault 9f867d70). amos-assistant, 2026-12-11: *"Build CL-1431 now on its own ... eng, no ruling, a
defect under either reading. Hold CL-1416 until he answers."* CL-1416 is NOT built here; its step 1
is `research/R-CL1416-creation-sole-source.md`.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/prospecting/creation_universe_sync.py`
`attention_order`, lines 199-202 on HEAD 919d10a7:

> `# Hunt specs carry vendor symbols ("KEEP-USD.CC"); the table`
> `# carries instruments ("KEEP-USD"). Match on the base.`
> `return str(cell.get("symbol", "")).split(".", 1)[0]`

The cell is cut to its base, and the row's instrument is used whole.

- **Step 1, our own cached data.** The fabric's universe nodes spell crypto as the pair
  (`BTC-USD@kraken`) and every ibkr instrument with its exchange suffix (`000270.KO@ibkr`,
  `EURUSD.FOREX@ibkr`, `XAUUSD.FOREX@ibkr`; `data/prospecting/universe_u-2026-12-11.json`). The
  table copies them (`SONY.US`). Creation's hunt specs carry the same suffixes (`SONY.US`).
- **Step 2, the failing thing's own docstring.** The comment states the crypto case only and
  generalises it to every class. The docstring says *"cells whose symbol is in the targeting table
  move to the FRONT"*. That is the intent, and the code does not meet it for equity.
- **Step 5, the store that records what happened.** `data/loop_state/bg_run.log`: all 461
  *"attention handoff"* lines read *"across ['crypto']"*. The newest three read *"365 cell(s)
  front-loaded from the targeting table (120 rows)"*, which is 73 crypto rows × 5 intervals.
  The table holds 47 equity rows.

Step 5 answers it. The defect claim survives, and no clause explains it away.

## 2. Check what exists (S3, S4)

`tools/capability_inventory.py --check attention_order`: `creation_universe_sync.py` (the
function) and `handoff.py`, which names it in its docstring only. There are three other table-to-instrument joins, each a
private `_bare` (`sym.rsplit(".", 1)[0]`): `research/creation_feedback.py` (`prior_order`),
`prospecting/handoff.py` and `prospecting/vindication_arms.py`. The spelling rule the bridge writes
lives inline in `build_synced_universe` (`sym = f"{inst}.CC"` for kraken; `inst` verbatim for
ibkr). No module names that rule, so this build names it (`creation_symbol`) instead of writing a
fifth copy.

## 3. Differential (step 4)

- **G1, the matcher cuts one side only** (chosen). Evidence: the replay (section 5) reproduces the
  live log's 73-crypto, 365-cell figure exactly on HEAD, and fronts all 120 rows when the row is
  mapped to creation's spelling.
- **G2, the table should spell instruments as bases** (rejected). The fabric's spelling is the
  vendor's identity: EODHD *"SYMBOL.EXCHANGE — for example AAPL.US, BP.LSE or SAP.XETRA"* (S1). A
  base loses the exchange. Creation's merged universe holds 7 names listed on two exchanges
  (ASML.AS/ASML.US, SAP.US/SAP.XETRA, AZN.LSE/AZN.US, BHP.AU/BHP.US, RIO.AU/RIO.US, ROP.SW/ROP.US,
  SU.PA/SU.TO), and today's table carries both ASML listings in different patches.
- **G3, cut both sides to the base, as `prior_order` does** (rejected). It would match equity
  rows, but it pairs every namesake listed on two exchanges. Measured on today's table:
  `ASML.US` (equity/EU/semis) and `ASML.AS` (equity/NL/unclassified) would share one rank. That
  same flaw in the three `_bare` readers is logged as CL-1432, not fixed here.

## 4. Gap (R3)

**Missing:** one exact rule mapping a fabric (instrument, venue) to creation's hunt symbol, used by
both the bridge that writes creation's universe and the hand-off that reads the table back.
**What the system does without it:** the hand-off guesses the inverse by cutting a base. That
holds for crypto only, so the table's index has reached creation's order for crypto alone, on
every sweep the log records.

## 5. Measured on our stores

`research/data/R-CL1431/replay.py` (read-only) runs today's live `targeting_table.json` through
HEAD's `attention_order` and through the fix, over creation's merged universe (the running
release's hand file plus the live synced and discovered files). Output:
`research/data/R-CL1431/replay_2026-12-11.txt` (derived from data, stores named):

- HEAD 919d10a7: 73 instruments fronted (× 5 intervals = 365 cells), all crypto. This equals the
  live log line.
- Fix: 120 instruments fronted (600 cells): crypto 73, equities_singles 47. Every table row finds
  its creation cell (0 unmatched).

## 6. Classification (step 6)

No money, venue order, universe or compliance change: the universe and every gate are untouched,
and the hand-off is still a reordering, never a filter. No §51 or §46.3 amendment, no append-only
rewrite, no external send, and no new number in a decision path: the rank is the table's own
`index_value`. **Engineering; proceeds.**

## 7. Pre-mortem (step 7)

*Assume this failed in a month. Why?*
- A row with no venue. The table's constructor requires one, but a bare mapping (older tests, a
  hand-made list) lacks it. Covered: such a row matches either spelling the bridge can write
  (`inst` or `inst.CC`), and never a base. The existing tests in
  `tests/test_look_make_attention_handoff.py` pin this case and stay green.
- The bridge's spelling changes in one place only. Covered: `build_synced_universe` now writes
  through `creation_symbol`, and a plant pins that the two agree.
- Equity rows now outrank crypto in the queue by index. That is intended: the order is the
  fabric's index across classes. Each class queue is fronted separately (`attention_order` runs
  per class), so classes do not compete for a slot.

## 8. Research (step 8), graded

| Grade | # | Source | Seller / standing | Bears on |
|---|---|---|---|---|
| B | S1 | EODHD, "API for historical data and volumes", eodhd.com/financial-apis/api-for-historical-data-and-volumes (read 2026-12-11) | the market-data vendor documenting its own symbol format, which it sells | *"Ticker in EODHD format, SYMBOL.EXCHANGE — for example AAPL.US, BP.LSE or SAP.XETRA."* and *"the suffix is our exchange code rather than a MIC"*: the suffix is part of the instrument's identity |
| B | S2 | EODHD, "List of supported crypto currencies", eodhd.com/financial-apis/list-supported-crypto-currencies | the same vendor | *"Every crypto ticker follows the pattern BASE-QUOTE.CC — for example BTC-USD.CC"*; *"The Code field comes back without the exchange suffix, as BTC-USD"*; *"Append .CC to use it in other endpoints"*: crypto, and only crypto, maps pair to symbol by appending `.CC` |
| B | S3 | EODHD, "List of supported forex currencies", eodhd.com/financial-apis/list-supported-forex-currencies | the same vendor | *"just add 'FOREX' postfix to any currency pair"*: FX keeps its suffix in the symbol, as the fabric spells it |
| B | S4 | the same historical-data page | the same vendor | ARGUES THE OTHER WAY, in part: *"The .US suffix may be omitted: a request for AAPL returns the same series as AAPL.US."* So the vendor treats a bare US code as the US listing, which would let a base match US rows. Scope: it covers .US only, as a request default. It does not make `ASML` mean both ASML.US and ASML.AS. Decided against relying on it |

No A-grade source exists for a vendor's own symbol convention. The vendor's documentation is the
primary source for its own format: decide on B here, stated. Our own measurement (section 5) is
the deciding leg.

## 9. Reconciliation (step 9)

- **Code** (what runs): the bridge writes kraken as `pair.CC` and ibkr verbatim; the hand-off
  cuts the cell to a base.
- **Vault / ruled** (what was intended): addendum 225, *"cells whose instrument sits in the
  fabric's CURRENT targeting table move to the front"*, for every class. No class is excluded.
- **Research:** the vendor's identity is SYMBOL.EXCHANGE, and crypto is the one class whose
  fabric spelling lacks the suffix (S1, S2).
- **Why they disagree:** an assumption that held when the code was written. Addendum 225 (2026-09-09)
  built the hand-off when the table was crypto only (the table docstring then: "the fabric
  prospects crypto"). Equity rows arrived later, and the base cut was never revisited.

## 10. Simulation leg (step 13)

**Simulation leg (planted run):** tests/test_cl1431_attention_match.py

No figure, threshold or policy moves; the matching rule does. The leg is the deterministic
replay on the live stores (section 5) plus the planted worlds in the test file: an equity row, an
fx row, a mixed crypto and equity table ranked across classes, and a cross-exchange namesake.
Scenario check against the research: S1's SYMBOL.EXCHANGE identity is the namesake plant
(`AZN.US` fronts `AZN.US` only); S2's crypto pair-plus-`.CC` is the crypto twin; S4's bare-US
default is deliberately not followed (G3).

## 11. Contract (step 11)

- Goes quiet: *"attention handoff: ... across ['crypto']"* while the table holds equity rows. The
  next sweep after a release that carries this build names `equities_singles` in that line.
- Must not move: membership (no cell dropped or added), the hunt allocation and its caps, reask
  floors, every gate, the stamp priors (`prior_order` is untouched), the synced file's bytes
  (`creation_symbol` writes exactly what the inline spelling wrote).
- By: the first creation sweep on the release that carries this build.

## 12. Build (step 17)

`creation_universe_sync.creation_symbol(instrument, venue)` is the ONE rule: `pair.CC` for
kraken, the instrument verbatim otherwise. `build_synced_universe` writes both of its spellings
through it. `attention_order` maps each row to its creation symbol and matches cells EXACTLY. A
row with no venue matches `inst` or `inst.CC`, never a base.

**What it does that the check does not require (R3):** it names the spelling rule once, so the
bridge that writes creation's universe and the hand-off that reads the table back cannot disagree
again. It also refuses the base cut that would pair two listings of one name, which the obvious
fix (G3) would have introduced.

### 12.1 Plants and twins

`tests/test_cl1431_attention_match.py`, 8 tests. On HEAD 919d10a7, 5 failed and 3 passed
(`research/data/R-CL1431/plants_on_head_919d10a7.out`). The 5 plants: equity row fronted, fx row
fronted, mixed classes ranked by index, a cross-exchange namesake not fronted, and the bridge and
the hand-off sharing one spelling (RED at the missing `creation_symbol`). The 3 twins: a crypto row
still matches its `.CC` cell, no table leaves the order unchanged, and a reordering never filters.
On the build: 8 passed. The existing neighbours, `tests/test_look_make_attention_handoff.py`,
`tests/test_creation_universe_bridge.py` and `tests/test_cl1405_lapsed_approvals.py`, are unedited
and green: 30 passed with the new file.

### 12.2 Fault found on the way

CL-1432 (logged through the door, joined to F336, owner fabric, no ruling): `prior_order`,
`handoff` and `vindication_arms` join the table by a base cut at the last ".", so `ASML.US` and
`ASML.AS`, both on today's table in different patches, share one key. In `prior_order`, one
listing's stamps are read for both listings' cells. The fix is `creation_symbol` at those three
sites. Their files are outside this claim, so it is not built here.

### 12.3 Stated limits

- The order changes only on a release that carries this build. The loops run
  r20261207-0ba5bb7.
- CL-1416, whether creation may hunt outside the table at all, is untouched and held for
  Hussain (the question went to amos-assistant, msg c8cfbc1a).

## 13. Break-test (step 14)

- **Reused holdout / hindsight labels:** none; no fit, no label.
- **Small N per cell:** none; a string-identity rule, exhaustively checked on today's 120 rows (0
  unmatched).
- **Uncounted trials:** none; nothing tuned.
- **Cost differences:** none; nothing is charged.
- **A settled ruling it re-opens:** none. It implements addendum 225's hand-off for every class;
  addendum 1712's sole-source question is not touched (it stays a reordering).
- **An existing module it duplicates:** none. It extracts the bridge's existing inline rule into
  one named function and uses it twice, instead of adding a fifth `_bare`.

**Agreement:** code (the bridge's own spelling), vault (addendum 225, every class) and research
(the vendor's SYMBOL.EXCHANGE identity, crypto's `.CC`) agree: match the row through the bridge's
spelling, exactly. They DISAGREE with the obvious fix of cutting both sides, which the vendor's
identity (S1) and our universe's 7 cross-exchange namesakes rule out. The live log's 365-cell
figure is reproduced on HEAD and becomes 600 on the fix.

### Break test F336-CREATION-OFF-TABLE-SOURCE#1

Claim: creation's attention hand-off matches every targeting-table row to its hunt cells through `creation_symbol`, the bridge's own exact spelling rule (kraken pair.CC, ibkr verbatim). So equity and fx rows are fronted and a cross-exchange namesake is not, and it stays a reordering, never a filter (CL-1431). Script `research/data/R-CL1431/breaktest.py`, output `research/data/R-CL1431/breaktest_2026-12-11.txt`.

- attack the check's own claim :: `research/data/R-CL1431/replay.py` asserts against the LIVE store, not the plants: today's `targeting_table.json` through HEAD's `attention_order` fronts 73 instruments (365 cells), which equals the live `bg_run.log` line; the fix fronts 120 (600 cells, crypto 73 + equities_singles 47), 0 rows unmatched (`research/data/R-CL1431/replay_2026-12-11.txt`). Survived.
- include files I did not write :: `tests/test_look_make_attention_handoff.py`, `tests/test_creation_universe_bridge.py` and `tests/test_cl1405_lapsed_approvals.py`, unedited, 30 passed with the new file. B1: `build_synced_universe` on the live `screen_buckets.json` gives the identical universe on HEAD and the fix (1,164 entries, `breaktest_2026-12-11.txt` line B1), so the synced file's bytes do not move. Survived.
- vary the world size :: B2, every node of `universe_u-2026-12-11.json` (1,187) as a table row: HEAD fronts 556 cells (crypto and research_only only); the fix fronts 1,164, which is every synced entry, across crypto, commodities, forex, equities_singles and research_only. The 23 equity nodes left have no creation cell because they are not screened-approved (expected). Survived.
- try the obvious fix and show it is wrong :: B3, cutting both sides to the base (as `prior_order`'s `_bare` does): today's table holds `ASML.AS` and `ASML.US` under one base, so a row for one would front both. The fix with an `ASML.US` row only fronts `['ASML.US']`. The plant `test_plant_cross_exchange_namesake_is_not_fronted` pins it, and the same flaw in the three `_bare` readers is logged as CL-1432. Survived, and it found a fault.
- run it where I did not write the tests :: `tools/suite_time.py focused --scanners --run --base 919d10a7`, output `research/data/R-CL1431/focused_build.txt`. Result: focused 1,002 collected, 1,000 passed, 1 failed, 1 error. Both reds are ENV: git object writes in pytest temp repos read *"Permission denied"* (`tests/test_f21_ninth_fold.py::test_cl533_...`, `tests/test_cl397_cl581_citation_reading.py::test_twin_cl397_...`). Rerun alone: 2 passed (`research/data/R-CL1431/focused_reds_rerun_alone.txt`). Live lane: 7 collected, 7 passed. Survived.
- reproduce on the unchanged code first :: `research/data/R-CL1431/plants_on_head_919d10a7.out`: on HEAD 919d10a7, 5 failed (the plants) and 3 passed (the twins); the HEAD replay reproduces the live log figure (above). Survived.
- walk it on the AST, not on a string :: B4 walks every `.py` under adaptive_apex, scripts and tools. The only caller of `attention_order` is `scripts/loop_background.py:3742`, per class queue. `build_synced_universe` is called by `creation_universe_sync.py:169` and `scripts/mc_cl1405_lapsed_approvals.py` (unchanged output, B1). Four `_bare` definitions: three are CL-1432's table joins, and `governance/addendum_number.py:187` is unrelated (ledger bytes). Survived.
