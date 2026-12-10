# Pre-registered presence statistics and recut criteria (stage 6)

**Written 2026-09-02, BEFORE any presence record is computed.** Changing any
criterion after a record exists is a phase re-ruling, KC4-countable
(R-CL-17). Per P-R35, nothing below reads or ranks by a performance metric.

## Tier-1 recut — the daemon's screen-station outcomes (zero new trials)

Source: `data/loop_state/bg_progress.jsonl` (every row an already-KC4-counted
act; recutting adds zero trials, R-CL-20's counting logic). The outcome
vocabulary was surveyed to write these criteria — that survey read outcome
LABELS only, no measurements; it is declared here rather than hidden.

- **Attempt** (the presence question was asked): a cell whose outcome is
  `screen: absent`, `judged: *`, or `pilot: *`. The screen station asks "is
  edge concentration of family F present in instrument i"; judged/pilot rows
  imply the screen answered yes earlier in that cell's life.
- **Hit**: any attempt whose outcome is NOT `screen: absent`. Presence at the
  screen, regardless of later judgement — a judged-FAILED cell is a presence
  HIT whose profitability failed the judge, and conflating the two is the
  exact laundering P-R35 bans (Wiecki: presence ≠ profitability).
- **Excluded** (no presence question asked): `toll gate: *` (a cost refusal),
  `infeasible window ex ante`, `no data`, `gate: *` (data-gate refusal),
  `seeded: legacy cell credited*` (a credit marker). Excluding them from the
  denominator is conservative: they can never manufacture presence.
- **Aggregation**: per (family, instrument), summing across intervals — a
  bar-size change is a new hypothesis for TRIALS (route 3), but presence is a
  family-level question and the interval rides in the note.
- **Snapshot**: sha256 of the source file at recut time, on every record.

## Tier-1a — the 136 legacy calibration measurements

To be attempted AFTER the daemon recut, by field inventory of
`data/backtests/*/post_test.jsonl`. Pre-registered posture: if those rows
carry ONLY performance quantities (DSR, PBO, returns), they are
**unrecuttable without violating P-R35** — presence derived from a
performance number is presence-by-performance. In that case the finding is
recorded and tier-1a stays empty; it is NOT forced.

## Tier-2 — documented presence (published effects)

Source: `research/known_knowns.py` INVENTORY (no fourth copy of citations),
mapped by the same effect-to-class table the cold-start seed uses
(`prospecting/cold_start.py`, addendum 166 basis). One documented record per
(effect, asset class): n_hits = n_attempts = 1, tier `documented`,
`source_citation` = the inventory's own citation, instrument = the class
marker `class:<asset_class>` (documented presence is class-level; the note
says so). Grade-B breakout carries its grade in the note — B shapes, never
decides.

## Fresh screens (tier 3) — NOT authorised by this file

Tier-3 statistics (trend: sign predictability at the family horizon;
mean-reversion: variance ratio below one; thresholds) will be pre-registered
in a SEPARATE dated section here before the first fresh attempt, which is
gated on the evidence-density floor (spec node added 2026-09-02) and spends
one KC4 trial per attempt.

## Tier-3 fresh-screen statistics — pre-registered 2026-09-02, SECOND dated section

Written before any fresh attempt (none has run; the executor refuses to run
until P-R33's bucket admission is ratified — see fresh_screen.py). Grade E
throughout; changing a value after a fresh attempt exists is a phase
re-ruling.

- **Trend-shaped families** (trend, breakout, ma_crossover and kin): sign
  predictability — the fraction of bars where sign(trailing 12-bar log
  return, skipping the most recent) equals sign(next-bar log return),
  in-sample only. Presence HIT at >= 0.55 over >= 200 observations
  (a priori; 0.55 sits ~1.4 binomial sigma above chance at n=200).
- **Mean-reversion-shaped families** (short_term_reversal, log_corridor,
  bollinger_squeeze and kin): variance ratio VR(5) — variance of 5-bar
  returns over 5x variance of 1-bar returns. Presence HIT at VR(5) <= 0.95
  over >= 200 observations (Lo-MacKinlay basis, grade A as literature;
  threshold a priori).
- One KC4 trial per attempt, registered BEFORE the statistic is computed
  (trial registry's own refusal enforces the ordering); embargo respected;
  never a held-out window.
- Recorded outcome text is presence language only — the P-R35 constructor
  refuses anything else.

## ~~P-R33 profile distance~~ — RETRACTED 2026-09-02, same day it was written

A third dated section pre-registering a profile distance was written here
under a misread instruction ("append the P-R33 as it is" meant SHOW the
rule for decision, not ratify it). P-R33 remains PENDING; the section is
retracted before anything used it, and the candidate distance definition
now lives in the decision material put to Hussain, not in a
pre-registration. Nothing was cut, folded or spent under it.


## Tier-3 fresh-screen statistics — RE-REGISTERED 2026-10-01, THIRD dated section (supersedes the second for every family it names)

Written before any fresh attempt: **none has ever run** (`presence_records.json`
carries 7,459 recut and 12 documented records and 0 fresh — addendum 464), so
by this file's own rule — *"changing a value after a fresh attempt exists is a
phase re-ruling"* — this is a new dated section before the first attempt, not a
re-ruling. Basis: the second section's two bars were MEASURED against sealed
planted edges (addenda 464, 469, 475) and found wrong in opposite directions;
what replaces them was measured in the same harnesses. Grade D (own measurement
on planted controls) for every bar below; the statistics are grade A as
literature. Self-resolved under Hussain's delegation of 2026-10-01 ("do thorough
research and solve this ruling yourself"); ratified on his confirm.

- **Sign predictability at 0.55 is RETIRED.** On daily data the statistic sits
  at 0.50–0.52 even on a planted 120-bar trend: 0–2% hits on every planted
  class including the trend it was for (addendum 464). The bar was unreachable,
  not strict.
- **VR(5) ≤ 0.95 is RETIRED as a presence screen.** Real daily returns carry
  that much microstructure reversal on their own: 37–60% of planted NULLS trip
  it (464, 475), and it reads bid-ask BOUNCE as reversal (62–65%, 475), which
  does not exist at the mid. The variance ratio remains a valid DESCRIPTIVE
  statistic of a series; it is not a screen for a rule.
- **One statistic per SHAPE, keyed off `shape_family_map`, each pre-registered
  here with its measured bar (false pass on planted nulls / power on the planted
  edge the shape is for):**
  - trend, breakout: Pesaran-Timmermann directional accuracy of the rule's
    position for the next bar's sign, p < 0.05 (464: 2–8% / 22–67% at the
    default candidate; power is the candidate's, CL-45).
  - ma_cross and its variants: the same, on the STATED N (475: 8% / 45%); if N
    is searched, White's reality check over the grid (3% / 22%).
  - stretch: Lo-MacKinlay VR(5) against a block-bootstrap null AND
    Pesaran-Timmermann on the rule (464: VR alone is not a screen, above).
  - oscillator_extreme: Pesaran-Timmermann on the rule, or BLL's rule-on-random-
    walk NET OF THE SPREAD charged per flip, on the stated (n, lo, hi) (475:
    3–8% / 45–52% on a multi-day overshoot; 10–12% on bid-ask bounce).
  - calendar: Pesaran-Timmermann on the STATED calendar (469: 7% / 95%); the
    reality check over the calendar universe if the calendar is searched (5% /
    28%).
  - dated_event: Corrado's rank test (469: 4% / 76%); the shifted-calendar
    bootstrap when event windows overlap (9% vs 25–31%); events REGISTERED
    before returns are read.
  - ratio: OLS t ≥ 2 or the null-imposing residual bootstrap (469: 3–7% / 77–
    83%); the Campbell-Yogo pretest routes rho > 0.95 with |delta| > 0.5 to the
    bootstrap.
  - threshold: a PRE-REGISTERED level c with the null-imposing bootstrap (475:
    0–7% / 68–72%); a level chosen on the data only with the sup-Wald bootstrap
    null (3–7% / 62%), never the chi-square (45% false).
  - cross_sectional: factor-residual rank IC AND the leave-one-name-out spread,
    both at t ≥ 2 (475: 2–5% / 59%; each alone fails one break).
  - inverse_volatility: the managed-on-unmanaged alpha, HAC t ≥ 2 (475: 5% /
    73% on a premium across names).
  - every shape, every cell: the hold screen, PSR ≥ 0.95 of buy-and-hold on the
    dev window (464: 6% / 44–87%), nominating the hold route (CL-74).
- **The false-pass level is 5% per shape**, cited from the estate's existing
  level (`hansen_spa.KC4_SIGNIFICANCE_LEVEL` = 0.05, R-KILL-4; PSR at 0.95),
  not chosen.
- Unchanged from the second section: one KC4 trial per attempt, registered
  BEFORE the statistic is computed; embargo respected; never a held-out
  window; presence language only on the record (P-R35).

## Tier-1 recut — PHASE RE-RULING 2026-10-29, FOURTH dated section (holdout-discipline outcomes EXCLUDED)

**A phase re-ruling, KC4-countable, and counted.** Records exist (7,478 recut
records in the map last written 2026-10-08), so by this file's own first lines this change is
a phase re-ruling and not a new section written before a record. It is
**RULED by Hussain, "yes", option (C), ledger addendum 1000 (2026-10-29)**,
and it is counted in the KC4 pool (`data/trials/kc4_pool.jsonl`) as one
trial of type `phase re-ruling`, trial id `PHASE-RERULING-PRESENCE-2026-10-29`,
registered before the recut that applies it and resolved after it.

**What changed in the outcome vocabulary, and only this.** On 2026-10-08 the
holdout judge (`adaptive_apex/research/holdout_discipline.py`, addendum 649)
began writing `holdout discipline: <DECISION>` to the tier-1 source, for a
cell it would not judge again. The vocabulary above does not name that kind,
so the recut refused it, as written, on every cycle from that day on.

- **Excluded** (no presence question asked), added: `holdout discipline: *`.
  That covers every member of `holdout_discipline.DECISIONS` that is written
  (`FAIL_OF_RECORD_STANDS`, `PASS_STANDS`, `UNDECIDABLE`; `RETRY_ALLOWED`,
  `FIRST_READ`, `PRESAMPLE_RETRY`) and any later member. The grounds: such a
  row records a REFUSAL TO LOOK AGAIN. The cell's original judgement was
  counted the day it happened, under `judged: *`. Counting the refusal as
  an attempt would add a look that never happened.
- **Attempt, Hit, Miss, the other Excluded kinds, Aggregation, Snapshot**:
  unchanged.
- **An outcome kind this file still does not name is still refused**, never
  guessed. A later new kind is another phase re-ruling.

**Break test, recorded with the ruling (addendum 1000).** Under this rule
the rebuilt map equals the map as of 2026-10-08 plus the real `judged:` and
`pilot:` rows since. Under "attempt and hit", up to 405 hits would have been
added on cells already counted. Measured before the recut was run (grade D,
`data/loop_state/bg_progress.jsonl` read as labels only):

- The map last written on 2026-10-08 carries snapshot `sha256:0f083ffb3c977555`.
  That hash is the source file's first 227,419 lines, and the recut over
  those lines reproduces the frozen map exactly: 7,478 of 7,478
  (family, instrument) records, attempts and hits equal.
- The rows after them carry 405 `holdout discipline:` outcomes of three kinds:
  `FAIL_OF_RECORD_STANDS` (first 2026-10-07), `UNDECIDABLE` and `PASS_STANDS`.
  No other unnamed kind occurs.
- With the exclusion, the recut over the whole file equals the frozen map plus
  those later rows' `screen:`, `judged:` and `pilot:` outcomes: 7,535 records,
  exactly.

## Tier-1 recut — PHASE RE-RULING, PROVISIONAL 2026-12-10, FIFTH dated section (five unnamed creation kinds EXCLUDED)

**PROVISIONAL, not ruled.** Self-resolved by session A13 (F10 / CL-1155) as
R-CL1155-1 and sent to amos-assistant for Hussain, because by the fourth
section's rule (addendum 1000) a new outcome kind is a phase re-ruling and is
his. The four-step note is `research/R-CL1155-presence-vocabulary.md`. It
reaches the live map only when a release carrying it is adopted. If the
ruling differs, this section is struck and the ruled one appended.

**Why now.** F198 (CL-37/38) began writing `no completed round trip in the
development span: ...` on 2026-12-08 16:53Z, and F08 (CL-22/76) began writing
`screen refused before the look: ...` at 22:25Z. The vocabulary names neither,
so the recut has refused on every fabric cycle since. The map has been frozen
since 2026-12-08 16:45 (82 such rows on 61 records, measured 2026-12-10).

- **Excluded** (no presence question asked), added:
  `no completed round trip in the development span*`, `hunt-config:*`,
  `screen refused*` (with or without "before the look"), and
  `frozen: judge skipped*`. The first four are written before the screen
  looks. The last is written after the screen said yes; the cell is judged
  once the freeze clears, and counted then.
- **Also covered:** `cost abstain (R6 NOT SURE)`, added to the exclusions on
  2026-11-18 (addendum 1302, CL-839) with no phase re-ruling. This section
  puts it under the same ruling.
- **Attempt, Hit, Miss, the other Excluded kinds, Aggregation, Snapshot**:
  unchanged. **A kind this file still does not name is still refused.**
  From this section on, the build that adds such a kind fails its own test
  (`tests/test_cl1155_presence_vocabulary.py`, the writer contract) instead
  of the fabric's next pass.

**Break test, measured before the recut was run.** Labels only, grade D,
`research/measure_cl1155_options.py`. Under this rule the recut over the
whole store gives 8,709 records against the frozen map's 8,705: 0 lost and 0
lowered. Under attempt-and-hit or attempt-and-miss, 61 records move. The gate
`scripts/mc_cl1155_presence_vocab.py` (pre-registered at 27a9e74b) finds the
exclusion equal to truth on every record without a post-screen row.
