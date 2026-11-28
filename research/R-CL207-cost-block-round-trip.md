# R-CL207 — a published cost block's round trip is a ROUND TRIP

*2026-10-13, session `test-creation-loop-mechanism`. Fault row `CL-207`, the
last open row of cluster `F10-LOOP-COST-INPUT` (the other six folded
2026-10-12 as register row `L51 CR-COST-INPUT`, ledger addendum 685; rulings
R-F10-1..3 ratified, addendum 689). The build is
`adaptive_apex/prospecting/cost_coverage.py`; the pin is
`tests/test_cost_block_round_trip_unit.py`; the gate is
`scripts/mc_cl207_cost_block_unit.py`, artifact
`artifacts/cl207_cost_block_unit_2026-10-13/`.*

Grades: **A** peer-reviewed and replicated · **B** practitioner- or
vendor-measured, self-published by someone selling something (named) · **C**
marketing or anecdote · **D** our own measurement or simulation · **E** chosen
a priori. Decided on A; B shaped; C used for nothing.

---

## 1. Station 1 — the row re-verified, and it is exact

`CL-207` says a registry-priced block reports ONE leg as its round trip, and
gives three figures. Re-measured 2026-10-13 on HEAD, `publish_cost_blocks`
against `testing/cost_dial.resolve_cost_dial`, as of 2026-10-12 at USD 1,000:

| instrument | block `round_trip_bps` | T2's dial, all-in round trip |
|---|---|---|
| CHFZAR.FOREX | 20.8545 | 41.7090 |
| BTC-USD | 80.0 | 160.0 |
| XRP-USD | 80.0 | 160.0 |
| ISUS | 20.0 | 40.0 |
| AMD.US | 3.78 | 7.7782 |

**The row's three figures reproduce exactly, and the fault is wider than the
row by two instruments** — XRP-USD and ISUS, which the row did not name. It is
exactly one half on all five, because the two legs of those five schedules are
symmetric; on the four US equities it is not exactly a half, and §4 is about
why that matters.

Four of the handover's five station-1 questions, answered:

* **Does the row RECOMMEND a remedy?** No remedy is stated. §4 break-tests the
  obvious one and refutes it.
* **Does the row make an ABSENCE claim?** Yes — *"No production reader"*. **It
  HOLDS**, and here is the scope of the search: every call site of
  `coverage_for`, `cost_block`, `publish_cost_blocks`,
  `resolve_block_for_symbol` and `band_from_block` across `adaptive_apex/`,
  `scripts/`, `tools/` and `tests/`; the only production consumer is
  `scripts/loop_background.py`, which refuses a REGISTRY block in a guard whose
  own comment cites this fault. A grep for `"status": "PRICED"` over every
  `.json` and `.jsonl` in the tree returns **0 matches** — the block map is
  never persisted, it lives in `loop_background._COST_BLOCKS` in process. And
  as of 2026-10-13 the live targeting table's 30 rows resolve to **0 PRICED, 22
  MEASURED, 8 ABSENT**, so the PRICED branch is unexercised by live data.
* **Does the row cite a STORE and a FIELD?** It cites `points_bps`,
  `round_trip_bps`, `round_trip` and `resolve_cost_dial`. All four exist and
  behave as described.
* **Does the row PARSE?** Yes; `tools/id_namespace.py --check CL-207` resolves
  it with no mis-shape warning.

**What the row leaves out, and it decides the fix:** `points_bps` is not a
misnamed field. *Point* is `execution/cost_surface.py`'s own word for the
registry's `total_bps` at ONE `side`, so a point is a leg by definition and
`points_bps` was always per-leg and correct. Only the field that READ it was
wrong. That is why no existing check needed changing (§6).

## 2. Reconciling the three sources

**The code** halved the round trip in one module and declared the right rule in
three others. **The vault** ruled the round trip as the publication unit, in two
legs, in 2026-09 and never revisited it. **The research** says the primitive
quantity is one-way per unit of turnover and the headline for a strategy is the
round trip — both legitimate, which is exactly why a field must name its unit.

They disagree for one reason, and it is neither a stale document nor an unbuilt
intent: `cost_coverage.py` was written to answer *can the registry price this
row at all* — a question one leg settles — and later grew a `round_trip` field
for a consumer that needed the other kind of answer (`G09`, ledger addendum 363
step 8). **The unit was inherited from the priceability question.** The three
modules that compute a round trip for a DECISION all resolve two legs:

