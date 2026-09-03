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
