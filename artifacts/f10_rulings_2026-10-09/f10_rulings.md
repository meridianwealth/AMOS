# F10-LOOP-COST-INPUT: the two owner rulings, CL-14 and CL-152, researched and break-tested (2026-10-09)

Research only. Nothing in the vault, the ledger or any existing file was touched. New files:
`scripts/mc_f10_rulings.py`, `artifacts/f10_rulings_2026-10-09/` (`result.json`, `stdout.txt`, `run.log`,
and a copy of this note). Seed 20261009. Two runs gave the same output, sha1 `c74ed696e624`. The input
sha1s are in `result.json`.

Grades: A = peer-reviewed; D = our own measurement or simulation; E = chosen a priori.

**The short answer: neither is a new ruling.** Each is already answered on the record. Each needs one
confirm from Hussain to close it. The work that remains in F10 is engineering.

---

## CL-14: should the toll gate's bar go up from break-even to an edge bar?

### The plain question
Before a cell is tested, the creation loop checks that the cell's gross profit per round trip on the
development window at least pays the round-trip cost (`config/hunt_config.yaml:62`,
`min_capture_toll_multiple: 1.0`; applied at `scripts/loop_background.py` `capture_per_trip < toll_multiple * cost`).
The row asks whether that should be a multiple above 1, and if so which.

### Is it still owed? No. It was answered by addenda 624 and 665.
- **CL-65 already carries CL-14.** CL-65's own row names the number CL-14 is waiting on:
  *"Hussain rules the miss-to-false-pass cost ratio (Harvey–Liu), the SESOI (CL-14), and whether a three-year
  admission lag is acceptable"* (vault `05-build/open-items.md`, CL-65). That number has now been ruled:
  - **624:** *"what I dont want is us missing real edges because we were being too careful ... let's make sure
    not to lose considerable real edges too early on"*.
  - **665, decision 2 ("ratified."):** the SESOI *"is never a pass mark"*.
  - **665, decision 1 ("C"):** economics is judged at the capital actually deployed.
  - **665, decision 3 ("yes"):** the forward stage judges all-in cost at the deployed size.
- **The edge bar already exists, at deployment.** It is R-ECON-1 (619, *"adopt that line"*): the backtest
  must earn at least four times its cost. It is applied all-in at the deployed size by the ratified L = 30%
  framework (665).
