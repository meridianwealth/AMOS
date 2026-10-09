# Break-test of the SIGN-AWARE FLIP (2026-10-09)

RESEARCH ONLY. No existing file edited; no vault, ledger or git write; no daemon; no vendor fetch; at most 14 workers.

**New files.** `scripts/mc_sign_aware_flip.py`, plus `artifacts/sign_aware_flip_2026-10-09/`:
- `preregistration.md` and `prereg_sha1.txt` (e7b42e69…), written and hashed BEFORE any sweep or held-out world ran;
- `probe.json` and `probe2.json` (power tuning only);
- `mc_rows*.json`, `real_rows*.json`, `analysis*.json`, `run1_*.log`, `run2.log`.

**Determinism.** MC rows eb5cb1ea, real rows cc38bc18 and analysis 131525eb are byte-identical at 14 and at 8
workers. Seed 20261009; the held-out worlds use 20261009 + 5,000,000.

## 0. What was tested

| Variant | What a cell that passes at the decision price but fails one 15m step later does |
|---|---|
| **F** (plain flip; the pre-registered winner) | waits on finer data |
| **S** (sign-aware; found post hoc) | reversion-signed shapes are refused; trend/breakout shapes wait |
| **B** (fix, shape-free; pre-registered) | refused iff the gross loss L ≤ (position changes) × measured spread / 2, the most the bounce can explain; otherwise waits |
| **BS** (fix; pre-registered) | refused iff reversion-signed AND L ≤ that bound |

**Reproduction first.** On the derivation's own rows, S scored 152.0 and F 154.75: 26 refused, 3 of them true edges.
Reproduced exactly.

**Verdict rule, fixed beforehand.** S holds iff ALL four:
1. it costs no more than F on the held-out worlds;
2. it costs no more than F on fresh seeds of the original worlds;
3. it wins at least 8 of the 12 weight pairs;
4. at most 10% of its refusals are wrong.

A fix holds on the same four. Otherwise F stands.

## 1. Result: S FAILS. Both fixes FAIL. The plain flip stands.

Primary weights, λ = 1 (wrong refusals / refusals in brackets):

| | F | S | B | BS |
|---|---|---|---|---|
| Held-out worlds (1,040 cells) | **43.75** | 90.0 (56/95) | 121.5 (84/109) | 74.5 (37/62) |
| Fresh seeds, original worlds (1,502 cells) | **100.75** | 107.0 (10/25) | 133.0 (36/52) | 107.0 (10/25) |
| Weight pairs won vs F (held-out, of 12) | — | 1 | 0 | 1 |
| Wrong-refusal share | 0 | **59%** | 77% | 60% |

S fails all four conditions.
- **The post-hoc gain was a seed artefact.** On fresh seeds of the SAME `E_true_daily_reversion` world, 9 of 24 flips
  were real edges, against 3 of 26 in the derivation.
- **It loses badly where reversion is real and fast**, in the held-out worlds:

  | Held-out world | Flips | Real edges among them | F cost | S cost |
  |---|---|---|---|---|
  | `HR_fast_rev_15` | 22 | 13 | 2.25 | 13 |
  | `HR_fast_rev_30` | 29 | 24 | 3.25 | 26 |
  | `HR_fast_rev_60` | 21 | 12 | 2.25 | 12 |
  | `HR_fast_rev_120` | 17 | 6 | 5.75 | 9 |
  | `HR_2day_rev_lo` | 1 | 1 | — | — (refused wrongly) |

- **It wins only** on `HR_slow_fx_wide` (5 bounce flips, none real: 0 against 1.25) and in one weight corner
  (w_nd = 1, w_me = 0.3).
- **The irreversibility weighting makes it worse.** A refusal has no route back: CL-54's routes are for shortfalls,
  and sub-ruling 4 closes the bar-size route. At w_wr = 2, S costs 146 against F's 43.75; at 3, 202.

**Misclassification.** If the momentum cells carry a reversion label, S costs:
- 137 against 90 on the held-out worlds;
- 228 against 107 on the fresh seeds.

The 47 mixed-world trend flips are all real, and so are the 40 top-gainer flips.
- A wrong `KU_HYPS` label turns a fast momentum edge into an irreversible refusal.
- `martingale_dca`'s provisional label is exactly that exposure. On the real census, 2 of its 6 flips (JPYCAD and
  SEKCHF at 15m) lose about 37–41 at L/SE ≈ 3, far beyond any bounce bound.
- A label wrong in the other direction (reversion labelled momentum) costs nothing: it collapses to F.

**Why the bounce-bound fix fails.** L ≤ changes × s/2 is too generous a test. Noise of ±1.96·SE dominates it at
these sample sizes. Shape-free, it refuses real momentum flips: 47 of 47 in the mixed world, 8 of the top-gainer
flips, and 7 in HL_40. Restricting it to reversion shapes (BS) only cuts the fast-reversion wrong refusals from 56
to 37.

