# R-CL435: g4 holds a member quarter the identity reader contradicts

Session adaptive-apex-oneclick-prod-49, 2026-10-28. F02 / CL-435, built on
Hussain's "yes" to "prod-49 builds CL-435 under F02?" (relayed by
amos-assistant). The build is in `adaptive_apex/research/g4_clock.py`
(`identity_holds`, `clock_one`'s `identity`, `member_clocks`), and the tests
are `tests/test_cl435_g4_identity.py`.

## Gap (R3, named before the build)

**Missing:** `member_clocks` reads only `series_clock.reading_for`. That is
a CLOCK reader, and it decides by correlation, so it calls a quarter
pairable wherever the daily file co-moves with the 1h file, even when the
daily file is another instrument there. The row measured 17 quarters on 10
symbols that read ALIGNED or OFFSET on the clock and CONTRADICTED on
`sibling_identity` (prod-c5, 2026-10-28).

**What the system does without it:** g4 pairs that member's returns in
those quarters as the member. g4 records and gates nothing (R-CL409-1), so
the harm is a wrong diversification reading, permissive wherever the
impostor correlates less with the candidate.

**What the mechanism does that a check would not require:**
- It also holds the first date after each contradicted run, because that
  date's return starts from the other instrument's close. The gap rule only
  protects the intraday windows, not the daily join.
- It names each held quarter on the member's record.
- A candidate is NOT read by it. Its series is the one it was judged on,
  seam repair included, and station 1 already records its identity.

## Sources, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Schwenkler, Shah & Yang, as graded in `research/R-CL415-sibling-identity.md` | identity is a LEVEL question; a correlation reads a different instrument as related wherever the two co-move | why the identity reading, not the clock's correlation, decides whether a quarter is this instrument |
| A, **THE OPPOSING SOURCE** | Little & Rubin, *Statistical Analysis with Missing Data* (3rd ed. 2019), ch. 3, paraphrased | complete-case analysis costs efficiency, and is unbiased only when the dropped data are missing at random | argues against dropping dates. It is not adopted: these dates are not missing at random, they are another instrument, so pairing them is a bias, not a recovered sample. The cost is measured below and is zero on the live book |

## Measurement on our own stores

These were run through the real readers on the cache on 2026-10-28, with
`clock_one` without and with identity:

| Symbol | Quarters clock-pairable and identity-contradicted | Dates paired before | after | held as another instrument |
|---|---|---|---|---|
| COHR.US | 2021Q2, 2021Q4, 2022Q1 | 1253 | 1063 | 190 |
| UNI-USD.CC | 2024Q3, 2024Q4, 2025Q1 | 274 | 0 (unmeasured, named) | 274 |
| CYBER-USD.CC | 2024Q2, 2024Q3, 2025Q1, 2026Q2 | 364 | 0 (unmeasured, named) | 364 |

These are 10 of the row's 17 quarters, on its three named symbols.

**Live leg:** the held book today has 6 members (AMD.US twice, SPY.US,
CHFZAR.FOREX, CHRW.US and MCK.US). None has a CONTRADICTED quarter, so 0
members and 0 dates are newly held, as the row predicted. MXNZAR.FOREX is
no longer a member.

The counts include the first date after each contradicted run (COHR.US's
one extra; on the other two every date was already held).

## Simulation

Planted readers in the tests, each set against its unplanted twin:
- the three real shapes: a scattered set of quarters, one run covering
  every paired date, and four quarters;
- a reading with no CONTRADICTED quarter, and identity None, each of which
  pairs every date.

The plants were break-tested: with `identity_holds` disabled, 5 of the 8
tests fail. The 3 that pass are the failure-mode tests (the reader raises,
the reader cannot load, there is no reading).

No Monte Carlo was run, because the rule has no parameter to choose. The
identity verdict and its thresholds are CL-415's, measured in its own gate,
`scripts/mc_cl415_sibling_identity.py`, and are used unchanged here.

## Limits

- The identity reader reads the RAW daily file that `adjusted_source`
  resolves, so a member whose returns come from a seam-repaired series
  (CL-308, MXNZAR.FOREX) could be held in quarters the repair fixed. Today
  no such member is in the book.
- A member with no 1h file has no identity reading and is held by nothing
  new. The clock reader already holds every date it cannot place.

**Agreement:**
- The graded source and the measurement agree that a correlation-based
  clock lets an impostor quarter through: 10 quarters on 3 symbols.
- The live leg and the row agree that today's book is untouched.
- The opposing source's efficiency cost is real in general and measures
  zero on the live book.
