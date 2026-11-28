# R-F12-station-open-rows — CL-361, CL-362, CL-559 (F12-ENSEMBLE-STATION), research to the ruling

Session A8, worktree wt-A8, 2026-11-16. Dispatched from batch B-3c ("yes", Hussain,
2026-11-16) as **RESEARCH ONLY to station 3 (ruling-blocked)**. Nothing is built and nothing is
claimed. All three rows carry "Needs a ruling: YES", and the ledger has no disposition for any of
them: the ledger was grepped for `CL-361`, `CL-362` and `CL-559` on 2026-11-16, and
`tools/rulings_tickets.py` was read. The last mentions are "Open on his queue" lines up to
addendum ~870 and addendum 1075 (vii). This note builds on the earlier records and does not redo
them: `research/R-F102-forward-averaged-trading.md` sections 2-5 (where CL-361 and CL-362 were
found) and `research/R-F17-creation-feedback-circuit.md` section 13 (CL-559's break test).

## 1. Route (R4) and station 1 (re-verify each row against the code)

| Row | Claim, FILE and QUOTE | Step that answered |
|---|---|---|
| CL-361 | `adaptive_apex/research/spec_ensemble.py` `ensemble`: *"net.append(g - half \* abs(p - prev))"*, a linear charge. `adaptive_apex/research/cell_cost.py:132` *"CREATION_NOTIONAL_USD = 5_000.0"*: the all-in rate amortises the minimum over the full notional | Step 2 (the docstring says *"one averaged position carried forward (CL-326, ruled)"*). Step 4: the consumer is the creation judge. The forward stage and T2 charge the full minimum per order, under R-F102-2 (RATIFIED, addendum 858). **Clause (a): two owners contradict, and that contradiction is the finding** |
| CL-362 | same function: *"g = prev \* logret[i]"* | Step 2: the station copies `single_returns`' log alignment, which is exact only for a position of 0 or 1. Steps 3-6 return nothing that bounds the error, so under **clause (b) the defect claim survives** |
| CL-559 | `scripts/loop_background.py:2098` *"JUDGED_OBJECT = \"station\""*; the measurement is `research/f17_measurements/m2c_persistence.py` / `m11_station_breaktest.py` | Step 6: the ledger. Addendum 814 RULED the station, and 1075 (vii) leaves this finding unruled. **Clause (a): two measurements disagree** |

All three quotes were re-read in the code on 2026-11-16 and are verbatim.

## 2. What exists (S3)

- `capability_inventory --check "flat minimum"`: only `scripts/mc_capital_basis.py`, which is not a per-order station charge.
- `--check "constant mix"`: no module.
- The per-order restatement already exists **forward**: R-F102-2, in `adaptive_apex/testing/framework_deployment.py` `restate` with qtys, and `testing/averaged_position.py`. A creation fix for CL-361 reuses that arithmetic. It does not write a second copy of it.

## 3. Differential (two candidate gaps or more per row, and what separates them)

- **CL-361:**
  - G1: the station's cost formula omits the flat minimum on partial steps.
  - G2: creation's notional (USD 5,000) is the wrong scale. If so, the undercharge would be a scale artefact and not a formula error.
  - What separates them: F102's E1 diagnostic. With the flat fee removed, every scheme tracks the station (a 108, b 104, c 103 of 110 cells). With it charged per order, 46 of 110 track at best. The undercharge is `min x (1/q - 1)` per step at **any** notional, and it shrinks only as notional grows. So G1 is the gap and G2 only scales it.
- **CL-362:**
  - G1: the stream uses the log return of the 0/1 rule on a fractional position.
  - G2: the forward scheme (units held) is the wrong reference.
  - What separates them: the bias `ln(1+p r) - p ln(1+r) ~ 1/2 p(1-p) sigma^2` is identically zero at p in {0,1}. It is non-zero exactly where p-bar is fractional, and it grows with sigma^2: BTC +201 bp a year, EURUSD +3 bp a year (F102 E2). The units-held scheme earns neither stream. So G1 is the gap whichever reference is ruled.
- **CL-559:**
  - G1: averaging costs edge in momentum-type families. This would be a real object error.
  - G2: the measurement does not measure the ruled object, at the ruled charge, on clean labels.
  - What separates them: section 6 below. The measurement departs from the ruled object in three named ways, and **0 of 18 families can be read at registered costs today**. G2 is not excluded, so G1 cannot be asserted.

## 4. Gap (R3)

- **CL-361:** missing is a station charge that is a function of step size. Today the judge charges a partial step a fraction of the minimum, while the market (and the forward stage) charges the whole minimum.
- **CL-362:** missing is a station return that is the return of an executable book. Today the judge scores `p ln(1+r)`, which no book earns.
- **CL-559:** missing is a measurement of the station against the book on the ruled object, at the ruled charge. Today two incompatible measurements stand side by side (814 and M2c/M11).

## 5. Classification (the delegation interval)

All three are **STOP for the sitting**.

- CL-361 changes the ruled station cost of addendum 814: *"paying c/2 times the change in the averaged position and never more"*.
- CL-362 changes the ruled object's return.
- CL-559 asks whether to re-open 814.

A NEW NUMBER in a decision path (CL-361 option b: a break-even buffer size) is a HALT class in its own right.

## 6. Own measurements, this tree, 2026-11-16 (read-only)

**M-A, CL-559's re-read trigger.**
- Script: `research/f12_station_open/measure_cl559_coverage.py 2026-11-16`, which reads the same per-family sets as M11 (the KC4 pool, `C:/t/f17/m/kc4_pool.jsonl`) and `cell_cost.registry_cost`.
- Result: **0 of 18 families have 8 or more priced instruments.** The most priced in any family is 3 (ma_cross: 009150.KO, ABBN.SW, BTC-USD).
- That is unchanged from M11 on 2026-11-04 (0 of 17), so the recommended re-read is not yet due.

**M-B, exposure, read from the live stores (`data/loop_state/bg_failures.jsonl`, `bg_passes.jsonl`).**
- Rows carrying `judged_object`: **815** station judgements between 2026-10-28 and 2026-11-16, all in `bg_failures.jsonl`. **0 station rows reached `bg_passes.jsonl`.**
- Cost source of those rows: `class_interim` 771 (94.6%), `venue_measurement` 29, `registry` 15.
- Venue suffix: US 638, FOREX 59, TO 30, CC 25, KO 19, SW 15, others 29.
- **3 rows passed G1**, all on IBKR per-order-minimum venues, and all three then failed at gate 4 (unmeasured tail correlation):
  - AZN.US stoch_rsi, 14.02 bps, 2026-11-02
  - TSM.US stoch_rsi, 14.02 bps, 2026-11-02
  - 000660.KO breakout, 35.31 bps, *"commission ... minimum KRW 4000 = 6.15 bps at the notional, BINDS"*, 2026-11-05
- 25 further rows failed exactly one door: sample_sufficiency 23, kc3_fragility 1, cost_speed_limit 1. MinTRL and the cost ceiling both read the net stream, so CL-361 and CL-362 could move them either way.
- **Reading:** none of the three defects has produced a false final pass on the record so far. CL-361's direction (an undercharge, so lenient) reaches G1 on exactly the venues it concerns. Most of the judged universe trades on a flat-minimum venue, so CL-361 is not a corner case.

**M-C, what CL-559's statistic actually measured.** This was read from `m2b_persistence.py` and `m11_station_breaktest.py` lines 95-125. The station there is **equal-weighted over grid points** (*"pbar = sum(1.0 if q[j] else 0.0 for q in pos) / len(pos)"*). It is not the ruled bet-weighting with the 0.95 development-span merge. It is charged linearly (CL-361) and scored on `p-bar x log r` (CL-362). The **book point is a cited default**, chosen with knowledge of the literature's samples, which overlap 2009-2025. That is a hindsight-label advantage over a grid average that selected nothing. Each of the four departures could move the sign.

## 7. Research, graded

| Grade | Source | What it says | Bears on |
|---|---|---|---|
| A | Booth & Fama, "Diversification Returns and Asset Contributions", *FAJ* 48(3) 1992, 26-32 (abstract and the derivation as reported; full text not read) | the compound return of a constant-weight portfolio exceeds the weighted average of its assets' compound returns by a variance term; compound ~ average minus half the variance | CL-362: the station's `p ln(1+r)` is the "weighted average of compound returns"; a constant mix earns the larger figure, by `1/2 p(1-p) sigma^2` against cash |
| A | Merton 1969/1971 (constant-proportion growth `pi mu - pi^2 sigma^2/2`), textbook, replicated | the same term, from the growth rate | CL-362: option (a) is exact for a constant mix |
| A (against) | Hallerbach, "Disentangling Rebalancing Return", *J. Asset Mgmt* 15(5) 2014, 301-316 (abstract and summaries) | the "rebalancing return" is a volatility return less a dispersion discount; its sign is not guaranteed and costs are ignored | CL-362: the bonus is not free. What a book earns depends on its rebalancing scheme, and the units-held forward scheme (R-F102-1, still PROVISIONAL) is not a constant mix. So no single stream is "the" executable return, and the choice is the ruled object's |
| B (against) | Blitz, *JPM* 2015 editorial (Robeco, sells factor products) | rebalancing is not a reliable source of return | shapes only: do not present (a) as an edge, present it as a correction |
| A | Christensen, Irle & Ludwig 2017; Morton & Pliska 1995; Korn 1998 (F102 section 2) | with a fixed cost per order, trade only outside a band | CL-361 option (b) |
| A | Garleanu & Pedersen, *J. Finance* 2013; Novy-Marx & Velikov, *RFS* 2016 (F102 section 2) | fixed costs give no-trade periods; turnover is the cost unit | CL-361: a linear charge is right only for proportional costs |
| B | Carver, *Systematic Trading* 2015 and blog (sells the book) | a minimum economic order; at small size a binary position beats a fractional one | CL-361 and CL-559: the station's advantage can vanish at small notional (F102 E3, break-even median USD 4,675 against the USD 5,000 creation notional) |
| A (against) | Yang 2004; Levine & Pedersen, *FAJ* 2016 (F102 section 2) | combining can degrade | CL-559's direction. Already weighed and ruled in 814, recorded and not re-opened |
| E | this note, section 9 | verdict-flip count under each option | the build's pre-registration |

## 8. Reconciliation (code, vault, research)

- **CL-361.** The code charges linearly. The vault ruled *"c/2 x the change ... and never more"* (814), and later RATIFIED the per-order minimum forward (R-F102-2, 858). The research says fixed costs are not linear.
  - **Why they disagree:** an unbuilt intent. 814 was ruled on registered proportional schedules (Kraken, no minimum), and the minimum entered with the IBKR registrations (addendum 772) after the arithmetic was fixed. 814's words were right for the costs it saw.
- **CL-362.** The code scores `p ln(1+r)`. The vault ruled the object as the averaged position, and never stated its return. The research (A) says a constant mix earns `ln(1+p r)`, while the A source on the other side says no stream is free of the rebalancing scheme.
  - **Why they disagree:** an assumption carried over from a 0/1 world, where every form coincides.
- **CL-559.** The code judges the station. The vault ruled it on 5 instruments, on a reserved holdout, at registered costs (803/814). M2c/M11 measured something else (section 6, M-C).
  - **Why they disagree:** the two measurements answer different questions. Neither refutes the other.

## 9. Proposals for Hussain's ruling, each break-tested

**R-CL361-1 — recommend (a):** charge each change of p-bar its own order cost inside the station's net stream, `max(minimum, rate x |dp| x N) / N` plus the proportional legs, at `CREATION_NOTIONAL_USD`, using the R-F102-2 arithmetic already ratified forward.
- Why: creation then charges what the forward stage and T2 charge, and the station is still judged on the ruled position. It also releases R-F102-1, held for CL-361.
- (b) buffering adds a new number (a break-even size) to a decision path and changes the object.
- (c) leaving it keeps a known lenient judge on 94% of the judged universe's venue type.
- Break test against the seven items:
  - reused holdout: none, nothing is re-selected.
  - hindsight: none.
  - small N: the exposure is 3 G1 passes and 25 one-door failures.
  - uncounted trials: none, no new choice.
  - cost differences: this is the fix of one.
  - a settled ruling re-opened: **814's "never more"**, which is why it is Hussain's.
  - a duplicated module: avoided, by reusing R-F102-2's arithmetic.
- Owed at build (E): re-judge the 3 G1 passes and the 25 one-door rows under (a). Pre-registered: report flips both ways. Adopt regardless of count, because the charge is the market's.

**R-CL362-1 — recommend (a):** the station earns `ln(1 + p-bar x r)` less its cost.
- Why: it is identical to today's stream at p-bar in {0,1}, so **no 0/1 verdict and no book-point figure moves**, and it is exact for a constant mix (Booth & Fama; Merton).
- (b) the units-held stream ties the judge to R-F102-1, still provisional.
- (c) recording the bias keeps a stream no book earns.
- Against (Hallerbach): the forward book is units-held and not constant-mix, so a tracking gap remains: F102 E1, median TE 0.25%. Record it as the known limit. Do not chase it in the judge.
- Break test: direction is lenient where p-bar is fractional and volatility is high (BTC +201 bp a year), at most `1/8 sigma^2` a bar. No holdout reuse, no new trial, no new number. 814's object is unchanged, only its return form.
- Owed at build (E): the same re-judge as CL-361. The two are built together on one stream.

**R-CL559-1 — recommend: record, leave 814 standing, re-read when 8 or more instruments are priced in a family.** This is the standing recommendation of addendum 1075 / R-F17 section 13, with three new reasons:
1. M-A: 0 of 18 families can be read today.
2. M-C: the statistic measured an equal-weighted, linearly-charged, log-scored station against a cited (hindsight-advantaged) book point. That object differs from the ruled one in four named ways, two of them this cluster's own open rows.
3. Option 2, "measure now at creation's declared charges", would read 94.6% `class_interim` figures, which are declared UNMEASURED (R4 clause (c): a declared gap places no bound on the value). It cannot settle the sign either.

Break test: no re-selection, no new number. A per-family choice of object would re-open 814 on evidence chosen after seeing the split, so it is refused here. **Add to the re-read:** run it on the ruled object, after CL-361 and CL-362 are ruled, so that it measures what is judged.

## 10. Pre-mortem ("this failed in a month — why?")

- CL-361 (a) built on `cell_cost`'s scalar: the minimum has to be taken out of the scalar to be charged per step. If the build cannot recover it, it double-charges. The build must decompose the cost into a proportional part and a minimum part and pin the decomposition.
- CL-362 (a) adopted, and someone later compares station and book Sharpes across versions without a convention marker. Mitigation: a `return_form` field on the judged object.
- CL-559 re-read never fires because nobody watches the coverage count. Mitigation: the coverage script is committed here and is cheap. A health question could read it, which is a separate fault, not this row.

**Agreement:**
- On CL-361 all three legs agree that the linear charge is wrong for a fixed fee. They disagree only on remedy shape, and that disagreement is the ruling.
- On CL-362 code and research disagree, and the research's own opposing source (Hallerbach) limits the fix to a correction of form, not a claim of return.
- On CL-559 the legs DISAGREE, and the disagreement is the finding: a measurement of a different object cannot overturn a ruling on the ruled one, and no measurement of the ruled object at registered costs is possible yet.

**Simulation leg:** none run. No proposal here moves a figure or threshold beyond the arithmetic forms above, and the verdict-flip re-judge is pre-registered (section 9) for the build that follows the rulings.
