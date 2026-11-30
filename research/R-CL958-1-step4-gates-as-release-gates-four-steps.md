# R-CL958-1 — should a step-4 research gate stand as a release gate? (four steps)

Session A6, F74-STANDING-REDS-UNOWNED / CL-958, 2026-11-30. The ask is Q1 of
`research/R-CL958-promotion-reds-owners.md` (Classification and Recommendation), owed after
CL-958's build (96d55447, ledger addendum 1449) and handed in order by amos-assistant on
2026-11-30 (item 3 of its order). It is an ask, not a build: excluding a class of gate from the
release would amend the selection ruled in ledger addendum 717 (ruling 1, *"Releasing requires no
new test failures since the last release"*, the gate being "each changed module's simulation gate
passing"), and only Hussain amends a ruled selection (S10).


## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.1 The claim, with its file and its quote (R4)

**Claim:** the nightly promotion fails on gates whose RED is the recorded RESULT of a
pre-registered experiment, not a defect in the change it promotes, and it cannot tell the two
apart.

- **File:** `adaptive_apex/governance/release_gates.py` selects every `scripts/mc_*.py` that
  reaches a changed module; a non-zero exit is a RED. **Quote** (its own `_default_runner`
  returns `{"rc": rc, ...}` and the verdict is read from `rc`): nothing in the selection or the
  verdict reads what KIND of gate it ran.
- **The gates' own words** (re-run once each in wt-A6 on 2026-11-30 for CL-958, tails in the
  CL-958 note's class table): `mc_cl767` *"VERDICT: NOT CONFIRMED: read the hypotheses above"*;
  `mc_s13_neff` *"VERDICT: NOT CONFIRMED: read the hypotheses above"*; `mc_cl742_disk_watch_redo`
  *"VERDICT (a) RED: O4 holds the break invariants False"*; `mc_cl762_redo` *"I2 blob pins RED"*.

**Routing (R4), in order:**
1. Our own cached data: `data/governance/gate_verdicts.jsonl` and `promotion_acts.jsonl` (below).
2. The failing thing's own docstring: each gate's R24 literal names the RED it expects. For
   `mc_s13_neff`: *"If H1 and H2 hold on every seed, N1 stays dropped. Overturn of the step-3
   recommendation: if RAW coverage ..."*. That is a hypothesis test, so its RED is a result.
3. Provenance and its scope: ledger addendum 717 was ruled 2026-10-15, when the step-4 gates were
   few. Its scope is "simulation gate", and it does not distinguish a regression gate from a
   result gate.
4. Who consumes the value: `adaptive_apex/governance/promotion.py` reads every RED as a refusal.

The routing answers at step 4. The consumer reads one kind where the gates carry two.
**Clause (a)** applies: the gate's docstring says its RED is a result, and its consumer reads that
RED as a defect. That contradiction between two owners IS the finding. It is not a question of
which owner is right.

### 1.2 The population, counted today (derived from data)

Source: `promotion_acts.jsonl` seq 23, the newest FAIL, 76 failing nodes, routed by
`adaptive_apex/governance/red_routing.py` with the open rows of the register passed in. A worktree
reads none by design (`release_promotion.live_open_rows`).

| Class | Nodes | Which |
|---|---|---|
| R — a pre-registered result reading RED / NOT CONFIRMED | 12 | cl697_fold_refit, cl767, s13_neff, cl910_fresh_step4, cl910_registration_options, cl917_reused_symbols, cl917_reused_symbols_v2, cl742_disk_watch_redo, cl762_delay_sweep, cl946_verdict_first, cl955_turnover_basis, cl743_final_read |
| P — a blob-pinned replay refusing a moved module | 2 | cl762_redo, f14_lookahead_latency |
| A — a step-4 gate refusing to run without its pre-registration commit | 6 | cl697_basket_r_legs, _selection, _selection_b3, _size_decide, cl697_us_basket_size (*"REFUSED: a full run names its pre-registration commit with --prereg"*), cl946_slot_trial |
| T — a step-4 gate that times out at the default budget | 3 | f12_station, f12_station_four_step, f12_station_refined |

**The count reconciled.** The CL-958 note's line 84 says *"23 of 56 are step-4 research
simulations, or blob-pinned replays"*. Addendum 1449's table says 12 + 2. Both are true of
different sets. 23 = 12 R + 2 P + 6 A + 3 T. Q1 is about the 14 (R and P), whose RED is a result.
The 9 (A and T) never produce a result in the release lane at all, so they bear on Q1 only as gates
that cannot run as release gates. A belongs to its owner (CL-956), and T belongs to Q2.

### 1.3 What the record says about the 14 (derived from `gate_verdicts.jsonl`)

- **All 14 have read RED on every run on record and never GREEN.** Each has run under ONE gate
  digest:

  | Gate | RED runs |
  |---|---|
  | cl697_fold_refit | 17 |
  | cl767 | 14 |
  | s13_neff | 12 |
  | cl910 x2 | 12 each |
  | cl917 x2 | 12 each |
  | cl742_disk_watch_redo | 18 |
  | cl762_delay_sweep | 16 |
  | cl946_verdict_first | 12 |
  | cl955_turnover_basis | 17 |
  | cl743_final_read | 13 |
  | cl762_redo | 15 |
  | f14_lookahead_latency | 12 |

  - So on our record, **a result gate's verdict has never moved with the code under it.** It
    reads the same RED whatever the promotion carries.
- **A gate that is always RED cannot catch a regression.** RED cannot get redder. Whatever the
  release does with these 14, keeping them blocking buys no detection on the record.
- **The rows behind the 14 are mostly settled.**
  - Closed: CL-742 FIXED 2026-11-17, CL-762 FIXED 2026-11-19, CL-767 FIXED 2026-11-18 and CL-743
    CLOSED 2026-11-19 (R-CL743-1 RULED).
  - Ruled: R-CL917-1 RATIFIED 2026-11-20, and CL-697 RULED "yes with two conditions" (addendum
    1243).
  - Waiting: CL-910 waits on R-CL99-1..5, CL-946 is OPEN and CL-955 is OPEN, its ruling owed.
  - Read from each row's Status and ruling cells in `05-build/open-items.md` on 2026-11-30.
- **Kind cannot be read from the code.**
  - 437 of 575 `scripts/mc_*.py` carry an `R24 =` literal, and only 10 of them carry a
    `"decision"` key. Of the 14, 2 do (cl767, s13_neff).
  - A word search for step-4 language (`step 4`, `pre-registration`, `--prereg`) matches 142
    gates. Of those, **16 have read both GREEN and RED under ONE gate digest.** Each of them is
    a gate that noticed a change in the code under it. Among them are
    `mc_cl577_rule_programme`, `mc_cl409_g4_intraday`, `mc_f91_session_accountability`,
    `mc_f93_fx_conversion`, `mc_cl554_suite_time`, `mc_cl911_897_redo`, `mc_f04_shape_map` and
    `mc_f65_occasion_size`.
  - So **"mentions a pre-registration" and "is a result gate" are different sets.** A reader that
    inferred the kind from words would have exempted 16 gates that have caught real movements.
- **The cost to the line.**
  - No promotion has PASSED since r20261118, 12 nights.
  - The 14 stood in every attempt from seq 15 to 23. With every other red fixed, they alone would
    still have failed all nine.

### 1.4 Every option, broken alone on those stores

**(a) Keep ruling 1 of 717 as it stands; route only (what CL-958 built).**
- **Breaks:** the 14 block every promotion that selects them, for ever. Each is always RED by
  design (1.3), and 8 of them sit on rows that are closed or ruled.
- The line cannot PASS until each one's module drops out of the changed set. That happens only
  when a promotion passes, so it is circular.
- **Detection bought: none.** None of the 14 has ever moved (1.3).
- **Holds where:** it re-opens nothing and hides nothing. Every red stays in front of a reader,
  and CL-958 now names its owner and its age.

**(b) A step-4 gate is selected only until its row is ruled or closed; after that it is reported,
not failing.**
- **Breaks (1): it reads a row's state, which is not the gate's.**
  - CL-742, CL-762 and CL-767 are FIXED, and their gates still read RED.
  - That is right, because the result was "the hypothesis failed" and the fix took another route.
  - But a FIXED row does not say whether the gate's red is the RESULT the ruling stood on or a NEW
    red.
  - If the code under a reported gate regressed, (b) would report it and fail nothing.
- **Breaks (2): it needs the gate-to-row link.** Of the 14, 12 name their row in the file name
  (`red_routing.own_ids`). `mc_s13_neff` and `mc_f14_lookahead_latency` name a register item, not
  a CL row, so (b) has no row to read for them.
- **Breaks (3): the record has no detection to lose today.** None of the 14 has moved, so (b)
  cannot be shown to lose a catch on our record. It cannot be shown not to lose one either.
- **Holds where:** it unblocks 8 of the 14 now: cl742, cl762 x2, cl767, cl743, cl917 x2 and
  cl697_fold_refit, whose rows are closed or ruled. Four stay blocking on rows that are still
  OPEN: cl910 x2, cl946 and cl955. Two have no row to read: s13_neff and f14.

**(c) Each step-4 gate declares a `kind` in its R24 literal, and the release reads RESULT, not
RED, for a result-kind gate.**
- **Breaks (1): the declaration does not exist.** 0 of 575 gates declare a kind for this purpose.
  - The `"kind"` keys that do appear (`"interactive"`, `"stay"`) are other things.
  - All 14 would need an edit, and so would every future step-4 gate.
- **Breaks (2): kind cannot be inferred** (1.3). The word set catches 16 gates that have caught
  real movements, so a declaration is the only honest source of kind.
  - A declaration is self-made, so a session whose gate goes red can declare "result" to get out
    from under it.
  - Nothing on our stores bounds that. Every red on the 14 has been the same red.
- **Breaks (3): "reads RESULT" is undefined for P.** A blob-pinned replay's red says the module
  moved since the result was measured. That is information about the release: the result no
  longer describes the shipped code. Reporting it as a result would hide that.
- **Holds where:** it classes the gate by what the gate is, not by the state of a row. And a
  result-kind gate still runs, so its output stays on the record.

**What none of the three does, measured:** none of them can tell the RESULT the ruling stood on
apart from a DIFFERENT red from the same gate.
- The 14 are seeded and deterministic (R24, S8), so their RED output is reproducible.
- A changed output under an unchanged gate digest is exactly what a regression in the code under
  it would look like. That is what the 16 catchers in 1.3 did.
- Nothing records a gate's output, only its verdict. So that distinction is UNMEASURED today
  (R4 (c)), and it is carried to step 3.

## 2. Step 2 — the sources, fetched and quoted in full text

**How the sources were fetched**
- Fetched 2026-11-30 by a research leg of session A6.
- Every quote below is from a page fetched in this run.
- Where a sentence reached the leg split, its parts are joined with " / ".

**How they are graded.** The build method's scale (addendum 411):
- **A** peer-reviewed and replicated;
- **B** practitioner-measured, self-published, with the seller named;
- **C** marketing or anecdote;
- **E** worth pre-registering.

**What none of them covers.** No source found addresses this exact case: a DETERMINISTIC gate whose
red is a correct negative result. Every source below bears on it by analogy. Each one's scope is
stated, so that it is not over-applied.

| # | Source | Grade | Used |
|---|---|---|---|
| S1 | Fowler, "Eradicating Non-Determinism in Tests", 2011, martinfowler.com/articles/nonDeterminism.html | C (ThoughtWorks sells consulting) | yes |
| S2 | Winters, Manshreck, Wright, *Software Engineering at Google*, ch. 23, O'Reilly 2020, abseil.io/resources/swe-book/html/ch23.html | B (Google sells cloud build and CI) | yes |
| S3 | the same book, ch. 14 "Larger Testing", abseil.io/resources/swe-book/html/ch14.html | B (as S2) | yes |
| S4 | Schultzberg, Ankargren, Frånberg, "Risk-aware product decisions in A/B tests with multiple metrics", arXiv:2402.11609, 2024 | B (Spotify sells the Confidence experimentation platform); preprint, 100k of 137k characters read | yes |
| S5 | Nosek, Ebersole, DeHaven, Mellor, "The preregistration revolution", PNAS 115(11), 2018 | A, partly | **NOT USED** (abstract only; the full text sat behind a captcha) |
| S6 | Kim, Yang, Yang, Chen, "How Disabled Tests Manifest in Test Maintainability Challenges?", ESEC/FSE 2021 | A, partly | **NOT USED** (abstract only; the PDF would not render) |
| S7 | Habchi, Haben, Papadakis, Cordy, Le Traon, "A Qualitative Study on the Sources, Impacts, and Mitigation Strategies of Flaky Tests", ICST 2022, arXiv 2112.04919 | A, partly (qualitative: 14 interviews, 38 grey-literature articles) | yes |
| S8 | Wolff, *A Practical Guide to Continuous Delivery*, Addison-Wesley 2017, section 1.5, informit.com excerpt p=2765001 | C (INNOQ consultancy; the book is sold) | yes |
| S9 | pytest documentation, "How to use skip and xfail", docs.pytest.org/en/stable/how-to/skipping.html | C for any effect; authoritative for what the mechanism does (sells nothing) | yes |

**Fetched and not usable:**
- Luo et al. FSE 2014: no render, empty abstract.
- Google Testing Blog 2016-05-27: the body did not render.
- Kohavi, Tang & Xu 2020: HTTP 500, and paywalled.

So the guardrail framing usually cited to Kohavi is taken from S4, which was read.

### 2.1 Sources that argue for keeping every red blocking (the other way)

**S8 (Wolff)**
- *"In such a case the release is never going to be promoted into the following phases, like
  explorative testing or production."*
- *"As a consequence, the pipeline would be broken off."*
- On capacity tests: *"an automated test should be used that unambiguously indicates whether the
  software is sufficiently fast."*
- Bears on (a). Scope: checks of the product's own fitness. It does not consider a check whose red
  is a correct finding.

**S1 (Fowler)**
- *"Once you start ignoring a regression test failure, then that test is useless and you might as
  well throw it away."*
- *"A danger here is that tests keep getting thrown into quarantine and forgotten," / "which means
  your bug detection system is eroding."*
- Scope: non-deterministic tests.

**S7 (Habchi et al.)**
- *"it's a dangerous way to go because then suddenly the number of tests goes down."*
- *"You move the problem from the developer, who will not see the flaky failures anymore,"*
- *"many flaky tests remain unaddressed or removed"*
- Scope: flaky tests. Already in the CL-958 note.

### 2.2 Sources that class some checks apart

**S2 (Google, ch. 23)** sets the norm and then limits it.
- The norm: *"We have established a cultural norm that strongly discourages committing any new work
  on top of known failing tests,"*
- The limit: *"Policies that say, "Nobody can commit if our latest CI results aren't green" are
  probably misguided."*
- And: *"Some teams rely on a tool to remove such flaky tests from presubmit temporarily" / "while
  the flakiness is investigated and fixed."*
- Scope: code regression tests at Google scale.

**S3 (Google, ch. 14)**
- *"Unlike a typical test, it is not clear whether diffs are a good or bad thing"*
- *"Any deviations in behavior must be reconciled as either anticipated or unanticipated
  (regressions)."*
- *"Tests that require human investigation, like A/B diff tests, require special handling to be
  meaningful"*
- *"A/B diff tests that require manual blessing of diffs can also be incorporated into such a
  workflow."*
- This is the closest analogue found: a check whose output a person must classify, and whose
  blessed output is then the expectation.
- Scope: behaviour diffs between two versions, not a hypothesis test.

**S4 (Spotify)**
- Success metrics are *"Metrics that we aim to improve, tested with superiority tests."*
- Guardrail metrics are *"Metrics that we do not want to see deteriorate more than a certain
  threshold,"*. Also: *"guardrail metrics are metrics where we want to make sure no regression
  happens."*
- Ship *"if and only if"* *"at least one success metric is significantly superior"* and *"all
  guardrail metrics are significantly non-inferior"*.
- So the class is declared before the experiment, and only the regression class vetoes.
- Scope: product ship decisions in online experiments, validated by the authors' own simulation,
  not by real experiments.

**S9 (pytest)**
- *"An xfail means that you expect a test to fail for some reason."*
- *"Both `XFAIL` and `XPASS` don't fail the test suite by default."*
- `strict=True` *"will make `XPASS` ("unexpectedly passing") results from this test to fail the
  test suite."*
- *"the test will be reported as a regular failure if it fails with an exception not mentioned in
  `raises`."*
- The mechanism, as its owner states it: a DECLARED expected failure stops failing the suite. It
  still fails the suite when the outcome CHANGES shape (`raises`) or turns over (`strict`).
- Scope: a test-framework feature, not release policy.

### 2.3 What the sources agree on and where they part

**Where they agree:**
- A regression red of shipped behaviour blocks (S2's norm, S8, S1).
- Every exemption found is tied to a declared reason (S1, S2, S9).
- Every separate class rots unless something forces it back to a reader (S1, S7). S6 points the
  same way but is abstract-only and NOT USED.

**Where they part:**
- S8 blocks on every stage.
- S2 calls the all-green rule *"probably misguided"*.
- S3 and S4 describe checks whose outcome is not a verdict on a defect at all.

**The defences against the rot that the sources name:**
- a cap on numbers or on time. S1: *"One is a simple numeric limit: e.g. only allow 8 tests in
  quarantine"*; his week is an example, not calibrated;
- an owner;
- a declared expected outcome that still fails when the outcome changes (S9, and S3's blessed diff).

None of these defences is measured, so their effect is grade E.

**What this gives step 3.** S3 and S9 together describe a fourth option that the three in step 1
lack. The expectation is the gate's recorded OUTPUT, not its verdict word:
- a result gate passes the release while it reproduces the result its ruling stood on;
- it FAILS when it reproduces anything else.

That is the distinction step 1 found no option draws (1.4, last paragraph).

## 3. Step 3 — the options refined from the sources, each broken again on our stores, and the recommendation

### 3.1 What step 1 missed: an existing module (break-test item "an existing module it duplicates")

`adaptive_apex/governance/accepted_reds.py` is already the estate's ONE list of *"the gates that
are RED by ruling, and the clauses each ruling accepts"*. It was RULED as R-CL474-1 in ledger
addendum 1010.

**What it does.** Its docstring says:
- *"A selected gate reads ACCEPTED only when: its verdict is RED ... and the clauses its output
  reads RED are a non-empty SUBSET of the entry's accepted clauses. Otherwise it FAILS, naming each
  clause outside the set."*
- *"An entry is added only under a ruling that names its clauses. It is removed when its gate is
  GREEN again"*.

**Who reads it.** `release_gates.reading` reads it (line 537), and so does the hand-off close.

**How it behaves, measured on `promotion_acts.jsonl`.**
- All 6 entries were read ACCEPTED across the promotions that selected them:
  - mc_cl410_series_clock 22;
  - mc_size_by_evidence 22;
  - mc_f59_regime_proposals 18;
  - mc_cl245_weekly_cadence 13;
  - mc_cl721_replay_gate 9;
  - mc_f183_shadow_comparator 9.
- No `accepted_refused` clause appears on the record.
- One entry left by its own rule when its gate went GREEN (mc_cl415, 2026-10-29).

So the route options (b), (c) and (d) would build already exists. It was ruled for exactly this,
and it is fail-closed per clause. A new class mechanism beside it would duplicate it. **Step 1's
options are restated against it.**

### 3.2 The options, refined

- **(a) As it stands.** Every selected red fails. CL-958's routing names the owner.
- **(b) Row-state exemption.** Unchanged from 1.4.
- **(c) A declared kind.** Unchanged from 1.4.
- **(d) A pinned output.** This is S9's strict xfail and S3's blessed diff.
  - The ruling records a digest of the result gate's whole output at its results commit.
  - The release passes the gate while it reproduces that digest exactly, and fails on any other
    output.
- **(e) The existing route, one ruling per gate.** Each result gate enters `accepted_reds`
  under its own ruling, which names its clauses. Each entry needs a reader for that gate's output.
- **(e+) The existing route, under one class ruling.**
  - A step-4 result gate becomes eligible for an entry when its row is RULED or CLOSED and its
    results section recorded the RED clauses.
  - Engineering then makes the entry: its clauses are exactly those the recorded results run read
    RED, and its reader is fail-closed.
  - The entry cites the row's ruling or closing addendum, and it carries the four-step note's
    results commit.
  - It leaves by the module's own rule when the gate turns GREEN.
  - Blob-pin reds (class P) are never eligible. Neither is a gate on a row that is still OPEN.

### 3.3 Each broken again on our stores

**(a)**
- Broken as in 1.4: 14 nodes have been permanently RED by design, with zero detection on the record.
- The source arguing the other way (S8, *"the pipeline would be broken off"*) holds for checks of
  the product's fitness. A NOT CONFIRMED hypothesis is not such a check.

**(b), (c)**
- Broken as in 1.4.
- Both also duplicate 3.1. Each builds a second list of exempt reds that the hand-off close would
  not read.

**(d) The pinned output.**
- ~~**Measured: the outputs are stable enough to pin.** Four result gates were run twice each
  through `release_gates._default_runner` at 0e2dbdb3. Their outputs were byte-identical on both
  runs: mc_cl743_final_read, mc_cl946_verdict_first, mc_cl910_fresh_step4 and
  mc_cl917_reused_symbols.~~ *(Struck 2026-11-30, the same session: that run passed `--run-on`,
  which none of those four declares. Each exited 2 on an argparse usage error, so the "identical"
  outputs were two usage messages. The measurement is re-run in the dated correction below.)*
- **It breaks on maintenance.** Any change of wording, column or rounding in a gate's print fails
  the release, even where the result is unchanged. That is S3's *"manual blessing"* load, and the
  re-blessing would have no owner.
- **It is a new mechanism beside 3.1.** A second list of reds the release accepts is the duplication
  that break-test item names.
- **It holds where** it catches a change of value inside a clause. Clause subset (e) does not catch
  that.

**(e) One ruling per gate.**
- It cannot be entered as it stands. Of the 12 class-R gates, only CL-917's R-CL917-1 and CL-697's
  ruling (addendum 1243) are rulings at all. Neither names clauses.
- CL-742, CL-762 and CL-767 closed with "no" in their ruling cell, so there is no ruling to cite.
- Each gate would therefore cost Hussain one ruling, with no new information in any of them: the
  four-step results already recorded what the RED is.
- **It holds where** it is fully inside the ruled route. The precedent is mc_cl721_replay_gate's
  entry, added by this session as a provisional under an existing ruling (addendum 1222).

**(e+) One class ruling.**

*Which of the 14 it would admit today* (cells read 2026-11-30):

| Admitted | Why |
|---|---|
| cl742_disk_watch_redo, cl762_delay_sweep, cl767, cl743_final_read | their rows are FIXED or CLOSED |
| cl917 x2 | R-CL917-1 RATIFIED |
| cl697_fold_refit | CL-697 RULED |

| Stays failing | Why |
|---|---|
| cl910 x2 | R-CL99-1..5 not ruled |
| cl946_verdict_first | CL-946 OPEN |
| cl955_turnover_basis | CL-955 OPEN |
| s13_neff | its row is not read (it names a register item, not a CL row) |
| cl762_redo, f14_lookahead_latency | class P, never eligible |

So it admits 7 of the 14. The 7 that stay are each owned or routed: the 4 by their OPEN rows, and
the 2 P and s13_neff to their owners.

*Cost:* one reader per output shape. The 7 print 5 shapes:
- "VERDICT: NOT CONFIRMED ... H1 True H1b False" (cl767);
- JSON ending "FAIL" (cl917 x2);
- "VERDICT (a) RED: ..." (cl742);
- "VERDICT RED" with an invariant table (cl762_delay_sweep);
- "RED: rule 1: ..." (cl743);
- a JSON verdict (cl697_fold_refit).

The 6 existing readers took one each.

*Broken where:*
- **Clause subset does not catch a change of value inside an accepted clause** (3.3 (d)). Whether
  that happens to a result gate's clauses under a real regression is UNMEASURED (R4 (c)). Step 4
  measures it.
- **The rot the sources warn of** (S1, S7) is bounded by the module's own rules, not by a new
  number:
  - an entry leaves on GREEN;
  - a clause outside the set fails;
  - the close names a STALE entry.
- **No count or time cap is proposed.** S1's 8 tests and one week are his examples and are not
  calibrated, so a cap would be a new number in a decision path.

*Re-opens:* nothing ruled. It extends who may add an entry, from "a ruling that names its clauses"
to "a class ruling plus the recorded results". **That extension is the ask.**

### 3.4 The recommendation

**(e+)**, asked as one class ruling R-CL958-1.

The reason: it uses the route Hussain already ruled for reds that are RED by ruling (3.1), and it
admits only gates whose rows are settled. Every other red keeps failing and keeps its owner. It
costs one ruling where (e) costs one ruling per gate, and the per-gate rulings would add nothing
the four-step results did not already record.

**What would overturn it.** (e+)'s one measured weakness is that it cannot see a change of value
inside an accepted clause. If step 4's simulation shows that a planted regression in the code under
a result gate is missed by clause subset and caught by (d)'s digest on a material share of
plants, the recommendation becomes (e+) with (d)'s digest as a second, stricter condition on each
entry. The materiality bar is pre-registered in step 4a.

**What it does not do.**
- It changes no verdict of the 4 OPEN-row gates or the 2 P gates.
- Q2, the 9 never-GREEN timeouts, is separate.
- Nothing is built before the ruling (S10). The 7 stay red in the promotion until he rules.

*Dated correction, 2026-11-30 (session A6, before any pre-registration):* 3.3 (d)'s determinism
measurement was re-run with the argv the release builds. A gate gets `--run-on` only where it
declares it (`release_gates`, *"Only flags the gate DECLARES"*).
- **What was run.** Five result gates, each twice through `_default_runner` at cabb6b32:
  mc_cl743_final_read, mc_cl946_verdict_first, mc_cl910_fresh_step4, mc_cl917_reused_symbols and
  mc_cl767.
- **What it read.** Every run was a real RED (rc 1), in 4.7 to 20.1 s, and each gate's two outputs
  were byte-identical (913 to 2,186 bytes).
- **What stands.** (d)'s premise stands, now on a measurement, and so does the recommendation.
- **Which step was skipped (R4's honest limit):** the leg did not read each run's exit code before
  comparing outputs. Two identical usage messages read as two identical results.

## 4. Step 4a — pre-registration (committed before the gate script exists)

**The question.** Step 3's one measured weakness of (e+): clause subset cannot see a change of
value inside an accepted clause. When the code under a ruled result gate changes, how often does
the gate's output change while (e+)'s clause reading does not? This is the change (d)'s digest
would catch. The share decides whether (e+) stands alone or needs (d) beside it.

**The gate:** `scripts/mc_rcl958_1_result_gate_detection.py`. It is committed in a commit of its
own after this section and before the results.

**The gates under test** (derived from data: all five are class R at seq 23, their outputs were
byte-identical across two runs, and each runs in 4.7 to 20.1 s):
- mc_cl743_final_read;
- mc_cl946_verdict_first;
- mc_cl910_fresh_step4;
- mc_cl917_reused_symbols;
- mc_cl767.

Each is run with the argv the release builds: `--run-on` only where the gate declares it.

**One world, built the same way for every arm:**
- A scratch export of the commit under test, made with `git archive`, never a checkout (CL-167).
- One mutant applied to one module that the gate imports directly from `adaptive_apex`. These are
  the code under test.
- The gate is run once in the export through `release_gates._default_runner`, and its output is
  read by each arm.
- The mutant is drawn by a seeded RNG from five operators, each applied at one site:
  - a comparison flipped (`<`↔`<=`, `>`↔`>=`, `==`↔`!=`);
  - an arithmetic `+`↔`-`;
  - an integer literal plus or minus 1;
  - a float literal times 1.1;
  - `and`↔`or`.
- A mutant whose source does not compile is redrawn, so it is never counted.

**Each mutant is classified against the unmutated baseline of the same export:**
- **UNREACHED:** output byte-identical and rc equal.
- **REACHED:** anything else.

**The arms, each scored on REACHED mutants only:**
- **(e+) clause subset.** It flags a mutant when the clause set differs from the baseline's, or
  the output cannot be read, or the rc is not 1.
  - The clause set comes from one generic, fail-closed reader: every name printed with a boolean
    False, from Python or JSON dicts or `Name True/False` pairs, plus the final verdict line's
    first word.
  - That reader stands in for the per-gate readers (e+) would build. The approximation is stated.
- **(d) digest.** It flags a mutant when the output or the rc differs from the baseline's. By
  construction it flags every REACHED mutant.
- **(a)** fails every run, mutated or not, so it is not scored. It is reported as "fails always,
  detects nothing beyond that".

**The metric.** MISS = among REACHED mutants, the share (e+) does not flag. It is pooled over all
gates and seeds, and reported per gate as well.

**The decision.**
- **(e+)+(d)** iff pooled MISS ≥ 0.25 AND at least 10 REACHED mutants are missed. The
  recommendation then becomes (e+) with (d)'s digest as a second condition on each entry.
- **(e+)** stands otherwise.
- **The basis of 0.25 (chosen a priori):**
  - at one reached code change in four going unseen, the digest's cost is worth paying;
  - that cost is that every print or rounding change fails the release and needs a re-blessing
    with no owner (3.3 (d));
  - below it, the clauses carry what the rulings stood on.
- **The basis of the 10-mutant floor (chosen a priori):** a share over fewer misses would rest on
  one or two gates' quirks.

**The limit, stated before any run.**
- A REACHED mutant is a change, not necessarily a regression. The simulation cannot tell harmful
  from harmless.
- So MISS bounds what (e+) does not see. It does not measure what it should see.

**Seeds:**
- **Fixed:** 958 and 9581.
- **Fresh:** the run day as YYYYMMDD, passed with `--seed`.
- **The gate REFUSES a fresh seed equal to a fixed one** (CL-1004).
- **Per gate per seed:** 20 mutants (chosen a priori: 5 gates × 20 × 3 seeds = 300 runs, about an
  hour at the measured run times).

**Plants**, each run on every gate, mutating the OUTPUT text only, never the code. They prove the
arms read the case:
- **P1 a clause flipped:** one `True` turned to `False` in a boolean the reader reads. (e+) MUST
  flag it and (d) MUST flag it.
- **P2 a number moved:** one digit changed in a number that is not a boolean. (e+) MUST NOT flag
  it and (d) MUST flag it. This is the case the question is about.
- **Green twin:** the unmutated output re-run. Neither arm may flag it.

A plant that fails voids the run: no verdict is read, and that is reported as GATE UNSOUND.

**R24 literal:** the gate carries one, naming the red (P1, P2), the green (the twin), the decision
above and the seeds.

**Overturn of the step-3 recommendation:** the decision rule above, read once on all three seeds.
Nothing is re-run to move it.

*Dated correction to 4a, 2026-11-30 (session A6). Written BEFORE the gate script's commit and
before any counted run. The only runs so far were smoke runs of the uncommitted script, with
`--n` of 0 to 2 on two to three gates; none of them is a result.* Three things move, each found by
those smoke runs:
1. **The world is the release's own export.**
   - A bare `git archive` is under no release and no git tree, so
     `governance/live_root.root_of` raises LookupError. mc_cl946's baseline crashed on it.
   - The world is now built by `governance/release.export`, the function the promotion's release
     is built with. It carries RELEASE.json, uses `junctions=()` (no link onto any store, S16/S17),
     and is linked to an empty scratch folder.
2. **mc_cl946_verdict_first is dropped from the gates under test.**
   - Its own docstring: *"TRACE (fixed, derived from data): every `submitted` row of the live
     record"*.
   - In a world with no stores it crashes (StatisticsError). Reaching the live record would need a
     junction onto the live stores, which S16/S17 rule out.
   - So four gates are under test: mc_cl743_final_read, mc_cl910_fresh_step4,
     mc_cl917_reused_symbols and mc_cl767. That is 4 × 20 × 3 = 240 mutant runs. The decision
     rule and both bars are unchanged.
3. **The reader and P1 for an output with no printed boolean.**
   - mc_cl743_final_read prints its clauses as a list (*"RED: rule 1: a read is honest for
     build_method P-O3, ..."*) and an arrow word (*"-> holds"*), with no True or False. The generic
     reader read only its verdict word, so P1 could not be built.
   - The reader now also reads each listed item of a `rule N: ... for a, b, c` line as a clause,
     and each `... -> word` as a clause.
   - P1, for an output with no printed boolean, drops one listed item instead of flipping a
     boolean.
   - On all four outputs, P1 and P2 read as required and the twin is quiet.

## 5. Step 4c — results, against the pre-registration at 72e5413c (and its dated correction 698368af)

**The run (derived from data):**
- `scripts/mc_rcl958_1_result_gate_detection.py --seed 20261130 --n 20 --commit 5aaabc05`.
- The gate was committed alone at 5aaabc05, after the pre-registration 72e5413c and its dated
  correction 698368af.
- Seeds were fixed 958 and 9581 and fresh 20261130. The fresh seed is not a fixed seed.
- The record is `research/R-CL958-1-gate/run_5aaabc05.json` (sha1 8310686d73bf). It is the single
  counted run and nothing was re-run.

**The plants and the twin held on all four gates.** The baselines were all RED (rc 1): mc_cl743 in
3.7 s, mc_cl910 in 7.7 s, mc_cl917 in 7.7 s and mc_cl767 in 20.4 s. On every gate:
- P1 (a clause flipped) was flagged by both arms;
- P2 (a number moved) was flagged by (d) only;
- the twin was flagged by neither.

So the gate is sound and the verdict is read.

**The gate's own words:**
- *"mutants 240, REACHED 15, missed by (e+) 0, MISS 0.0; record sha1 8310686d73bf"*
- *"VERDICT: (e+) stands (MISS 0.0000 vs 0.25, missed 0 vs floor 10)"*

| Gate | Mutants | REACHED | Missed by (e+) |
|---|---|---|---|
| mc_cl743_final_read | 60 | 0 | 0 |
| mc_cl910_fresh_step4 | 60 | 6 | 0 |
| mc_cl917_reused_symbols | 60 | 0 | 0 |
| mc_cl767 | 60 | 9 | 0 |

**What the 15 REACHED mutants were:**
- mc_cl910: 6 mutants in `research/sesoi.py` (a float scaled, a `-` turned to `+`) and in
  `research/registration_record.py` (a float scaled). One of them turned the gate GREEN (rc 0):
  `sesoi.py` line 95, 0.05 to 0.055.
- mc_cl767: 9 mutants in `governance/session_identity.py` (`and` to `or`, `==` to `!=`, at lines
  296 to 392).
- Every one changed the clause set, so (e+) flagged all 15.
- None was a change of value alone. No REACHED mutant was of P2's kind.

**Against the decision rule.** MISS 0.0 is below 0.25, and 0 missed is under the floor of 10, so
**(e+) stands.** The step-3 recommendation is not overturned.

**The limit, read from the record.** Three things limit how much weight this result can carry:
- **The test was weak.**
  - 137 of the 240 mutants were drawn in `governance/gate_report.py`. That is a reporting helper
    the gates import directly; it is not the code their results stand on.
  - mc_cl743 and mc_cl917 reached nothing.
  - The pre-registered draw (a module chosen uniformly from the direct imports) put most mutants
    where they could not move a result.
- **The floor could not be crossed at this reach.**
  - With 15 REACHED, the floor of 10 missed could have been met only by a MISS of 0.67 or more.
  - So the run could have overturned the recommendation only on a large effect.
  - It **found none**, and the 15 it did reach were all seen by (e+).
- **This is grade E evidence, recorded as such.** It is not a bound on (e+)'s miss rate. A
  stronger test would draw mutants from each gate's import CLOSURE, weighted to the modules its
  result stands on.
  - That would be a new pre-registration. It is not a re-run of this one.
  - It is not needed for the ask, because (e+) is fail-closed per clause and keeps every existing
    rule of `accepted_reds` (an entry leaves on GREEN; a clause outside the set fails).

### 5.1 The ask, as it goes to Hussain (R-CL958-1)

**Question.** Fourteen gates are permanently RED by design, and they block every nightly promotion
that selects them. Each is a step-4 research simulation whose pre-registered hypothesis lost
(class R), or a replay pinned to a module that has since moved (class P). None of them has ever
changed its verdict, so none detects anything as a release gate.

**Recommendation (e+), one class ruling:**
- A step-4 result gate whose row is RULED or CLOSED may be entered by engineering in the existing
  accepted-reds list (`adaptive_apex/governance/accepted_reds.py`, which you ruled as R-CL474-1 in
  addendum 1010).
- Its accepted clauses are exactly those its recorded results run read RED, with a fail-closed
  reader. The entry cites the row's ruling or closing addendum.
- Any other clause, a crash or a GREEN still surfaces by that module's existing rules.
- Blob-pinned replays and gates on OPEN rows are never eligible.
- Today it admits 7 of the 14: cl742_disk_watch_redo, cl762_delay_sweep, cl767, cl743_final_read,
  cl917 ×2 and cl697_fold_refit.
- The other 7 keep failing and keep their owners: cl910 ×2, cl946_verdict_first,
  cl955_turnover_basis, s13_neff, cl762_redo and f14_lookahead_latency.

**The other options and why not:**
- **(a) keep blocking:** the line cannot pass while they are selected, and it buys no detection.
- **(b) a row-state exemption** and **(c) a self-declared kind:** each duplicates the ruled list,
  and (c) is self-made by the session whose gate went red.
- **(d) a whole-output digest:** a second list, and it fails on any print change.
- **(e) one ruling per gate:** the same result for 7 rulings instead of 1.

**Break-test:** step 4. The detection gate missed 0 of the 15 reached code changes. Its reach was
weak and is stated (section 5).

**The materiality bar:** MISS of 0.25 or more with at least 10 missed would have added (d). It was
chosen a priori, and its basis is in 4a.

**The sources leaned on, by grade (from section 2):**

| Grade | Source | What it carries here |
|---|---|---|
| B | S2, *Software Engineering at Google* ch. 23 (Google sells cloud build and CI) | the all-green rule called *"probably misguided"*; the norm that a regression red blocks |
| B | S3, the same book ch. 14 | a check whose blessed output is its expectation |
| B | S4, Schultzberg et al. 2024 (Spotify sells Confidence) | classes declared before the experiment; only the regression class vetoes |
| A | S7, Habchi et al. ICST 2022 (qualitative) | the other way: a non-blocking class moves the red away from whoever could act on it |
| C | S1 Fowler, S8 Wolff, S9 pytest | shaping only; never leaned on |

**Simulation leg:** scripts/mc_rcl958_1_result_gate_detection.py

**Agreement:** the three legs agree on the shape.
- **Code:** `accepted_reds` is already the ruled, fail-closed route the release and the close both
  read.
- **Vault and ledger:** addendum 1010 ruled that route for reds that are RED by ruling, and
  addendum 717's selection never distinguished result gates.
- **Research:** S3 (blessed diffs) and S4 (classes declared before the experiment, only guardrails
  veto) describe a declared class that reports rather than blocks, under a named expectation.

They disagree on one point, the rot that S1 and S7 warn of. On our record that rot is bounded by the
module's own exit rules, not by a new cap. The sources' caps (8 tests, a week) are uncalibrated
examples and are not adopted. The step-4 measurement agrees with (e+) and is weak (grade E).
