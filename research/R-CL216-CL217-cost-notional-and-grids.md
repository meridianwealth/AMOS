# R-CL216-CL217 — a cost is a number only AT a notional: the measured block's size, and the two grids

*Cluster F10-LOOP-COST-INPUT, its last two open rows. Fold of 2026-10-13,
session `cost-rows-eb33a9`. Gate: `scripts/mc_cl216_cost_notional_basis.py`.
Tests: `tests/test_cost_block_notional_basis.py`, `tests/test_cost_size_grids.py`.*

## 1. Station 1 — the rows re-verified, and what they leave out

**CL-216's figures reproduce exactly.** I measured over
evidence@a1a739f8c05c:data/health/per_instrument_cost.jsonl (264 rows; newest per (instrument, venue) as of 2026-10-12 = 133):

- 105 rows state no notional. These are every Kraken row.
- 28 rows state USD 1,000. These are every IBKR fx row.
- 21 of the 28 carry a `round_trip_bps_by_notional` map.
- On HEAD, every block declares `notional_usd: 1000.0`.
- EURUSD.FOREX's map reads 41.7856 / 5.7856 / 2.1856 bps at USD 1,000 / 10,000 / 100,000. A block at 10,000 published 41.7856, a factor of 7.2.

**What the row leaves out, and it decided the design. The 105 "unstated" rows are not missing a notional. Their figure has none.** `per_instrument_cost.fold_samples` writes `all_in_round_trip_bps = 2 x (taker + spread / 2)`, the TOUCH round trip, and no size enters that formula. It is the cost of an order that fits at the best bid and ask. The same row's `profile` walked the ASK side of ONE book read at each size, and it shows:

| size USD | order fit at the touch | median walk beyond the touch, buy side, bps | p90 |
|---|---|---|---|
| 33 | 73 of 105 | 0.00 | 12.2 |
| 1,000 | **13 of 105** | 11.3 | 318 |
| 5,000 | **2 of 105** (1 unfillable) | 83.5 | 2,111 |

Against a median touch figure of 193.7 bps, the walk at USD 5,000 (the creation notional, R-F10-1) is a median of **45%** of the figure. Creation charged the touch figure there unchanged. F10's own record named this as limit (e), *"the walk beyond the touch is a stated under-charge"* (addendum 685). That stated gap now has a measured size.

**The fx half is LATENT, measured.** `cell_cost.block_round_trip` re-prices fx commission from the block's declared notional. On the 63 live (row, size) cells, that re-pricing reproduces the store's own map to **9.8e-15 bps**. It is right today only because the block notional (1,000) equals the row's stated notional (1,000). A block published at any other size would have re-priced from a size the figure was never measured at.

**CL-217 reproduces exactly**: (33, 1,000, 5,000, 25,000, 100,000) against (100, 1,000, 10,000, 100,000), sharing {1,000, 100,000}. The fault leaves out that the CREATION notional (5,000) is in neither grid's reasoning, and that a third grid exists: the fx writer's map at (1,000, 10,000, 100,000, 1,000,000), whose key set `tests/test_fx_per_pair_cost.py:255` pins exactly.

## 2. R4 — routed before declaring anything broken

| step | read | result |
|---|---|---|
| 1 own data | the store, newest rows | the figures above |
| 2 docstring | `BLOCK_NOTIONAL_USD`: *"this names the one it was resolved at so a reader can tell"* | false for a MEASURED block: the contradiction is the finding (a) |
| 3 provenance + scope | `fold_samples`: the touch formula; `impact_estimate`: *"ONE BOOK READ IS NOT A MEASUREMENT"* | the figure's scope is the touch |
| 4 consumer | `cell_cost.block_round_trip:307` and the loop at `scripts/loop_background.py:3036` | the only production reader of a block's notional |
| 5 store of what happened | judged rows since F10 | **0 judged cells were ever charged from a venue block** (5 rows carry a cost, all `class_interim`). The fault has moved no verdict yet |
| 6 ledger | 685 (e); G28 / G32 (addenda 511, 535) | G32 ruled that registering one day's top of book is the stale-figure defect, and that 0.0 beyond the touch is provable only below the worst of several reads |

## 3. Research — graded