* `adaptive_apex/testing/cost_dial.py`, verbatim: *"TWO LEGS PRICED
  SEPARATELY. Round trip = BUY leg + SELL_TO_CLOSE leg, each priced by the
  registry (transaction tax is BUY-only in the registry's own `price()`), never
  'one side doubled'."*
* `adaptive_apex/runtime/config_resolution.py`, verbatim: *"The round trip is
  BUY plus SELL_TO_CLOSE, resolved separately, because
  `RegistryCostEstimate.total_bps` is one side and the two sides are not
  required to be symmetric."*
* `adaptive_apex/research/screen_core.py` sums the two sides the same way.

And `tests/test_cost_registry_isus_measured.py` pins that the registry
**declares** ISUS's sell side unmeasured and *"not mirrored from the buy
side"*. So the estate had already ruled this three times in three modules.
Decided on the reconciled picture: **publish both quantities, each under a name
that states its unit** — which is what the dial does (`dial_bps`,
`buy_rate_bps`, `sell_rate_bps`) and what the block now does.

## 3. The literature leg (A and B; every quote read in the source)

| Grade | Source | What it says, verbatim | Used for |
|---|---|---|---|
| A | Novy-Marx & Velikov (2016), *RFS* 29(1) — read from NBER w20721 via `pypdf` | p6, Roll's model: `Pt = Vt + cQt` where *"c is the effective cost of trading"* — the ONE-WAY primitive. p5: *"Round trip transaction costs for typical value-weighted strategies average in excess of 50 bps"*. p5: costs *"reduce realized spreads by more than 1% of the monthly **one-sided** turnover"*. p8: *"the danger of extrapolating transaction costs estimated on large, relatively liquid stocks to small stocks"*. p10: a missing observation is *"replaced with the estimated cost of trading the **nearest match** stock"* | both units are real and they are not the same number: `c` per fill, `2c`-ish per round trip. The round trip is the quantity reported FOR A STRATEGY, which is what a cost block is published for |
| A | Perold (1988), *JPM*, "The Implementation Shortfall: Paper versus Reality" — **the source that argues the other way** | cost is measured PER EXECUTION against the decision price, decomposed `IS = Cd + Ce + Ci + Co`. There is no round trip in the metric at all | read and NOT adopted as the publication unit. It is the unit of the PAPER ENGINE's per-fill shortfall, and the estate's live defect of mixing the two is `CL-208` — a different cluster (`F68`), deliberately untouched here. Perold is why the block now publishes `buy_bps` and `sell_bps` beside the round trip rather than only the round trip |
| A | Gârleanu & Pedersen (2013), *JF* 68(6) | the per-period cost is quadratic in **Δθ**, the CHANGE in positions — `½ Δθᵗ Γ Δθ` | agrees with Perold on the primitive; confirms the unit depends on the consumer, not on the instrument |
| A | Chen & Velikov (2023), *JFQA* 58(3) | *"Trading costs are extremely right-skewed … Anomaly portfolios load up on this right tail"*; the spread is *"a lower bound trading cost"* | **the direction of the error.** Half a round trip is a lower bound on the round trip, which is the PERMISSIVE direction for a screen: the halved field ADMITS cells |
| A | Hasbrouck (2009), *JF* 64(3) | *"cross-sectional variation is larger than the aggregate time-series variation"* | why a per-instrument figure is the right shape and why the legs are resolved per schedule rather than per class |
| B | **Opposing on magnitude:** Frazzini, Israel & Moskowitz (2018), "Trading Costs", AQR working paper — **AQR sells the factor funds the paper vindicates** | costs *"an order of magnitude smaller than previous studies suggest"*, for *"a large arbitrageur"*, and by the authors' own statement *"not those facing the average investor"* | read, not adopted: this account trades as a small taker paying per-order minimums. Settled already in `research/F10-literature-leg.md` and not re-opened |

**What the literature changed in the design, and it was not decorative.** The
first design published only the corrected round trip. Perold and
Gârleanu-Pedersen say the one-way figure is a legitimate quantity with its own
consumers, and `CL-208` proves the estate HAS such a consumer today
(`testing/containment.py` compares a per-fill shortfall). Publishing only the
round trip would have forced any such reader to halve it — recreating this
fault from the other side. So the block publishes `buy_bps` and `sell_bps`
beside `round_trip_bps`, and `points_bps` keeps its per-leg meaning instead of
being redefined.

## 4. Break-testing the obvious remedy — it is WRONG (D)

The remedy a reader of the row would reach for is `round_trip = 2 × BUY`.
Measured 2026-10-13 over **all ten registered schedules × the whole four-size
grid, 40 of 40 cells** (`scripts/mc_cl207_cost_block_unit.py`, Part B):

| instrument | USD 1,000 | USD 5,000 | USD 100,000 |
|---|---|---|---|
| AMD.US | −2.81% | −10.02% | **−17.95%** |
| CHRW.US | −2.65% | −7.73% | −10.18% |
| AIQUY.US | −1.11% | −1.38% | −1.38% |
| ATEYY.US | −0.54% | −0.55% | −0.55% |
| CHFSGD / CHFZAR / MXNZAR / BTC-USD / XRP-USD / ISUS | 0.00% | 0.00% | 0.00% |

Negative means `2 × BUY` sits BELOW the true round trip — **the permissive
direction again.** The cause is primary-sourced in the registry itself: SEC
Section 31 (0.206 bps) and FINRA TAF (USD 0.000195 a share, capped at 9.79) are
SELL-only. Worst cell AMD.US at USD 100,000, −17.9477%.

**Two things follow, and both are in the build.** The second leg is RESOLVED,
never mirrored. And the round-trip FLOOR is the two legs' floors SUMMED, not one
doubled — the sell floor is the higher of the two on every US equity schedule,
and `worst_case_floor_bps` is *"a LOWER BOUND on the worst case"* by its own
docstring, so a sum of lower bounds is the only operation that keeps its
contract.

**Also measured, and it is what makes the tightening safe rather than merely
closer:** `resolved` and `unmeasured` **agree between the two legs on 40 of 40
cells**. So `band_resolved = buy.resolved and sell.resolved` moves no live
verdict — it closes the day a schedule's legs differ — and, honestly, **it
cannot be planted**: a plant on either property cannot change any answer today.
The gate says so in its own output rather than carrying a plant that fires
nothing.

## 5. The simulation leg — the gate and what running it found

`scripts/mc_cl207_cost_block_unit.py`: **GREEN, 8 of 8 invariants, 7 of 7
plants RED, 7 of 7 plants actually RUN.** Two runs byte-identical, sha1
`1562069ceade`.

Invariants: I1 the block equals T2's own dial (40 cells); I2 the legs sum and
both are published; I3 not one leg; I4 not the buy leg doubled where the legs
differ (16 asymmetric cells); I5 the bps and the fraction are one quantity; I6
a correct round trip is still NOT a band (`G08` untouched); I7 each published
leg is the registry's own figure for that side; I8 the round-trip floor is the
legs' floors summed (16 asymmetric-floor cells).

**I7 and I8 exist because RUNNING the gate refuted the first version of it,**
and this is the nineteenth and twentieth check in this programme to come back
false:

* **the `buy_leg_doubled` plant did not fire I4.** The plant wrote the buy
  figure into the sell leg too, so the published legs were internally
  consistent and I4 skipped the row as symmetric. I1 still caught it, but I4's
  claim — *not the buy leg doubled* — was weaker than it read. **I7 checks each
  leg AGAINST THE REGISTRY rather than against the other leg**, and the plant
  now fires it. A second plant,
  `buy_leg_doubled_without_faking_the_sell_leg`, was added so I4's own claim is
  exercised.
* **the `round_trip_floor_doubled` plant came back GREEN** — no invariant could
  see it, and the gate's own plant table admitted the floor was "not an
  invariant here". A plant that cannot change the answer is not a plant. **I8
  gates the floor** rather than excusing it.

One check in the test file was also false and was caught by reading it:
`test_the_round_trip_floor_is_the_two_floors_SUMMED_not_one_doubled` first
asserted `x == a + (x − a)`, a tautology. It now resolves the sell leg's floor
through `surface` and asserts the sum.

## 6. The break-test checklist, before adopting

* **Reused holdout:** none — no holdout is read. Every figure is a registry
  resolution at a stated date and notional.
* **Hindsight labels:** none. Every lookup is bitemporal; `as_of` and
  `known_by` are threaded by the caller and no clock is read.
* **Small N per cell:** the agreement and the asymmetry rest on the **ten
  registered schedules** — the whole registry, not a sample, but a small
  universe, and stated as such. The invariants are structural identities, so
  they do not rest on N; what rests on N is the claim that the legs' bands
  agree, which is a fact about today's ten schedules and nothing more.
* **Uncounted trials:** none. All 40 (schedule × notional) cells are in the
  artifact; no cell was selected.
* **Cost differences:** every PRICED block's figure DOUBLES (exactly, where the
  legs are symmetric; by slightly more on the four US equities). Nothing
  downstream reads it: 0 PRICED rows live, no persisted block map, and
  `loop_background` guards `source != REGISTRY`. **No judged row, T2 status row
  or verdict moves.** This is a publication fix, and the addendum says so
  rather than claiming an effect.
