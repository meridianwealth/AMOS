# R-CL1652-2 — the weekly tier-change rule for the live no-learning control, and what "expectation" means as a number (F283 / CL-1691, session A2)

The row is CL-1691 (logged 2026-12-24, vault ed8b28f4), the residual of CL-1652. The control it reads
was built at 588d2d9c (ledger addendum 2045): 35% of creation's looks are drawn uniformly at random
and the learner allocates the other 65%. Hussain ruled the split (ledger addendum 2039): *"the learning
group should get 65% and non learning should get 35% and we monitor the prformance on weekly basis and
change tiers based on analysis"*. The heading of that addendum adds *"starting high and working down"*.
The rule for changing tiers, and the number "expectation" stands for, are his. This note is the
four-step research behind the ask. It decides nothing.

## 1. Step 1 — route, what exists, every option broken on our stores (session A2, 2026-12-24)

**Four-step: step 1 of 4**

**Route (R4).** The claim is a GAP, not a defect: `adaptive_apex/health/learning_control.py`
`weekly_report` returns `"verdict": None` with the note *"no verdict: the weekly tier-change rule and
the expectation it tests are not yet ruled"*, and `adaptive_apex/research/hunt_allocation.py`
`CONTROL_SHARE = 0.35` is a constant nothing changes. Step 2 (the docstring) answers it: both are
by design, waiting on this ruling.

**What exists (S3).** `tools/capability_inventory.py --check` on sequential, alpha spending, e-value,
confidence sequence and mSPRT, 2026-12-24. Nothing matches alpha spending or mSPRT. The estate does
hold anytime-valid machinery, but none of it tests two arms' event rates:
- `adaptive_apex/testing/eb_width.py`: the predictable plug-in empirical-Bernstein confidence sequence
  (Waudby-Smith & Ramdas 2024), for a bounded MEAN (per-fill shortfall), one sample.
- `scripts/mc_anytime_valid_gate.py` (addendum 293): it measured on the estate's own gate that a
  fixed-n interval read every cycle loses its nominal coverage. That is the precedent for O1's break
  below.
- The other matches (`s42_instruments`, `change_detector`, `promotion_judge` and the mc_ scripts) use
  "sequential" in other senses; none compares two arms.

What exists and is reused here:
- `learning_control.conditional_p` and `verdict`: the exact conditional binomial per read, and a
  Bonferroni spend of 0.05 over a fixed `HORIZON_READS = 8`.
- `tier_budget`'s seeded switchback (R-F07-2, addendum 764's design), the precedent for a pre-set
  read schedule.

**Measured for this step (derived from data).** Three scripts, read-only on the live tree's
`data/loop_state/bg_progress.jsonl` (2026-12-24, 119.8 MB), by `weekly_report`'s own look rule (a
charged, non-relook family cell; a find is "FINAL PASS"):
- `research/data/R-CL1652-2/m1.py` → `m1.out`. Over the 9 full ISO weeks W43 to W51: **5,560 looks a
  week, 0.222 finds a week (2 finds in 9 weeks, both on 2026-12-20: SNPS.US rsi2_trend, UNP.US
  stoch_rsi), 0.040 finds per 1,000 looks; 8 of 9 weeks had no find.**
- The other 23 finds on record carry no `t` stamp. Their cell keys date them 2026-08-28 to 2026-10-02.
  **So R-CL1652-1's figure (25 finds in 34,157 focus looks, 7.3e-04 a look; about 3.5 learned finds a
  21-day phase in its gate) describes a burst that ended in early October. Today's rate is about a
  fifth of what that gate assumed.** By R4 clause (a), two owners disagree, and the disagreement is the
  finding: R-CL1652-1's power table (section 5) is optimistic for today by about that factor. It is
  corrected here, not there, by a dated note when this note's results land.
- `m2.py` → `m2.out`. Outcome classes of the same looks. A look stops at the first stage it fails:
  the toll gate (cost), an infeasible window, screen absent, the pilot, holdout discipline, then the
  judge. **Looks reaching the judge (any `judged:` outcome): 43 to 620 a week over W43 to W51, about
  50 a week in W48 to W51.** Holdout-discipline reads: 130 to 728 a week. Both are 200 to 2,000 times
  as frequent as finds.
