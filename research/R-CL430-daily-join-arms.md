# R-CL430: which dates g4's DAILY join reads, four arms measured side by side

Session adaptive-apex-oneclick-prod-49, 2026-10-28. This is F02 / CL-430,
built on Hussain's "yes" in session. The question is whether to re-open
R-CL409-1, RATIFIED under ledger addendum 935. amos-assistant presents it
together with prod-8a's CL-416 (the same question for the ERC sizer and the
seam repair).

The gate is `scripts/mc_cl430_daily_join.py`. Its pre-registration is in
`artifacts/mc_cl430_daily_join/preregistration.md` (version 1 and amendments
1 to 3, sha1 0aa90641), and its records are the three run files beside it.

## Gap (R3, named before the build)

**Missing:** a measurement of what the ratified reader join COSTS on a held
book whose daily files are far longer than the reader's 1h coverage, set
against the arms that would recover the lost dates.

**What the system does without it:** g4 reads the ratified join. On the live
book that measures 0 or 1 of 5 members leave-one-out (2 member pairs in
total), where the files' own dates measure 24. That is ledger addendum 926's
dated note of 2026-10-28.

The CL-409 note's Limits DECLARED the cost ("a member's history before its
1h file ... stops counting"), and addendum 935's LEFTOVERS repeat it. A
declared gap explains the absence of a measurement and never bounds its
value (R4 (c)), so this measures it.

**What the mechanism does that a check would not require:** it measures
four arms on one set of worlds and separates two errors that a single
number confuses:
- **DATES:** is a return paired with its true trading day?
- **WINDOWS:** asynchronous-close attenuation.

It then tests the per-member arm's one assumption against the cache itself
(M1).

## Sources, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Hayashi & Yoshida (2005), *Bernoulli* 11(2): 359-379, and (2008), *AISM* 60: 367-406 | "the product of any pair of increments ... will make a contribution to the sum only when the respective observation intervals ... are overlapping" (2008, as quoted in R-CL409) | The definition of truth. Own-window truth sums the candidate over the member's interval. |
| A | Little & Rubin, *Statistical Analysis with Missing Data* (Wiley, 3rd ed. 2019), ch. 3, paraphrased and not quoted | complete-case analysis is unbiased when data are missing completely at random, and its cost is efficiency | Why A is honest but thin. Dates held by coverage are missing by calendar, not by value, so A's cost is the sample, not a bias. The gate shows 0 permissive cells for A on every seed. |
| A, **THE OPPOSING SOURCE** | Scholes & Williams (1977), *J. Financial Economics* 5(3): 309-327; Dimson (1979), *JFE* 7(2): 197-226, paraphrased | with nonsynchronous trading, keep ALL the data and correct the estimate with lead and lag terms, rather than discarding observations | Argues against holding dates. It is not adopted, for a reason the measurement gives: their correction is for a STATIONARY lag in a linear slope. A misdated file is a per-PERIOD offset (EURUSD late 2020Q4-2022Q3 only, per CL-410), and g4 reads a lower-tail correlation behind a floor. The arm that keeps everything (B) reads permissive on 94-95% of a late file's cells. |
| B | Burns, Engle & Mezrich (1998), "Correlations and volatilities of asynchronous data", *J. Derivatives*; read through Patrick Burns' Portfolio Probe blog (2011), which sells portfolio software | "The major effect is that correlations appear to be too small." | Shapes, does not decide: why the WINDOWS question exists, and why D was added. |
| E | C refined to exclude US-listed ADRs | — | M1's contradictions concentrate there (below). Worth pre-registering, and not adoptable from this run, which found it after looking. |

## Measurement on our own stores

**Live leg** (read-only, HEAD 29963aa7, the committed reader), leave-one-out
over the 6-member held book. Measured member pairs per member, for A / B / C:

| Member | A | B | C |
|---|---|---|---|
| BH-ISUS-001 | 0 | 4 | 4 |
| S-BG-0238 | 1 | 5 | 4 |
| S-BG-0239 | 1 | 5 | 4 |
| S-BG-11265 | 0 | 4 | 4 |
| S-BG-14325 | 0 | 4 | 4 |
| S-BG-7685 (CHFZAR) | 0 | 2 | 0 |
| **Total** | **2** | **24** | **20** |

D is UNMEASURED by construction: the held book carries no member hourly
P&L.

**M1** ran the committed reader over 948 symbols cached at both 1h and
daily, with 0 errors. Session-venue quarters the reader MEASURED: 11,074.
Of those, 10,813 read ALIGNED, 0 OFFSET and 261 MIXED, so the contradicting
rate is 2.36% against the pre-registered 1%. **M1 fails.** The 60 listed
contradictions concentrate in US-listed ADRs: AHCHY 6, CHEOY 6, ASCCY 5,
CHGCY 5, CLCGY 5, CSUAY 5, ATDRY 4, ATEYY 4, ANPDY 3. Ordinary listings
appear once each (ADBE 2025Q4).

FX for comparison: 2,411 ALIGNED, 834 OFFSET, 152 MIXED and 1,197
UNRELATED. That is why C never extends FX.

## Simulation (pre-registered)

Three registered seeds (20261028, 430, 4300) of 100 worlds each, 9,000-day
files, the reader covering the last 2,190 days. The verdict is **GREEN**:
- I1 and I2 hold;
- the twin and determinism hold;
- P1, P2 and P3 read RED against unplanted twins that read 0.0;
- P4 reads GREEN.

