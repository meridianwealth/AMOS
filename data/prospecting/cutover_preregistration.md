# Pre-registered comparison: targeting table (shadow) vs incumbent selection

**Written 2026-09-01, BEFORE the shadow phase's first tick emitted a table.**
Per Q3's ruling (MILESTONE_LEDGER.md addendum 163): the data gate cuts over to
the table as sole instrument source only when, on THIS comparison, the table's
shadow record is at least the incumbent's on both criteria over one full phase.
This file is the pre-registration; changing it after the phase starts is a
KC4-countable re-ruling, not an edit.

## The two criteria, verbatim from the ruling

1. **Data-gate ready rate.** Of the instruments each source put forward that
   the creation loop's data gate then examined, the fraction ruled `ready`
   (vs short-by-N / parked). Measured from `research/data_gate.py` verdicts
   over the phase; the table's candidates are its rows at each tick, the
   incumbent's are the instruments the daemon's hunt config walked that tick.
2. **Edge-screen yield per look.** Edge-screen episodes on each source's
   candidates that found edge concentration meeting the screen's own recorded
   threshold, divided by episodes run. Measured from the trial registry +
   edge-screen records; an episode attributes to whichever source(s) proposed
   the instrument that tick (both, where they overlap — overlap dilutes
   neither).

## Decision rule

- Cutover when: table ready-rate ≥ incumbent ready-rate AND table yield-per-look
  ≥ incumbent yield-per-look, each computed over the FULL phase, no partial
  reads. Ties pass (the ruling's words: "at least the incumbent's").
- Otherwise: shadow continues one more phase; a second consecutive miss is a
  finding recorded against the fabric's v1 ranking (R3: record, don't rebuild
  on the same reading).
- The comparison and any cutover are logged as a research-lane phase-boundary
  event in the fabric ledger and this file's directory, and the table's
  `mode` flips to `sole_source` with `cutover_ref` naming this file plus the
  comparison record's id.

## Stated gaps at pre-registration (R1)

- The phase boundary date is not yet ruled (envelope draft pending, Q1);
  "one full phase" binds to whatever Hussain's logged calendar_time rules.
- The incumbent's candidate list per tick is reconstructed from
  `config/hunt_config.yaml` cells and `bg_progress.jsonl`; if that
  reconstruction proves ambiguous the ambiguity is recorded, never resolved
  by choosing the reading that favours the table.
