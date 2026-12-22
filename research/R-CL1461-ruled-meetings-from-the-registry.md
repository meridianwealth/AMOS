# R-CL1461: the DISJOINT pin's ruled set is a hand copy, and it read seven ruled registrations as drift (F128, CL-1461)

Session A8, worktree wt-A8, 2026-12-21. Built on f0649d10 (synced). Dispatched in batch B-2026-12-21 (Hussain,
"okay approved") with CL-1020, which A4 FIXED on 2026-12-02 (64ba3626, addendum 1550); CL-1461 is the open row. The
row is in the vault at `05-build/open-items.md` CL-1461 (A3, 2026-12-18).

## 1. Route (R4, in order)

The claim, with its file and quote: `tests/test_cost_coverage.py` held
`NON_FX_MEET_BY_RULING = {("SPY.US", "ibkr")}` and `_check_the_meeting_set` asserted
`non_fx == NON_FX_MEET_BY_RULING & targeted`. The live targeting table meets the registry on seven non-fx pairs, so
the pin reads red.

1. **Our own cached data answered.** The live `data/prospecting/targeting_table.json` (generated_on 2026-12-21, mode
   shadow, 120 rows, ledger of release r20261207-0ba5bb7) read 2026-12-21: `targeted & registered` is 005930.KO,
   009150.KO, 1308.HK, AMD.US, ASML.AS, AVGO.US, LRCX.US, all at ibkr. Same seven as the row's 2026-12-18 measurement.
   The priceability pin holds (0 of 120 PRICED at AS_OF 2026-09-26; AMD.US NEEDS_SHARE_PRICE), so only DISJOINT is red.
2. **The failing thing's own docstring** says the finding is "the fabric's OWN prospects meeting the registry", the
   non-fx side "pinned by name" so a meeting "cannot appear unnoticed". It names one ruling (option (D), addendum 767)
   and no other.