| Grade | Source | Quoted | Bears on |
|---|---|---|---|
| A | Gomber, Schweickert & Theissen 2015, *Eur. Financial Management* 21(1) (CFR WP 11-14 read) | *"Measures for the cost of a round trip trade can be obtained by simply adding the XLM for a purchase and a sale"* (p. 7). XLM is read *"for each minute of the trading day"* over 21 days; *"€ 100,000 trades can only be executed 21.9% of the time"* (p. 8) | a round trip at a size walks BOTH sides, averaged over many reads, with an availability rate |
| A | Brauneis, Mestel, Riordan & Theissen 2021, *J. Banking & Finance* 124 | *"QS is a special case of CRT, measuring the cost of a roundtrip for trades not exceeding the quoted inside depth"* (p. 5); one snapshot every ~9 s; Coinbase BTCUSD CRT daily mean 3.41 bps, sd 4.20 | the touch figure is the round trip ONLY within touch depth, and depth is noisy even in daily averages, in crypto |
| A | Keim & Madhavan 1998, *FAJ* 54(4) | spreads *"fail to capture the fact that large trades ... may move prices in the direction of the trade"* (p. 52) | the touch figure is a lower bound beyond the touch |
| A | Chen & Velikov 2023, *JFQA* (FEDS 2020-039 read) | *"Spreads are a lower bound trading cost because they correspond to the smallest market orders"* (p. 5); *"Trading costs are extremely right-skewed"* (p. 17) | the direction of the error is permissive |
| A | Novy-Marx & Velikov 2016, *RFS* 29(1) (NBER w20721 read) | the spread measure *"does not account for price impact"* (p. 24) | the same, from the other standard |
| A | Almgren, Thum, Hauptmann & Li 2005, *Risk* 18(7) | *"X/V is a more natural variable than X itself"* (p. 13) | a size grid is properly per-instrument. The literature prescribes no dollar grid |
| A | **AGAINST** — Obizhaeva & Wang 2013, *J. Financial Markets* 16 | the optimal strategy *"depends on their dynamic properties such as resilience"*, not static depth (p. 1); savings of 0.33–1.88% at book half-lives of 0.9–5.4 min | a visible walk OVERSTATES the cost of a split or patient execution |
| A | **AGAINST** — Bouchaud, Farmer & Lillo 2009 (arXiv 0809.0822) | *"vanishing revealed liquidity, but large latent liquidity"* | the same, through hidden size |
| A | **AGAINST, domain** — Tóth et al. 2011, *PRX* 1 | the square-root law holds for metaorders, *"Q/V ranging from a few 10^-4 to a few %"* | the latent book is not the visible one |
| B | Kraken support, *Iceberg Orders* (the venue documents its own product) | *"only the display size is shown in the order book snapshot"* | Kraken's visible book can omit resting size, so a visible walk can over-charge |

Irvine, Benston & Kandel 2000 (CRT) was read from its abstract only (the full text returned 403), and it shapes nothing beyond the CRT definition the A sources already quote. Domowitz, Hansch & Wang 2005 was **CITED AND NOT QUOTED** and shapes nothing. No C is leaned on. The full leg, with page-pinned quotes, was read from the PDFs with pypdf. Keim & Madhavan, a scanned PDF, was read from page images.

## 4. Reconciliation — code, vault, research

- **The code** published a touch figure under the block's notional and carried it unchanged to USD 5,000. It re-priced fx from the declared notional, and it read neither the map nor the profile.
- **The vault** ruled, through G32 and G28, that past the measured, provable bound impact is UNKNOWN and not a number. One day's book is the stale-figure defect. F10 itself listed the under-charge as a known limit.
- **The research** says the same, from outside:
  - the touch is the round trip only within touch depth (A);
  - a round trip at size walks both sides over many reads (A);
  - a one-read, one-sided walk is not that measurement (A, by its absence from every source);
  - the visible walk can also over-state the cost for a resilient book (A, against).

**Why they disagreed:** neither a stale document nor an overturned assumption. `cost_block` was written when every block it published came from the registry, where *"resolved at"* is true. The MEASURED branch (G09, 2026-10-01) and the fx rows (G20, 2026-10-03) were added under the same field without the field's meaning being re-read. The fx carry was then written against the declared field and happened to agree with the truth. The code was missing the size relation. The vault held the rule that decides it (G32). The research supplied what to do with a lower bound.