- **A second edge bar already sits downstream of the toll.** It is the judge's cost door:
  `scripts/loop_background.py` `ceiling = sr_g / 3.0`, read by `robustness_gate` as
  `cost_sr_per_year <= family_cost_ceiling`. On round trips that means capture of at least 3× the cost
  (Carver's ⅓), at the same loop cost. It is live: **3,482 of 5,463 judged rows FAILED it**
  (`bg_failures.jsonl` + `bg_passes.jsonl`).
- **CL-14's premise is half right.** It says *"anything clearing it sits at zero net expectancy before a
  single statistical gate runs"*. That is true of the toll alone, but two edge bars sit after it.
- **Duplication found while checking.** CL-77 / addendum 492 already rules the shape-level cost gate as a
  BREAK-EVEN gate: *"a cell whose registry cost exceeds the shape's break-even is not looked at"*. Raising the
  toll would contradict that gate's footing.
- **Not the same question (named so it is not conflated).** L22 (c), *"the registry or the fabric: which is
  the cost owner that gates a LOOK"*, asks which cost feeds the gate, not which multiple. R-CL-14 is the tier
  split, a different id.

### What the break-test measured

**Part A, the record** (`result.json` → `A_cl14_record`):
- **Toll refusals.** 83,734 progress rows. 66.8% of them had a capture at or below zero.
- **No current pass is anywhere near a higher bar.** At the toll's own constant, the lowest dev multiple
  among the distinct passes is **9.4×** (MCK.US) and the median is about 26×.
- **At all-in cost at the deployed size**, the 7 priced passes:

  | Cell | Dev multiple at deployed size |
  |---|---|
  | CHRW | 123× |
  | AMD ×2 | 38× / 52× |
  | CHFZAR | 14.8× |
  | AIQUY | 11.5× |
  | CHFSGD | 3.99× |
  | ATEYY | 2.43× |

  A toll of 3× would kill only ATEYY, and 4× would also kill CHFSGD. **R-ECON-1 at size already refuses both**
  (CL-65 v2). So a raise changes no funded strategy. It only duplicates R-ECON-1, earlier and on noisier data.
- **Compute saved by a raise.** Of the 2,603 judged rows carrying a dev capture, a raise to 2× or 4× would have
  removed 23% or 40% before judgement. **None of them passed gate 1.** That is because the judge's 3× cost door
  kills them anyway.

**Part B, planted worlds on the real cell configurations.**

*Setup:*
- The 8 registered instruments × 16 loop families, with N, h, all-in cost at the deployed size and σ taken from
  the CL-65 v2 table.
- 9 truth multiples, 3 holdout spans, 400 reps: **1,382,400 worlds.**
- The toll reads the default candidate; the tuned candidate is the best of 10. The judge's 3× cost door, the
  statistical door (one-sided t, 1.645), and R-ECON-1 at size are applied as built.

*Truth classes, from R-ECON-1's ratified text:*
- ECONOMIC: μ ≥ 2c, since "the half that remains must still cover the costs at least twice over".
- UNECONOMIC: μ < c, a strategy that loses money.

*The pipeline as RULED* (cost input fixed, R-ECON-1 at size wired), counts per 1,000 cells:

| Toll multiple | Economic edges killed at the toll | Economic funded (60%-null / uniform) | Uneconomic funded (60%-null / uniform) | Economic lost per uneconomic stopped, vs 1× (60%-null / uniform) |
|---|---|---|---|---|
| none | 0% | 58.2 / 129.2 | 17.8 / 9.6 | — |
| **1× (today)** | 23% | **54.2 / 120.5** | **7.9 / 4.5** | (none→1×: **0.40** / 1.6) |
| 1.5× | 26% | 53.6 / 119.1 | 7.4 / 4.2 | 1.21 / 4.7 |
| 2× | 29% | 52.8 / 117.3 | 6.9 / 3.9 | 1.38 / 5.2 |
| 3× | 38% | 50.2 / 111.6 | 6.1 / 3.4 | 2.2 / 8.0 |
| 4× (R-ECON-1's bar) | 46% | 45.2 / 100.3 | 5.4 / 2.9 | 3.6 / 12.9 |

**How to read it:**
- **Break-even is the knee.** Going from no toll to 1× stops 10 uneconomic passes per 1,000 for 4 real edges
  (0.40 real edges per bad one).
- **Every step above 1× costs more than one real edge per bad one stopped.** It is 1.2–3.6 under a 60%-null
  prior and 4.7–12.9 under a uniform prior.
- **That is the trade 624 rejected.** 624 holds that a missed real edge is the costlier error, so a raise
  above 1× is against the ruled direction.
- **Raising to 4× cuts the false-discovery share only from 12.5% to 10.5%** under the 60%-null prior.
- **Crypto is the worst hit.** At 4×, the toll alone kills 46% of economic Kraken edges, against 13% at 1×.
- **Today's wiring** (class constants, R-ECON-1 not wired) gives the same shape. The ratio is 0.79–2.45 under
  60%-null and 2.4–6.2 under uniform. Only at 1.5× under a heavy null prior does a raise stop more bad edges
  than it loses, and only marginally.

**Where the false passes actually come from: the cost INPUT, not the multiple.** This matches the earlier
cost break-test's 23–26% → 12% finding.
- **Fixing the cost the loop reads** (today → `cost_fixed_no_recon`, both at 1×) cuts uneconomic funded per
  1,000 from 11.6 to 8.1 (60%-null) and from 8.1 to 4.7 (uniform). That is −30% / −42%, at no change in the
  multiple.
- **That fix is CL-17 / CL-06 in this same cluster, and it is engineering.** It needs no ruling.

**A further, measured reason not to raise.** The toll is an edge-versus-cost screen on the dev mean. That is
arm C of `scripts/break_cost_screen_selection.py`, where dividing the hurdle by the survivors inflates FWER
to 0.1865 against α 0.05, and to 0.3380 at a 10% keep rate (G09). A toll refusal is a progress row
(`mark()`), not a pool registration, so a stricter toll is a stronger selection before the trials are
counted.

**Plants:**
- A kill-all toll kills 100% of economic edges: RED, as it must.
- With shuffled truth, discrimination reads 0.0009: RED, so the harness is not reporting structure that is
  not there.
- **In a planted pipeline where the toll is the ONLY cost guard** (no 3× door, no R-ECON-1), raising to 2×
  stops 23% of uneconomic passes: SEEN. So the harness detects a benefit when one exists. In the estate as
  built, the benefit is absorbed by the doors downstream.

### Recommendation
- **Close CL-14 as answered** by 619, 624 and 665. The toll stays at break-even, 1.0.
- **Its real defect, the cost it multiplies, is engineering:** CL-17 / CL-06, and G09 / G20, in this cluster.
- **No figure changes.**

### Wording to ratify
> *"CL-14 is closed. The toll gate stays at break-even (1.0): it only screens out cells that cannot even pay
> their own trading cost. The edge bar is R-ECON-1 at the size we would actually deploy (addenda 619 and
> 665), and the judge's existing cost door already asks for three times cost before that. Raising the toll
> would lose more real edges than the bad ones it stops, which is what addendum 624 ruled against. What is
> wrong with the toll is the cost figure it reads, and fixing that is engineering (CL-17)."*

---

## CL-152: should a new ISUS cost schedule be ratified from the measured fees?

### The plain question
The nightly COST DRIFT line has read three ISUS fee disagreements since 2026-10-08:
*"ibkr/ISUS fee 10.6 vs 18.0; 106.0 vs 135.0; 0.106 vs 5.13"*. The last pair differs by about 48×. The row
asks whether he should ratify a new ISUS schedule from those measurements. CHFZAR's ABSENT is the other half
of the row, and it is CL-198, engineering.

### Is it still owed? No. It is a duplicate of G37, ratified and built three days before CL-152 was logged.
- **Addendum 574, 2026-10-05.** Hussain said *"confirming"* to register ISUS v3, `ISUS_IBKR_MEASURED`:
  5.285 bps per side with a GBP 1.00 floor. That is IBKR's own arithmetic, measured at eight sizes on this
  account.
- **Addendum 677 already classified v2 → v3 as a CORRECTION.** A lookup known on or after 2026-10-09
  resolves v3's figures for v2's range too. The restated row reads `ISUS_IBKR_MEASURED@2c`.
- **CL-152 was logged on 2026-10-08** from the drift line. Its search found no row naming the ISUS drift
  because the fix was filed under its own name, G37 `CP-FEE-FLOOR`.

### Why the drift line still rings (R4 routing, steps 1–5; quotes in `result.json` → `C_cl152`)
**The three "measurements" are not measurements of the rate.** They are the three ISUS rows written
2026-10-01 to `data/health/ibkr_cost_previews.jsonl`, **before** Y08 `CP-PREVIEW-UNITS` was built that same
day.
- **What went wrong in those rows.** Their `commission_bps` divides the commission by the notional
  REQUESTED. The venue actually priced 1/100th of it: ISUS is quoted in pence, so a requested USD 1,000
  bought 0.1222 shares, "10.03 GBP".
- **The three rows:**

  | Requested | Venue priced | Commission band | Recorded bps | True bps |
  |---|---|---|---|---|
  | 1,000 | GBP 10.03 | GBP 1.00 … 1.06 | 10.6 | 997–1,057 |
  | 100 | GBP 1.00 | GBP 1.00 … 1.06 | 106 | 10,000–10,600 |
  | 100,000 | GBP 1,002.20 | GBP 1.00 … 1.06 | 0.106 | 9.98–10.58 |

- **The recorded figure is 1.06% of the truth on all three.** Every one of them sits on the GBP 1.00 floor,
  so they carry **no information about the rate at all**.
- **Y08's own row forbids this read:** *"Until then no `commission_bps` from this script may be read for any
  instrument whose quote currency or unit differs from the request."* `venue_fee_measure.latest_measurements`
  reads them regardless; none of the three rows has Y08's `ordered_amount` field.
- **The registry side is read as of 2026-10-01 with `known_by` = that day**, so it resolves v2, the FLOOR-
  AS-AN-ADD error that G37 corrected (18.0 / 135.0 / 5.13 bps).

**Against what the venue actually priced, the current registry agrees:**
- **The three preview rows.** v3, restated, charges GBP 1.00 at each, **inside the venue's band 3 of 3**.
- **574's ladder points.** Read from `artifacts/ibkr_tier_2026-10-05/isus_ladder_buy.jsonl`, the 6 ladder
  points land inside the band 6 of 6 today. The two floor points are pinned by
  `tests/test_cost_registry_isus_measured.py`.

**What v3 changed, all-in round trip with the 20 bps placeholder spread:**

| Size (GBP) | v2 | v3 |
|---|---|---|
| 500 | 82 | 60 |
| 1,000 | 56 | 40 |
| 2,000 | 43 | 30.6 |
| 10,000 | 32.6 | 30.6 |

### The only thing that is Hussain's
**677's classification of ISUS v2 → v3 as a CORRECTION.**
- **677 took it over the v3 builder's docstring** (*"it was true of its own period"*, R4 (a)) and flagged it
  for his veto.
- **It is the one restatement that ADMITS.** ISUS is cheaper for 2026-09-22 … 10-05 when the lookup is known
  late. That is the same footing on which 574 was put to him before registering.
- **Recommendation: confirm.** The plan did not change. v2 modelled it wrong, and the measurement proves it
  (eight of eight points; v2 missed every one by more than a pound).

### Engineering left in F10 (no ruling; the DRIFT line is a check, so R3: build the gap, never move the check)
1. **The drift reader must honour Y08.**
   - Skip rows that lack `ordered_amount`, or that carry `commission_bps_absent`.
   - Price at the amount the venue priced, compared in the contract currency against the venue's returned
     BAND, as 574's test does, not against a point.
2. **Resolve with `known_by` = the day of the drift check**, so a correction already on the registry is what
   the measurement is compared with.
3. **CL-198**, the bare `CHFZAR` key (only `.CC` is normalised).
4. **A fresh authenticated preview run on current code.** G38 `CP-PREVIEW-PENCE` is the blocker for an LSE
   symbol: the pence/previous-close trap. Until it lands the ISUS drift has no live measurement either way.
   That is an absence, not a disagreement (R4 (b)).

### Wording to ratify
> *"CL-152 is closed as a duplicate. The new ISUS schedule it asks for already exists: you confirmed it on
> 2026-10-05 (G37, addendum 574), and it matches every price IBKR quoted us. The 'drift' is the nightly check
> reading three old test quotes from before a units fix, which were priced in pence and against the old
> schedule. Fixing the check is engineering. I also confirm addendum 677's reading that the old ISUS
> schedule was a modelling mistake (a correction), not a fee change."*

---

## Settled rulings honoured, and limits

**Settled rulings honoured:**
- 619 (R-ECON-1 text, used as the truth class).
- 624 (lean to power; forward as the second filter).
- 665, decisions 1–3 (C, £10,000 a venue, L = 30%; SESOI a label; all-in at deployed size). No figure from
  them is moved.
- 574 (v3, ratified) and 677 (corrections, delegated).
- Y08 (the preview units rule).
- G09 (the edge-vs-cost screen and FWER).
- CL-77 / 492 (the break-even per-shape cost gate).
- No holdout was read; Part A reads recorded dev captures only.

**Limits:**
- The per-row toll cost in Part A is the loop's class constant by symbol suffix. The 300 rows priced from a
  venue block are read at the constant, which is why 231 judged rows sit below 1×.
- Per-trip returns are Gaussian, with no regime and no decay.
- The statistical door is CL-41's t-model, not the eight-door judge; MinTRL and KC4 would lower every funded
  rate, never raise it.
- Selection is best of 10 on dev.
- The 60%-null prior is 481's planted universe (E).
- Every IBKR schedule is interim / UNMEASURED by grade: under R4 (c) a declared gap places no bound on c.