**Delay truth.** At λ = 15, a bot as slow as the cache step, F is the worst:

| | F | S | B |
|---|---|---|---|
| Held-out cost | 50.5 | 36.75 | 33.25 |

Its 134 waits are needless, because finer data cannot help a slow bot. This is the latency condition already in the
derivation's proposal, not a case for S. At λ = 5, F still wins (37.25 against S 62.25).

## 2. Real census: 89 flips, all reproduced from today's cache

Of the 89 flips, 70 are reversion-signed.

**What S would do:** refuse 70 and send 19, against F sending all 89.

**Is a reversion flip bounce or noise?** Spread is Roll's estimate on the 730-day 15m series; the loop's resolved
cost is the upper-bound alternative.

| Interval | Reversion flips | Bounce-sized (Roll) | Noise-compatible (abs L < 1.96 SE) | Excess | Flip in BOTH 365-day halves |
|---|---|---|---|---|---|
| 15m | 42 | 35 | 5 | 2 | 14 |
| 1h | 9 | 1 | 2 | 3 | 0 |
| 4h | 6 | 2 | 3 | 1 | 0 |
| 8h | 6 | 2 | 2 | 1 | 0 |
| 1d | 7 | 0 | 6 | 1 | 0 |

**At 15m, the bounce reading holds in the main.**
- 35 of 42 flips are bounce-sized by Roll, but only 14 of 42 against the loop's own cost.
- The two spread sources disagree by a median of about 2.5× (Roll 10 bp against cost 4 bp). Only a MEASURED spread
  decides which is right (ratified proposal 1).
- Even then, only 14 of 42 flip in both halves.

**At 1h and above, it does not hold.**
- 5 of 28 reversion flips are bounce-sized, and 13 are noise-compatible.
- **None of the 28 recurs in both halves.**
- A 1d flip with a 15-minute delay cannot be bounce on a liquid name: the loss is window noise. This is the same
  disagreement already on record for the passes (MCK 0.89 against −0.08, and so on).
- Refusing these would kill cells on noise, permanently.

**Excess, not bounce, under Roll (8 cells):**
- AMD martingale_dca 4h;
- GEV rsi 1d;
- JPYCAD martingale_dca 15m;
- NOKSEK stretch 1h;
- NZDSEK stretch 1h and divergence 1h;
- QQQ rsi 8h;
- SEKCHF martingale_dca 15m.

**One measured anchor.** IBKR's realtime median spread for CHFZAR is 1.38 bp (`data/health/ibkr_quote_spreads.jsonl`).
The registry's Corwin-Schultz figure is 20.37 bp. That is the R4(c) pattern again: a guessed spread is not a bound
on the bounce.

**Momentum flips (19):**
- L/SE is below 2 in 17 of them, so they are mostly noise as well.
- F sends them for data; so does S.

## 3. Settled rulings and duplication

- **Addendum 665's KEY note:** *"A cell failing that … is WAITING ON FINER DATA and never passes on bars."*
  - F is that text.
  - S would amend it, turning WAITING into REFUSED for a class of cells. That is Hussain's act, and the evidence
    above argues against making it.
- **CL-39 sub-rulings 3 and 4:** a refused cell has no route back. Sub-ruling 3's fifth route covers DEFECTS, and
  sub-ruling 4 closes bar size except beyond the five hunted intervals. A WAITING cell is self-correcting once its
  data arrives.
- **Proposal 1 (ratified)** already requires a measured spread for any passing or near-passing instrument, so a
  bounce test costs no new data. But it failed here as a refusal gate (B, BS).
- **Duplication.** The flip reads the judge's own first-tradable-price verdict. CL-39's break-test moved U4 to the
  judge's delay-fill fix, and no second retention measurement is added. S and F both comply.

## 4. Honest limits

- The worlds are synthetic.
- The proxy judge is t > 1.96.
- A waiting cell is "correct by assumption", which flatters F. But F's advantage over S comes from wrong REFUSALS,
  not from that assumption.
- `HR_slow_fx_wide` has no power at 1h at any amplitude: it was recorded, not tuned further.
- The first power probe read bimodal rates; the second grid is in the script.
- The census figures are on a 730-day window, not each cell's judged window.
- The cache-digest field "now" covers only the 89 flip symbols, so it is not comparable with the census's
  224-symbol digest. All 89 flips reproduced.

## 5. Ratifiable rule (plain words)

> *"Keep the plain flip. A strategy that passes at the decision price but fails at the first price we could really
> have traded is never passed on bars and never refused for it: it WAITS on finer data, whatever its shape, if we
> can execute faster than 15 minutes; otherwise it is judged at our measured delay. Its shape's bias direction is
> recorded beside it but decides nothing. The sign-aware refusal is rejected: on fresh worlds it refused real
> reversion edges six times in ten, and nothing gives a refused cell a route back."*