Permissive cells / scored cells, under date truth for A, B and C and candle
truth for D:

| Member | A | B | C | D |
|---|---|---|---|---|
| M-us | 0/179-182 | 0/200 | 0/187 | 0/195-197 |
| M-fx | 0/176-183 | 0/200 | 0/176-183 | 0/194-198 |
| M-au | 0/0-1 | 0/200 | 0/100 | 0/195-198 |
| M-fxlate | 0/178-185 | **120-126/128-132** | 0/178-184 | 0/196-200 |
| M-fxold | 0/179-186 | **99-119/200** | 0/179-186 | 0/197-198 |
| M-unrel | unmeasured | **110-127/113-128** | unmeasured | held |
| M-usold (stress) | 0/177-180 | 104-118/200 | **54-57/182-185** | 0/196-200 |

**Decision, by the pre-registered rule: A.**
- B is inadmissible.
- C is admissible, materially more measured (+1.04 to +1.08 members a world,
  p effectively 0) and passes the live leg (20 ≥ 2), but **fails M1**.
- D is admissible and gains the most (+2.52 to +2.72), but fails leg (c):
  it cannot be built for g4 on the live book.

**WINDOWS, reported:** the daily-file arms' signed error against own-window
truth in the covered quarters is -0.005 to -0.014 on every member they
measure. That is the asynchronous-close attenuation at a 1-hour close
difference, and it is small. At M-au's 14 to 15 hours, A and C measure
almost nothing in the covered quarters: one cell, -0.155.

## Differential

What this adds to CL-409's experiment D: a reader shorter than the series;
a file late only outside coverage; an unrelated file; a session venue late
outside coverage; a synchronous-candle arm; and the live leave-one-out
count as a decision leg. D's world had none of these.

The pre-registration names the shipped arm (A), so no code changes.

## Pre-mortem: "it goes wrong because…"

* **the reader is not the oracle.** CL-410's gate owns that. M1 reads the
  real reader's verdicts.
* **C's session assumption fails before coverage, where nothing can check
  it.** M-usold measures the price: 30% permissive. M1 shows the assumption
  already fails on ADRs inside coverage.
* **D's exactness is by construction.** Stated in the pre-registration
  (amendment 2). D's real risks are its inputs, and this world does not
  plant them.
* **the gate's own design was wrong three times.** Each defect was found on
  unregistered seed 1 and recorded as an amendment before a registered seed
  ran:
  - truth over the full span mixed sampling into alignment;
  - two plants were unfireable behind the tail floor;
  - P1's leak was inert, because the candidate's clock still held every
    leaked date.

## Route (R4)

1. **Own data:** the live leave-one-out and M1, above.
2. **Docstrings:** `g4_clock.DAILY_JOIN_POLICY` and `judge`'s daily-clocked
   path ("every date the reader holds ... dropped and counted").
3. **Provenance and scope:** R-CL409-1 (935), and R-CL-25's floors, applied
   unchanged.
4. **Consumers:** g4 records and gates nothing.
5. **The store:** `bg_failures.jsonl`'s g4 fields.
6. **The ledger:** addenda 926 (the live leg) and 935.
7. **External research:** above.

## Reconciliation

- **CODE:** the ratified reader join holds every uncovered date and pairs
  the covered ones on their true days.
- **VAULT:** CL-430 says that costs most of the evidence on the live book.
- **RESEARCH:** complete-case analysis is honest at the price of
  efficiency, while the opposing literature keeps all the data with a
  correction.

The measurement decides between them.
- **Keeping everything blindly (B) is permissive:** the opposing source's
  correction assumes a stationary lag, and the estate's offsets are
  per-period.
- **Keeping everything on structural grounds (C) is honest in the
  simulation and on ordinary listings.** It fails the cache's own check,
  because US-listed ADRs read MIXED in 2.4% of covered quarters.
- **The candle (D) removes the windows question** but needs hourly P&L that
  g4's held book does not carry.

So the vault's measured cost is real, and the ratified state is the only
arm that passes every pre-registered leg. The pre-registered rule therefore
keeps it.

## Limits

* The decision is A by the rule fixed in advance. C's failure is narrow,
  concentrated in one instrument class, and was found after looking. A C
  that excludes ADRs (graded E above) needs its own pre-registration on
  fresh seeds and a fresh M1 rule before it can be recommended.
* D's admissibility says only that the candle is correctly BUILT. For g4 it
  is not constructible. For the sizer and the seam repair, which read
  prices, `series/fx_candle.py` builds it for FX only. This gate does not
  measure J2's real-data residual (0.922), because the oracle's relabel is
  exact.
* A measures M-au almost never in the covered period: 6 years of a 14-hour
  asynchronous pair falls under R-CL-25's tail floor. That is the WINDOWS
  question, and the reader cannot fix it.
* The world is synthetic and the reader an oracle.

**Agreement:** the three legs agree on the decision and disagree on one
point, recorded rather than smoothed.
- The graded sources say holding missing dates is honest and costs
  efficiency, and the simulation confirms it: A has 0 permissive cells on
  every seed, and B reads permissive on 94-95% of a late file's cells.
- Our own stores agree on the cost (A measures 2 member pairs live, against
  B's 24 and C's 20).
- They disagree on C. The simulation finds C honest on every realistic
  member, but the cache shows its assumption failing on US-listed ADRs at
  2.4% of covered quarters, over the 1% fixed in advance. So the rule keeps
  A.