* **A settled ruling re-opened:** none. R-B's round-trip convention is APPLIED,
  not changed. `BLOCK_NOTIONAL_USD` stays 1,000 and `SIZE_GRID_USD` stays
  `(100, 1_000, 10_000, 100_000)` — whose a-priori reasoning is source-pinned
  by `tests/test_cost_coverage.py` — so R-F10-1's USD 5,000 creation notional
  is untouched. `G08`'s refusal to answer R6 from a registry band is the same
  refusal it was, pinned by I6.
* **An existing module duplicated:** none. The two-leg pattern is REUSED from
  `runtime/config_resolution.py`. `research/cell_cost.registry_cost` was
  considered and rejected on three grounds: `cell_cost` already imports from
  `cost_coverage`, so a module-level reverse import is circular; it returns no
  band, width or floor, which `coverage_for` needs for `floors_bps` and
  `band_resolved`; and `resolve_cost_dial` collapses `CostScheduleAbsent` and
  `CostRegistryMisuse` into one absence, so the ABSENT-versus-
  NEEDS_SHARE_PRICE distinction could not be recovered from it.
* **A check changed to accommodate the build:** **none.** `points_bps` kept its
  per-leg meaning precisely so that
  `test_a_priced_row_carries_a_point_and_a_floor_at_every_grid_size`'s
  `all(v == 80.0 ...)` on live BTC-USD stays true untouched. One FIXTURE moved
  — `_priced(...)` in `tests/test_cost_block_publication.py` must now construct
  a well-formed row with two legs — and not one assertion in that file changed.

