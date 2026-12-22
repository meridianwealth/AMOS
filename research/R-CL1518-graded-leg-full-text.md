# R-CL1518: R-24 (c) admits a note on any A/B row, while addendum 1833 admits a source only on its full text (F236-R24-SIM-LEG-FROM-WORDS)

**Four-step: step 4 of 4** (4c below; build owed)

- **Session:** A6, worktree wt-A6, 2026-12-22.
- **Row:** CL-1518 (F236, joined by mechanism), logged 2026-12-22 by A3 (door lines 90405cca, vault ed2d8e7b). Needs a ruling: R-CL1518-1, *which rule governs a build note whose external leg is honestly empty: R-24 (c)'s three-leg admission or addendum 1833's full-text rule, and whether a NOT USED row may count as a leg.*
- **Read at:** HEAD 4e8247f0 (tools/r24_conformance.py unchanged since).

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim:** the landing check for R-24 (c) counts a graded leg from any table line that begins with an `A` or `B` cell. Addendum 1833 says a source counts only on its full text. So a note whose one external source cannot be read in full either cannot land or lands on a row that says the source was not used.

**File and quote:** `tools/r24_conformance.py`: `_GRADE_ROW = re.compile(r"^\|\s*(A|B)\s*\|", re.M)`, and `note_legs` sets `"graded_source": bool(_GRADE_ROW.search(text))`. `note_conforms` names the miss `"no graded (A/B) source row"`. `tools/safe_commit.py` (F74 / CL-863) refuses a NEW note that R-24 (c) does not admit. The row's text is never read.

**Step 1 (our own data):** measured on this tree, `research/data/R-CL1518/measure_rows.py` (output `measure_rows.json`), over all 953 `research/R-*.md`:
- 857 notes carry at least one A/B row, and 96 carry none.
- **5 notes meet the graded leg ONLY with rows that say NOT USED, SUMMARY-ONLY, UNFETCHABLE, abstract only or paywalled:** R-CL1007-1-negated-provisional-cue.md, R-CL1044-1-e2-3-instrument-four-steps.md, R-CL1179-weekly-monthly-arms.md, R-CL1458-router-two-records.md, R-CL616-7-deferred-ask-tracker.md. Each is admitted by the regex on rows that record no read.
- 84 further notes carry at least one such row beside a read one.
- The row's own case: A3's research/R-F268-quote-grade-and-collar.md was refused (`Nothing committed`). Its one external source (IBKR Client Portal API v1) returned HTTP 403.

