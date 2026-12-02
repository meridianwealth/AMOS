# R-CL588-1 — mc_cl490_whole_window's J1: a point bar with no allowance for its noise (F123 / CL-588)

Session A2, worktree wt-A2, 2026-12-02. Four steps, then the recommendation is built PROVISIONAL under Hussain's
rule of 2026-12-01/02 (a ruling never parks a build: only a live, money or compliance act waits).

**Four-step: step 1 of 4**

*(Dated 2026-12-02: the line above was true at step 1. All four steps have run since; see sections 2 to 6.)*

## 1. The question

`scripts/mc_cl490_whole_window.py` `invariants` reads `"J1": x["a2_fpr"] is not None and x["a2_fpr"] <= 0.01`,
on 200 immaterial worlds a seed, every seed (the fixed seeds 5 and 77 and the run day). The row (CL-588) says that
"reads RED or GREEN by the day's fresh seed". The question: what should J1 read, so that the gate's verdict is
about the code and not the draw? This is a §46.3 repair of a pre-registered bar, so it is a ruling, and R3 bars
changing it in the same act as a build.

## 2. Step 1 — each option broken alone on the stores

### Route (R4, in order)

The claim, with its FILE and QUOTE: `scripts/mc_cl490_whole_window.py` `invariants`, `x["a2_fpr"] <= 0.01`.
The row says: "seed 5 a2_fpr 0.015 (J1 False), seed 77 a2_fpr 0.005 (J1 True)".

1. **Our own cached data.** `artifacts/mc_cl490_whole_window_2026-11-03.json` gives seed 5 3 of 200, seed 77 1,
   and 20261103 1. This tree reproduces them: `research/R-CL588-1-data/seed_5.json` has 3,
   `seed_77.json` 1 and `seed_20261103.json` 1. The per-world re-draw is faithful to the gate.
2. **The gate's docstring.** J1 is pre-registered in `research/R-CL490-whole-window-parity.md` §0: "A2's alarm
   rate on IMMATERIAL worlds <= 0.01, every seed".
3. **Provenance and its scope: ANSWERS PART.**
   - The 0.01 is "the F16 gate's 0.01 bar" (R-CL490-1 item iii).
   - The bar's SCOPE was ruled afterwards. R-CL490-2 (addendum 1052) adopted the verdict "with its domain
     declared": the bar holds "for prints no coarser than 5 bp of price".
   - That domain ships as `t0_parity.VERDICT_DOMAIN_MAX_TICK_BP = 5.0`. Its confirmation ran the gate with
     `--max-tick-bp 5` and read 0 alarms in 489 worlds.
   - The gate's DEFAULT run still applies J1 to every world, including the coarse prints the ruling put outside
     the bar.
4. **Consumer.** The nightly promotion and the release gate run it with the day's seed. `max_tick_bp` is None, so
   every world is driven.
5. **The store of what happened.** See the measurement below.
6. **Ledger.** CL-588 was raised to Hussain by amos-assistant at the addendum that logged it (line `RULING
   CL-588`). No ruling is on record; the board says the same.

**R4 clause (a), a contradiction between two owners, IS the finding.** The pre-registration (J1 on every immaterial
world) and the adoption ruling (the bar holds only up to 5 bp) disagree about where the bar applies. The gate
encodes the first, the shipped verdict the second.

**And the row's mechanism is not the measured one.** The gate runs the FIXED seed 5 every time, and seed 5 reads 3
of 200 on every run. So the gate is RED on EVERY run, not "by the day's fresh seed". All three of seed 5's alarms
are on prints of 9.46, 50.96 and 88.05 bp, outside the ruled domain. The row's binomial arithmetic (about 0.32 at a
true 1%) is right for a fresh seed. It is not why the gate is red.

### Measurement — measured on this tree, derived from data

Script: `research/measure_rcl588_1_options.py`, at 8c03cd6b. For each seed it re-draws the gate's worlds in the
gate's own order and drives the SHIPPED `run_parity` under `every_recorded` on every immaterial world. It records
each world's print tick in bp (`tick_bp`) and whether it alarmed. There were 17 seeds:
- the two fixed seeds;
- 20261103, the original fresh seed;
- 20261109, the day the row was logged;
- every date from 20261120 to 20261202.

Data is in `research/R-CL588-1-data/`. Scores come from `research/score_rcl588_1_options.py`.

| | worlds | false alarms | rate | 95% upper limit |
|---|---|---|---|---|
| in the ruled domain (tick <= 5 bp) | 2,802 | 2 (ticks 0.8 and 4.95 bp) | 0.0007 | 0.0022 |
| outside it (tick > 5 bp) | 598 | 13 | 0.0217 | — |

