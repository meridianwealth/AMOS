# R-CL1020: six live-lane cost pins go red on the days the fabric's fx patch is in focus (F128, CL-1020)

Session A4, worktree wt-A4, 2026-12-02. Built from base 8ba53c0d (synced). The row is in the vault at
`05-build/open-items.md` CL-1020 and was measured by A9 on 2026-12-01: in the sealed live lane at 2fade588, 6 of
178 failed.

## 1. Route (R4, in order)

The claim, with its files and quotes:
- `tests/test_cost_coverage.py` pins `meet = {("SPY.US", "ibkr"), ("EURUSD.FOREX", "ibkr"), ("XAUUSD.FOREX", "ibkr")}`,
  then `assert t[cc.PRICED] == 0` and `assert set(by_class) == {"crypto", "equity"}`.
- `tests/test_fx_per_pair_cost.py` pins `assert v["source"] == "venue_measurement"` on every costed fx block, requires a
  band on every priced fx block, and pins `assert fx == []` after the hand file fails.
- On 2026-12-01 the live store contradicted every one of those pins.

1. **Our own cached data answered.** I ran the sealed live lane today (`SS.run(..., lanes=[live], select=[both
   files])`) at live HEAD 88437fee: 10 collected, 10 passed. The same pins were red on 12-01 and are green on 12-02.
   - The live `data/prospecting/targeting_table.json` was written 2026-12-02 01:00. It holds 120 rows: 114
     `crypto`/kraken and 6 `equity`/ibkr, with no fx.
   - In `data/prospecting/fabric_ledger.jsonl`, the fabric's `forex/global/majors` patch records a `sentinel` LOOK on
     76 fx pairs every day (11-30, 12-01 and 12-02 each give 76). The creation loop's hand-offs of 12-01 read
     *"CHFZAR.FOREX 4h: spawned 2026-11-29 by the creation loop from a table row … join on the CURRENT table (no
     table history kept)"*, so the table did carry CHFZAR on earlier days.
   - The table's own `rank_basis` reads *"L0 sentinel v1 rank 120/120 … allocator focus order across patches
     (attention index v1, grade E)"*. Whether fx rows enter the 120 depends on the day's focus cut.
2. **The docstring of the thing that fails.** `loop_background._fx_targeting_rows` and `cost_blocks_for` carry the G20
   premise *"the targeting table is the FABRIC's, and the fabric prospects crypto — so no fx instrument has ever
   appeared in it"*. Every one of the six pins encodes that premise, and the fx patch has since overturned it.
3. **Provenance and scope.** The DISJOINT pin's own comment scopes it to the three option-(D) names *"by ruling and
   not by drift"*. It never contemplated the fabric targeting a cross that is registered.
4. **Consumers.** `loop_background` (the `_price_cell` path at `:5209` and `:5298`) asks the REGISTRY first, never
   reads a registry block (*"A REGISTRY block is never read here"*), and takes a band only off a non-registry block. A
   registry-sourced CHFZAR block with no band is therefore correct seniority, not an R6 gap.
   - Reproduced: `publish_cost_blocks` returns `source=registry, width=None, band=None` for CHFZAR, CHFSGD, EURUSD,
     BTC-USD and XRP-USD alike, on 2026-10-03 and on 2026-12-01.

Step 1 answered the claim and steps 2 to 4 confirmed it. Clause (a) applies: **the owners contradict each other, and
the finding is that the pins are stale against a store that is right by design.**

## 2. Differential

- **(A) The store is wrong: a stray writer put fx into the fabric's table.** Refuted. The fx rows come from the
  fabric's own `forex/global/majors` patch, which looks at 76 pairs daily. The creation loop spawned strategies from
  those table rows on 11-20, 11-22, 11-27 and 11-29. The table is a focus cut across patches.
- **(B) The code moved between 2fade588 and today.** Refuted by replay at HEAD 925b4dde (scratch `replay.py`):
  - Today's live table with the 76 fx pairs of 12-01 planted back in reproduces the six reds exactly. The meeting set
    is CHFSGD, CHFZAR, EURUSD and MXNZAR; CHFSGD has no band and a `registry` source.
  - The same table without them passes all six.
  - The reds therefore follow the store's shape, not the code.
- **(C) The pins are stale: they encode G20's no-fx premise as if it were constant.** Confirmed by (A) and (B).

## 3. Gap (R3)

**What is missing.** Six pins assert properties of ONE day's focus cut, and nothing states the invariant each pin
protects in a form that holds on every cut.

**What the system does today without it.** The six go red whenever the allocator's focus admits the fx patch and green
when it does not. Every close reads them as "RED BEFORE THIS CHANGE TOO", so nobody owns them. A real regression in
the same tests (a crypto prospect becoming priceable by default, a measured fx block losing its band, an fx failure
taking the crypto blocks) would hide among them.

