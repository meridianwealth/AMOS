# R-I45/46/47 — Three stages that admit what the protocol says they must refuse

*Research, break tests and the two-way plan for the three stage probes the
drill (`adaptive_apex/health/stage_plants.py`, addendum 566) found ADMITTED
on the real code, 2026-10-05. Each is a CONTRACT gap — the stage cannot see a
fact it needs — not a threshold, so the simulation leg is the planted drill
itself (both directions, fixed and fresh seeds), not a Monte Carlo over a
statistic.*

## 1. The three gaps, named (R3)

| Row | Stage | What it admits today | What it cannot see |
|---|---|---|---|
| I45 | edge screen (`research/edge_screen.py`) | a 4,000-bar lookback on a 3,300-bar development span | the span — `ScreenRecord` carries none |
| I46 | pilot (`research/pilot_test.py`) | the whole series with "the holdout starts at its end" | any record of where the holdout was reserved — none exists; the loop re-derives `dev_n = int(len * 0.75)` (`scripts/loop_background.py:934`) and `holdout.partition` returns an in-memory object |
| I47 | tester intake (`testing/intake.py`) | a feed row whose family/instrument disagree with the ledger row for the same id | nothing — it has the ledger row in hand and compares only status and spec hash, while its own docstring says *"A mismatch is a DEFECT, not a discrepancy to smooth over"* (R4 clause a: a contradiction between two owners is the finding) |

## 2. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Arnott, Harvey & Markowitz 2019, category 3 "Define the Test Sample Ex Ante" | the test window is fixed BEFORE the model touches the data; a window a model can reach into is not a test window |
| A | Nosek, Ebersole, DeHaven & Mellor, *The preregistration revolution*, PNAS 2018 | a time-stamped record of what was decided before the data was seen is what makes "ex ante" checkable later; without the record the claim is unfalsifiable |
| A (contrary) | Szollosi et al., *Is preregistration worthwhile?*, Trends in Cognitive Sciences 2020 | a record proves ORDER, not quality: a reservation row cannot show the family never peeked at a cached series. Shapes I46: the pilot's check is on boundary consistency and ordering, and it is stated as that, never as proof of non-contamination |
| A | Sullivan, Timmermann & White, *Data-Snooping, Technical Trading Rule Performance, and the Bootstrap*, J. Finance 1999 | lookback windows consume sample: a rule with lookback L has N − L evaluable observations; their 7,846 rules used lookbacks ≤ 250 days on ~100 years. A lookback at or beyond the span evaluates nothing |
| A (contrary) | Moskowitz, Ooi & Pedersen, *Time Series Momentum*, JFE 2012 | long lookbacks (12 months) are legitimate and reduce turnover — so I45's rule is a BOUND (window must leave evaluable bars), never a cap on window length, which would be a threshold nobody ruled |
| B | the estate's own ratification, correction 4 of 2026-08-30 (addendum 138) and the 2026-09-18 move of authority to the ledger (`intake.py` docstring) | the ledger row is the authority for a strategy's identity; the feed is cache. Self-published by the estate about itself — shapes I47, does not decide it |
| D | **measured on this tree** — the drill's readings 2026-10-04/05 against the real stage functions: all three probes ADMITTED, every control refused, every twin admitted (`data/health/stage_plants.json`) | the fact to be moved |

## 3. Break tests

**B1 (I45) — is "window ≥ span" the right bound, or a threshold in disguise?**
A window of L bars needs L bars of history before its first value; on a span
of N development bars it yields N − L evaluable bars. At L ≥ N that is ≤ 0: the
screen can only compute by reading past the development span — into the
holdout — or not at all. Refusing L ≥ N introduces no number (the bound is the
span the caller states). A stricter bound (say L ≤ N/2, or N − L ≥ MinTRL)
WOULD be a threshold: MinTRL is gate 1's door, not the screen's, and the
screen's job is to register the question cheaply. So the rule is exactly
L < N, stated as such, and the span is recorded in the trial's basis so the
audit trail carries it.

