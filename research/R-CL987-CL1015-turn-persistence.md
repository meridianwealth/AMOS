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

**Agreement:**
*(appended after the build)*
