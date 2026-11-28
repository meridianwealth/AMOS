# R-CL662 — the breadth tool's hunted book reads the hunt pause

F142-RULE-BREADTH, row CL-662, found in the CL-622 build. Session A3, worktree `wt-A3`, 2026-11-11. The method is
ledger addendum 411 and FIX_DRILL.md. The mechanism is CL-622's, so its research
(`research/R-CL622-hunted-coverage.md` section 6) carries over and is restated below for the reader.

## 1. Route (R4), the claim with its file and quote

**The claim.** `tools/breadth.py` `_hunted_book`: *"return [f for f in _effects() if plan.allowed(f).allowed]"*,
and `cmd_coverage` hands `_effects()` to `theme_coverage.coverage`, which reads the plan and the parked set only.
Neither reads `rule_library.PAUSED`.

1. **Our own data.** `py -3.14 tools/breadth.py coverage` at 0d095cbd prints momentum LIVE with runs
   `[..., 'intraday_momentum', 'nr7_close']`, while nr7_close is paused from 2026-11-10. The claim survives.
2. **The docstring.** `theme_coverage.coverage`: *"`plan` ... (None = every hunted family runs); `parked` names
   families whose every cell is parked on its data"*. A pause is neither, so the reader has no place for it.
3. **Provenance and scope.** R-CL614-1 is keyed on the data day; neither reader takes a date.
4. **Who consumes it.** `cmd_coverage` (a printed map, no decision), `cmd_admit` (addendum 533 R2's breadth door:
   a new family's delta against the hunted book), `measure_record` (R5's write-once yearly record).
5. **The store.** The hunt refuses nr7_close's cells (`family_scope`, `tests/test_cl614_nr7_pause.py`).
6. **The ledger.** R5's record population is ruled (addendum 533 R5). amos-assistant's route (a), 2026-11-11:
   R5's record stays exactly as ruled, paused families included, which is the status quo and needs no ruling.

## 2. Differential

- **A. The theme map has no bucket for a pause.** Confirmed: `parked` means parked on data, and putting a pause
  there would mislabel it.
- **B. The admission door's book includes a paused family.** True of the list, and today without effect:
  `_reference_streams` leaves every scope-bound family out, nr7_close among them. It would bite the first time a
  closes-only family is paused.
- **C. R5's record includes a paused family.** True, and by route (a) correct as ruled: a pause is reversible, and
  dropping a family from the record could read as a never-fall FALL. Out of scope.

**Decided:** build A and B, and leave C exactly as it is.

## 3. Gap (R3)

**Missing:** the hunt pause on the breadth tool's two non-record readers. **Today, in its absence:** the theme
map lists a paused family as running, so a theme whose only family is paused would read LIVE; and the admission
door would measure a candidate against a bet the hunt does not take, once a paused family replays.

**What the mechanism does that the check does not require:** the pause comes from its one owner through
`rule_programme.hunt_holds` (never a copy); the map lists a paused family under its own word with the hunt's
reason; and R5's record reader is pinned to its ruled population, so this build cannot move it by accident.

## 4. Classification

No delegation-interval class. The admission door's book loses a family the hunt does not run; no threshold, bar
or number in its rule changes, and today the book's measured streams are identical (section 8). R5 untouched.

## 5. Pre-mortem

- **R5 moves after all**, through the shared `_hunted_book`. Guarded: the record reader is called without the
  pause, and a test and a gate invariant pin it.
- **The map's new state breaks a reader.** `LIVE_PAUSED` is read only by `summary_lines` and the tool; with no
  pause given, the map is byte-identical.

## 6. Research, graded

The sources and grades of `research/R-CL622-hunted-coverage.md` section 6, with the grade first:

| Grade | Source | What it says, and what it bears on |
|---|---|---|
| A | Grinold (1989), JPM; Grinold & Kahn (1999) | Breadth is the bets actually taken. A paused family takes none. |
| A | Clarke, de Silva & Thorley (2002), FAJ 58(5) | A forecast counts only as far as it reaches positions. A paused family's transfer is zero. |
| B | Michaud, Esch & Michaud (2020), J. Investing (New Frontier Advisors sells resampled optimisation) | **Against:** a count of bets is a poor breadth measure. Bears on the map as a list, not a score; asks nothing more. |
| A | Rahman et al. (2016), MSR '16 | An inventory that reads a switched-off feature as live is measured debt. |

