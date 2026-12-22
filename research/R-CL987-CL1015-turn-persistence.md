# R-CL987-CL1015 — a close names a turn as a red's cause without checking the red persisted after it (F233 / CL-987, CL-1015)

Session A5, worktree wt-A5, 2026-12-02. Base 347b573d. Cluster F233-CLOSE-LOCALISATION-COST (CL-878 is already
FIXED by A13, f22b377e, ledger addendum 1353; this note covers the two rows left open).

## Route (R4)

**CL-987 claim** (vault row): the close "labels a load-flaky gate OWN on whichever fold commit it happened to flake
at ... with no check that the commit touches anything the gate reads, and no re-run alone".
- FILE `adaptive_apex/governance/red_cause.py`, QUOTE (`gate_causes`): `out.append(Cause(g, "gate", OWN, f"the
  fold's own regression by its (parent, commit) window: "`, reached for every `blocks` item that is not "no result",
  TIMEOUT or ERROR.
- FILE `adaptive_apex/governance/handoff_check.py`, QUOTE (`attribution_of`): `if any(p["at_parent"] not in
  RG.FAILING and p["at_commit"] in RG.FAILING for p in pairs): return FOLD`.
- Step 2 (the failing thing's own docstring) answered HALF the claim: `fold_pairs` docstring, "commit -> the gates
  in `gates` its OWN changed paths select". So a touch check EXISTS: da3d8f64 is in the pairs only because the gate
  index selects mc_f52_executor_writes from its paths (benchmark.py, fold_clusters.py are in that gate's import
  closure). The row's "no check that the commit touches anything the gate reads" is wrong as worded; what is
  missing is different (below). Clause (a): the row and the code disagree, recorded as a finding.
- Step 5 (the store of what happened): `close_runs/F182-20261117T154735Z-247-run1.txt` line 415, the gate's pairs in
  first-parent order: `... da3d8f64 GREEN->RED, 1fb578b6 GREEN->GREEN`. 1fb578b6's parent fd123bbd is a descendant
  of da3d8f64 (first-parent line, 2026-11-20 against 11-17) and read GREEN, and so did 1fb578b6. The turn did not
  PERSIST: a later state carrying da3d8f64 passed. `attribution_of` never reads the pairs after a turn.

**CL-1015 claim** (vault row): find_turn's hinted branch accepts the hint "and never checks that the test stays red
from the hint to the window's end".
- FILE `adaptive_apex/governance/red_cause.py`, QUOTE (`find_turn`): `if probe(hint - 1) is False and probe(hint) is
  True and probe(hint - 1) is False and probe(hint) is True: return {"turn": hint, "probes": probes, "hinted":
  True}`. No state between hint and n is probed. Answered at step 2: confirmed.
- Step 5: `close_runs/F122-20261118T185344Z-264-run1.txt`, probes `1699:red, 1699:unlinked red, 0:green, 791:green,
  792:red, 791:green, 792:red`: 907 states between hint and head, none probed.

**One defect, two surfaces.** Both accept a green-to-red step as the cause of TODAY's red without any reading of the
states after it. The test path's plain bisection does not have this flaw by construction (every probe above its
located turn read red, since `hi` only moves on red), so the defect is confined to the two shortcuts: the CL-878 hint,
and CL-441's pair attribution.

## Measured (own stores; `research/measure_cl987_cl1015.py`, read-only, re-runnable)

Over the 171 close outputs in the queue's close_runs store (`close_queue` record), 2026-12-02:
- **M1 (CL-987).** 21 gate lines attributed FOLD with a turn (one per close and gate). In **3** every turn is
  contradicted by a later pair state reading GREEN: F140 -24 `mc_commit_route` (6f1182dc; later green ecd750c1,
  926e9213), F15 -244 `mc_commit_route` (6f571e7e; 01dca984), F182 -247 `mc_f52_executor_writes` (da3d8f64;
  1fb578b6). In **10** the turn is the last selecting fold commit, so nothing in the record can test persistence. 8
  persisted (every later pair failing).
