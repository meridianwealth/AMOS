# R-F74 — plan for CL-322 (the R-24 notes ratchet) and CL-752 (the dead hash branch)

Session A6, worktree wt-A6, F74-STANDING-REDS-UNOWNED, 2026-11-17. A plan, measured on this tree at 84d32637; nothing
built. Both rows need an F74 claim. Today a claim is held off by A5's ALONE claim (CL-701), and F74 stays
ruling-blocked until Hussain confirms CL-512.

## CL-752: the dead hash branch (small, no ruling)

`scripts/mc_rl023_forward_expectation.py:175` reads
`rng = np.random.default_rng([seed, abs(hash(wname)) % (2 ** 31)] if False else seed * 1000 + list(WORLDS).index(wname))`.
The `if False` arm never runs. The salted-hash census
(`tests/test_cl134_salted_hash_seeds.py::test_the_real_tree_has_no_unexplained_hash_call_and_no_stale_allowance`) is
right to refuse the unexplained call, and still reads red today (measured: 1 failed). **Fix:** delete the dead arm,
leaving `np.random.default_rng(seed * 1000 + list(WORLDS).index(wname))`. That is the seed every run already uses, so
the gate's output is byte-identical. The register row itself says: delete, never allow.

**Simulation leg, measured 2026-11-17:** I imported `run_seed` from `scripts/mc_rl023_forward_expectation.py` and from a
scratch copy with the dead arm deleted, then ran both on the gate's fixed seeds (7 and 11, at 2,000 cells each). The
serialised results are **IDENTICAL** for both seeds (9,122 and 9,378 bytes). The scratch copy was removed afterwards.

## CL-322: the notes ratchet (larger; one part may need a ruling)

**Measured** (`tools/r24_conformance.py` `survey`, this tree): 431 notes, 320 conforming, **111 nonconforming**,
against `NOTES_NONCONFORMING_BASELINE = 2`. That baseline was *"Measured 2026-10-03, the day the pin was written: of
three notes under research/"*. It was pinned on a population of 3, which has since grown 143-fold, and no step of
the drill checks a new note against it before landing. So the red does not say quality fell. It says a
three-note pin was never re-measured.

What is missing, per note (one note can lack several):

| Missing | Notes |
|---|---|
| graded (A/B) source row | 102 |
| Agreement line | 46 |
| simulation leg | 19 |
| own-store measurement | 9 |

69 notes lack only one part.

**The main finding: the detector is narrower than the notes.** `_GRADE_ROW = ^\|\s*(A|B)\s*\|` accepts a grade
only in a table's FIRST column. Of the 102 "no graded row" notes, **69 do grade their sources** in another form the
detector cannot read. Counted by form, with overlaps: a grade in a later table column 49, `(A)`/`[A]` 23,
"grade A" 17, `**A** —` 5. **33** carry no grade in any of these forms. Many of the 33 are engineering notes (pre-
registrations, wiring, gate design) where external literature has little to say, or notes like
`R-CL722-eb-hc-build.md` that point to another note's graded table ("Not redone").

**Two owners disagree (R4 (a)).** The test reads every `R-*.md` note. R-24 (c), as I43 framed it, is about a
*proposal* note. Whether every research note must carry the four parts, or only proposal notes, is a scope
question. Under R3, the detector's form and the scope are part of the CHECK. Changing either is not something a
build may do alongside the notes; it is its own route with its own ruling.

**Proposed route, in order:**
1. **No check change.** For the 69 notes that grade in another form, add a first-column graded row as a dated
   addition that copies the note's OWN existing grade. Nothing new is graded after the fact. Likewise add an
   `**Agreement:**` line only where the note's own text already states where its legs agree. Re-measure, then move
   the literal DOWN to the measured count, never up.
2. **The 33 ungraded notes are not retrofitted.** Inventing a graded source or an agreement for a closed note would be
   dishonest, so that fix is dropped for them (the method's "drop the fix if it can't be made honest"). They stay
   counted.
3. **One ask, its own route:** should R-24 (c) cover every research note, or proposal notes only (with notes that
   point to another note's graded table counting as graded)? That is a check change: §46.3 if the test is treated as
   a scenario, else a ruling on I43. Only after it is ruled does the literal move again.
4. **Gap the ratchet does not cover:** a new note can land nonconforming without anything stopping it. The build
   should add a check AT LANDING: `safe_commit` warns, or `verify_citations` reports, for a new `research/R-*.md`
   that does not conform. This stops the count from growing back. It is what the mechanism does that the check does
   not require (R3).

**Research, graded.**

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Strathern (1997), "'Improving ratings': audit in the British University system", European Review 5(3) | when a measure becomes a target it stops being a good measure (Goodhart's law, generalised) | **argues the other way** against a blanket retrofit: filling in legs to turn the detector green would be the counter gamed. That is why step 2 drops the fix for the 33 notes and step 1 copies only grades already present |
| A | Campbell (1979), "Assessing the impact of planned social change", Evaluation and Program Planning 2(1) | the more a quantitative indicator drives decisions, the more it is corrupted | the landing check (step 4) measures at the point of writing rather than chasing the count afterwards |

**Pre-mortem:** (a) The copied grades turn out to be someone's paraphrase rather than the note's grade. Mitigation:
copy only a token already in the note, with the line cited. (b) A peer's note lands during the build and the
measured literal goes stale. Mitigation: measure inside the claim window and commit the literal with the notes.
(c) The retrofit touches notes another session is editing. Mitigation: blob the commit against HEAD.

**Break-test:** no holdout or labels apply. The count is measured, not chosen. Step 3 is the one place a settled
check would be re-opened, which is why it is an ask and not a build. Nothing duplicates an existing module: the
landing check goes in `tools/r24_conformance.py`.

**Agreement:** the measurement and the test's own pin agree that the red is a pin never re-measured on a grown
population. They disagree on scope (every note, or proposal notes), and that disagreement is the one ask.

*Dated correction, 2026-11-17, same day (session A6):* the graded table above grades Strathern (1997) **A**. The
no-shell research leg could read only its abstract, and it is a peer-reviewed essay, not a measurement, so its grade
is **B**. Campbell (1979) was cited from memory and not fetched, so it is withdrawn. Both are re-graded in
`research/R-CL322-scope-results.md`. The ~~A~~ grades in the rows above stand corrected by this note and are not
rewritten.
