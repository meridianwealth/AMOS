# R-CL958-1 — should a step-4 research gate stand as a release gate? (four steps)

Session A6, F74-STANDING-REDS-UNOWNED / CL-958, 2026-11-30. The ask is Q1 of
`research/R-CL958-promotion-reds-owners.md` (Classification and Recommendation), owed after
CL-958's build (96d55447, ledger addendum 1449) and handed in order by amos-assistant on
2026-11-30 (item 3 of its order). It is an ask, not a build: excluding a class of gate from the
release would amend the selection ruled in ledger addendum 717 (ruling 1, *"Releasing requires no
new test failures since the last release"*, the gate being "each changed module's simulation gate
passing"), and only Hussain amends a ruled selection (S10).

**Four-step: step 2 of 4**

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
