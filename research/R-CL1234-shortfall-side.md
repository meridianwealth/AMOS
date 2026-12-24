# R-CL1234 — Perold's implementation shortfall had no side term

F289-SHORTFALL-SIDE-BLIND, row CL-1234; session A10, worktree wt-A10, 2026-12-24. Dispatched from
batch B-2026-12-24a (ledger addendum carrying Hussain's "so lets tell the dispatcher group B is done
and have a batch of 33 approved?"). Built on ed5861593.

**Fix-loop verbs.** `scripts/fix_loop.py take CL-1234` refused: *"CL-1234 is not a live row in the
queue (state absent); only the checker opens rows"*. It is a door row, as CL-701, CL-705 and CL-717
were, so this note carries every section the `diagnose`, `contract` and `prove` verbs would read;
the plants and the twin were run directly.

## 1. Route (R4, the defect claim with its file and its quote)

**Claim.** `adaptive_apex/research/implementation_shortfall.py`, `ImplementationShortfall.implicit_bps`
at HEAD 6a5f45b03: `return ((self.average_fill_price - self.arrival_price) / self.decision_price * BPS
* self._fill_share)`; `delay_bps` and `opportunity_bps` have the same shape, and neither the class
nor `measure` takes a side. A sell that fills below its decision price reads as a gain.

1. Own cached data: the register's worked case, run on HEAD, gives implicit -60, opportunity -120,
   total -180 for a sell whose cost is +180 (plant 1 below, red on HEAD).
2. The failing thing's docstring: "Perold's four components, each measured rather than inferred";
   the components are named costs ("Spread and impact on what DID execute"). Nothing restricts the
   class to buys. The docstring and the arithmetic disagree for a sell: clause (a), the finding.
3. Provenance and scope: R1 basis "primary source cited, Perold's decomposition"; Perold's shortfall
   is paper P&L minus real P&L, which is side-signed by construction. The scope never says buys only.
4. Who consumes it: `research/measurement_runner.py:373` (`isf.measure(**output.execution)`), reached
   only when `output.execution` is set; no producer sets it. `from_simulated_fill` has no non-test
   caller. The paper twin's trade rows (`t1_paper.step_paper`, `step_paper_averaged`) write a raw
   `delay` with no side; no production reader takes the `delay` part (`forward_intake` and T2 read
   explicit, implicit and `execution_delay_bars`). Latent, as the row says.
5. The store: `data/tester/telemetry.jsonl` (section 9).
6. The ledger: the estate's other two shortfall readers are already side-signed:
   `t2_live_gate.shortfall_vs_twin` (`sgn = 1.0 if side == "buy" else -1.0`, CL-1197 / F68) and
   `exchange_rate_wire.realised_fill_cost` (CL-276). This module was left out of both.

Answered at step 1, confirmed at steps 2 and 6: the defect stands.

## 2. Check what exists (drill step 3)

`tools/capability_inventory.py --check "implementation shortfall"`: `research/implementation_shortfall.py`
and `scripts/mc_cl521_tif.py` (a time-in-force gate, not a shortfall). `--check "trade side"`: one
unrelated calibration gate. `--check "signed shortfall"`: none. Read by hand: `t2_live_gate.shortfall_vs_twin`
(side-signed, live minus twin, a different quantity), `exchange_rate_wire.realised_fill_cost` (explicit +
implicit only, side-signed), `testing/twin_shortfall.py` (CL-1294, joins a live fill to its twin and calls
`shortfall_vs_twin`; takes the side from the LIVE row). None signs the reference decomposition or reads
the paper rows' parts as costs. The build reuses the convention, not a module: no duplicate.

## 3. Differential (drill step 4)

- **G1 (taken): the arithmetic has no side term.** Evidence: the class has no side field; the OMS16
  fixture gives -180 for +180; mirroring a sell's prices onto a buy gives the opposite sign.
- **G2 (alternative): the class is a buy-only measure by design and callers must mirror sells.**
  Evidence against: no docstring, caller or ruling says so; `from_simulated_fill` passes
  `PaperBrokerSimulator` fills, which carry `side` and include sells; `measurement_runner` passes the
  execution dict straight through. A buy-only contract nobody states is G1 under another name.
- **G3 (alternative, for the paper rows): the raw `delay` is a declared price-move convention, not a
  cost, so only a reader is missing.** Partly true: the twin's column has always been the raw move,
  and re-signing it now would put two conventions in one append-only column. That decides the build
  shape for the rows (record the side, keep the column, add the one signed reader); it does not
  explain the class away.

Klass K05-adjacent (two owners of one convention disagree); locus `adaptive_apex/research/implementation_shortfall.py`.

## 4. Gap (R3, named before the build)

**Missing:** a side term in the estate's reference Perold decomposition, and a side on the paper
twin's trade rows with one reader that turns their recorded moves into costs.
**What the system does today without it:** reads every order as a buy. A sell's adverse fill and a
missed falling market show as gains, so the measure meant to rank execution policies (W07.06) ranks
sell-side execution backwards; and a sum of the paper rows' `delay` across sides adds a sell's
favourable move as a cost and its adverse move as a gain.

**What the mechanism does that the check does not require:** the market adjustment is signed by side
too (a sell that missed a falling market is stripped of the market's move, not doubled); a simulated
fill's own side reaches the measure; an order with no side is refused by name rather than defaulted;
`write_trade` refuses a side that is not buy or sell; and the reader recovers the side of the 78 legacy
rows from the twin's exact construction, says it DERIVED it, and refuses to guess on any route whose
construction it does not know.

## 5. Classification (drill step 6)

Money, a venue order, the universe, compliance: no — the measure gates nothing and has no producer.
A §51/§46.3 amendment: no. An append-only rewrite: no — no stored row is changed; the column keeps its
meaning and new rows gain a field. An external send: no. A NEW NUMBER in a decision path: no — no
threshold, figure or policy moves; the sign is definitional. **Not parked.**

## 6. Pre-mortem (drill step 7)

Assume it failed in a month. (i) A new writer puts a SIGNED delay on a trade row and the reader signs
it again: guarded by the write_trade docstring naming the column as the raw move, and the reader
signing only `PRICE_MOVE_PARTS`; a writer that departs must say so. (ii) A caller passes `side` from a
field whose vocabulary is "enter/exit" or "long/short": refused by name in both `measure` and
`write_trade`, not silently mapped. (iii) The derivation misfires on a future twin route with a
different fill construction: derivation is limited to the two named routes and requires the fill's
offset to match the explicit charge to 1e-6, else it returns None with its reason. (iv) An UNPRICED
paper fill (charge zero) cannot be derived: those rows carry `cost.side` (CL-801's record), read first.

## 7. Research, graded (drill step 8)

A research leg was sent the one question (sell-side sign of delay, implicit and opportunity; any
convention that argues otherwise). Its reading limit: no PDF could be decoded in its run, so Perold
1988, Almgren & Chriss 2000, Kissell and Peterson & Sirri 2003 were not read in full by it. Every quote
below was read from HTML full text by the leg and is marked so.

| Grade | Source | Passage | What it says |
|---|---|---|---|
| A | Peterson & Sirri 2003, J. Financial Markets 6 — quoted in full text in `research/R-CL276-venue-fill-cost.md` §2 (read then) | "The biases result from errors in the inference of the trade direction and errors in the assignment of the benchmark quote" | a cost estimate is biased by a wrong DIRECTION; recording our own order's side removes that bias by construction |
| CITED, NOT READ | Perold 1988, J. Portfolio Management 14(3) | — | the definition (paper minus real P&L) the oracle in the gate encodes; not graded on its text |
| C | arXiv 2609.13597 (unrefereed preprint, sells nothing) | "Here σ=1 for buys and −1 for sells, so lower values of IS indicate better execution"; σ multiplies both the executed and the unfilled term | side sign on executed AND opportunity parts, cost positive |
| C | arXiv 2601.22113 (preprint) | "where side∈{+1,−1} indicates a buy or sell order" | side-signed execution part |
| C | MathWorks, Deep RL for optimal trade execution (vendor docs; sells MATLAB) | "For a sell trade: ImplementationShortfall = ArrivalPrice×TradedVolume − ExecutedPrice×TradedVolume" | sell signed so positive is a cost |
| C — **argues the other way, in part** | Hendricks & Wilcox, arXiv 1403.2229 | "Assuming a sell program, we can then define the total trading revenue as…" and a buy example reported at −101 bps | a liquidation-only model with cost positive, plus a buy reported gain-positive (P&L signing) in the same paper |
| CITED, NOT READ (abstract only) | Ellis, Michaely & O'Hara 2000, JFQA | abstract: 76–81% classification accuracy | inferring direction is lossy; ungraded |

### 7a. The opposing source and what it changed

Hendricks & Wilcox mix P&L signing with cost signing, and Almgren–Chriss-style models carry no side
field at all ("by symmetry"). Both argue that a side can live OUTSIDE the arithmetic. That shaped the
row-side build: the paper column stays the raw move (a convention with a side kept beside it, as they
do), and the sign is applied at one reader. It did not change the class: the class is a decomposition
with a stated cost meaning, and an unstated buy-only symmetry is exactly G2. The direction-inference
literature (EMO, abstract only; P&S, A) is why the reader derives a side only where the writer's
construction makes it EXACT, never statistically.

**Decision on A, shaped by C:** Peterson & Sirri (A) — record direction rather than infer it; the C
sources agree on the +1/−1 convention; no A source read in full states the sell-side delay term, which
follows from the same algebra and is tested against the P&L oracle rather than asserted from a source.
Full-text access to Perold 1988 and Kissell would let the convention be graded A directly (ask routed
in the hand-off as a literature request, not a blocker: addendum 1833's route).

## 8. Reconciliation (drill step 9) — code, vault, research

- Code: two of the estate's three shortfall readers are side-signed (CL-276, CL-1197); the reference
  class is not. Vault: the register row names the defect; no ruling says buys only. Research: +1/−1
  convention, cost positive.
- **Where they disagree, why:** the reference class predates the side-aware readers (it was added
  2026-08-24, 8eecb964a, measurement-library module; CL-276 and CL-1197 were built later on the live path) — an
  UNBUILT INTENT: the later builds fixed the sign where a live fill would flow and left the reference.

## 9. Own measurement (drill step 10) — measured on the live store, 2026-12-24

Read-only, `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\tester\telemetry.jsonl`, through the
SHIPPED reader (`research/cl1234/live_store_reading_2026-12-24.txt`):

- 89 trade rows (2026-09-01 to 2026-12-23), all route `paper-pessimistic-v1`; 11 carry `cost.side`
  (6 buy, 5 sell), 78 carry no side (the register's "78 of 80" was its 2026-12-09 count).
- Every one of the 78 is determinate from the twin's construction; on the 11 with a recorded side the
  derivation agrees 11 of 11 (measured before the reader existed, by the same rule).
- Resolved: 66 buys, 23 sells. Sum of the raw `delay` column: +4,380.4 bps; sum of the delay COST:
  -1,552.8 bps. The 23 sells' raw delay is +2,966.6 bps and their cost -2,966.6 bps: a reader summing
  the column was wrong by 5,933 bps, and in sign.

## 10. Contract (drill step 11)

Quiet: this row's defect — the plants of `tests/test_cl1234_shortfall_side.py`. Unmoved: every buy
figure of `implementation_shortfall` (twin `test_twin_the_buy_arithmetic_is_unchanged` and the 61
existing tests of the two module test files, same assertions), every paper trade row's existing fields
and values (the six writes gain only `side`). By: this commit.

## 11. Plants and twins (drill step 12)

`tests/test_cl1234_shortfall_side.py`: 9 plants, 3 twins. On HEAD ed5861593 all 12 failed
(`research/cl1234/plants_on_head.txt`); the 3 twins fail on HEAD only because they call the new API
(`side=`, `shortfall_cost_bps`, `write_trade(side=)`), so they are API twins, not pre-build greens.
After the build: 12/12.

## 12. Simulation (drill step 13)

**Simulation leg:** scripts/mc_cl1234_shortfall_side.py

`scripts/mc_cl1234_shortfall_side.py`, R24 literal, seeds 1234001, 1234002 and the run day 20261224,
4,000 orders and 4,000 twin rows each (`research/cl1234/gate_run_2026-12-24.txt`): GREEN. G1 shipped
measure vs the paper-minus-real oracle, max error 2.3e-13 bps on both sides; G2 the reader recovers
every twin row's side and delay cost exactly (0 failures); G3 a sell and its mirrored buy cost the same
(max 1.3e-12). Plants RED on every seed: P1 HEAD's side-blind arithmetic off by up to 2,277 bps; P2 a
raw-column sum off by 5,923–26,851 bps; P3 a side-less-as-buy reader wrong on 1,971–1,995 rows.
**Scenario coverage vs the research:** the research covers executed and unfilled parts on both sides
(covered: G1 draws full, partial and zero fills) and direction inference (covered: P3, and the reader's
derive-only-when-exact rule). Not covered by either: fees on the decision vs fill notional (CL-1197's
residue, out of scope here).

## 13. Break-test before adopting (drill step 14)

- Reused holdout / hindsight labels / small N per cell / uncounted trials: not applicable — no
  estimate is fitted; the oracle is a definition. The live reading is a count, n = 89, stated as such.
- Cost differences: none — no cost figure moves; `explicit` is never re-signed.
- A settled ruling it re-opens: none found. CL-801's ruling (T-prime) fixed what `cost` records; this
  adds a top-level field beside it and reads `cost.side` first where present.
- An existing module it duplicates: no — `shortfall_vs_twin` is live-minus-twin, `realised_fill_cost`
  is one venue fill's explicit + implicit; neither reads a stored row's parts.
- **Break found and fixed:** the first shape re-signed the paper twin's `delay` at write time. That
  would have put two conventions in one append-only column (89 raw rows, then signed ones) with no
  marker a naive reader would check. Dropped for: column unchanged, `side` recorded, one signed reader.

## 14. Triangulation (drill step 15)

**Agreement:** code (the two live-path readers, CL-276 and CL-1197), research (+1/−1, cost positive;
P&S on recording direction) and the oracle all sign by side; the vault row asks for it. **Disagreement:**
Hendricks & Wilcox's P&L-signed example, and the twin's own raw column — reconciled by keeping the raw
column with its side and signing at the reader, not by changing either.

## 15. Build (drill step 17)

- `adaptive_apex/research/implementation_shortfall.py`: `side` field (required, refused if not buy or
  sell), `_sign`, delay / implicit / opportunity multiplied by it, market adjustment signed, summary
  names the side, `from_simulated_fill` passes the fill's side, `measure(side=...)` refuses absence.
- `adaptive_apex/testing/telemetry_store.py`: `TRADE_SIDES`, `PRICE_MOVE_PARTS`, `PAPER_TWIN_ROUTES`;
  `write_trade(side=)` (validated, written top-level); `_trade_side` and `shortfall_cost_bps`, the one
  signed reader.
- `adaptive_apex/testing/t1_paper.py`: the six `write_trade` calls pass the order's side.
- Tests: `tests/test_cl1234_shortfall_side.py` (new, 12); `tests/test_backtest_measures.py` helper
  `_order` and two inline `measure` calls pass `side="buy"`; `tests/test_deflated_sharpe_and_gaps.py`
  `_Fill` carries `side = "buy"`. No assertion changed; 61 collected before and after in those files.

## 16. Prove (drill step 18)

See the addendum for the focused set's collected and passed before and after.
