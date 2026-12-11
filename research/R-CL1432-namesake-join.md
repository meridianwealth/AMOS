# R-CL1432 — three table joins key a fabric row by a base cut, so cross-exchange namesakes share one key (F336 / CL-1432)

Session A11, worktree wt-A11, 2026-12-11. Cluster F336-CREATION-OFF-TABLE-SOURCE. Row CL-1432
(owner fabric, no ruling) was logged by this session during CL-1431's break test (vault 1d679325,
door lines 4878c621; `research/R-CL1431-attention-match.md` section 12.2). Built on 439d0fed.
CL-1416 is not touched: it stays held for Hussain (msg c8cfbc1a). CL-1432 is not a fix-loop queue
row (`fix_loop.py take CL-1432`: *"not a live row in the queue (state absent); only the checker
opens rows"*), so, as for CL-1431, the drill's evidence is carried by this note, the break-test
record and the addendum.

## 1. Route (R4)

**The claim, with its file and quote.** Three private helpers, identical on HEAD 439d0fed:

> `def _bare(sym: str) -> str:`
> `    return sym.rsplit(".", 1)[0] if "." in sym else sym`

at `adaptive_apex/research/creation_feedback.py:345` (`prior_order`: stamps keyed
`stamps[_bare(str(inst))]`, read `stamps.get(_bare(str(c.get("symbol", ""))))`),
`adaptive_apex/prospecting/handoff.py:51` (`sync`: `table`, `class_of` and `patch_of` keyed by
`_bare`, the spawn tested `if _bare(inst) not in table`) and
`adaptive_apex/prospecting/vindication_arms.py:68` (`_Patches._map` writes both the full and the
bare instrument, `of` falls back `m.get(instrument) or m.get(_bare(instrument))`; `measure`'s
`table_class` keyed by `_bare`).

- **Step 1, our own cached data.** `data/prospecting/universe_u-2026-12-11.json` (1,187 nodes)
  holds seven names listed on two exchanges: ASML.AS/ASML.US, AZN.LSE/AZN.US, BHP.AU/BHP.US,
  RIO.AU/RIO.US, ROP.SW/ROP.US, SAP.US/SAP.XETRA, SU.PA/SU.TO. Two of them are not even one
  company: SU.PA is Schneider Electric and SU.TO is Suncor Energy. Each pair has ONE `_bare` key.
  The KC4 pool has spawned all fourteen listings (`spawned_strategies`, 35,139 strategies).
- **Step 2, the docstrings.** `prior_order`: *"the spawner's try-order weighted by P-R38 stamps"*
  of THIS instrument. `handoff.sync`'s finding reads *"spawned ... by the creation loop from a
  table row"*: a hand-down claims the strategy's own instrument was on the table.
  `vindication_arms.stamp_class`: *"the same key `boundary_learning.stamp_classes` gives a table
  row"*. Each one promises a per-instrument join, and the base cut does not keep that promise.
- **Step 3, provenance and its scope.** CL-1431's own build named the spelling rule
  (`creation_symbol`) and the namesake hazard (*"a base would pair "AZN.US" with "AZN.LSE""*).
  These three readers were left out of that claim.
- **Step 5, the store that records what happened.** Section 5: today the join moves nothing
  live, because both ASML listings are on the table with equal stamps and no other namesake is.
  By clause (c) a quiet store explains no value. The break test (B2) shows the old join handing
  down 324 spawns of an off-table listing once one listing of each pair leaves the table.

The defect claim survives, as a latent fault with no live effect today.

## 2. Check what exists (S3, S4)

`tools/capability_inventory.py --check row_symbols`: `prospecting/creation_universe_sync.py`
only, which is the module that holds `creation_symbol` (CL-1431, the ONE spelling rule).
`--check rsplit`: no module. The AST walk (`research/data/R-CL1432/breaktest.py`, B4) found 83
`split(".")[0]`/`rsplit(".")[0]` sites. Those that touch an instrument are reviewed in section 12.3.
This build adds no fourth rule. It extends `creation_symbol`'s module with the join helpers
(`row_symbols`, `spawn_symbols`, `lookup`), and `attention_order` now uses `row_symbols` instead
of its inline copy.

## 3. Differential (step 4)

- **G1, the three joins cut both sides to a base** (chosen). Evidence: the plants. With an
  `ASML.US` row only, HEAD hands an `ASML.AS` spawn down (`not_on_table` 0) and weights an `ASML.AS`
  cell with `ASML.US`'s stamps. With both rows, the last row's class and stamps win for both.
- **G2, the table or the snapshot should carry bases** (rejected, as in R-CL1431 G2). The vendor's
  identity is SYMBOL.EXCHANGE (R-CL1431 S1), and SU.PA and SU.TO are different issuers.
- **G3, exact first, then fall back to the base** (rejected). This is what `_Patches.of` already
  did, and it is the obvious fix. It still matches an off-table namesake whenever the exact
  spelling is absent (B3: table `{ASML.US}`, `ASML.AS` matched → True).

## 4. Gap (R3)

**Missing:** a join from a creation-side symbol to a fabric row that uses the bridge's spelling rule
exactly. **Today, in its absence:** each reader cuts both sides at the last ".", so a listing
inherits its namesake's stamps (prior_order), table membership, class and patch (handoff), and
patch and class (vindication arms). The P-R40 boundary and the spawner's try-order then learn and
act on the wrong listing.

## 5. Measured on our stores

**Own-measurement leg, measured on this tree** (439d0fed plus the build, against the live stores
under `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data`; script
`research/data/R-CL1432/measure.py`, output `research/data/R-CL1432/measure_2026-12-11.txt`):

- targeting table 120 rows; 35,139 spawned strategies.
- On the table: old join 3,374, new join 3,374. Spawns whose membership differs: 0. Class differs
  on a both-matched spawn: 0.
- Patch from the 2026-12-11 snapshot: differs for 0 spawns.
- prior_order stamp weight over 914 symbols × 4 bars: differs in 0 cases.

So the build moves no live output today. That is the "must not move" half of the contract.

## 6. Classification (step 6)

No money, venue order, universe or compliance change. The joins feed a try-order (never a
filter), a fabric LOOK row, and a learning arm. Nothing changes the universe, a screen or a gate.
No §51 or §46.3 amendment, no append-only rewrite (the fabric ledger is appended only, and
nothing is backfilled), no external send, and no new number. **Engineering; proceeds.** The
screening-register base fallback found on the way (section 12.3) IS compliance and is not touched.

## 7. Pre-mortem (step 7)

*Assume this failed in a month. Why?*
- **Legacy pool spellings.** Early crypto spawns are spelled by the bare pair (`S-CL-001`,
  `BTC-USD`). Under `creation_symbol` a kraken row is only `BTC-USD.CC`. Covered: `spawn_symbols`
  looks a suffix-less symbol up as itself and as itself plus ".CC", which names one kraken pair
  and is never a cut. The twin `test_twin_handoff_exact_and_legacy_crypto_spellings` pins it.
- **A row or node with no venue** (older tests, bare mappings). Covered: `row_symbols` gives both
  spellings the bridge can write, the same rule CL-1431 gave `attention_order`. The 50 neighbour
  tests, unedited, stay green.
- **Live nodes lacking `.venue`.** `InstrumentNode` has a `venue: str` field
  (`universe_graph.py:58`), and `run_prospecting.py:572` passes `snapshot.all_nodes`.
- **Cost.** `lookup` is a dict probe of at most two keys. The table map is built once per sync.

## 8. Research (step 8), graded

| Grade | # | Source | Seller / standing | Bears on |
|---|---|---|---|---|
| B | S1 | EODHD, "API for historical data and volumes" (carried from R-CL1431 S1, read 2026-12-11) | the vendor documenting the symbol format it sells | *"SYMBOL.EXCHANGE"*: the suffix is part of the instrument's identity, so a base names no single instrument |
| B | S2 | EODHD crypto list (R-CL1431 S2) | the same vendor | *"BASE-QUOTE.CC"*, and *"The Code field comes back without the exchange suffix, as BTC-USD"*: the bare pair is a legitimate crypto spelling, which is the basis of `spawn_symbols`' one widening |
| B | S3 | EODHD historical-data page (R-CL1431 S4) | the same vendor | ARGUES THE OTHER WAY, in part: *"The .US suffix may be omitted"*. Scope: a request default for .US only. It does not let `SU` name both SU.PA and SU.TO. Not followed |

There is no A grade for a vendor's own convention, so the vendor is the primary source. We decide
on B, stated, and our own measurement and plants are the deciding legs.

## 9. Reconciliation (step 9)

- **Code** (what runs): `creation_symbol` is the bridge's spelling. Three readers still cut both
  sides to a base.
- **Vault / ruled** (what was intended): R-CL-30 (stamps of the instrument tried), CL-1412 (the
  class a row had at hand-down), and addendum 225's hand-off. All three are per instrument.
- **Research:** the identity is SYMBOL.EXCHANGE (S1).
- **Why they disagree:** an unbuilt intent. The readers were written when the table was crypto
  only, so a base cut only stripped ".CC". Equity namesakes arrived later, and CL-1431 fixed
  one of the four readers.

## 10. Simulation leg (step 13)

**Simulation leg (planted run):** tests/test_cl1432_namesake_join.py

No figure, threshold or policy moves. The join rule does. The leg is the deterministic replay on
the live stores (section 5), the world-size variation B2 (every snapshot node as a row, then one
listing of each namesake pair dropped), and the planted worlds in the test file. Scenario check
against the research: S1's identity is the namesake plants, S2's bare pair is the legacy-crypto
twin, and S3's .US default is not followed (G3 is rejected).

## 11. Contract (step 11)

- **Goes quiet:** a hand_off row, prior weight, vindication class or patch read across a namesake.
  Today that count is 0 (section 5), and it stays 0 when only one listing of a pair is on the
  table (B2: 324 → 0).
- **Must not move:** every live join output measured in section 5 (3,374 on table, 0 class,
  patch or weight differences); `attention_order`'s order (the same keys, now through
  `row_symbols`); the synced universe's bytes (`build_synced_universe` is untouched).