- `m3.py` → `m3.out`, analytic. The number of finds a one-sided sequential test needs at 0.025 a side
  (Wald's approximation, log(1/alpha) over the KL a find carries), and the weeks that takes at
  0.222 finds a week:

| learned share s | rho 1.5 | rho 2 | rho 3 | rho 5 |
|---|---|---|---|---|
| 0.65 (today's 35% control) | 218 finds, 18.9 years | 81, 7.0 years | 37, 3.2 years | 21, 1.9 years |
| 0.80 | 333, 28.9 years | 130, 11.3 years | 63, 5.5 years | 38, 3.3 years |
| 0.95 | 1,205, 104 years | 489, 42 years | 247, 21 years | 153, 13 years |

  rho is the learned arm's find rate over the control's. **On finds alone, no rule of any kind can
  move a tier on evidence inside two years at today's rate, at any rho below 5.** A smaller control
  only makes it slower. This bounds every option below; it is a property of the counts, not of a
  test.

**The options, each broken alone on our stores.** A "tier" is a control share c; Hussain's order is
high to low, from 0.35.

- **O0 — what runs: weekly report, no rule.** The split never moves. Breaks his ruling ("change tiers
  based on analysis").
- **O1 — a weekly read of the cumulative exact p at 0.05, act on the first crossing.** What a reader
  of `weekly_report` would do by eye. Breaks on peeking: 52 reads a year of a fixed-sample test
  raise the false-WORKS rate far above 0.05 (step 4 measures by how much on our counts). It is the
  RED this note must catch.
- **O2 — Bonferroni over a fixed horizon of H weekly reads** (`verdict` with `horizon_reads = H`).
  Valid. At H = 52 each read is at 0.05/52 a side; with s = 0.65, even an all-learned run of finds
  needs 16 of them in a row (0.65^16 < 0.00096). At 0.222 finds a week that is 72 weeks of nothing
  but learned finds. Breaks on power: it would never move a tier.
- **O3 — group-sequential alpha spending by information (Lan-DeMets, O'Brien-Fleming shape),
  information = cumulative finds.** Valid at any read times if the information horizon K is fixed in
  advance. Breaks on K: at rho = 2, K is about 81 finds, seven years. A tier change mid-test changes s,
  which the per-find score handles (each find's null share is its week's s), but K must still be met.
- **O4 — an always-valid mixture likelihood ratio (e-process) on finds, read weekly without limit.**
  Each find multiplies the evidence by its likelihood ratio at that week's s. Valid at every read and
  across tier changes, if s is set before the week's looks (step 2 checks the theorem). Breaks on the
  same counts as O3, and pays some power for having no horizon (step 2).
- **O5 — a faster endpoint: looks reaching the judge (or passing holdout discipline), learned against
  control, under O3 or O4.** About 50 to 600 events a week instead of 0.22. Breaks on validity of the
  SURROGATE: the learner allocates by FINAL PASS yield (`fold_arms`), so a higher judge-reach rate in
  the learned arm need not mean more finds, and at 25 finds on record the link cannot be tested
  (step 2 reads the clinical literature on surrogates).
- **O6 — step down on a calendar, stop only on evidence of HARM.** Start at 0.35, step to 0.20, 0.10,
  0.05 every N weeks unless the learned arm reads HARMS. "Working down" without proof. Breaks his
  "based on analysis", and shrinks the control before it can ever conclude.

**What "expectation" can mean as a number.** Three readings, each broken:
- **E1 — a minimum rate ratio rho_min** (learned finds a look over control finds a look). The natural
  one: the learner is expected to find at least rho_min times as often as chance. Breaks on time: at
  rho_min = 2 and s = 0.65, seven years on finds (table above).
- **E2 — an absolute rate** (finds a week). Breaks: it moves with the markets and the universe, not
  with learning; the control exists to cancel exactly that.
- **E3 — a ratio on the faster endpoint** (judge reach). Reachable in weeks; inherits O5's surrogate
  break.
