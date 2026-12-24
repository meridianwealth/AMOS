# R-CL1218-1 — the D3 gates: retire each from the release index, one gate at a time (four steps)

Session A4, worktree wt-A4, F118-RELEASE-GATE-CLEARING / CL-1218 (and CL-1094's D3 set), 2026-12-24. Built on
3676c460b. The retirement route exists (CL-1218, b676cc8e, addendum 1961): `gate_retirement.RETIRED` is one list
that every selector drops, the gate's file stays, and an entry stands only on a REASON (SUPERSEDED, ANSWERED,
NO_VERDICT) and an AUTHORITY. A gate whose own source cites a ruling id or a pre-registration is Hussain's per gate,
so its authority must be a ruling RULED in an addendum's RULINGS seam; any other gate may go on its register row.
Addendum 1961 named six candidates and said each "needs its own four-step note, READY, before it goes to him".
This note carries them, each as its own decision; `mc_meta_plants_fire` is added (addendum 2033's LIMITS).

**Four-step: step 1 of 4**

## 1. Step 1 — each gate read on the stores, and why it is RED or TIMEOUT every night

Sources read, all on this tree or the live stores read-only:
- the verdict store `data/governance/gate_verdicts.jsonl` (live, read 2026-12-24 ~12:00Z), head-side rows;
- each gate run ONCE today at 3676c460b, as the release runs it (bare argv, plus the date flag the release
  supplies from `release_gates.DATE_FLAGS` where the gate requires one), 900 s cap, whole output kept under
  `research/rcl1218_1/` (`run_d3.sh` and `run_<gate>.txt`, `run_<gate>_dated.txt`);
- each gate's own pre-registration note, and the ledger's RULINGS seams for its question.

| Gate | Head verdicts on record | Today, run as the release runs it | Why, from its own record | Its question's ruling |
|---|---|---|---|---|
| `mc_cl780_regime_stall` | RED 47 of 47 (2026-11-21 to 12-24) | crash: `LedgerMisuse: component_no 0 is outside 1-50` | `research/R-CL780-regime-stall-ungraded.md` s.12: it *"raised on its FIRST check_alive call ... before any outcome was computed"*; *"the crashed file is LEFT as committed, superseded and never cited for a result. The scored gate is a new file, scripts/mc_cl780_regime_stall_r2.py"* | R-CL780-1 (d) RULED, addendum 1609 |
| successor `mc_cl780_regime_stall_r2` | GREEN 40 of 40 | not re-run (GREEN on record) | the scored gate of s.12-13 | — |
| `mc_rcl978_1_walk_forward_basis` | RED 32 of 32 | `GATE UNSOUND: a plant failed; no verdict is read` (P-DEV3 False), rc 1 | `research/R-CL978-walk-forward-basis.md` s.5: *"By the pre-registered rule, no verdict is read. P-DEV3 failed ... The plant was mis-specified, and that is recorded rather than re-run"*; round 2 (s.7-8) is `mc_rcl978_1_round2` | **R-CL978-1 NOT RULED**: addendum 1923 kept it out of the blanket confirm, *"the live act is held behind a switch"* |
| successor `mc_rcl978_1_round2` | NEEDS_ARGS 34 of 34 | not re-run | it requires `--seed` and `--out`; the release has given it no verdict | — |
| `mc_rf193_readings` | RED 26 of 26 | RED, T3 alone (`arm_t.T3: false`; T1, T2, W1-W3 true), rc 1, 39 s | `research/R-F193-readings-four-steps.md` s.5: *"Traced to the gate, not the build ... The gate's T3 expected the counts of TWO seeds"*; the amended gate is `mc_rf193_readings_v2` | R-F193-1 and R-F193-2 RULED, addendum 1609 |
| successor `mc_rf193_readings_v2` | GREEN 24 of 24 | not re-run | the scored gate of s.6 | — |
| `mc_r_cl1021_1_s1_break` | RED 27 of 27 | `REFUSED (K4): scripts/mc_f12_station.py is blob 56e97973..., not the pinned 16ec6346...`, rc 2 | `research/R-CL1021-1-f12-s1-four-steps.md` s.5: a one-time break-test of `mc_f12_station.py` *"at the pinned blob only"*; *"The break-test PASSES, and recommendation (a) stands"* (2026-12-03). The station has moved on since, so K4 refuses every run | R-CL1021-1 (a) RULED, addendum 1609 item 10; the provisional lifted (8fb2f701) |
| `mc_cl993_reach_two_tiers` | RED 36 of 36 | `C6: 0 -> FAIL`, `DECISION: REDESIGN THE PLANT (C6)`, rc 1 | `research/R-CL993-2-saturated-record-alarms-four-steps.md` s.5: C6 is *"today's rule (shipped reach_receipt) MISSES the module plant"*, 39 of 52 on 2026-12-01, and the decision was *"BUILD R3"*. R3 is built (eb6ea4bf), so the shipped rule now catches the plant and C6 cannot pass: the instrument measured the pre-build rule | engineering (register row CL-993: decision *"no"*; FIXED 2026-12-01) — but the gate cites its pre-registration, so the route makes it Hussain's |
| `mc_cl994_nested_count` | RED 33 of 33 | RED, bare and with `--after-build` alike: R2 arm I2 in 123 and 113 worlds, I3 in 165 (seeds 994, 20261202), `i6_writer_green: false`, rc 1, 77 s (section 1.1) | `research/R-CL994-1-nested-trial-count-ask.md` s.9: *"Verdict on HEAD: PASS on all three seeds"* on 2026-12-02 | R-CL994-1 RATIFIED, addendum 1542 |
| `mc_meta_plants_fire` | TIMEOUT 18 of 18 | TIMEOUT at 14,400 s alone (addendum 2033; `research/R-CL1094-never-green-gates.md` s.9) | its docstring: *"For every scripts/mc_*.py: run it CLEAN (expect GREEN) and run it once per declared plant (expect RED)"*. Its run grows with the estate (836 gates at 00460923), so no fixed budget holds | none: its source cites no ruling and no pre-registration, so its retirement is engineering on its register row |

What this says, before any option is chosen:
- **Five are research gates whose question is closed and whose RED is about the gate, not the code.** cl780 and
  rf193 are superseded files their own notes left in place to keep the history honest (each has a GREEN
  successor). rcl978_1 is a round-1 gate whose own note reads "no verdict" by design. r_cl1021_1 pins a blob that
  has moved on. cl993's decisive arm measured a rule that has since been replaced.
- **None of these REDs is a finding about today's code.** Each run reproduces exactly the reason its own note
  recorded. Every night each one is a FAIL that nobody owns. It hides nothing, and it re-reads a question already
  answered.
- **Two differ.** rcl978_1's question is NOT ruled, and its successor gives no verdict in the release either.
  meta_plants_fire is not research at all: it is an audit of every gate's plants, and it has never finished in a
  release.

### 1.1 cl994, read today

Bare (`run_cl994_nested_count.txt`) and with the gate's own `--after-build` flag
(`run_cl994_nested_count_after_build.txt`), the same reading: the R2 arm fails I2 and I3, and the I6 writer half
reads false. The gate builds its R2 arm as *"O0 plus three terms"*, and O0 is `pd.read_pool(...)` (line 84). Since the
build 9c64a5a5, the shipped `read_pool` IS R2, so the arm adds the three terms on top of a reader that already
carries them. The note recorded this when it built: s.10, *"The gate's own `--after-build` reads RED by construction,
and that is recorded, not hidden (addendum 1529)"*. Its after-build proof is
`research/cl994/after_build_equivalence.py` (*"0 mismatches in 2,400 readings"*) and the four plants of
`tests/test_cl994_nested_trial_count.py`, which run in the suite. So the gate measured the pre-build reader. Its
question is answered on a committed record, and nothing else carries the gate itself on.

### 1.2 The options, each broken alone on these readings

| Option | What it does | Broken on the readings above |
|---|---|---|
| **A. Retire** (an entry in `RETIRED`, with its reason and successor) | the release stops selecting the gate; the file and its records stay | Holds for cl780, rf193 (SUPERSEDED, a GREEN successor on record), r_cl1021_1, cl993, cl994 (ANSWERED, each on a committed result). For rcl978_1 the reason holds (NO_VERDICT by its own note), **but its question is not ruled**, and its successor `mc_rcl978_1_round2` gives no verdict in the release either (NEEDS_ARGS 34 of 34): retiring it leaves R-CL978-1 with no gate the release reads |
| **B. Repair the gate** so it reads GREEN | re-pin r_cl1021_1 to today's blob, fix cl780's `component_no`, fix rf193's T3, rebase cl993 and cl994 on the shipped code | Each repair edits a gate after its results, which G1 of the four-step method forbids (*"not edited again before the results"*). The notes kept the files unedited for exactly that reason (cl780 s.12, rf193 s.5). And four of the repairs already EXIST as their successors or proofs. Breaks: it rewrites history and duplicates what exists |
| **C. Accept the RED** (an `accepted_reds.ACCEPTED` entry) | the release reads the RED as ACCEPTED under a ruling | It keeps every gate running every night to re-read an answered question, and `refusals` forbids one gate in both lists. Not a cure for a crash (cl780 prints no clauses) or a refusal (r_cl1021_1). Breaks for those two outright |
| **D. Leave as is** | nothing | Each one is a FAIL with no owner on every close and promotion that selects it (CL-1094's reading). That is the harm the route was built to stop |
| **E. meta_plants_fire only: scope it** (`--only` per changed gate) | keep the audit in the release on a subset | It changes what the gate asserts (a release would audit some gates' plants, not all) and needs its own design, so it is a build with its own row, not a retirement. As a retirement, `NO_VERDICT` fits: it has never given a verdict (~~TIMEOUT 18 of 18~~ TIMEOUT on all 19 of its rows: 17 release builds and 1 close head-side, 1 close base-side *(count corrected 2026-12-24 after V1)*). The script stays runnable by hand |

**Four-step: step 2 of 4**

## 2. Step 2 — the sources, read in full text and graded (addendum 411's scale)

These are the sources of the retirement route itself (`research/R-CL1218-gate-retirement-route.md`, "Research
(graded)"), read in full by a research leg on 2026-12-23 (texts through a PDF-to-text proxy). None is new. They are
restated here because each bears on a per-gate choice, and the R1/V1 checks of addendum 1809 run on THIS note, so
they re-fetch each quote. Not one source studies Monte Carlo gates; the transfer from code tests is unmeasured (E).

| Grade | Source | Quote (verbatim, full text) | Bears on which gate |
|---|---|---|---|
| A (direction, replicated by Shi 2014) | Graves, Harrold, Kim, Porter, Rothermel, "An Empirical Study of Regression Test Selection Techniques", TOSEM 10(2) 2001, doi:10.1145/367008.367020 | *"On the median, minimization test suites found 16% of the faults that would have been found by retest-all"* (s.4.3.1) | ARGUES AGAINST removal by redundancy. None of the seven is retired for redundancy: each one's question is answered elsewhere or it gives no verdict. The file stays, so the gate can be run again |
| A (direction, replicated by Graves 2001) | Shi, Gyori, Gligoric, Zaytsev, Marinov, "Balancing Trade-offs in Test-suite Reduction", FSE 2014, doi:10.1145/2635868.2635921 | *"the removed tests could detect faults that the remaining tests ... would not detect as software evolves"* (s.1) | ARGUES AGAINST: the strongest case against retiring a pinned gate (r_cl1021_1) or a decision gate (cl993, cl994). It holds only for a test that can still detect something: r_cl1021_1 refuses before it runs (K4), and cl993's C6 and cl994's R2 arm read the pre-build code, so on today's code neither detects anything |
| B (peer-reviewed, one study; sells nothing) | Luo, Hariri, Eloussi, Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014, doi:10.1145/2635868.2635920 | *"Flaky tests should not simply be removed or disabled"* (Table 1 discussion) | ARGUES AGAINST retiring a gate for failing. None of the seven is retired for failing. Each RED is the reason its own note recorded (step 1), so FAILING alone is never the REASON |
| B (peer-reviewed, one study; sells nothing) | Kim, Yang, Yang, Chen, "How Disabled Tests Manifest in Test Maintainability Challenges?", ESEC/FSE 2021, doi:10.1145/3468264.3468609 | *"many disabled tests are not referenced in issue reports and are not tracked by any software artifact"* (s.6.1) | every entry carries authority, addendum, date, reason and successor, and the census prints it every run: the rot Kim measured is a record defect, which the entry closes |
| NOT USED *(dated 2026-12-24, session A4: no locator a checker can fetch, and the figure was paraphrased, so it carries no weight here)* | ~~Bhatta, Kendemah, Jha, "Understanding Test Deletion in Java Applications", MSR 2025~~ | ~~91.4% of deletions were of obsolete tests (paraphrased)~~ | — |
| NOT USED | Rothermel et al. ICSM 1998, STVR 2002; Pinto, Sinha, Orso FSE 2012; Yoo and Harman survey | abstract only or unreachable | — |

### 2.1 What the sources add to step 1

- **Against (Graves, Shi):** a removed test may catch a fault later. The answer, per gate: the release stops
  selecting it, the file and its records stay, and taking the entry out restores it. And a gate that cannot detect
  anything on today's code (a refusal, a crash, an arm on replaced code) loses no detection when it is retired.
- **Kim:** the risk of a retirement is losing track of it. The entry and the census are the tracking.
- **No source supports option C (accept the RED).** Every source on keeping a failing test keeps it so that it
  gets FIXED. An accepted RED on an answered question keeps a test failing that nobody means to fix.

**Four-step: step 3 of 4**

## 3. Step 3 — refine, and the recommendation for each gate, with its reason

Refined from step 1's breaks and step 2's sources:
- B (repair) is dropped. It edits gates after their results, against G1, and for four of the gates the repair already
  exists as the successor or the proof.
- C (accept the RED) is dropped. No source keeps a test failing that nobody means to fix, and it cannot carry a crash
  or a refusal.
- D (leave as is) is the harm itself.
- So the choice per gate is A (retire) or keep it, and each A names its REASON and its successor, as `refusals` reads them.

**Each gate is its own ruling, numbered so that one "yes" cannot answer two:**

| Ruling | Gate | Recommendation | Reason | Successor (or what carries the question) | What would make the answer wrong |
|---|---|---|---|---|---|
| R-CL1218-1 | `mc_cl780_regime_stall` | **retire** | SUPERSEDED | `scripts/mc_cl780_regime_stall_r2.py` (GREEN 40 of 40) | none on record: its own note left it *"superseded and never cited for a result"* |
| R-CL1218-2 | `mc_rcl978_1_walk_forward_basis` | **retire** | NO_VERDICT | `scripts/mc_rcl978_1_round2.py` | its own pre-registered rule reads no verdict, today and every night (P-DEV3 mis-specified, recorded not re-run). **This does not decide R-CL978-1**, which stays unruled behind its switch. The round-2 gate reads NEEDS_ARGS in the release, which is a separate leftover |
| R-CL1218-3 | `mc_rf193_readings` | **retire** | SUPERSEDED | `scripts/mc_rf193_readings_v2.py` (GREEN 24 of 24) | none on record: its T3 is the gate defect the note's s.5 found and v2 fixed |
| R-CL1218-4 | `mc_r_cl1021_1_s1_break` | **retire** | ANSWERED | `scripts/mc_f12_station.py`, which carries S1 and its `--plant-linear-mix` on (GREEN 47 on record) | Shi 2014's case, a test that would catch a later fault: it cannot, because K4 refuses before it runs on any blob but 16ec6346 |
| R-CL1218-5 | `mc_cl993_reach_two_tiers` | **retire** | ANSWERED | none as a gate. The shipped-path proof is its note's s.6, after build eb6ea4bf | its C6 measured the pre-build rule. On today's code it can only fail |
| R-CL1218-6 | `mc_cl994_nested_count` | **retire** | ANSWERED | none as a gate. The after-build proof is `research/cl994/after_build_equivalence.py` (0 of 2,400) and `tests/test_cl994_nested_trial_count.py`, which run in the suite | its R2 arm stacks R2 on a reader that already is R2, RED *"by construction"* (its note's s.10) |
| (engineering, row CL-1094) | `mc_meta_plants_fire` | **retire**, PROVISIONAL, reported, not asked | NO_VERDICT | none. The script stays runnable by hand (`--only`, `--list`) | it has never given a verdict (~~TIMEOUT 18 of 18~~ TIMEOUT on all 19 of its rows: 17 release builds and 1 close head-side, 1 close base-side *(count corrected 2026-12-24 after V1)*; 14,400 s alone was not enough). Retiring it loses no verdict the release ever had. Scoping it (option E) is a build of its own row |

**Why retire rather than keep each one:** every night each is a FAIL that nobody owns on every close and promotion
that selects it, and it re-reads a question already answered, or one it cannot answer. Retirement keeps the file and
the records, prints the entry in every census, and is undone by taking the entry out. That answers Graves and Shi on
their own terms.

**The recommendation: retire all six on their rulings, each as its own "yes", and retire meta_plants_fire as an
engineering act on its row.** Before any ask goes: the entries are proven against the route's own `refusals` and
the census's coverage reading (step 4).

**Four-step: step 4 of 4**

## 4. Step 4a — pre-registration (committed before the gate script exists)

**The gate:** `scripts/mc_rcl1218_1_d3_retire.py`, committed ALONE after this section, not edited before the results.
It does not change `RETIRED`. It builds the seven proposed entries in memory and reads them through the route's own
code, which is under test and pinned here by blob, as it stands at this commit:
`adaptive_apex/governance/gate_retirement.py` at blob 7571b862, `adaptive_apex/governance/release_gates.py` at blob
5b3c0e5f. The gate refuses to run (rc 2) if either blob differs.

**Inputs.** The tree at the gate's commit. The live verdict store `data/governance/gate_verdicts.jsonl`, read-only,
head-side rows whose `on` is on or before 2026-12-24 (the cut, threaded in as `--as-of`; no clock is read). The live
ledger, read-only, for the authority reading. No randomness: every reading is deterministic, so a fixed and a fresh
seed are the same run, and that is stated rather than simulated.

**The proposed entries** are step 3's table: six with ruling authorities R-CL1218-1 to R-CL1218-6, addendum the
placeholder 0 (not yet ruled), and meta_plants_fire with row authority CL-1094 (addendum 2033), each with its
reason and successor as in step 3.

| Id | Criterion | Prediction |
|---|---|---|
| K1 | the real index (`release_gates.gate_index` on the tree) passed through `gate_retirement.retire` with the proposed entries drops EXACTLY the seven, and every other gate stays, each named successor included | PASS: 7 dropped, every successor kept |
| K2 | `refusals` on the proposed entries returns exactly one refusal for each of the six, and each says the ruling is not RULED by Hussain; meta_plants_fire draws none | PASS: 6 refusals, all "not RULED"; 0 for meta_plants_fire |
| K2-twin | the same six, read against a synthetic ledger whose addendum 9999 carries `RULINGS: R-CL1218-1 ... R-CL1218-6 RULED by Hussain` with addendum 9999 on the entries: zero refusals | PASS: 0 |
| P1 (plant) | cl780's entry with row authority CL-1218 instead of its ruling: refused as Hussain's per gate (its source cites a pre-registration) | RED as required: 1 refusal naming "per gate" |
| P2 (plant) | rf193's successor renamed to a gate that does not exist | RED: "does not exist" |
| P3 (plant) | cl780's successor set to rf193 (itself in the list) | RED: "is itself retired" |
| P4 (plant) | cl994 also put in `accepted_reds.ACCEPTED` | RED: "one list may not accept what another retires" |
| K3 | `census(...)["orphaned_by_retirement"]` with the seven entries, under the real index: every module that only a retired gate reached. Material: any module under `adaptive_apex/`, `tools/` or `scripts/` (not `scripts/mc_`) that no remaining gate reaches is NAMED in the ask, and blocks a "retire" recommendation for the gate that leaves it until it is named | PASS: none orphaned |
| K4 | each named successor has at least one GREEN head verdict on or before the cut, and its class is not NEVER_GREEN or NEVER_VERDICT | PASS for cl780 _r2, rf193 v2, f12_station; **FAIL, declared now, for rcl978_1's round2** (NEEDS_ARGS 34 of 34): recorded in R-CL1218-2's ask, and it does not block, because NO_VERDICT needs no successor to carry a verdict |

**Decision rule.** Each ask R-CL1218-k goes to Hussain READY only if K1, K2, K2-twin, every plant and K3 hold for its
gate. K4 is reported per gate. A K3 orphan blocks that gate's ask until the orphan is named. meta_plants_fire's entry
is built only if K1, K2 and K3 hold for it.

## 5. Step 4 results (2026-12-24), against the pre-registration 69a82584, gate 2661c29f

**The run.** `py -3.14 scripts/mc_rcl1218_1_d3_retire.py --as-of 2026-12-24` at head ~~2661c29f9~~ 2661c29fb *(typo corrected 2026-12-24 after V1)* (the gate committed
alone after 69a82584, not edited since; both pins matched). One run, no smoke run before it (only `py_compile` and a
check that the shipped `_ruled_in` reads the synthetic RULINGS line, neither of which reads an outcome). Console and
record: `research/rcl1218_1/gate_run_2026-12-24.txt`. exit 0, `VERDICT: GREEN`. Deterministic: no seed.

| Id | Prediction | Result | Held |
|---|---|---|---|
| K1 | 7 dropped, every successor kept | dropped exactly the seven; `successors_kept: true` | yes |
| K2 | 6 refusals, all "not RULED"; 0 for meta_plants_fire | 6 refusals, each *"R-CL1218-k is not RULED by Hussain in the RULINGS seam of addendum 0"*; none for meta_plants_fire | yes |
| K2-twin | 0 | 0 refusals | yes |
| P1 | RED, "per gate" | *"cites 'Pre-regist', so its retirement is Hussain's per gate (CL-1218)"* | yes |
| P2 | RED, "does not exist" | *"successor scripts/mc_rf193_readings_v9.py does not exist"* | yes |
| P3 | RED, "is itself retired" | *"successor scripts/mc_rf193_readings.py is itself retired"* | yes |
| P4 | RED, "one list may not accept" | *"also in accepted_reds.ACCEPTED: one list may not accept what another retires"* | yes |
| K3 | none orphaned | `orphaned: []`: every module the seven reach is reached by a remaining gate | yes |
| K4 | PASS for _r2, v2, f12_station; FAIL declared for round2 | _r2 ALWAYS_GREEN (40), v2 ALWAYS_GREEN (24), f12_station MIXED (GREEN 47, RED 13, TIMEOUT 33); round2 NEVER_VERDICT (NEEDS_ARGS 34) | yes, as declared |

**By the decision rule:** K1, K2, K2-twin, every plant and K3 hold for each gate. So asks R-CL1218-1 to R-CL1218-6
are READY to go, each on its own, recommending retirement. meta_plants_fire's entry may be built on CL-1094. K4
is reported per gate: round2 is NEVER_VERDICT, which R-CL1218-2's ask states. f12_station is MIXED, not
ALWAYS_GREEN. Its REDs and TIMEOUTs belong to its own rows (CL-990, CL-1094), not to S1.

**Simulation leg (planted run):** scripts/mc_rcl1218_1_d3_retire.py

**Agreement:** three legs agree on all seven.
- **The code:** today's runs reproduce each note's recorded reason, and the route's own `refusals` and census accept
  the entries once ruled.
- **The vault and the ledger:** ~~five of the six questions are ruled (1542, 1609)~~ four of the six questions are
  ruled (R-CL780-1, R-F193-1/-2 and R-CL1021-1 in 1609, R-CL994-1 in 1542), cl993's is engineering on its row, and
  rcl978_1's is unruled; each note itself calls its gate superseded, answered or unsound. *(corrected 2026-12-24,
  session A4, after V1: the count was wrong.)*
- **The research:** retire only what is superseded or answered, keep the file, and keep a record (Kim, Bhatta).

They **disagree** on two points, and both are stated in the asks rather than smoothed over:
- Graves and Shi argue against removing tests at all. They are answered gate by gate (s.2.1): none of the seven can
  detect anything on today's code.
- ~~rcl978_1 is retired while its question stays unruled.~~ rcl978_1 WOULD BE retired, on R-CL1218-2, while its
  question stays unruled; nothing is retired by this note. *(corrected 2026-12-24, session A4, after V1 read the
  sentence as a present-state claim.)* Its own pre-registered rule reads no verdict, so the
  retirement takes nothing from R-CL978-1.

### 5.1 The graded legs, in the grade-first form R-24 (c) reads (section 2's sources, restated, none new)

| Grade | Source (read in full; section 2) | Bears on |
|---|---|---|
| A | Graves, Harrold, Kim, Porter, Rothermel, TOSEM 2001, doi:10.1145/367008.367020 | against removal: the file stays, the entry is reversible |
| A | Shi, Gyori, Gligoric, Zaytsev, Marinov, FSE 2014, doi:10.1145/2635868.2635921 | against removal as code evolves: answered per gate (none can detect on today's code) |
| B | Luo, Hariri, Eloussi, Marinov, FSE 2014, doi:10.1145/2635868.2635920 (one study; sells nothing) | failing is not the reason: each RED is its note's recorded reason |
| B | Kim, Yang, Yang, Chen, ESEC/FSE 2021, doi:10.1145/3468264.3468609 (one study; sells nothing) | each entry carries its record, printed by every census |

### 5.2 Results, read once more: the gate's own pin, and ask R-CL1218-7 (dated addition, 2026-12-24, session A4)

Against the pre-registration 69a82584, read from the gate 2661c29f's own source, not from a new run. The gate refuses
(rc 2) unless `adaptive_apex/governance/gate_retirement.py` is blob 7571b862. Any entry added to `RETIRED`, the six
on their rulings or meta_plants_fire on its row, changes that blob. From then on the gate refuses every night, exactly
as `mc_r_cl1021_1_s1_break` does on K4. So:
- meta_plants_fire's entry is **held**, not landed now: built and its plants run (2 FAILED on 37fc212d, then 67 of 67
  across it and the retirement tests), then reverted. Its test is parked at
  `research/rcl1218_1/held/test_cl1094_meta_plants_fire_retired.py.held`. It lands in the same commit as the six's
  entries, once they are ruled.
- **R-CL1218-7** (its own "yes"): retire `scripts/mc_rcl1218_1_d3_retire.py` in that same commit, as ANSWERED, with no
  successor. Its question (do the seven entries stand on the route?) is answered by section 5, and from that commit on
  it can only refuse.