- **By:** the first fabric tick and creation sweep on the release that carries this build.

## 12. Build (step 17)

`creation_universe_sync.row_symbols(instrument, venue)` gives the keys of a fabric row:
`creation_symbol`'s one spelling, or both bridge spellings when the row has no venue.
`spawn_symbols(symbol)` gives the keys to look a creation symbol up under: itself, and itself
plus ".CC" only when it has no "." at all. `lookup` probes those keys. `prior_order`,
`handoff.sync` (table, class, patch) and `vindication_arms` (`_Patches`, `measure`'s table class)
use these helpers, and the three `_bare` helpers are deleted. `attention_order` now builds its
keys through `row_symbols`, with identical behaviour.

**What it does that the check does not require (R3):** one join rule for all four readers of
the table. The fifth reader inherits the rule by importing it and does not write a sixth cut.
It also keeps the legacy bare-pair crypto spawns joined (`spawn_symbols`), which the plants do
not require.

### 12.1 Plants and twins

`tests/test_cl1432_namesake_join.py`, 10 tests. On HEAD 439d0fed, 6 failed and 4 passed
(`research/data/R-CL1432/plants_on_head_439d0fed.out`). The 5 plants are: namesakes read their
own stamps, an off-table listing stays UNMEASURED, an off-table namesake is not handed down, a
namesake carries its own class and patch, and a vindication patch is not read across. The sixth
red is the source pin that no `_bare` remains in the three modules. The 4 twins are: exact and
crypto spellings in prior_order, exact and legacy crypto in handoff, the same in
vindication_arms, and the helper's own spellings. On the build, all 10 pass. The neighbours
`test_cl1412_handoff_class`, `test_cl1412_vindication_inputs`, `test_cl1431_attention_match`,
`test_cl452_handoff_key`, `test_look_make_attention_handoff` and `test_capability_vindication`,
unedited: 60 collected and 60 passed with the new file.

### 12.2 Stated limits

- The joins change only on a release that carries this build. The loops run the adopted release.
- No backfill. Fabric ledger hand_off rows written under the base cut stand as written (S6).
  Section 5 shows none is wrong today.

### 12.3 Other base cuts reviewed (B4), not changed

- `research/screening_stage.py:130` `resolve`, an exact screening-register key first and then
  the base. **Compliance**, so step 6 STOPS any change here. Measured on the live register (177
  keys): every namesake key is suffixed, the 11 bare keys are ETFs (ISUS, SPY, EFA, IEF, GSG, VNQ,
  SPUS, SPSK, SPRE, ISDW, SGLN), and 0 of the 1,187 universe listings resolve through a bare key.
  This is a latent hazard of the same shape: a future bare key would screen every listing with its
  base. It has no effect today and is not logged as a defect. It is raised in the hand-off report
  for routing.
- `runtime/kill_switch.py:289` `instrument_keys` over-holds a stop by design, and its docstring
  states the limit.
- `research/family_scope.py:764` pools deflation counts by stem, which over-counts and is
  conservative.
- `scripts/run_prospecting.py:91` and `health/stage_probers.py:137` count distinct instruments
  per day, so namesakes count once. That is a count, not a join.
- `execution/venue_fee_measure.py:342` matches a base only when the match is unique.
- The rest are module, file-extension or fx-pair parsing.

### 12.4 Two fixtures re-spelled (S1, S2)

The focused run caught two existing tests whose table rows were spelled as bare bases with no venue
(`{"instrument": "BBB"}` against cells `BBB.US`). They matched only through the base cut this build
removes. No stored row can take that form: `TargetingRow` requires `venue`
(`targeting_table.py:59`), and the live table's 120 rows all carry a venue, with every ibkr row
dot-suffixed (measured 2026-12-11). The rows were re-spelled `BBB.US`/`CCC.US` and
`AAA.US`/`CCC.US` with venue `ibkr`. This was an edit by function identity, and **every assertion
is unchanged**. Both files together: before the edit, on the build, 20 collected, 18 passed; after,
20 collected, 20 passed. This edit does not change the CL-1432 check. It moves a fixture from an
unwritable spelling to the stored one, and it is stated here so that a reviewer can judge it.

## 13. Break-test (step 14)

- **Reused holdout / hindsight labels:** none. Nothing is fitted or labelled.
- **Small N per cell:** none. It is a string-identity rule, checked exhaustively on the live table,
  the pool and the snapshot.
- **Uncounted trials:** none. Nothing is tuned.
- **Cost differences:** none. Nothing is charged.
- **A settled ruling it re-opens:** none. It implements R-CL-30, CL-1412 and addendum 225 per
  instrument. CL-1416's question is not touched.
- **An existing module it duplicates:** none. It extends `creation_symbol`'s module and deletes
  three private copies.

**Agreement:** code (the bridge's `creation_symbol`), vault (per-instrument stamps, class and
hand-off) and research (SYMBOL.EXCHANGE) agree: join exactly through the bridge's spelling. They
DISAGREE with the obvious exact-then-base fallback (B3), which the vendor's identity and SU.PA ≠
SU.TO rule out. The measurements also disagree with the size of the fault: it moves nothing live
today and 324 spawns in B2's world. That makes it latent, and it is recorded as such.

### Break test F336-CREATION-OFF-TABLE-SOURCE#2

Claim: the three table joins outside attention_order (creation_feedback.prior_order, handoff.sync, vindication_arms) key a fabric row by creation_universe_sync.row_symbols and look a creation symbol up through spawn_symbols, exactly, with no base cut. So cross-exchange namesakes (ASML.US/ASML.AS) never share a stamp, class, table membership or patch (CL-1432). Script `research/data/R-CL1432/breaktest.py`, output `research/data/R-CL1432/breaktest_2026-12-11.txt`.

- attack the check's own claim :: `research/data/R-CL1432/measure.py` runs against the LIVE stores, not the plants. Today's table, pool and snapshot through the old and new joins: 3,374 vs 3,374 on table, and 0 differences in class, patch or prior weight (`research/data/R-CL1432/measure_2026-12-11.txt`). The fault is latent, and the build moves nothing live. Survived.
- include files I did not write :: `tests/test_cl1412_handoff_class.py`, `tests/test_cl1412_vindication_inputs.py`, `tests/test_cl1431_attention_match.py`, `tests/test_cl452_handoff_key.py`, `tests/test_look_make_attention_handoff.py`, `tests/test_capability_vindication.py`, unedited: 60 collected, 60 passed with the new file. Survived.
- vary the world size :: B2 (`research/data/R-CL1432/breaktest_2026-12-11.txt`): with all 1,187 snapshot nodes as rows, old 31,638 = new 31,638. With one listing of each of the 7 namesake pairs dropped, old 31,638 and new 31,314. The old join hands down 324 spawns of an off-table listing (SAP.US 63, ROP.SW 63, BHP.AU 53, ASML.AS 49, SU.PA 39, AZN.LSE 37, RIO.AU 20), and the new join hands down 0. Survived.
- try the obvious fix and show it is wrong :: B3, exact-first-then-base (what `_Patches.of` did): table `{ASML.US}`, so `ASML.AS` matched → True. `row_symbols`/`lookup` → False. Survived.
- run it where I did not write the tests :: `tools/suite_time.py focused --base 439d0fed --paths <the 5 changed paths> --scanners --run`, output `research/data/R-CL1432/focused_build.txt`: 1,217 collected, 1,212 passed, 3 failed, 2 errors. Two were OWN, `tests/test_learning_wires_creation.py::test_stamp_prior_reorders_stably_and_never_filters` and `tests/test_learning_wires_fabric.py::test_handoff_joins_on_the_table_needs_a_patch_and_upgrades_unmeasured_once`, whose fixtures spell table rows as bare bases (section 12.4). Three were ENV: git object writes read *"Permission denied"* under xdist (`test_cl907_import_check_blind_spot`, `test_f48_cited_evidence_unstaged`, and `test_artifact_records`). Rerun serially with the fixed tests and the plants, 33 passed (`research/data/R-CL1432/focused_reds_rerun.txt`). Live lane: 9 collected, 9 passed. Survived, and it caught two fixtures.
- reproduce on the unchanged code first :: `research/data/R-CL1432/plants_on_head_439d0fed.out`: on HEAD 439d0fed, 6 failed (5 plants and the source pin) and 4 passed (the twins). Survived.
- walk it on the AST, not on a string :: B4 walks every `.py` under adaptive_apex, scripts and tools. It finds 0 `def _bare` left in the three modules. The only other `_bare` is `governance/addendum_number.py:187` (ledger bytes, unrelated). Callers: `prior_order` only at `scripts/loop_background.py:3759`, `handoff.sync` only at `scripts/run_prospecting.py:572`, `_Patches` only at `vindication_arms.py:156`. Of the 83 `split(".")[0]` sites, the instrument ones are reviewed in section 12.3 (one compliance hazard, 0 live effect). Survived, and it found a hazard outside the claim.