## 5. Measured and simulated

**Every figure below is MEASURED on the live store, or DERIVED FROM DATA in the simulation.**

- **Dispersion, derived from data:** 97 Kraken pairs were read twice on 2026-10-01. The per-read log-dispersion of the walk is **0.558 at USD 5,000** and **1.015 at USD 1,000**. For scale on the opposite end, two BTC reads on 2026-09-22 differ 4.9x at 1,000 and 6.2x at 5,000.
- **The simulation**, `scripts/mc_cl216_cost_notional_basis.py`, ran 100,000 cells per world on seeds 20261013, 1 and 7, with the adoption rule written to file BEFORE the first run. The rule is R-F10-1's own criterion: adopt the walk only if it keeps >= 95% of the economic cells AND funds fewer uneconomic cells, in every world. **P2** is the touch figure plus the one-read walk.
  - In the registered worlds (sigma 0.56 / 1.0 / 1.5, sell-side asymmetry 0.5 / 1 / 2, two edge priors), P2 **passed 54 of 54**. It funds 18–43% of the uneconomic cells, against P1's 45–56%.
  - **The break-test the opposing literature supplies:** with the true walk at kappa x the visible one, P2 passes **12 of 54**. At kappa 0.5 it keeps as few as 92% of the economic cells, and at kappa 0.25 as few as **80.3%**. No store measures kappa.
  - **P3** (half the walk, a third design, COUNTED) fails **4 of 27**, and its 0.5 is a tuned constant.
  - **Decision: P1.** The touch figure stays the charge and is DECLARED a lower bound, with the walk published as evidence. Three designs were tried. On a fresh seed (20261014): P2 passes 72 of 72 registered worlds and 16 of 72 break worlds, and the decision is unchanged.
- **The gate**: GREEN, 9 of 9 invariants, 7 of 7 plants RED, 7 of 7 plants actually RUN. Two runs are byte-identical, sha1 `ed72c871acac`. I9 (no block claims R6 without a figure AND a resolved width) and its plant `r6-without-width` were added after the CL-207 session pointed out that its own I6 guards PRICED blocks only, and a size-resolved MEASURED figure must never turn a point into a band (G08). Each plant fires the invariant whose claim it attacks: `map-ignored` fires I2 alone, and `grid-drift` fires I7 alone.
- **Live effect: none, measured.** I8 compares every live block's creation charge (126 blocks) with HEAD's carry rule, frozen in the gate: 0 differ. The F10 gate's sha1 is unchanged at `2ca19b95a276`.

## 6. Pre-adoption checklist

| check | finding |
|---|---|
| reused holdout | none: no strategy is judged here |
| hindsight labels | none: the store's rows are dated, and `measured_index` is bitemporal |
| small N per cell | **the decisive one**: one read per instrument. It is why the walk is evidence and not a charge |
| uncounted trials | three designs (P1, P2, P3) counted in the record, and the rule was fixed before the first |
| cost differences | the registry route charges a measured impact at the notional (G28) and the measured route does not. **Stated, not closed**: closing it needs the both-sided, many-read measurement below |
| a settled ruling it re-opens | none. G32's no-one-day-figure rule is APPLIED. R-F10-1's notional and criterion are reused unchanged. R-F10-2's matched interim is unchanged (peers are the touch figures, kind-matched as ruled) |
| an existing module it duplicates | none. The fx carry stays in `cell_cost`, and the block does not re-implement it. `MEASURED_ELSEWHERE` publishes no figure rather than carrying one. The snapshot sentence lives once (`cost_coverage.touch_snapshot_note`) |

## 7. Rulings — self-resolved, PROVISIONAL until Hussain's confirm

