# R-CL246 build leg: the ruled screen leg landed (F76, session A4, 2026-11-16)

The companion of `research/R-CL246-CL247-breadth-ruling-words.md` (A6's measurement and loss, whose file A6's claim still holds). Read that note's second leg and its dated arm-B correction first.

**Ruling.** CL-246 RULED by Hussain, *"yes"*: BH at q 0.15, read weekly (`MILESTONE_LEDGER.md`, dated
note under addendum 1232, 2026-11-16). Nothing is re-asked (R2).

**Route (R4).** The claim was "the screen leg reads a bar that is no longer the ruled one". Step 2 (the
failing thing's own docstring) answered: `adaptive_apex/research/breadth_admission.py`, `screen_leg`,
*"R2's first conjunct as RULED: at least one look whose own measured p clears the per-look 5%"*. That was
the ruling before 2026-11-16 and is not the ruling now.

**Differential.** (1) The bar is wrong: the literal any-look 5% in place of BH 0.15. (2) The cadence is
unenforced: `tools/breadth.py admit` can be run on any day (*"what nothing in the code stops today"*,
`scripts/mc_cl246_screen_leg.py` scheme `weekly`), so a reading taken more often than weekly is more looks
at accumulating data than the ruled figures measured (Armitage, McPherson & Rowe 1969, grade A, row 3
above). The evidence that separates the two is that both hold: (1) is the bar's literal, and (2) is the
phrase "read weekly", which has no mechanism. Both are built.

**Gap (R3).** What was missing: the ruled reading, and a weekly mark. What the system did in their absence:
it admitted on one look at its own 5%, which is 1.000 of null families a quarter at estate scale (table
above), on any day the tool was run. **What the mechanism does that the check does not require:** the leg
gives ONE answer on every day of a week (`week_mark`), so its answer does not depend on when someone runs
it. A look whose id carries no date cannot be placed against the mark, so it counts at p = 1 and is never
the discovery. The superseded literal reading is still reported beside the ruled one, so any change of
admission can be traced to the reading that moved.

**Classification.** It touches no money, no venue order, no universe and no compliance. It adds no new
number: q 0.15 is ruled. The week's anchor, an ISO 8601 Monday, is a calendar convention chosen a priori.
It sets the day the mark falls on, not how strict the bar is, and the measured scheme read once at each
week's end with any anchor. Stated as PROVISIONAL in the addendum (S10), not resolved silently.

**Pre-mortem.** If this fix has failed in a month, the likely reasons are these:
1. CL-76's core is wired, p-values arrive, and the family's looks span more than the 13-week horizon the
   loss measured, so m and the chances both grow past what was measured. This is carried as a LEFTOVER
   below and is not built here: phase-scoping the looks is a design question the ruling did not answer.
2. A caller reads the leg with no `as_of` and treats it as the weekly reading. Only the admission tool
   passes `as_of`. `rule_bench.r2_breadth`, `measure_cl517_breadth` and `mc_f13_breadth` are replays and
   benches, and the docstring says so.
3. A screen id's date format changes. `look_date` then returns None, and the look counts at p = 1. That
   is safe: it is stricter, never looser.

**Own measurement (measured on this tree, 2026-11-16).** Live `data/trials/kc4_pool.jsonl` holds 15,432
screen looks and 0 carry a p-value. Every family therefore reads UNMEASURED before and after this build,
and **no live admission verdict moves today**. The reading governs once CL-76's calibrated p arrives.

**Simulation.** No figure moved past the ruling: q 0.15 is the loss's own pick. The shipped path is checked
against the measurement instead: `test_twin_the_shipped_reading_is_the_measured_one` asserts that the leg
agrees with the gate's vectorised BH (`fdr_pass`, dependent=False) at q 0.15 on 80 random p-vectors of
1-149 looks.

**Break-test.** Reused holdout: none is read. Hindsight labels: none. Small N: the figure is the ruled
loss's band, not a re-derivation. Uncounted trials: an undated or unscored look still counts in m.
Cost differences: none. A settled ruling it re-opens: none. CL-77's BHY still governs the phase-end
control, which is reported beside this one and unchanged. A module it duplicates: none. It reuses
`look_ledger.step_up`.

**Agreement:** code (the leg now reads BH 0.15 against the weekly mark), ledger (the ruling) and
measurement (the loss's pick, which the shipped-path twin reproduces) agree. They disagree on one point,
carried and not hidden: the measurement's horizon was 13 weeks, and the leg reads all of a family's looks
to date.

**Side finding, fixed in the same file.** `AdmissionVerdict.as_dict` wrote the key `"measured"` twice:
`"measured": self.screen.measured`, then `"measured": SCREEN_LEG_MEASURED`. The text overwrote the count.
Nothing reads the key (grep across adaptive_apex, scripts, tools and tests). The text now sits under
`"measurement"`, pinned by `test_plant_the_verdict_keeps_the_measured_count`.

**Tests.** New: `tests/test_cl246_ruled_screen_leg.py` has 9 nodes. On 0d9e3b85 the 5 plant nodes are
RED, and so are 2 twins, because they call the new `week_mark` and `SCREEN_FDR_Q`. With the build, 9 of 9
pass. Changed by function identity: `test_f13_breadth_and_theme.py::test_the_screen_leg_is_the_ruled_reading_and_bhy_is_reported_beside_it`,
where the lucky family now reads NOT_PASSED under BH and its literal reading is still asserted PASSED,
reported. That file has 38 tests before and 38 after. Focused set: 194 collected, 194 passed.