## 7. Pre-registration (fixed before the first run)

Gate `scripts/mc_cl662_breadth_pause.py`, exact identities over seeded worlds:

- **I1 NEVER RUN.** A paused family is never in a theme's `families_live` or `families_parked`, and is listed in
  `families_paused`.
- **I2 TWIN.** With no pause given, every theme's map equals the map from the HEAD formula (a frozen copy).
- **I3 STATE.** A theme reads LIVE only on an unpaused running family; a theme whose running families are all
  paused reads LIVE_PAUSED.
- **I4 R5 UNMOVED.** `_hunted_book()` with no pause returns exactly the HEAD book; the record reader calls it so.
- **I5 SHIPPED.** As of 2026-11-11 momentum reads nr7_close paused, not run; as of 2026-11-06, run.
- **I6 DETERMINISM.** Two runs, one digest.

Plants: `run_paused` (the pause dropped by the fold: I1 and I5 RED), `record_paused` (the record's book passed
the pause: I4 RED), `state_blind` (a paused-only theme reads REACHABLE_NO_FAMILY: I3 RED). Twin: `no_pause`
GREEN on I2. Seeds 20261111 and 662; fresh, the run day. 400 worlds a seed.

**Decision rule.** Adopt only if every invariant is GREEN on both seeds and every plant RED on its invariant.

## 8. Result (2026-11-11, after the pre-registration was committed at fedf5b7b)

Measured on this tree, `scripts/mc_cl662_breadth_pause.py`, records under `artifacts/mc_cl662_breadth_pause/`:
GREEN 6 of 6 on seeds 20261111 (digest e1aaa6c11d1f) and 662 (af11d09d3696); the fresh seed is the run day,
20261111. Plants: `run_paused` RED on I1 (1,266 counter-examples) and I5, and on I3 by its vacuity guard (no
paused-only theme left to read); `record_paused` RED on I4; `state_blind` RED on I3 (184). Twin `no_pause` GREEN.
`tests/test_cl662_breadth_pause.py` 7 collected, 7 passed (six failed at HEAD fedf5b7b, the R5 twin passed);
with `tests/test_f13_breadth_and_theme.py`, 45 passed. `tools/breadth.py coverage` now prints momentum's runs
without nr7_close and *"paused ['nr7_close']"*. R5's record book is unchanged and still carries nr7_close.

## 9. Break test, before adopting

- **Reused holdout, hindsight labels, uncounted trials.** None: no return is read and no look is taken.
- **Small N per cell.** Identities, not statistics; one counter-example refuses.
- **Cost differences.** None.
- **A settled ruling it re-opens.** R5's record population is left exactly as ruled (route (a)), pinned by I4 and
  a test. R2's breadth door keeps its rule and bar; its reference book loses a family the hunt does not take,
  which is today without effect, because the scope-bound nr7_close was never replayed there.
- **An existing module it duplicates.** The pause is read through `rule_programme.hunt_holds`, the CL-622 owner;
  `theme_coverage` gains a bucket and no second reading of the pause.
- **What broke.** The first sketch passed the pause into `_hunted_book` everywhere, which would have moved R5's
  record. The default stays unpaused, and only the theme map and the admission door pass it.

## 10. Reconciliation: code, vault, research

The code read no pause on these readers; the vault rules the pause (R-CL614-1) and R5's record (addendum 533 R5);
the research says an untaken bet adds no breadth. Reconciled: the two readers that describe or admit read the
pause, and the ruled record stays as it was.

## 11. The three legs

**Agreement:** the research (an untaken bet adds no breadth), the measurement (nr7_close paused and listed as
run) and the code's own `parked` docstring, which has no place for a pause, agree on the theme map and the
admission book. They DISAGREE on R5's record, where breadth theory would drop the family and the ruled
never-fall record would then read a FALL; the record is left as ruled, and Hussain is told the question exists.

## 12. Rulings

None asked. Route (a), amos-assistant 2026-11-11: R5's record keeps its ruled population, the status quo.