- **R-CL216-1.** A block's `notional_usd` keeps its meaning: the notional the block answers FOR. The notional its figure was measured or resolved at is `figure_notional_usd`, and the relation between them is `notional_basis`. This follows R-CL207-2's precedent: the existing field keeps its reading, because `tests/test_cost_block_publication.py:118` pins it, and the truth is published under new names. *Alternative rejected:* redefining `notional_usd` would have moved an existing assertion.
- **R-CL216-2.** A TOUCH figure (a row stating no notional) is published at every notional with `round_trip_is_lower_bound: True`, and the basis says so. It stays a lower bound even where the one read fit at the touch, because G32 provability needs the worst of several reads.
- **R-CL216-3.** The one-read, buy-side walk is PUBLISHED (`touch_profile`, and in the basis a judged row inherits), and NEVER CHARGED. P1 by the pre-registered rule and its break-test (§5). It re-opens on a measured kappa (the gate's `--kappa-floor`), or on a both-sided, many-read measurement.
- **R-CL217-1.** The two grids stay two tuples, joined by a CHECKED containment:
  - the measurement grid contains every coverage size and both decision notionals, refused otherwise by a test and the gate;
  - the measurement grid becomes (33, 100, 1,000, 5,000, 10,000, 25,000, 100,000), chosen a priori as the union in its comment;
  - the coverage grid is unchanged (pinned a priori);
  - the fx map's grid is unchanged (pinned), and is checked to hold the block notional.

  This is a THIRD remedy, beside the two CL-217's row left open (one grid imported by both, or two grids with the comment struck): the comment is struck AND the relation is checked. The superset sits on the MEASUREMENT side because walking a fetched book costs nothing per size, while each coverage size costs two registry resolutions per row since CL-207, and the coverage tuple is source-pinned with its a-priori reasoning.

  *Alternative rejected:* one tuple imported by both. That would turn four registry resolutions per row into seven for no consumer, and move a pinned constant.

## 8. What the mechanism does that no check required (R3)

- **Reading the map** makes every published size answerable wherever the measurement answers it. That holds at sizes no consumer asks for today (10,000 and 100,000), not only at the one the fault names.
- **`MEASURED_ELSEWHERE`** publishes NO figure at a size the row does not answer. This is a declared absence, never a neighbour's number.
- **The carry starts from `figure_notional_usd`**, and an fx figure stating no notional is carried UNREBASED and says so. That case is unreachable today; the defect would have reached it the day a block is published at another size.
- **The lower bound travels into the judged row's `cost.basis`**, so every crypto cell's record will say its charge is a floor, with what the book showed at USD 5,000.
- **The measurement grid now walks 100 and 10,000 too.** Future runs can be read against every coverage figure.

## 9. Pre-registered experiment (E)

Measure kappa and the sell side before any walk is charged:

- sample Kraken minor-pair books on BOTH sides, many reads spaced across sessions and days (`execution/impact_estimate.sample_impact` exists for the buy side);
- compute the XLM / CRT round trip at USD 5,000 with its availability rate;
- where crypto fills at size exist, compare each order-event journal FILL against the walk at its instant.

The adoption rule is fixed now: §5's, with kappa's measured lower 95% bound fed to `--kappa-floor`.

## 10. Limits, stated

1. **The charge is still a lower bound for crypto at USD 5,000.** This fold DECLARES the under-charge. It does not remove it, because no honest figure exists yet (§9).
2. The dispersion calibration is two same-day reads per pair, and the cross-day value (1.5) is a priori.
3. The simulation's edge priors are a priori (F10's two, reused).
4. `can_answer_r6` is unchanged for a touch block. Its width is the spread's dispersion, not the walk's, so a NOT SURE band around a lower bound is itself too low. Unchanged deliberately: removing it would be MORE permissive. Recorded.
5. Rows measured before 2026-10-13 carry the five old sizes. A block at 100 or 10,000 on an old Kraken row reports *"no book read was recorded"*.
6. **Live verdict effect today: none.** No judged cell has been charged from a venue block since cost recording began.

**Agreement:** the three legs agree on the mechanism and disagree on one magnitude, which is the finding.

- The code's measured walk, the vault's G32 rule and the A sources (Keim & Madhavan, Brauneis et al., Chen & Velikov) all say the touch figure is a lower bound beyond the touch.
- The simulation agrees that charging the one-read walk would be better only if the visible book is the true cost (kappa near 1).
- The opposing A sources (Obizhaeva & Wang; Bouchaud et al.) and Kraken's own iceberg documentation are exactly why that is not assumed. Under them the walk over-charges, and the simulation shows the walk failing R-F10-1's rule at kappa <= 0.5.

So the reconciled decision is to declare and not to charge, with kappa pre-registered as the measurement that re-opens it.