The bar's failures sit almost entirely where R-CL490-2 says the bar does not hold. That is the same split prod-c5
found on 2026-11-03, now measured on 17 seeds.

### The options, each broken alone

These are J1's options, each scored on the same 17 seeds. P(RED) is per seed, exact binomial, at the measured n
(200 all worlds, about 165 in-domain, about 495 pooled in-domain over one run's three seeds).

| option | what J1 reads | seeds RED of 17 | P(RED) at true 0.002 / 0.01 / 0.02 | how it breaks |
|---|---|---|---|---|
| O0 (today) | point rate <= 0.01, every world | 1 (seed 5, FIXED, so every run) | 0.008 / 0.32 / 0.77 | RED on every run, from out-of-domain worlds the adoption ruling excluded; a true rate at the bar flips a fresh seed one time in three |
| U | 95% Clopper-Pearson UPPER limit <= 0.01, every world | 17 | 1.0 / 1.0 / 1.0 | unmeetable at n=200: zero alarms in 200 gives an upper limit of 0.0149. It is CL-467's exact-zero defect again |
| L | RED only when an exact one-sided test rejects "rate <= 0.01" at 5% | 0 | 0.000 / 0.016 / 0.21 | passes a doubled rate (0.02) four times in five; it cannot fail a mechanism whose false alarms double |
| D | R-CL490-2's domain applied to J1: point rate <= 0.01 on in-domain worlds, every seed; out-of-domain rate reported | 0 | 0.044 / 0.49 / 0.84 | the noise is unchanged in kind. A true in-domain rate near the bar still flips. At the measured 0.0007, a seed reads RED about 0.6% of the time and a three-seed run about 2% |
| DU | D, with the 95% upper limit pooled over the run's seeds <= 0.01 | 0 | 0.26 / 0.96 / 1.0 | strict. It reads RED on about 26% of runs at a true 0.002, five times under the bar, and about 5% at the measured 0.0007. It changes "every seed" to "pooled", which is a second edit to the pre-registration |

Every option leaves J2, J3, J4, J5 and the plants as they are.

**Not an option: drop the fixed seed 5.** That fits the check to the build, because it removes the draw that fails.
It is the same move R3 forbids.

## 3. Step 2 — graded sources, full text, at each break

The sources were fetched on 2026-12-02 by a research leg. Gandy and Morris were also read in full in earlier
notes: `research/R-CL136-shuffle-plant-bar.md` and `research/R-CL888-sim-leg-scope.md` (PMC6492164).

| grade | source, and what was read | quote | the option it breaks or bears on |
|---|---|---|---|
| A | Gandy (2009), *JASA* 104(488), arXiv math/0612488, §1 and the abstract, full text of both | *"Two individuals using the same statistical method on the same data should arrive at the same conclusion."* / *"Monte Carlo tests do not satisfy this law."*; resampling risk is *"the probability that p^ and the true p are on different sides of the threshold α"* and, for the naive estimator, *"can be substantial"*; *"Previously suggested sequential or non-sequential algorithms, using a bounded sample size, do not have this property."* | **O0 and D**: a point reading against a bar, at a fixed n, cannot bound its own flip rate near the bar, which is the row's complaint. Gandy's remedy is sequential and unbounded in n, and it is not finite when the true value sits ON the bar. So no fixed-n option, L, D or DU, removes the flip. Each only moves it away from a chosen true rate |
| A | Morris, White & Crowther (2019), *Stat. Med.* 38(11), full text, PMC6492164 | Table 1: *"Choose a value of n_sim that achieves acceptable Monte Carlo SE for key performance measures."* §5.3: *"the central issue is Monte Carlo error: key performance measures need to be estimated to an acceptable degree of precision."* §4.1: *"set the seed at the beginning, once and only once"* | **U**: the remedy for a bar the run cannot resolve is more simulations, not a bound the run can never meet. At n=200 U is unmeetable (Step 1). **All**: the fixed seed is a reproducibility device, not a validity one. Seed 5's RED is reproducible, which is exactly why it is RED every run |
| A | Thulin (2013), arXiv 1303.1288, full text (ar5iv). Argues the other way | *"exact intervals have often been deemed to be too conservative"*; *"when shorter intervals are desired, the increase in required sample size can be substantial"*; and for exactness, minimum coverage *"asserts that overcoverage is a less serious problem than undercoverage."* | **U and DU**: an exact (Clopper-Pearson) limit errs toward reading RED. For a gate that is the safe side, but it buys that safety in false REDs: DU reads RED about 26% of the time at a true rate five times under the bar (Step 1) |
| A | Hanley & Lippman-Hand (1983), *JAMA* 249(13). SECONDARY, via a later JAMA letter summarising it; the original was not reachable. NOT USED for a figure | *"if 0 events are observed in N trials, the upper limit of the 95% confidence interval (CI) for the frequency of events is approximately 3/N."* | **U**: 0 in 200 bounds the rate at about 1.5%, above the 1% bar. Our own exact arithmetic says the same (0.0149) |
| A | Brown, Cai & DasGupta (2001), *Stat. Sci.* 16(2), ABSTRACT ONLY, NOT USED | (abstract) *"we recommend the Wilson interval or the equal-tailed Jeffreys prior interval for small n"* | would shape the interval if U or DU were chosen; it is not quoted from full text, so nothing rests on it |
| A | Koehler, Brown & Haneuse (2009), *Am. Stat.* 63(2), ABSTRACT ONLY, NOT USED | (abstract) *"in many settings, Monte Carlo error may be more substantial than traditionally thought."* | context only |
| A | Clopper & Pearson (1934), *Biometrika* 26(4). Paywalled, title only, NOT USED | — | the limits are computed, not quoted |

**What the sources settle, and what they do not.**
- They settle that a fixed-n point bar has an irreducible flip rate near its bar (Gandy). They settle that the
  honest remedy for an unresolvable bar is a larger n (Morris).
- They say nothing about WHERE this bar applies. That is the domain question Step 1 found, and the adoption ruling
  R-CL490-2 (addendum 1052) answers it for the shipped verdict.
- None argues for a fixed seed as a validity device. The research leg searched for one and found none. It recorded
  that absence, not a quote.

## 4. Step 3 — refine, and the recommendation

**The refinement of D (D').**
- J1 reads its 0.01 point bar on the immaterial worlds INSIDE R-CL490-2's domain, on every seed, as now. "Inside"
  means a print tick at or under `t0_parity.VERDICT_DOMAIN_MAX_TICK_BP`. That value is IMPORTED, never copied, so
  the gate and the shipped verdict cannot drift apart.
- J1 is False when a seed has no in-domain immaterial world, because nothing was measured.
- The out-of-domain rate is RECORDED and printed beside J1, but it decides nothing. The adoption ruling already says
  the bar does not hold there, and 13 of 598 says the same.
- Each seed's 95% upper limit is printed beside its point rate. This is Morris's "report the Monte Carlo error",
  and it decides nothing.
- J2 to J5, the plants, the seeds and the 0.01 bar are unchanged.

**No new number.** The domain is the ruled 5 bp (addendum 1052), read from the shipped constant. The 0.01 is the
pre-registered bar (R-CL490-1 item iii).

**RECOMMENDATION: D'.** It is the only option that makes the gate test what was adopted. The shipped verdict's
false-alarm promise is "<= 0.01 for prints no coarser than 5 bp" (1052), and D' tests exactly that promise.
- **Why not O0:** it tests a promise nobody made, so it is RED every run on seed 5's coarse prints.
- **Why not U:** it cannot pass at n=200.
- **Why not L:** it passes a doubled rate four times in five.
- **Why not DU:** it adds a second change to the pre-registration (pooling) and reads RED about 5% of the time at
  the measured in-domain rate.
- **What D' does NOT fix (Gandy):** a true in-domain rate at the bar would still flip by draw. At the measured
  0.0007 the flip chance is about 2% of runs. That is stated as a limit, not hidden, and the printed upper limit
  shows when a RED is the draw.

### Break-test (the seven items, on D')

| item | result |
|---|---|
| reused holdout | none. D' is confirmed in Step 4 on FRESH seeds never run (2026120301, 2026120302, 2026120303), under a rule written first |
| hindsight labels | the domain is not chosen from the failures. It was ruled on 2026-11-03 (1052) from the live estate's coarsest print (1.88 bp, at 2.7x), before this row existed. Step 1 shows the failures fall outside it; it does not choose it |
| small N per cell | about 165 in-domain worlds a seed. Zero alarms bounds a seed at about 1.8% one-sided, which a single seed cannot resolve against 0.01. That is why the bar stays a point bar, read on every seed, and why the limit is printed and not gated |
| uncounted trials | five options, 17 seeds, all recorded in Step 1, data committed |
| cost differences | none: no cost or money figure |
| a settled ruling it re-opens | none re-opened. It APPLIES 1052's domain to the gate. R-CL490-1's bar is kept. It is still a §46.3 repair of a pre-registered invariant, so it is built PROVISIONAL and goes to Hussain |
| an existing module it duplicates | none. The domain is `t0_parity.VERDICT_DOMAIN_MAX_TICK_BP` and the tick is the gate's own `tick_bp`, both reused |

X24's claim-typed lens (`tools/breaktest_register.py`) is NOT PERFORMED here, because it is advisory while
PROVISIONAL (R-CL881-1). The seven items above are the ruled ones.

## 5. Step 4 — pre-registration (written before the gate exists)

**Simulation leg:** scripts/mc_cl588_1_j1_domain.py

**The gate.** It re-draws `scripts/mc_cl490_whole_window.py`'s immaterial worlds per seed through the SHIPPED
`run_parity`, using `research/measure_rcl588_1_options.py`'s `immaterial_rows`, which is imported and not copied.
It reads J1 under D' and under today's O0.

**Seeds.** Fresh seeds, never run before: 2026120301, 2026120302 and 2026120303. Fixed seed 5 is added as the
known-RED twin. The seeds run in parallel processes.

**Criteria, fixed now:**
- **C1 (D' holds):** J1 under D' holds on each of the three fresh seeds.
- **C2 (the domain does the work), on seed 5:**
  - The plant DOMAIN-BLIND (O0, J1 on every world) reads RED.
  - The twin (D' on the same rows) reads GREEN.
- **C3 (D' still fails a real rise), plant INFLATE:** on each fresh seed's in-domain immaterial worlds, an alarm is
  ADDED to each world with probability 0.03, from `random.Random(seed)`. D' must read RED on at least 2 of the 3
  seeds.
  - Basis, derived from data: at about 165 worlds a seed, the per-seed chance of more than 1.65 alarms at a true
    0.03 plus the measured 0.0007 is about 0.96, so 2 of 3 holds with probability about 0.995.
- **C4 (no copy):** the gate's domain bar IS `t0_parity.VERDICT_DOMAIN_MAX_TICK_BP`, checked by identity at run
  time.
- **C5 (determinism):** two draws of a seed's rows on a short world count are equal.

**GREEN iff C1 to C5 all hold.** If C1 fails on any fresh seed, D' is withdrawn, the finding goes up without a
recommendation, and nothing is built. The gate writes its record through `gate_report.write_record` to
`artifacts/mc_cl588_1_j1_domain.json`.

**Predictions (before the run):**
- C1: 0 or 1 in-domain alarm a seed.
- Seed 5 under O0: 3 of 200, RED.
- Seed 5 under D': 0 of 171.
- C3: RED on 3 of 3.

## 6. Step 4 — results (pre-registration b3229e6f, gate d481319c committed alone)

The gate is `py -3.14 scripts/mc_cl588_1_j1_domain.py`, run once at d481319c. Its record is
`artifacts/mc_cl588_1_j1_domain.json` and its print is `research/R-CL588-1-data/gate_run.txt`.
**Verdict GREEN: C1, C2, C3, C4 and C5 all hold.**

| seed | D' in-domain | O0 whole world | out of domain | INFLATE under D' |
|---|---|---|---|---|
| 5 (fixed twin) | 0 of 171, holds | 3 of 200 = 0.015, RED | 3 of 29 | 8 of 171, RED |
| 2026120301 (fresh) | 0 of 172, holds | 0 of 200 | 0 of 28 | 5 of 172, RED |
| 2026120302 (fresh) | 0 of 148, holds | 2 of 200 = 0.010, holds at the edge | 2 of 52 | 4 of 148, RED |
| 2026120303 (fresh) | 0 of 169, holds | 0 of 200 | 0 of 31 | 4 of 169, RED |

**Predictions against the run.** All were met:
- C1 predicted 0 or 1 in-domain alarm a seed; the run gave 0, 0 and 0.
- Seed 5 under O0 was predicted at 3 of 200, RED; it read 3 of 200, RED.
- Seed 5 under D' was predicted at 0 of 171; it read 0 of 171.
- C3 was predicted RED on 3 of 3; it read RED on 3 of 3.

Fresh seed 2026120302 reads exactly 0.010 under O0, so it holds only at the bar's edge, on two out-of-domain worlds.
That is the flip the row describes, on a fresh seed. Under D' it reads 0 of 148.

**Agreement:** the three legs agree. The code shows the alarms are where the ruling says the bar does not hold. The
vault and ledger (1052) declare the bar's domain. The research (Gandy) says no fixed-n reading removes the flip, and
D' does not claim to: it moves the reading onto the population the promise covers, where the measured rate (2 of
2,802 over 17 seeds, now 0 of 489 more) sits about 14 times under the bar. **Disagreement:** CL-588's own text
blames the fresh seed. The measurement shows the FIXED seed 5 keeps the gate RED on every run. That correction goes
up with the provisional.

**Recommendation stands: D', built PROVISIONAL** under the standing rule. A ruling never parks a build, and this is
not a live, money or compliance act. Hussain confirms or reverts it through amos-assistant.