**What the mechanism does that the check does not require.** It holds each pin's invariant hermetically on BOTH cuts
(no fx, and fx in focus with registered crosses), plus planted-fault worlds, on every run. Before, the fx-in-focus
world was exercised only on days the live focus happened to produce it, and then only as a red.

## 4. Classification

Engineering. Only tests change. Nothing here touches money, a venue order, the universe, compliance, a §51/§46.3
amendment, an append-only rewrite, an external send, or a number in a decision path. No ruling is needed.

## 5. Pre-mortem

Assume the fix failed within a month. Possible reasons, and how each is handled:
- **A crypto pair gets registered (as BTC-USD and XRP-USD are) and the fabric targets it.** The non-fx meeting set is
  still pinned by name, so it goes red, as it should. That is the finding the test exists for.
- **A new class (commodity) enters the focus cut.** The gap-by-class check derives the classes from the coverage, so it
  holds. The ordering clause `crypto > equity` is the original finding and stays pinned.
- **A registry fx block someday carries a width.** `_check_priced_fx_bands` skips registry blocks and so would not see
  it. That is harmless, because the judge never reads it.
- **The judge starts reading registry blocks.** That is a code change, and its own tests are where it would show.

## 6. Sources, graded

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014 | Tests whose verdict depends on state outside the test, among them external resources, are a leading root-cause class of flakiness. Fixes remove the dependency or make it explicit | Open-source Java and Apache projects; carries over as a class, not as a rate |
| B (ThoughtWorks consulting and books) | Fowler, *Eradicating Non-Determinism in Tests* (martinfowler.com, 2011) | Quarantine non-deterministic tests and make each deterministic by controlling its inputs | Practitioner essay |
| B (vendor, sells a data-quality platform) | Argues the other way: data-contract testing on live data (e.g. Great Expectations docs) | Asserting on live data is deliberate, because it catches drift in the store | Supports keeping the LIVE tests. They are kept and still read the live store; only what they assert changed |

Decided on A (make the dependency explicit: the invariant is stated, and both cuts are planted). The other way is
honoured: the live tests still run on the live store every live lane.

## 7. Reconciliation

- **Code (what runs):** the fabric targets fx crosses on focus days, and the judge treats registry blocks as senior.
- **Vault (what was ruled):** option (D) (addendum 767) named the non-fx and fx meeting points. CL-694 (addendum 1250)
  registered 32 hold-route instruments. No ruling ever said the fabric's table excludes fx.
- **Research:** a test that depends on external state must state what it depends on.

They disagree on one point: the test comments (G20, *"no fx instrument has ever appeared in it"*) against the code.
The cause is **a stale document** (the G20 premise), not an unbuilt intent.

## 8. Measured on our stores (derived from data)

The live targeting table, fabric ledger, per-instrument cost store and instrument universe were read 2026-12-02 ~22:20Z.
- In the sealed live lane at 88437fee the two files run 10 collected, 10 passed.
- The replay at HEAD gives 0 of 7 failing with no fx and 6 of 7 failing with the 76 fx pairs planted. At the new code
  it gives 7 of 7 passing on both.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cost_coverage.py and tests/test_fx_per_pair_cost.py, the `test_cl1020_*` nodes

No figure, threshold or policy moves, so there is no Monte Carlo. The planted worlds are the hermetic tests named
`test_cl1020_*`:
- GREEN on the no-fx cut and on the fx-in-focus cut, in each file.
- RED on five planted faults:
  - a crypto prospect meeting the registry;
  - a priced crypto prospect;
  - a class dropped from the gap report;
  - a registry block for an unregistered pair; a measured block with no band; a cheap measured block;
  - an fx failure that drops the table's fx, and one that leaks the hand file's.

Every scenario the research covers (state outside the test) is the fx-in-focus world, and it is planted.

## 10. Break-test

- **Reused holdout, hindsight labels, small N, uncounted trials:** none apply, because no figure is fitted.
- **Cost differences:** none. No cost figure is read differently, and the registry is untouched.
- **A settled ruling it re-opens:** none. Option (D) still pins SPY.US by name, and every registered cross stays a
  ruling's.
- **An existing module it duplicates:** none. The checks live in the two test files beside the pins they restate.
  `capability_inventory --check "focus cut"` and `--check "targeting_table fx"` (2026-12-02) match no module, and no library code is added.

**Agreement:** the three legs agree. The store is right by design, the judge's seniority makes registry blocks
bandless on purpose, and the research says to state the dependency. They disagree only where the G20 comment is
stale, and that comment is left for its owner (LEFTOVERS).
