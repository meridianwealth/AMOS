# R-F174-2 (2026-11-30) — measuring a timing strategy's excess over an exposure-matched holding, at our window lengths

*2026-11-30, session A15, worktree wt-A15. Cluster `F174-SWING-OVERLAY-SIZING`, row CL-695. This is the second note,
routed by amos-assistant: "(b) first. Write the new measuring note on F174 ... with a fresh pre-registration for excess
over the exposure-matched holding. Hold the overlay half (a) and ask both together once the measuring half reads."*

*The first note, `research/R-F174-swing-overlay-sizing.md` (results 0628f5bc, RED), is cited and not repeated. Its
overlay half stands on C2 and C5. Its measuring half, G2, the daily capture spread with a circular-shift null, was
withdrawn on C3 (type I 0.14-0.15 at T 60) and C4 (power 0.24-0.27 at T 750). Its 5.3 points here: in the same
worlds, the excess over the exposure-matched holding separated the planted edge, +7% a year against -1.5% to -2.8%.*

**Four-step: step 1 of 4**

## 1. Step 1 — each option broken alone on our stores

### 1.1 The statistic, and what already exists

The statistic is x_d = r_strategy,d − ē × r_instrument,d, where ē is the strategy's own mean exposure in the window.
The test reads its mean, one-sided: does the strategy beat holding its instrument at its own average exposure?

What exists (`tools/capability_inventory.py --check hac` matches `adaptive_apex/research/screen_core.py`):
- `hac_t_mean`, the Newey-West Bartlett t of a mean.
- Two declared bandwidth rules: the textbook `floor(4 (n/100)^(2/9))` and LLSW's `1.3 sqrt(n)`.
- The module's own principle: it reads a look's p from *"the statistic's own simulated distribution under a null
  fitted to that cell's own dev returns"*, never from an asymptotic critical value.

Nothing in the estate computes an exposure-matched excess. The checks `exposure_matched`, `random_timing` and
`bootstrap_null` match nothing. This note reuses `hac_t_mean` and builds no second HAC.

| Grade | Source | What it says | Depth |
|---|---|---|---|
| A | Lazarus, Lewis, Stock & Watson (2018), "HAR Inference: Recommendations for Practice", JBES 36(4) | *"If Newey-West tests are used, we recommend the truncation parameter rule S = 1.3T^(1/2) and (nonstandard) fixed-b critical values."* and the textbook rule's size distortions *"range from 0.04 to 0.14, with a mean of 0.077"* | quoted as carried in `screen_core.py`'s docstring; re-fetched in step 2 |

### 1.2 The options

| Option | The null |
|---|---|
| E1 | HAC t on x, textbook bandwidth, normal p (one-sided) |
| E2 | HAC t on x, LLSW bandwidth 1.3√T, normal p. The module has no fixed-b critical values |
| E3 | A model-based null: 199 random timers, Markov chains with the strategy's own time in market and mean spell, run on the SAME instrument returns. p = (1 + #null ≥ observed) / 200. The null is gross of cost and the observed figure is net, so E3 is conservative against the strategy |
| E4 | A circular shift of the exposure. Broken by citation: the first note's C3 measured type I 0.14-0.15 at T 60 |

### 1.3 Measured on this tree's live stores (2026-11-30)

`py -3.14 research/measure_f174_2_excess.py --out artifacts/f174_swing_overlay/excess_step1.json`, seed 1742, K 199.
Same inputs and the same exclusion as the first note (S-BG-7900 VOID). S-BG-10696 and S-BG-15164 never held a
position. 11 strategies, 26 to 67 days each.

| Strategy | n | Time in market | Spell (days) | Excess, annualised | E1 p | E2 p | E3 p |
|---|---|---|---|---|---|---|---|
| S-BG-0238 | 56 | 0.52 | 14.5 | +17.2% | 0.427 | 0.406 | 0.500 |
| S-BG-0239 | 56 | 0.95 | 17.7 | -41.1% | 0.742 | 0.753 | 0.780 |
| S-BG-10385 | 45 | 0.24 | 11.0 | +16.0% | 0.420 | 0.390 | 0.350 |
| S-BG-10924 | 48 | 0.42 | 10.0 | -48.4% | 0.663 | 0.682 | 0.725 |
| S-BG-11265 | 47 | 0.68 | 32.0 | +7.2% | 0.452 | 0.449 | 0.360 |
| S-BG-12567 | 48 | 0.98 | 47.0 | -1.3% | 0.834 | 0.896 | 0.665 |
| S-BG-14325 | 45 | 0.47 | 7.0 | +54.1% | 0.075 | 0.097 | 0.070 |
| S-BG-7669 | 66 | 0.53 | 17.5 | +1.2% | 0.441 | 0.424 | 0.315 |
| S-BG-7685 | 67 | 0.10 | 3.5 | +15.9% | 0.121 | 0.098 | **0.010** |
| S-BG-7903 | 26 | 0.54 | 14.0 | +3.9% | 0.430 | 0.441 | 0.290 |
| S-BG-8878 | 53 | 0.47 | 25.0 | -5.6% | 0.563 | 0.565 | 0.660 |

These are derived from data. Below 0.05: E1 0, E2 0, E3 1. Below 0.10: E1 1, E2 2, E3 2. The mean of E1's p minus
E3's p is +0.040.

### 1.4 Each option broken

- **E1, the textbook HAC.**
  - Its size is distorted at small T by LLSW's own measure (mean 0.077 at 5%).
  - On our stores it is the most conservative of the three and finds nothing.
  - Not broken on the stores, but its size at T = 45-67 is unknown. The gate measures it.
- **E2, the LLSW bandwidth with normal p.**
  - LLSW pair the bandwidth with fixed-b critical values. Using normal ones is half of their rule, so its size at
    small T is also unknown.
  - It agrees with E1 to within 0.04 on every strategy.
- **E3, the Markov-timer null.**
  - **It DISAGREES with E1 and E2 on S-BG-7685 (0.010 against 0.121 and 0.098).**
  - That strategy is in the market 10% of the time, in spells of 3.5 days.
  - Two readings separate here:
    - (i) E3 sees a short-hold edge that the HAC variance, dominated by the 90% of days at zero, dilutes;
    - (ii) E3 is LIBERAL because the true no-edge timer is not Markov. A real rule's holds are not geometric: they
      are often near-fixed lengths, set by exit rules.
  - The gate must plant a no-edge timer that is NOT Markov (fixed-length holds) and read E3's type I there. **This is
    the load-bearing break of this step.**
  - E3 also assumes the exposure is independent of returns under the null. That is the null itself, so it is not a
    defect.
- **E4:** broken, by citation.
- **Uncounted trials:**
  - 11 strategies at 0.05 expect 0.55 false hits. One E3 hit is consistent with chance. No single strategy is called
    skilled on this table.
  - A reading across many strategies needs the family control the estate already has, the BHY of
    `batch_control.py` and `look_ledger.py`. That is a step-3 question.
- **Small N:** 26 to 67 days. The power at these lengths is the gate's to measure, and step 3 must not assume it.