## 7. Rulings

**SELF-RESOLVED, provisional until Hussain confirms** (delegation of
2026-10-01, ledger addendum 477, and his instruction for this cluster to
resolve its rulings by research). Each reverts in one place.

* **R-CL207-1** — a published cost block's `round_trip_bps` / `round_trip` is
  the ALL-IN ROUND TRIP at the block's stated notional, resolved as BUY plus
  SELL_TO_CLOSE **separately**, never one leg and never one leg doubled. The
  two legs are published beside it.
* **R-CL207-2** — `RowCoverage.points_bps` and `floors_bps` KEEP their per-leg
  meaning. A *point* is one side by `cost_surface`'s own definition, so the
  round trip is published under new, separately named fields and no existing
  check is altered.
* **R-CL207-3** — a round-trip band is RESOLVED only when both legs are; its
  worst-case floor is the SUM of the legs' floors; its `unmeasured` set is the
  UNION over the legs. `can_answer_r6` stays `False` for every PRICED block —
  the width is still not plumbed through and `G08` is unchanged by this fold.

## 8. Limits, stated

* **The agreement with T2's dial is an agreement between two READERS, not a
  second measurement.** Both resolve through the same `CostRegistry.price()`,
  so I1 proves they ask the same question — which is what `CL-207` says failed
  — and proves nothing about whether the registry's figures are right.
* **The band is still a point.** A PRICED block answers NO to R6 as it always
  did; this fold makes the point correct, not the width known. The width is
  `G08`'s open work.
* **The legs' band agreement is a fact about ten schedules on one day**, not a
  property of the registry. Two of the fix's properties rest on it being
  observable rather than planted, and the gate reports the figure instead of
  claiming the property is gated.
* **The block's declared notional is still not proven to be the measurement's
  notional on the MEASURED branch** — 105 of 133 newest store rows state no
  notional and 28 carry a by-notional map the coverage pass never reads. That
  is a distinct defect, measured here and **logged through the fault door**
  rather than fixed, because what to publish when the store is silent is a
  decision about the record and not about this field's unit.
* **A second cost size grid claims in its own comment to match this module's
  and shares 2 of 5 sizes** — also measured here and logged through the door.
* **`scripts/mc_hunt_by_shape.py` still sniffs this field's unit off its
  magnitude** (`× 1e4 if round_trip < 1`). I5 pins that the two published
  fields cannot drift apart, which is what that heuristic depends on; the
  heuristic itself belongs to another cluster and is untouched.

**Agreement:** all three legs agree on the mechanism and on the direction of
the error, and the simulation leg refuted the remedy the row's own reading
suggests. The code measured that one field carried two units and that three
other modules already held the right rule (so the fix is an application, not an
invention); the literature (A) says both units are real and names the permissive
direction of a lower bound, and the one source that argues the other way
(Perold) changed the design by adding the per-leg publication rather than being
rejected; the simulation (D) showed `2 × BUY` understates the round trip by up
to 17.9% in the permissive direction, and found two false checks inside the gate
built to prove it.