3. **Provenance and its scope.** `adaptive_apex/execution/cost_registry.py` holds the ruled registrations as tables:
   `F12_SCHEDULES` (option (D), addendum 767), `CL504_SCHEDULES` (R-CL504-1, addendum 1044), `CL694_SCHEDULES`
   (R-CL694-1, addendum 1250), and the four US equities of `US_EQUITY_TIERED_SPREADS` (addendum 325, "you have my
   ruling with this", 2026-09-22). **The row's own measurement is wrong on one name:** it says "all 7 were registered
   by CL-694 at d6118f40". AMD.US is not in `CL694_ROLL_BOUNDS`; its v1 is addendum 325's (2026-09-22) and its v2 a
   classified CORRECTION (`VERSION_STEPS`, F81 / CL-281, 2026-10-16). 009150.KO is R-CL504-1's. Five are R-CL694-1's.
   Every one of the seven is ruled.
4. **Who consumes the value.** Only this pin reads the meeting set. No library code reads which ruling registered a
   schedule: `capability_inventory --check "ruled registration"` and `--check "registered by ruling"` (2026-12-21)
   match no module; the four tables are read by the registry's own build loop and by their own tests only.

Stopped at step 4: the contradiction is between the pin's hand list and the registry's ruled tables (R4 clause a).
The registry is right (each table cites its ruling); the hand list is a second copy that was never updated.

## 2. Differential

- **(A) The store is wrong: the fabric should not target registered names.** Refuted. R-CL694-1 registered exactly the
  instruments the creation hunt wanted priced; the fabric targeting a priced name is the point of the registration.
  No ruling says the fabric's table excludes registered names.
- **(B) The registrations are wrong: something was registered without a ruling.** Refuted by step 3: each of the seven
  schedules is produced by a ruled table's builder, or by a classified version step from one (AMD.US v2).
- **(C) The pin's ruled set is a hand copy of what the registry owns, so every ruled registration the fabric later
  targets reads as drift, and an UNRULED one would read the same.** Confirmed: the old assertion cannot tell the seven
  ruled meetings from an unruled one; both fail it identically.

`fix_loop.py diagnose` is recorded with klass K00, locus `tests/test_cost_coverage.py`, gap (C), alt (A).

## 3. Gap (R3)

**What is missing.** A single place that answers "which ruling registered this schedule". The registry keeps the
ruled tables but nothing reads them as a set with their rulings, so the one reader that needs the answer kept its own
copy, which named one ruling of four.

**What the system does today without it.** The DISJOINT pin goes red whenever the fabric targets any ruled
registration other than SPY.US (2026-12-18, 2026-12-21), and is red in every live lane until someone edits the hand
list. While it is red, an unruled meeting would be invisible inside the same red.

**What the mechanism does that the check does not require.** `cost_registry.registering_ruling(schedule)` names the
ruling for ANY schedule (not only those the fabric targets), matches on (instrument, venue, schedule_id, version) so
the same name registered another way is not read as ruled, and follows `VERSION_STEPS` so a later version is ruled
only through a classified step. The pin's failure now NAMES the unruled pair. And a new twin pins the registry's
unruled set by name, so a registration made outside any ruled table is caught even when the fabric never targets it.

## 4. Classification

Engineering. A read-only lookup over tables that already exist, and a test. No cost figure, no schedule, no
threshold, no venue order, universe, compliance, §51/§46.3 amendment, append-only rewrite or external send. No NEW
NUMBER in a decision path: nothing in a decision path calls the lookup. No ruling needed.

## 5. Pre-mortem

Assume the fix failed within a month:
- **A new ruled table is added to the registry and not to `RULED_REGISTRATIONS`.** Its names land in the registry's
  unruled set and `test_cl1461_twin_every_unruled_schedule_predates_the_ruled_tables` goes red by name, telling the
  builder to add the table with its ruling. Hermetic, so it reds in every closure set, not only the live lane.
- **A version step is added without a `VERSION_STEPS` row.** The new version reads unruled; the twin catches it.
  `tests/test_cost_registry_corrections.py` already proves the classification set equals the steps the registry holds.
- **The fabric targets BTC-USD or XRP-USD (registered before any ruled table).** The pin goes red naming the pair.
  That is the finding the test exists for, and `test_cl1020_red_a_fabric_prospect_meeting_the_registry_is_caught`
  still holds.
- **A wrong entry in a ruled table is now read as ruled by the pin.** The tables are pinned by literal elsewhere:
  `test_cost_registry_cl694.py::test_plant_the_registry_tuple_is_the_ruled_32_once_each`,
  `test_cost_registry_cl504.py`, `test_cost_registry_f12_registered.py`. And the plant here pins the seven rulings by
  literal tag.

## 6. Sources, graded

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz, Yoo, *The Oracle Problem in Software Testing: A Survey*, IEEE TSE 41(5), 2015 | An oracle must be derived from a specification the tester can trust; implicit or hand-kept oracles drift from the specification they stand for | Survey across oracle kinds; carries over as a class |
| A | Luo, Hariri, Eloussi, Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014 | Tests whose verdict depends on state outside the test are a leading root-cause class; fixes make the dependency explicit | Open-source projects; as a class, not a rate |
| B (book sales and consulting) | Hunt & Thomas, *The Pragmatic Programmer* (DRY) | Every piece of knowledge has a single authoritative representation | Practitioner book |
| B (an employer's engineering blog promoting its own practice) | Google Testing Blog, *Tests Too DRY? Make Them DAMP!* (2019). **Argues the other way** | A test that reads the code's own constants cannot catch a wrong constant; tests should state their expectations literally | Unit-test style guidance |

Decided on A: the oracle (which meetings are ruled) is now derived from the one specification that cites its
rulings. The other way is honoured, not dismissed: the plant states the seven rulings by literal tag, the twin states
the unruled set by literal name, and each ruled table is pinned by literal in its own test file.

## 7. Reconciliation

- **Code (what runs):** four ruled tables in the registry, each citing its ruling; one hand list in the test.
- **Vault (what was ruled):** addenda 325, 767, 1044, 1250 each registered names; none excluded them from the fabric.
  The CL-1461 row attributes all seven to CL-694, which the code contradicts for AMD.US (addendum 325) and 009150.KO
  (R-CL504-1).
- **Research:** one authoritative oracle, with literal expectations where the oracle itself is what is tested.

Where they disagree, why: the test's hand list is a **stale document** (it was written when option (D) was the only
ruling); the row's attribution is a **stale document** too (a reading of the `git log -S` hit, not of the table). No
unbuilt intent, no overturned assumption.

## 8. Measured on our stores (derived from data)

Live `data/prospecting/targeting_table.json` (generated_on 2026-12-21) and `build_default_registry()` at f0649d10 plus
this change, read 2026-12-21 (scratch `m1461.py`, `m1461b.py`):
- 120 targeted, 50 registered pairs (61 schedules), 7 meeting, all non-fx ibkr equities.
- New pin on the live table: passes; rulings named: R-CL694-1 x5, R-CL504-1 x1 (009150.KO), addendum 325 x1 (AMD.US,
  with "v1->v2 CORRECTION").
- Registry schedules ruled / unruled: 46 / 15; unruled pairs exactly BTC-USD, XRP-USD (kraken), ISUS, CHFSGD, CHFZAR,
  MXNZAR (ibkr), the pre-ruling registrations.
- Old pin on the same table: red, the seven listed (the row's measurement reproduced).

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cost_coverage.py, the `test_cl1461_*` nodes

No figure, threshold or policy moves, so there is no Monte Carlo. Planted worlds, hermetic:
- PLANT (red on HEAD, green after): the seven ruled names plus SPY.US in focus pass and each names its ruling.
- GREEN twin: option (D)'s SPY.US alone still meets by ruling.
- RED: an unruled registration (NVDA.US by the same builder, outside any table) the fabric targets fails, by name.
- RED: the same AMD.US schedule at another venue, another schedule_id, or an unstepped v3 reads unruled.
- GREEN twin with a red edge: the registry's unruled set is exactly the six pre-ruling pairs.
The CL-1020 plants (a crypto prospect meeting the registry; fx in focus) still run unchanged.

## 10. Break-test

- **Reused holdout, hindsight labels, small N, uncounted trials:** none apply; nothing is fitted.
- **Cost differences:** none. No figure is read or changed; `registering_ruling` is called by no cost path.
- **A settled ruling it re-opens:** none. Every ruling is cited as given; the row's misattribution is corrected in the
  note and the register cell, not by changing what any ruling registered.
- **An existing module it duplicates:** none found (step 4). The lookup sits beside the tables it reads.

**Agreement:** the three legs agree that the registry is the one specification and the hand list was stale. They
disagree on one point: the CL-1461 row attributes all seven names to CL-694, and the code gives AMD.US to addendum 325
and 009150.KO to R-CL504-1. The code is right; the row's cell is corrected when it is marked FIXED.

### Break test F128-UNPRICED-T2-REGISTRATIONS#1
- attack the check's own claim :: `tests/test_cost_coverage.py::test_cl1461_red_an_unruled_registration_the_fabric_targets_is_caught` and `tests/test_cost_coverage.py::test_cl1461_red_a_ruled_name_at_another_venue_or_unstepped_version_is_not_ruled` (an unruled NVDA.US, another venue, another schedule_id, an unstepped v3: each read unruled)
- include files I did not write :: `data/prospecting/targeting_table.json` (the fabric's live table, generated_on 2026-12-21, 120 rows) read by the sealed live lane of `py -3.14 tools/suite_time.py focused --base HEAD --paths adaptive_apex/execution/cost_registry.py tests/test_cost_coverage.py --run -n 8` (live lane 40 collected, 39 passed, the one red CL-1460's)
- vary the world size :: `tests/test_cost_coverage.py` cuts `_CUT_NO_FX` (4 rows), `_CUT_FX` (7), `_CUT_RULED` (15) hermetic, and the live table (120 rows); the registry at 61 schedules
- try the obvious fix and show it is wrong :: NOT PERFORMED as a run. The obvious fix (add the seven names to the hand list) was argued wrong, not executed: §2 (C) and §3 of this note say a hand list cannot tell a ruled meeting from an unruled one
- run it where I did not write the tests :: `py -3.14 tools/suite_time.py focused --base HEAD --paths adaptive_apex/execution/cost_registry.py tests/test_cost_coverage.py --run -n 8` (65 files, among them `tests/test_cost_registry_cl694.py`, `tests/test_cost_registry_cl504.py`, `tests/test_cost_registry_f12_registered.py`, `tests/test_cost_registry_corrections.py`: 1250 collected, 1249 passed, 1 skipped)
- reproduce on the unchanged code first :: commit 392e9afe (the claim's HEAD): the old `_check_the_meeting_set` on the live table read the seven non-fx meetings and failed, as the row measured on 2026-12-18 (§8)
- walk it on the AST, not on a string :: NOT PERFORMED; not applicable: the lookup compares schedule identity tuples built by the registry's own builders, and parses no source text

### Dated note, 2026-12-22: section 6's sources marked NOT USED under addendum 1833 (session A8; amos-assistant's word)

Hussain's standing rule (ledger addendum 1833) says a source counts only on its FULL text. None of section 6's four rows was read in full when this note was written: Barr et al. 2015 (IEEE TSE), Luo et al. 2014 (FSE), Hunt & Thomas (*The Pragmatic Programmer*) and the Google Testing Blog post. **All four are NOT USED from today.** Their citations went to amos-assistant on 2026-12-22 to be requested.

**What loses its support.** The framing in sections 6 and 7 loses it: that an oracle should be derived from a trusted specification (Barr), that state outside a test is a flakiness root cause (Luo), and DRY against DAMP. **What stands.** The build (cf9ff9ac) and its verdict rest on the registry itself (`cost_registry.registering_ruling` over the four ruled tables) and on the live targeting table of 2026-12-21 (7 meetings, all ruled). That is our own measurement, section 8, and nothing in it moves. Appended; nothing above is rewritten.