**Step 2 (the failing thing's own docstring):** `note_legs`: *"Which of the three legs a research note carries ... a graded A/B source, a D measurement on our own stores, a simulation — three legs that share a source are one leg."* The leg is defined as a SOURCE graded A or B. A row that records the source as not read is not one. The regex reads the grade cell only.

**Step 6 (the record):** addendum 1833 (Hussain, 2026-12-22): a source counts only on its FULL text, and an unread one is marked NOT USED until it arrives. R-24 (c) (the three legs) is ruled, and F236 / CL-888's R-CL888-1 (ii) and -2 (f) are RATIFIED (ledger 6d451fde): the simulation leg is read from a declared FILE, not from words. Clause (a) of R4 applies: two owners disagree, and the disagreement IS the finding.

**The step that answered:** step 6 with step 2. The check reads a leg from words, as CL-888 found for the simulation leg, and the two rulings have since diverged on what a source is.

### 1.1 R-CL1518-1, the options, each broken alone

- **O1 — status quo:** any A/B row counts. *Breaks:* certifies research addendum 1833 says did not happen. Measured: 5 notes are admitted on unread rows alone. It also teaches padding: the cheapest way past a 403 is a NOT USED row.
- **O2 — a row counts only when it is read:** an A/B row whose text says NOT USED, SUMMARY-ONLY or UNFETCHABLE is not a leg. No escape is offered. *Breaks:* A3's note, and any build whose only source is unreachable, can never land. That stalls a build on evidence, and the ruled "never block a build on evidence" (re-ruled; feedback on record) forbids it. It also re-grades 5 landed notes as non-conforming. The ratchet reads that as a regression, so the census must take them by name.
- **O3 — O2 plus an honest empty leg, declared and listed:** an unread row is not a leg, AND a note may declare `**Graded leg: none read in full** (<why>, the asks <ids>)`. It is then admitted at landing, LISTED BY NAME wherever the ratchet or the landing report reads it (the F74 / CL-863 pattern for the four-step line), and its addendum must carry the open literature ask. *Breaks to test:* the declaration becomes the new padding, because it costs one line. The counter is that it is named in every report and must cite an ask id that exists. Is that enough? To be measured in step 2 against how CL-863's four-step line has been used.
- **O4 — read the refetch record instead of the note's words:** the graded leg is met when the note's `.refetch.json` (refetch_check) shows at least one A/B source fetched in full. *Breaks:* most build notes carry no refetch record (refetch runs where a note asks Hussain). It ties every build note to a paid or network step. It is also not offline-checkable at landing when the record is absent.
- **O5 — drop the graded leg for build notes:** R-24 (c) applies to proposals only. *Breaks:* it re-opens a settled ruling (R-24 (c)), which is the break-test's named failure. Dropped.

**Leaning after step 1 (not a recommendation yet):** O3, with O4's record read where it exists. To be broken against graded sources in step 2: graded evidence on checklists that certify on presence (Goodhart / Campbell) and the one that argues the other way (a declared exception becomes a routine bypass).

## 2. Step 2 — graded research, and the options broken against it

### 2.1 Own measurement: has CL-863's declared exception turned into a bypass?

O3 copies CL-863's pattern: declare the exception and get admitted, LISTED BY NAME. So the first question is how that pattern has been used. Measured on this tree with `research/data/R-CL1518/measure_four_step_line.py` (output `measure_four_step_line.json`, committed at step 1), derived from data over every `research/R-*.md` carrying `**Four-step: step k of 4**`:

- **106 notes declare the line. 56 of them still miss an R-24 (c) leg.**
- **24 of those 56 were first committed more than 14 days before 2026-12-22.** 23 still declare step 1 and 1 declares step 3. 18 miss the graded leg and 9 miss the Agreement line.
- **Nothing reads that list.** Grep over every non-research file: `four_step_step` is read only by `landing_reasons` (to admit) and by `survey` (to count, `notes_four_step_in_progress`). No health check, ratchet clause or report ages it or names an owner. The "LISTED BY NAME" promise in `tools/r24_conformance.py:208-211` is a tally, and a tally can only be read by someone who goes looking.
- Of the 5 notes admitted on unread rows alone (step 1), 2 also declare step 1 (R-CL1044-1, R-CL616-7). The other 3 (R-CL1007-1, R-CL1179, R-CL1458) declare nothing. They are admitted only because the regex reads the grade cell.

**What this shows (scope):** a declared exception with no end date, and no reader, became a standing state for about a quarter of its users. This is one store and one exception, which is small N. It does not show *why* the notes stalled: some four-step notes append their later steps but never update the step-1 line, so a stale line can sit on a finished note. It does show the mechanism O3 would copy has no way to end. **O3 as written in step 1 inherits that defect.**

### 2.2 The estate's own vocabulary for an unread source

`adaptive_apex/governance/refetch_record.py` (RULED, R-CL616-4 D2, addendum 1630) already defines the states. An author marks a row **NOT USED**, and refetch skips it. The checker marks a row **UNFETCHABLE** or **SUMMARY-ONLY** (`UNREAD`), and those rows are "LISTED for Hussain and never passed or held". So a row that says it was not read is already, by a ruled module, not evidence. The landing regex is the one reader that disagrees, which is a stale reader rather than a new policy. Any option must use these words and must not coin new ones.

**No literature-ask record exists.** S4 search: `capability_inventory --check literature / "full text" / refetch`, a Grep for `READING LIST|literature ask` over `*.py`, and the newest-mtime listing of the live `data/governance/`. Addendum 1833's asks travel as messages to amos-assistant (`coord_events.jsonl`). An option that requires "cite the ask id" therefore needs a record that does not exist. Inventing one would be new scope this row does not need.

### 2.3 Graded sources (full text only, per addendum 1833)

All three PDFs were fetched by this session's research leg on 2026-12-22 and read in full. They are cited by sha256 prefix and not committed.

| Grade | Source (read in full) | Finding, quoted | Scope |
|---|---|---|---|
| A | Bicchieri, Gächter, Molleman & Nosenzo (2025), "Group identity and peer effects in rule-following", J. Econ. Behav. Organ. 239:107264, CC BY; https://pure.uva.nl/ws/files/266400974/Group_identity_and_peer_effects_in_rule_following.pdf (sha256 b33d95e966fc85dd) | Abstract: *"examples of rule violations trigger further rule violations, even though overall rule compliance remains high."* Compliance was 60.2% after observing no violation and 54.5% after observing 1 in 7 (p < 0.001). Pre-registered AEARCTR-0010950, N = 7,033. | US online workers, a 4-minute maze task, unsanctioned violations, no punishment. It does NOT test a declared, sanctioned exception, and it does NOT show that a no-exception rule does better. Its replication is the authors' claim; that paper was not read. |
| C | Campbell (1976), "Assessing the Impact of Planned Social Change", reprinted JMDE 7(15) 2011; https://jmde.com/index.php/jmde_1/article/download/297/292 (sha256 8e5c0735c0ef6b28) | p.34: *"The more any quantitative social indicator is used for social decision-making, the more subject it will be to corruption pressures."* p.34, on covert evasion: *"Failure to record all citizens' complaints ... are simple evasions which are hard to check."* | The author calls his evidence *"predominantly anecdotal"*. It is graded C and **not leaned on**: it names the risk and decides nothing. |
| E | Simkin & Roychowdhury (2003), "Read before you cite!", arXiv cond-mat/0212043; https://arxiv.org/pdf/cond-mat/0212043 (sha256 366ca10fbdaf6701) | p.1: *"only about 20% of citers read the original"* (R ≈ 0.17 to 0.22, from repeated misprints among 4,300 citations). | One model, one cited paper, physics, before 2003. It shows that a citation can be present without being read, which is what the regex certifies. It is worth pre-registering here. On our own store, the equivalent measure is §1.0's count of unread-only rows. |

**NOT USED (full text not reached; asked of Hussain through amos-assistant under addendum 1833):**
- NOT USED: Banja, J. (2010), "The normalization of deviance in healthcare delivery", Business Horizons 53(2):139-148, doi:10.1016/j.bushor.2009.10.006. PMC2821100 returned reCAPTCHA. Europe PMC returned 403.
- NOT USED: Koppel, R. et al. (2008), "Workarounds to barcode medication administration systems", JAMIA 15(4):408-423, doi:10.1197/jamia.M2616. PMC2442264 returned reCAPTCHA. OUP showed only a summary page.

**What the graded leg does and does not settle.** No full-text source measures the two questions that separate O2 from O3. Does a declared, named exception turn into a routine bypass? Does a check with no exception drive covert workarounds? Both are open on the literature, and no option rests on the two NOT USED sources. The A-graded finding is narrower: violations that are *visible* breed more violations. It argues against O1, where 5 notes stand silently on unread rows. It does not choose between O2 and O3. The question that does separate them is answered on our own store (§2.1): a declared exception with no end and no reader became a standing state.

### 2.4 The options broken again

- **O1 — status quo:** broken. It certifies unread sources (§1.0: 5 notes), and the A source warns that a visible, uncorrected violation spreads.
- **O2 — an unread row is not a leg, with no exception:** still breaks on "never block a build on evidence". It also contradicts `refetch_record`'s own design, which LISTS unread rows for Hussain and never holds on them. Kept only as the comparison arm.
- **O3 — O2 plus a declared, listed empty leg:** **broken as written in step 1.** §2.1 shows the pattern it copies became standing for 24 of 56 notes. The repair, **O3′**, needs three conditions:
  - the declaration `**Graded leg: none read in full**` is admitted only beside at least one A/B row marked unread, so it points at a named source awaited;
  - the reader of unread rows uses `refetch_record`'s own words (NOT USED, UNFETCHABLE, SUMMARY-ONLY, plus "abstract only" and "paywalled" as measured in §1.0);
  - the declared notes are listed by name **with their age**, and a note past a stated age becomes a named item that someone reads. The age is chosen a priori and is a new number, PROVISIONAL.
  O3′ does NOT require an ask id, because no literature-ask record exists (§2.2).
- **O4 — read the refetch record:** a refinement inside O3′, not a rival. Where `research/<stem>.refetch.json` exists, its UNREAD verdicts override the note's words for that row. Where it does not exist (most build notes), the words are read.
- **O5:** dropped at step 1. It re-opens R-24 (c).

**Leaning after step 2:** O3′ with O4 inside it, to be recommended at step 3 with its break-test against the seven checks.

## 3. Step 3 — the options refined, and the recommendation

### 3.1 R-CL1518-1: RECOMMEND O3′ with O4 inside it (PROVISIONAL, self-resolved under addendum 718)

**What the build will add** (proposed at this step, not yet built; to land in `tools/r24_conformance.py` plus one health reader):

1. **An unread row is not a leg.** The graded leg is met only by an A/B row whose text does not say the source went unread. The unread words come from `refetch_record`, which is ruled: NOT USED, UNFETCHABLE and SUMMARY-ONLY. To these are added the two forms §1.0 measured in use, "abstract only" and "paywalled". Where the note's `research/<stem>.refetch.json` gives a row an UNREAD verdict, that row is unread whatever its words say (this is O4).
2. **An honest empty leg, declared beside what it awaits.** A note may carry the line `**Graded leg: none read in full**`. It is admitted at landing only when it also carries at least one unread A/B row, which names the source being waited for. A declaration with no such row is refused, and the refusal quotes the form.
3. **The cutover, as CL-888 did it.** Readings 1 and 2 apply to notes the cutover record `artifacts/r24_sim_leg_cutover.json` does not list, which are the notes first committed after CL-888. Earlier notes keep the word reading. Those that meet the leg only on unread rows (the 5 at §1.0) are LISTED BY NAME and pinned as a count that may only fall. None is refused and none is retrofitted.
4. **Every declared exception gets an end.** A new health condition, `HC.research.declared_exceptions`, runs in SHADOW. It reads every note that declares an exception, either an empty graded leg or CL-863's four-step step 1-3, and still lacks a leg. It is AMBER when such a note's first commit is more than **30 days** before `run_on`, and it names each note.

**Why O3′.**
- It closes the measured gap: 5 notes stand on rows that say they were not read (§1.0).
- It honours addendum 1833 ("NOT USED until it arrives") without stopping a build on an unreachable source, as "never block a build on evidence" requires.
- It ends the declared exception, which §2.1 measured as never ending.
- It reuses the ruled vocabulary (§2.2) and the ruled cutover (CL-888, R-CL888-2 (f)).

**Why not each other option.**
- O1 certifies unread sources.
- O2 blocks a build on evidence.
- O3 as first written copies a pattern measured to become standing.
- O4 alone does not apply to most build notes, which carry no refetch record. It is kept inside O3′.
- O5 re-opens R-24 (c).

**The provisional choices, each with its basis (R1).**
- (a) **The unread vocabulary.** Primary source: `adaptive_apex/governance/refetch_record.py` `UNREAD` and its NOT USED reading. "abstract only" and "paywalled" are derived from data (§1.0's regex over 953 notes).
- (b) **At least one named unread row beside the declaration.** Chosen a priori. It makes the declaration point at a source that can arrive, and it costs an honest author nothing, because addendum 1833 already requires that row.
- (c) **30 days.** Chosen a priori. A literature ask goes through amos-assistant to Hussain's sitting, and a source he supplies is read in the next session, so 30 days allows about four weekly sittings. §2.1 shows that a 14-day cut already catches 24 notes, so the figure is not tight. It is a new number in a decision path (FIX_DRILL step 6), so the build is PROVISIONAL and the number goes to Hussain with this note. It is the only figure that moves.
- (d) **SHADOW, AMBER only.** Chosen a priori, following the estate's rule for a new health condition: it sees and never blocks.

**What it does that the check does not require (R3).** The row's check is that A3's note can land honestly. This build does more:
- it stops crediting unread rows in every new note, not only A3's;
- it gives CL-863's four-step exception the end it never had (§2.1);
- it lets the refetch checker's verdict override an author's words;
- it lists the old notes by name instead of leaving them unseen.

### 3.2 The seven break-test items, against the recommendation

- **Reused holdout.** None: nothing is fitted. The gate (step 4) replays the 953 real notes, which confirms and is not out of sample. Planted notes on fresh seeds are the out-of-sample leg.
- **Hindsight labels.** A row's unread label is its own text, or the checker's verdict, both fixed when written. A note's age comes from its first commit date, read from git and never from the wall clock (S8: `run_on` is a parameter).
- **Small N per cell.** 5 unread-only notes and 24 stale declarations. The rule does not rest on these counts, and the planted worlds carry every kind.
- **Uncounted trials.** None: nothing is re-judged.
- **Cost differences.** None: no cost figure moves.
- **A settled ruling it re-opens.** None, checked:
  - R-24 (c)'s three legs are kept, since an unread row was never a source under `note_legs`' own docstring;
  - R-CL888-1 (ii) and -2 (f) are reused unchanged;
  - addendum 1833 is implemented, not altered;
  - CL-863's four-step admission is unchanged at landing and only gains an age reader. CL-863 is A6's own self-resolved PROVISIONAL, and the age reader is reported to amos-assistant with this note.
- **An existing module it duplicates.**
  - It reads `refetch_record`, which it does not copy.
  - `fix_judgement` already names a cited note's missing legs at a row's closure. It is not duplicated: it reads only notes a closing row cites, and it has no age. §2.1's 24 stale notes stood beside it.
  - `ask_readiness` reads the refetch record for asks only.

**The residual.** Logged through the door as its own fault: CL-863's four-step line has no end and no reader (§2.1), and it joins F236 by mechanism (a declared exception at R-24 (c) landing). Its build is item 4 above.

## 4. Step 4 — pre-registration (committed before the gate script and before any code)

**Simulation leg:** scripts/mc_cl1518_graded_leg.py

### 4.1 What the gate reads

The gate generates synthetic research notes from a seed. Each note is one of seven kinds. It reads every note with the reader under test, which is `tools/r24_conformance.py` as the commit lands it, and compares the result with the kind's planted truth:

| Kind | Planted note | Truth under O3′ |
|---|---|---|
| K1 | an A/B row read in full | leg MET |
| K2 | A/B rows that all say NOT USED / UNFETCHABLE / SUMMARY-ONLY / abstract only / paywalled, no declaration | leg MISSING, refused at landing |
| K3 | as K2, plus `**Graded leg: none read in full**` | leg MISSING, ADMITTED at landing, listed as a declared exception |
| K4 | the declaration with no unread A/B row | leg MISSING, refused, and the refusal quotes the form |
| K5 | a read row beside an unread row | leg MET |
| K6 | a row whose words say read, while its `.refetch.json` gives the row an UNREAD verdict | leg MISSING (the record overrides the words) |
| K7 | a note listed in the cutover record with only unread rows | the old reading holds (leg MET by words), and the note is listed by name among the old unread-only notes |

**The age reader.** Each declared note (K3, plus a four-step step 1-3 note missing a leg) is given a first-commit date drawn from 0 to 60 days before `run_on`. The reader must be AMBER on exactly those older than 30 days, and must name each one.

**Worlds and seeds.** 2,000 worlds of 40 notes each (chosen a priori: enough for every kind to appear many hundreds of times; the reading is deterministic, so worlds test coverage, not variance). Fixed seeds 1518 and 1551. The fresh seed is drawn from the operating system and printed. It is NOT the run day, because CL-1004 found that a run-day seed collapses into a fixed seed equal to that day.

### 4.2 Criteria (each a bar, fixed now)

- **C1 (the fix):** on every seed, every planted note is read exactly as its kind's truth, with 0 misreads over all worlds.
- **C2 (the plants are RED on the old reading):** on HEAD before the build, the gate fails C1 on K2, K4 and K6. The plant `--plant-presence` restores `_GRADE_ROW`'s presence reading inside the built reader and must fail C1 on K2 and K6. The plant `--plant-no-anchor` admits the declaration without its unread row and must fail C1 on K4. The plant `--plant-no-age` disables the age reader and must fail the age bar.
- **C3 (nothing old moves):** on this tree's 953 real notes, the built reader changes the conformance of no note the cutover record lists. The ratchet's `notes_conforming` is unmoved. The old unread-only list is exactly R-CL1007-1, R-CL1044-1, R-CL1179, R-CL1458 and R-CL616-7.
- **C4 (age):** AMBER on exactly the planted declared notes older than 30 days, on every seed. On the real store the count of declared notes older than 30 days is REPORTED and is not a bar.

**What would refute O3′:**
- C1 failing on a kind that cannot be repaired without reading the row's prose beyond the five unread phrases;
- C3 moving any old note.
Either sends the row back to step 3.

## 5. Step 4c — results, against the pre-registration at 996149a8

The runs are recorded in `research/data/R-CL1518/gate_runs_2026-12-22.txt` (gate `scripts/mc_cl1518_graded_leg.py`, 2,000 worlds × 40 notes per seed).

**Declared addition, which moves no bar.** The gate scores two readers. `spec` is O3′ exactly as §3.1 states it, so the option can be scored before any build. `built` is `tools/r24_conformance.py` as landed. The pre-registration named only the second. The first is added so that this step scores the POLICY, and the build is then scored against the same criteria.

| Criterion | spec (O3′), seeds 1518, 1551 and fresh 1970868468 | built, on HEAD before the build |
|---|---|---|
| C1 | **PASS**, 0 misreads on every seed | FAIL on K2, K3, K4, K6 and K7, as expected: the reader reads presence, and the functions do not exist yet |
| C2 | `--plant-presence` fails C1 on K2, K6 (and K3); `--plant-no-anchor` fails on K4; `--plant-no-age` fails C4 (1,944 and 1,953 of 2,000 worlds wrong). **PASS**: every plant is RED where pre-registered | old reading RED on K2, K4 and K6, as pre-registered. **PASS** |
| C3 | not applicable (no real notes are read) | owed on the build: the run with `--real` at the build commit |
| C4 | **PASS**, 0 wrong worlds on every seed | FAIL: no age reader exists |

**Verdict.** O3′ meets C1, C2 and C4 as a policy on fixed and fresh seeds, and is not refuted. The build is owed to the same gate: `--reader built` must turn GREEN, and C3 is read on the real store at the build commit. The build lands PROVISIONAL (R-CL1518-1, with the 30-day line as the one new number).

**Agreement:** the three legs agree that a row recording an unread source is not evidence:
- the own-store leg measured 5 notes admitted on such rows;
- the A-graded source warns that a visible, uncorrected violation spreads;
- the simulation shows O3′ reads every planted kind correctly while the presence reading misreads three.
They also agree that a declared exception needs an end: the own store measured 24 stale four-step declarations, and the age plant shows the reader is what catches them.
**Where they do not reach:** no source read in full measures whether a declared, named exception becomes routine (§2.3). The 30-day line rests on a choice made a priori, not on evidence. Banja and Koppel are asked and NOT USED.

## 6. Step 4c — results re-scored after the gate landed alone (gate 9b71e750), against the pre-registration at 996149a8

**The ordering breach, recorded.** The gate first landed in the results commit b9b6bbc9 (§5). Its runs were therefore scored before it had been committed alone, which ask_readiness G1 refuses because a gate could be tuned to its own result. The cure:
- 9b71e750 commits a gate change ALONE: C3 was pre-registered but only printed, and is now scored as a bar. No other branch changed.
- Every arm is re-run here on a NEW fresh seed. The runs are in `research/data/R-CL1518/gate_runs_2026-12-22_rescore.txt`.
- The step of the drill that was skipped is step 13's order: gate, then run.

| Criterion | spec (O3′), seeds 1518, 1551 and fresh 165590486 | built, on HEAD before the build |
|---|---|---|
| C1 | **PASS**, 0 misreads | FAIL on K2, K3, K4, K6 and K7 (no build yet) |
| C2 | **PASS**: presence RED on K2, K3 and K6; no-anchor RED on K4; no-age RED on C4 (1,944 and 1,953 of 2,000) | old reading RED on K2, K4 and K6, as pre-registered |
| C3 | owed on the build (`--real`) | owed on the build |
| C4 | **PASS**, 0 wrong worlds | FAIL (no age reader yet) |

The numbers are identical to §5 on the fixed seeds, as a deterministic reader must give, and the fresh seed agrees. The verdict of §5 stands: O3′ is not refuted, and the build is owed to `--reader built --real`.

## 7. Step 4c, continued — the built reader against the same gate, and O4 refuted (against the pre-registration at 996149a8)

The build was run, uncommitted, against `scripts/mc_cl1518_graded_leg.py --reader built --real` at gate 9b71e750. The run is recorded below; this section and the build land under the PROVISIONAL claim.

**First run: C3 exposed two errors in step 3, and both are fixed in the build rather than in the gate.**
- **(i) The wrong cutover.** Step 3 reused CL-888's cutover record. All 5 unread-only notes were first committed after that cutover, so the new reading reached them, and my premise that they were "old notes on the word reading" was wrong. The fix: the build names its own five (`GRADED_LEG_BEFORE`, derived from step 1's data). They keep the word reading, are listed by name, and the list may only shrink.
- **(ii) O4 refuted.** With the refetch override, 60 notes lost the graded leg: 55 through the override and 5 through words. With the HEAD reader, the non-conforming count was 71 against the pin of 72; with the override it was 110. The re-fetch checker writes UNFETCHABLE or SUMMARY-ONLY when IT cannot read a source, for example a PDF it cannot decode. This note's own Bicchieri row is one: the research leg read that PDF in full, and the checker recorded UNFETCHABLE. `refetch_record`'s ruled design (R-CL616-4 D2) LISTS such rows and never holds on them. **O4 conflated what the checker could reach with what the author read, and it re-opened a settled ruling (break-test item 6). It is dropped.** The reader keeps the row's own words only.

**Second run, on the built reader without O4 (seeds 1518 and 1551):**
- **C1: FAIL on K6 only** (11,412 and 11,365 misreads). K6 planted O4's truth, so its failure is the recorded refutation above, not a defect of the build. Every other kind is read as its truth. The gate is NOT changed to fit the build (R3). K6 stays in it as the record of the dropped option.
- **C3: PASS.** No note the ratchet records regresses. The list of old unread-only notes is exactly the five. 974 notes, 828 conforming.
- **C4: PASS.** 0 wrong worlds.
- The ratchet test `tests/test_r24_proposal_legs.py` passes (4/4); it failed at 110 with O4.

**Verdict:** O3′ without O4 is what lands, PROVISIONAL. The ask R-CL1518-1 carries both the dropped O4 and the 30-day line.

**A third error, caught by the build's own landing check on this note.** `empty_leg` first matched the declaration as a substring, so this note's step 3, which only *quotes* the form, read as declaring an empty leg with no unread row beside it, and was refused. The declaration is now read only as a line of its own (`_EMPTY_LEG`, anchored at line start). The gate's planted notes always put it on its own line, so the gate could not see this. Planted test K8 in `tests/test_cl1518_graded_leg.py` pins it.