- **M2 (CL-1015).** 11 test causes were hints ("an earlier close's turn, re-proved here"), with 21 to 907 states
  between hint and head and none probed. The state-792 hint (vault a2502085) was re-proved on F48 -205, F150 -207 and
  F122 -264: one located turn, carried into three closes over 2026-11-17..12-01. F122's red was I30, written
  2026-11-29..12-01 (CL-1015's row), after the 792 drift had been cleared on 2026-11-20 (d7f45685).
- Derived from data: how many of the 11 were re-turns cannot be read from the record, because the hinted path
  probed nothing that would show it. Only F122's is known (from the row's own investigation).

## Differential

| Candidate gap | Evidence for | Evidence against | Separates |
|---|---|---|---|
| G1 a turn is accepted with no reading after it (persistence unchecked) | M1's 3 lines; M2's 11 hints, F122's known wrong commit | — | the F182 pairs: a later state carrying da3d8f64 read GREEN |
| G2 no touch check (the row's wording) | — | `fold_pairs` selects by the commit's own paths (step 2) | the code |
| G3 no confirming re-run of a gate pair (alone) | find_turn confirms its pair; attribution does not | Lam et al. ISSRE 2020 and Shaker: alone hides failures seen under load; a re-run costs gate hours | research leg 2 |
| G4 bisection's own single-turn premise | Couder 2009; Saha and Gligoric s6 | plain bisection reads red above its turn by construction; the hint and the pair attribution do not | the code |

**Named: G1.** G2 is refuted at step 2. G3 is real but the research says an alone re-run is weak evidence and costs
hours; it is not built (see Reconciliation). G4 is the module's stated LIMIT and is not this row's.

## Gap (R3)

**Missing:** a check that the red PERSISTS after the turn a close names, on the two shortcuts that skip bisection:
(1) a hint (CL-878) is accepted on its own pair with no state above it probed; (2) a gate's FOLD attribution
(CL-441) is taken from any one green-to-red pair while later pairs it already ran say otherwise.

**What the system does today in its absence:** names an older commit for a newer red (F122: a2502085 for I30) and
labels a load flake OWN at an innocent fold commit (F182: da3d8f64), and drafts a peer fault row or tells the owner to
revert on that basis (an S1 act on a commit that did not cause it).

**What the mechanism does that the check does not require:** the plants only need the two worlds to name the right
thing. The mechanism also (a) prints, in each cause's evidence, the later state that contradicted a turn, so the
owner sees WHY it is UNKNOWN; (b) keeps the close's verdict exactly as it is: an unpersisted FOLD turn reads
UNATTRIBUTED, which blocks as FOLD did (only its label and words change); (c) re-proves a hint at the states where a
later turn would be, by the arm the gate below selects, so the saving CL-878 bought survives where the history is
monotone.

## Classification

Not in the delegation interval: no money, order, universe, compliance, §51 / §46.3 amendment, append-only rewrite or
external send. **A new number in a decision path?** The persistence arm's probe positions are a policy, selected by a
pre-registered rule (below). A label is never a verdict (red_cause's own docstring; R-F91-7), and no verdict moves
(FOLD and UNATTRIBUTED both block). The arm's cost against correctness IS a trade a ruling could weigh: it is built
PROVISIONAL as **R-CL1015-1** and sent to amos-assistant with its break-test (ledger 0766b79b's route). **R-CL987-1**
(provisional, recommendation NO): should an unpersisted FOLD turn stop blocking? The research (Haben 2023; Lam
OOPSLA 2020; Eck 2019) says a flaky-looking red is often a real fault, so the build keeps it blocking.

## Pre-mortem: "this failed in a month: why?"

1. The persistence probes cost more than the hint saved and the long closes grew again. Guarded: C3/C4 below bound
   the cost, and C4's loss, if any, is reported as a finding, not hidden.
2. A real regression introduced as flakiness at a fold commit was relabelled UNKNOWN and the owner ignored it. The
   verdict still blocks; UNKNOWN names the turn and the later green, never "not yours".
3. A later green pair was itself a flake (a false GREEN). Flakes in this estate are false REDs (load); a false GREEN
   would need a gate that passes when broken. The relabel only moves OWN to UNKNOWN, never to PEER or ENV.
4. Hinted causes stop being hinted because the persistence probe finds a green and bisects: correct, and it is what
   the record cannot show today.
5. The pairs' first-parent order is wrong for a merge. `fold_pairs` walks `rng["commits"]` (first-parent), oldest
   first; a later pair's parent is at or after the earlier commit on that line.

## Research (graded; A/B/C/E per addendum 411)

Leg 1 (culprit finding over non-monotone histories) and leg 2 (flake against regression), research-leg agents,
2026-12-02, full text where stated.

| Grade | Source | Verbatim | Bearing |
|---|---|---|---|
| A- | Saha and Gligoric, *Selective Bisection Debugging*, FASE 2017, s3.1 and s6 (full text) | s3.1: "we test νprobableBuggy−1. If that is a good version, then we conclude that νprobableBuggy is actually buggy. Otherwise, we perform traditional bisect"; s6: "we assume that the monotonicity property holds, i.e., once a change introduces a bug, any subsequent version manifests the bug as well." | the hint's acceptance rule has precedent ONLY under monotonicity, which they state; CL-1015 is the case outside it |
| A- | Henderson et al., *Flake Aware Culprit Finding*, ICST 2023 (Google; full text) | Eq. 5: Pr[P_i or C_j] = 1 − f̂ if i < j, "0 otherwise" (a pass at or after the culprit has zero probability); VI-A: "Ideally, industrial culprit finders would automatically detect that there are multiple distinct bug inducing commits." | the single-turn premise is in the model; the authors name multiple turns as unsolved. **Its priors are build-graph distance and flake rate (III-C), not an earlier run's turn: R-CL878's line "A proven earlier turn is the strongest prior there is" attributes to FACF what it does not say (R4 clause (a), recorded here, not struck in A13's note)** |
| C | Couder, *Fighting regressions with git bisect* (git's design, 2009) | "Note that there could be more than one "first bad commit" in the commit space we are searching." / "Now we will suppose that there is only one "first bad commit"." | the multiple-turn case named, then assumed away |
| A- | Najafi, Rigby, Shang, ESEC/FSE 2019 (Ericsson; full text) | "if the prediction is wrong, we will simply run more test executions to find the correct culprit"; two or more culprits in "25% of the time" (project B) | **argues the other way** on cost: testing a prediction first pays; a wrong one costs runs, not correctness (batches, not a linear history) |
| E/C | Gao et al., *BISCEPTER*, arXiv 2610.02995 (abstract only) | "Standard bisection selects the median commit of the remaining good-bad interval" | a prior places probes but keeps the good/bad interval: the S arm's shape |
| C | Bentley and Yao, *An almost optimal algorithm for unbounded searching*, IPL 1976 (not re-fetched; cited for the method's name) | — | exponential (galloping) search: the G arm |
| A- | Haben et al., *Discerning Flaky from Fault-triggering Test Failures*, Chromium CI, 2023 (full text) | s9: "1/3 of faults are revealed by tests that were found to be flaky at some point."; s8.3: "no amount of reruns can guarantee that a test is not flaky." | a flaky-looking gate red is not innocence: relabel, never excuse (R-CL987-1 NO) |
| A | Gruber et al., *Flaky Tests in Python*, ICST 2021 (full text) | "A 95 % confidence that a passing test case is not flaky on average would require 170 reruns." | a later GREEN is weak evidence of innocence; it is strong evidence that the named turn is not shown to be the cause |
| A (abstract) | Lam et al., *Longitudinal Study of Flaky Tests*, OOPSLA 2020 | "The remaining 15% of flaky tests become flaky due to other changes" | a commit can introduce flakiness: UNKNOWN, not ENV |
| A (abstract + slide mirror, second-hand) | Lam et al., ISSRE 2020 | "53% of flaky tests from TSO do not fail in ISO with 4000 runs" | **refutes the row's "re-run alone"**: alone hides load failures |
| A- | Parry et al., *Systemic Flakiness*, EASE 2025 | "Of the 810 flaky tests, 606 (75%) belong to a cluster." | reruns under load are not independent |

## Reconciliation

- **Code:** the hint skips the states above it; the gate attribution ignores pairs after a turn; plain bisection is
  self-consistent above its turn.
- **Vault:** CL-987 asks for a touch check (exists) and an alone re-run; CL-1015 asks for the persistence check.
- **Research:** every culprit finder that states it assumes monotonicity (Saha, FACF, Couder); a prediction is worth
  testing first (Najafi), but its acceptance rule is only sound under monotonicity; an alone re-run hides load reds
  (Lam ISSRE) and later greens do not prove innocence (Gruber, Haben).
- **Why they disagree:** the vault row's "touch check" is a stale reading of the code (it exists, `fold_pairs`); its
  "re-run alone" is an assumption the literature overturns. A13's note leaned on FACF for the hint's soundness, which
  FACF does not provide (an unbuilt assumption carried as a citation). Reconciled: build the persistence check on both
  shortcuts; keep every verdict; do not build an alone re-run.

## Pre-registration (committed with `scripts/mc_cl1015_hint_persistence.py`, before any scored run)

The gate's docstring carries C1 to C5, the arms (B, T, S, P1, P2, G, SHIP), the worlds (W1, W2, W2R) and the
SELECTION rule verbatim, with fixed seeds 987 and 1015 and a fresh seed (the run day, YYYYMMDD). **Counted before
it:** two smoke runs at 20 worlds, seed 1, to see the script run (not scored; the second after adding arm G and
world W2R, written into the docstring before this commit). The build ships the SELECTED arm in `find_turn`'s hinted
branch, then the gate runs once more with `--shipped ARM` (C5).

The gate side (CL-987) moves no figure and needs no simulation: its proof is a replay over the record. Pre-registered:
- **R1** `handoff_check.attribution_of` reads UNATTRIBUTED (not FOLD) when every green-to-red pair is followed by a
  later pair reading GREEN at its parent or its commit; FOLD when any turn has no later GREEN.
- **R2** replayed over M1's 21 lines, exactly the 3 unpersisted lines move FOLD -> UNATTRIBUTED; the other 18 are
  unchanged; `read_fold_gates` blocks all 21 before and after (no verdict moves).
- **R3** `red_cause.gate_causes` labels an UNATTRIBUTED block UNKNOWN with the later green state named, and a FOLD
  block OWN as today.

## Break-test (seven items)

| Item | Answer |
|---|---|
| reused holdout | the gate's worlds are drawn fresh per seed; the record replay is a check of the relabel, not a fit |
| hindsight labels | W2's truth is the generator's k2, never a label read from a close |
| small N per cell | 2,000 worlds per cell (SE < 0.011); the record's 3 and 11 are reported as counts, never rates |
| uncounted trials | the two smoke runs are counted above; every scored run is appended below |
| cost differences | C3, C4 bound the probes; a gate-side change costs no run |
| a settled ruling it re-opens | none: CL-878's hint was built by A13 under addendum 1353 with no ruling on its acceptance rule; CL-441's pair rule is kept and extended (its own "Known gap" note) |
| an existing module it duplicates | none: the probe stays `find_turn`'s; the pairs are `attribute_fold_gates`' own |

## Simulation

**Simulation leg:** scripts/mc_cl1015_hint_persistence.py

*(results appended after the scored runs)*

### Results (2026-12-02, appended; nothing above is changed)

**Every run counted.** Two smoke runs at 20 worlds, seed 1, unscored, before dcd8b4ce (above). Then:
- **Run 1**, fixed seeds 987 and 1015, 2,000 worlds per cell
  (`artifacts/mc_cl1015_hint_persistence/run1_fixed_seeds.json`): GREEN. C1 PASS on both seeds: TODAY's hint names
  the old turn in every W2 and W2R world at flake 0 (wrong rate 1.0 at every n). Selection: **S** on both seeds; C4
  LOST.
- **Run 2**, fresh seed 20261202 (`run2_fresh_seed_20261202.json`): GREEN, S, C4 LOST.
- **Run 3**, `--shipped S` on all three seeds after the build (`run3_shipped_S.json`): **RED as committed**. C5 PASS
  (the shipped find_turn equals S on every world), but C1 FAIL, because the gate's T arm read the SHIPPED function,
  which was then S. The gate is at fault, not the build. Fixed ALONE: T is `arm_T`, a frozen copy of the hinted
  branch at 347b573d, which is exactly what runs 1 and 2 scored. No criterion, world or seed moved.
- **Run 4**, `--shipped S` with the frozen T, all three seeds (`run4_shipped_S_frozen_T.json`): GREEN. C1 PASS, C5
  PASS, S.

**Readings, seed 987, flake 0.** Wrong turn on W2 / W2R, by arm:

| n | B | T (today) | S | P1 | P2 | G |
|---|---|---|---|---|---|---|
| 200 | 0.73 / 0.66 | 1.0 / 1.0 | 0.55 / 0.44 | 0.63 / 0.45 | 0.47 / 0.28 | 0.25 / 0.08 |
| 1200 | 0.71 / 0.63 | 1.0 / 1.0 | 0.56 / 0.43 | 0.66 / 0.44 | 0.50 / 0.27 | 0.26 / 0.06 |

Mean probes on a CORRECT hint (W1), n = 200 / 1200: B 11.7 / 14.3, T 6.0 / 6.0, S 10.8 / 13.3, P1 7.0 / 7.0,
P2 8.0 / 8.0, G 12.7 / 15.3.

Why the other arms fell:
- P1 and P2 failed C2 at flake 0.10 (W2 wrong 0.41 and 0.31 against B's 0.21 to 0.31).
- G failed C3 on the max-probe bound under flake: a falsely confirmed pair gallops, 28 against B's 15 + 4 + 2.
- No arm passed C4.

### THE FINDING: the fix gives back CL-878's saving, so the CL-1015 half is NOT built live

S costs about one probe less than plain bisection on a correct hint, where CL-878's shortcut cost 6. **CL-878's
saving was only honest under monotonicity**, which no source supports for this estate's histories and F122 refutes.
Shipping S would turn red tests CL-878 pinned to the shortcut (`tests/test_cl878_close_localisation_cost.py`:
`test_plant_a_proven_hint_is_found_in_six_probes`, `test_a_hint_locates_a_window_past_the_bisection_budget`,
`test_plant_an_earlier_close_s_turn_is_tried_first_and_reproved`: 17 collected, 14 passed, these 3 failed under S,
measured in wt-A5 2026-12-02, 32 min), and its gate's
H2 and H4 (`scripts/mc_cl878_turn_hint.py`). Three rules forbid landing it now:
- S1: never land a known regression.
- R3: never change another check in the same act as a build.
- S10: the trade is cost against correctness on a mechanism another build pre-registered.

So:
- **CL-987 is BUILT live** (below).
- **CL-1015's arm S is built and proved, and kept as two patches** that apply at the build's base:
  - `research/R-CL1015-S-arm-red_cause.patch` (find_turn, locate_test_red);
  - `research/R-CL1015-S-arm-tests.patch` (3 plants RED on the live code, 4 twins).
- **R-CL1015-1**, for Hussain via amos-assistant, recommendation **(a)**:
  - **(a)** adopt S, and retire CL-878's six-probe tests and the gate's H2 and H4 by a dated note, as superseded.
  - **(b)** keep today's hint and record CL-1015 as a stated limit: the cause's evidence would say "pair re-proved
    only", and the peer draft would hold rather than name the commit.
  - **(c)** G: it names the latest turn best (6 to 8% wrong on recent re-turns) at more probes than plain bisection.

### CL-987 built (live)

`red_cause.contradicted_turns` (pure), `handoff_check.attribution_of` (a gate whose every turn is contradicted reads
UNATTRIBUTED), `red_cause.gate_causes` (labels it UNKNOWN, naming the contradicting states). Plants
`tests/test_cl987_gate_turn_persistence.py`: 3 RED on the code before the build
(`test_plant_a_fold_turn_a_later_state_contradicts_is_not_FOLD`, `test_contradicted_turns_names_the_later_green_state`,
`test_plant_an_unpersisted_turn_is_labelled_UNKNOWN_not_OWN_and_the_close_stays_blocked`), and 7 of 7 GREEN after.

**Replay R2** (`research/replay_cl987_attribution.py`, over the 171 close outputs): 21 FOLD lines; 18 unchanged; 3
moved FOLD -> UNATTRIBUTED (F140 -24 and F15 -244 `mc_commit_route`, F182 -247 `mc_f52_executor_writes`); **0 close
verdicts moved**. Exactly as pre-registered. Consumer gates `mc_cl572_close_queue`, `mc_cl599_close_results` and
`mc_cl689_line_room`: rc 0.

**What the mechanism does that the check does not require:**
- The evidence names the contradicting states, so an owner can see why the cause is not theirs to revert.
- It reads every turn: a later persisted turn keeps FOLD.

**Agreement:** the three legs AGREE on CL-987. The code's own pairs show the contradiction. The research says a
later green is weak evidence of innocence, so the label is UNKNOWN and never an excuse. The record replay moves
exactly the 3 lines measured and no verdict. They agree on the CL-1015 DEFECT: the code probes nothing above the
hint; Saha and Gligoric, FACF and Couder all assume monotonicity; the record's F122 is a re-turn. They DISAGREE on
the cost. CL-878's measured saving (38% of probes, A13's replay) assumed what the literature only assumes and F122
refutes, and the gate shows that no arm keeps the saving without losing correctness on re-turns. Resolved toward the
measurement, and routed as R-CL1015-1 rather than built over another build's pre-registration.

*Dated note, 2026-12-22 (session A5; Hussain's standing rule of 2026-12-22, ledger addendum 1833 a0c0dc31, "can
we make sure if you need access to literature you ask instead of reading abstracts"; amos-assistant's word to mark
them now):* **these rows of the source table are NOT USED** until a full text is read:
- Gao et al., *BISCEPTER*, arXiv 2610.02995 (abstract only)
- Bentley and Yao 1976, IPL (not re-fetched; cited only to name the method)
- Lam et al., OOPSLA 2020 (abstract)
- Lam et al., ISSRE 2020 (abstract and a second-hand slide mirror)
- Eck et al. 2019 and Shaker (cited at the provisional and at G3, but absent from the source table, so their reading
  depth is unrecorded)

What loses its support, read in place, never rewritten:
- G3 and the Reconciliation's "an alone re-run hides load reds (Lam ISSRE)" rest on nothing read in full. "Do not
  build an alone re-run" now stands only on Parry et al. 2025 (reruns under load are not independent, full text)
  and the gate-hours cost. That decision is therefore WEAKER than written until Lam ISSRE is read.
- The provisional R-CL987 "keep an unpersisted FOLD turn blocking" cites Haben 2023, Lam OOPSLA 2020 and Eck 2019;
  it stands on Haben (full text) alone.
- The S arm's shape (Gao) and the G arm's name (Bentley and Yao) are a priori arm designs. Their scores are the
  gate's own measurement and do not move.

The citations went to amos-assistant for Hussain's request file. Where an open-access full text is read, a later
dated note restores the row with its path or URL and what the full text says.

*Dated note, 2026-12-22, later the same day (session A5; addendum 1833's rule): these rows, read at FULL TEXT.* An
agent of this session read every page of each, from the PDF's extracted text, run under `py -I` in a scratch
directory. They are not committed; each is cited by URL and sha256 prefix. Rows marked **restored** count again, on
the reading given here.

- **Lam OOPSLA 2020 restored**, SUPPORTED. Lam, Winter, Wei, Xie, Marinov & Bell, PACMPL 4(OOPSLA) Art. 202, DOI
  10.1145/3428270, CC BY. http://mir.cs.illinois.edu/winglam/publications/2020/LamETAL20OOPSLA.pdf, sha256
  805d85560577220f. Section 6.1: "208 of 245 (85%) ... it still leaves 15% of flaky tests that become flaky due to
  changes not being directly in the test class itself but rather elsewhere in the test suite, code under test, or
  library dependencies". Scope: 55 Maven Java projects. Section 3.1.2 also notes that plain `git bisect` "often
  gets misled and outputs a wrong commit" on flaky tests.
- **Lam ISSRE 2020 restored, PARTLY, and it does NOT carry what this note put on it.** Lam, Winter, Astorga,
  Stodden & Marinov, ISSRE 2020 pp.403-413, DOI 10.1109/ISSRE5003.2020.00045. Author copy at
  http://mir.cs.illinois.edu/winglam/publications/2020/LamETAL20ISSRE.pdf, sha256 0b88045817f146db.
  - The guideline reads "53% of flaky tests detected in TSO runs are not DETECTED in ISO runs"; detected means
    both passing and failing runs. Four of the 57 fail in EVERY isolated run, so "do not fail in ISO" is wrong.
  - Nothing is tested under load.
  - Against this note: of the 50 tests both modes detected, 28 fail MORE often in isolation. RQ3 advises "first
    run the tests in isolation, because tests tend to run faster and fail more often".
  - Supportable: "isolation did not reproduce the suite's flakiness for about half the tests". Not supportable:
    "an alone re-run hides load reds".
- **Shaker restored**, PARTLY. Silva, Teixeira & d'Amorim, "Shake It!", ICSME 2020 pp.301-311, DOI
  10.1109/ICSME46990.2020.00037. Pre-camera author copy at
  https://cin.ufpe.br/~damorim/publications/Silva_ETAL_ICSME20.pdf, sha256 339622f7513bbe50.
  - The baseline is PLAIN re-execution, not isolation. Under stress-ng CPU and memory load, 95 % of the 40-test
    held-out set was found, against 37.5 %. 61 new flaky tests went undetected in 50 plain re-runs.
  - Scope: 11 Android GUI apps, concurrency and timing flakiness only.
  - It supports "re-running without load misses failures that appear under load". It does not support anything
    about running alone.
- **Eck et al. 2019 restored**, PARTLY. ESEC/FSE pp.830-840, DOI 10.1145/3338906.3338945, arXiv 1907.01466v1,
  sha256 1eb761c061cdc504.
  - Production-code origin is a MINORITY in every category: 34 % of 61 concurrency cases, 15 % of 14
    resource-leak cases. 24 of 248 responses turned out to be permanent failures.
  - Scope: Mozilla only.
  - Read: a flaky-looking red is SOMETIMES a real fault, never "often".
- **BISCEPTER restored**, SUPPORTED as a PREPRINT; no peer review is indicated, so it is not grade A. Gao, Wüst,
  Jiang & Su, arXiv:2610.02995v1 (2 October 2026), sha256 07b6dba49c337688.
  - It selects a weighted-median pivot "while preserving the same good-bad oracle and interface as standard
    bisection", and falls back to the median (sections IV-A and IV-C).
  - It ASSUMES a deterministic, monotonic oracle (sections II-A and IV-D). Flaky oracles are never treated, and
    the evaluation is trace-driven simulation. This estate's gate reds can be flaky, so the S arm inherits an
    assumption the source does not cover.
- **Bentley and Yao 1976 stays NOT USED.** IPL 5(3):82-87, DOI 10.1016/0020-0190(76)90071-5; only a garbled 1975
  OCR preprint is open. It is cited only to name the method.

What moves, read in place:
- **"Do not build an alone re-run" loses its literature leg.**
  - Lam ISSRE does not say isolation hides load reds. If anything it recommends isolation first for debugging.
  - Shaker says that re-running WITHOUT LOAD misses load reds, which bears on any plain re-run, alone or not.
  - What stands: Parry 2025 (reruns under load are not independent) and the gate-hours cost.
  - The decision is therefore a cost judgement, not a finding from the literature. The note reported it to
    amos-assistant in that form.
- The provisional "keep an unpersisted FOLD turn blocking" stands on Haben 2023 and Lam OOPSLA 2020 (a later
  change can introduce flakiness), with Eck read as "sometimes".
- The arms' scores are the gate's own measurement and do not move.