**B2 (I46) — can the pilot refuse the leak WITHOUT a record?** No. In
production the loop hands the pilot `dated[:dev_n]` with
`holdout_start_index=dev_n`, so `index == len(in_sample)` is the NORMAL call;
the planted leak (whole series, index at its end) is indistinguishable from it
by construction. The pilot's blindness is total and honest. Only a record
written at reservation time — boundary index, boundary date, series length and
end, reserved_on — lets the pilot (or a later replay) check the slice it was
handed against where the holdout really starts. That is CL-59's *"reserved
before the family touched it"* made checkable, and Szollosi's limit applies:
it proves the boundary and the order, not that nothing peeked.

**B3 (I46) — who writes the record?** The reservation must be written where
the boundary is first decided — the loop, before any trial on that instrument
(`scripts/loop_background.py`, the creation track's file, in flight). This act
builds the record module and the pilot's check; the loop's one-line call is
the creation track's, named on the register row. An ABSENT reservation is
reported in the verdict as "boundary unverified — no reservation on record",
never refused: refusing would halt a live loop that was never wired to write
one ("never block a build on evidence; only a ruling blocks"), and the drill's
probe plants a PRESENT, mismatched reservation, which is the leak.

**B4 (I46) — a moved boundary.** A second reservation for the same
(instrument, bar size, series end) with a DIFFERENT boundary is the defect
R-CL-17/18 and §46.9 forbid (resizing the split after the result); `reserve`
refuses it; the same boundary again is idempotent.

**B5 (I47) — which ledger row is "the" row?** `ledger_status` decides the id's
status from its FIRST sighting (the duplicate rule). The compare must use that
same row, or the two reads of one ledger could disagree about which row is
the strategy. Family compares case/whitespace-insensitively (the feed and
ledger are written by the same loop; a spelling drift is a drift); instrument
likewise; a feed row without the field is not a mismatch (nothing to compare
— stated in the halt text, not silently passed).

**B6 — reconciliation of code, vault and research.** Code: three stages
with no contract for span, boundary or identity. Vault: §46.9 reserves the
holdout; CL-59 names the record's absence; the 2026-08-30 ratification makes
the ledger the authority. Research: ex-ante windows need a time-stamped
record (A), lookbacks consume sample (A), records prove order not purity (A,
contrary). They agree; the code is behind the vault's intent and the
literature supplies the limit the vault did not state (Szollosi).

**Checked before adopting:** no reused holdout (the record is written before
use); no hindsight labels; N per cell unchanged; no trial uncounted (a
reservation is not a trial and is kept OUT of the pool's enum — a seventh
TrialType would move every deflated score, `trial_registry.py` says so); no
cost change; no settled ruling re-opened (§46.9's 25% stands; nothing resizes
it); no duplicate module (`holdout.py` partitions in memory and says *"this
module makes the reservation; it does not build the walk-forward"* — it has
never WRITTEN one; the record module is the missing half, not a second copy).

## 4. Simulation leg

The sealed drill is the simulation: each build is two-way on the same path —
the planted truth refused, the honest twin admitted — on the drill's fixed
inputs and on fresh seeds in the two-way tests (`tests/test_stage_plants.py`,
`tests/test_edge_screen.py`, `tests/test_pilot_test.py`,
`tests/test_tester_intake.py` additions). No statistic is proposed, so no
Monte Carlo over one is owed.

## 5. Agreement

**Agreement:** the three legs agree. Literature (A) says a test window is
defined before the data is touched and a record is what makes that checkable;
the estate's record (D) shows three stages that cannot check it and one whose
docstring already promised to; the drill (simulation) shows each refusal
landing with its twin still admitted. **Where they disagree, the finding:**
the contrary source (Szollosi 2020) says a record proves order, not that
nothing peeked — so I46's reservation is stated as a boundary check and an
ordering check, and CL-58's "proven by nothing" is narrowed, not closed.
