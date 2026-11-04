# F118 / CL-470 — `scripts/mc_shadow_proposals.py`: the §46.3 REPAIR prediction, recorded before the repair

Session adaptive-apex-oneclick-prod-f7, 2026-11-04. **This file is the prediction**; it lands in a commit strictly
earlier than the builder change. Ruling: R-CL470-1, Hussain, ledger addendum 1013. Reading of §46.3: R-F118-1,
addendum 939.

## What ruling 1013 orders

(i) `FIT_AS_OF`, first pin 2026-10-28, with the fitted matrix and the days stated; (ii) a re-fit is a dated act under
addendum 953; (iii) the real series stays REPORTED and its branch reads at least `max(WINDOWS) + H + 2` days, printing
UNSCORED until then; (iv) the shift world's stay-starving odds are RELATIVE to the fitted row. TOL_ABS, the windows and
the four arms' verdicts are unchanged.

## A measurement ruling 1013 did not have

The ruling reads (i) as `state_history` read as of the pin. **That read no longer returns the fit the ruling quotes**,
because `creation_funnel._tail_rows` caps each ledger at 4 MB, so the reach of an as-of read shrinks as the ledger
grows. Derived from data, `data/loop_state/bg_failures.jsonl` on 2026-11-04 (16.8 MB, the 4 MB tail begins 2026-10-21).
Run through this gate's own `main` with only the series changed:

| The 60 days to 2026-10-28, read by | STARVING row | days S / I / F | verdict |
|---|---|---|---|
| A. the reader today (cap on today's ledger) | 0.750 / 0.125 / 0.125 | 6 / 16 / 38 | RED on (b), marginal_56 by 0.0234 (q025 0.0117) |
| B. no cap, the funnel's true state each day | 0.833 / 0.042 / 0.125 | 22 / 0 / 38 | RED on (b), marginal_56 by 0.0298 (q025 0.0186) |
| C. the ledgers as they stood on the pin, then the cap | 0.909 / 0.045 / 0.045 | 20 / 2 / 38 | **GREEN**, the matrix ruling 1013 quotes |

C is what the gate read on 2026-10-28 and what the ruling measured.

**R-CL470-2, SELF-RESOLVED, PROVISIONAL (sent to amos-assistant by addendum 718's route).** The gate carries C's series
as a literal (`FIT_SERIES_RUNS`) rather than reading it. Break test: a read as of the pin (A) is not a pin at all, since
its verdict moves as the ledger grows, which is the defect CL-470 exists to remove; a cut-then-cap read reproduces C but
makes the gate depend on the live ledger for a figure that is already fixed. The literal needs no entry in the gate-state
manifest, because the worlds read no store. Reverts by re-reading if he prefers.

**A FINDING RETURNED TO HUSSAIN, as ruling 1013 provides.** C's GREEN stands on a capped reading: two STARVING days of
the true series read IDLE on the pin. On the true series (B), marginal_56 beats the shipped markov_7 by more than TOL_ABS
with its paired quantile above zero. Whether that is the funnel's dynamics or the short sample is the first deliberate
re-fit's registered question; nothing here decides it. The cap itself is logged as its own fault.

## The repair, exactly

`FIT_AS_OF`, `FIT_SERIES_RUNS`, `FIT_SERIES`, `REAL_DAYS_NEEDED`, `shifted_stay`; `main` fits from the series, starts from
its last state, reads the real series for `REAL_DAYS_NEEDED` days as a report, and passes `shifted_stay` to the shift world.
`simulate`'s `sticky` default no longer carries 0.6. `score_world`, `bootstrap_skill` and the four arm expressions are
byte-identical. **(iv)'s value, chosen a priori before any run:** the odds of leaving STARVING halve (0.909 to 0.955),
doubling the expected spell, at any fitted row.

## The clauses

1. GREEN just before the first RED: the 2026-10-28 builds. 2. The stressor left the world through a store event, not a
commit: no commit touched the gate, the module or the funnel. 3. The arms are byte-identical; (iv) moves the builder, by
ruling. 4. This gate has no plant list of its own; (iii) and (iv) gain a plant and a twin in
`tests/test_cl470_shadow_gate_pin.py`.

## THE PREDICTION

| reading | now | predicted after |
|---|---|---|
| verdict, seeds 20260916, 20261104, 7 | RED | **GREEN** with a, b, c, d true |
| fitted STARVING row | moves daily | 0.909 / 0.045 / 0.045, on any run day |
| (d) on the deeper shift | measured on a shift OUT | shipped below frozen on the second half |
| real branch | can never score | scores and is REPORTED, the verdict unmoved by it |

Measured with the patched gate in the tree before this commit, on the three seeds: GREEN, a b c d true, second-half Brier
shipped 0.503 / 0.477 / 0.506 against frozen 0.582 / 0.606 / 0.784. So the prediction is measured as well as stated, and
the order of the commits records only that it preceded the repair's landing.
