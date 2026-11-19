# R-CL878 — a close's red-cause localisation is uncosted, unshared and unbounded (F233 / CL-878)

Session A13, worktree wt-A13, 2026-11-19. Drill: FIX_DRILL.md. Claim taken at 37025b4a (red_cause.py,
red_cause_probe.py, tools/handoff_check.py; all three unchanged since research, at the live head a177b611).
`scripts/fix_loop.py take CL-878` REFUSED ("not a live row in the queue (state absent); only the checker opens
rows"): a door-logged row is taken by its hand (F233#1, handed 2026-11-19 by amos-assistant), as A12 took CL-874.

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, CL-878: *"A close's red-cause localisation
bisects a window of hundreds of commits per red (389 to 916 measured), one pytest in a fresh clean worktree per
probe ... and is now the bulk of a long close's hours; the close prints no time per phase, so the cost is invisible
on the record"*. The code: `red_cause_probe.close_causes` logs *"red cause: locating {node} over {n} commit(s)"* with
no time, and `red_cause.MAX_PROBES`'s docstring prices a probe at *"under a minute to a few minutes"*.

1. Own cached data: the close queue's record (`data/governance/close_queue.jsonl`, `close_runs/*.txt`) answers it,
   measured below. The claim holds in part. Localisation is a LARGE share of the long closes (25 to 45% by the
   estimate below), not "the bulk" of every one. The median close with localisation ran 2.12 h, against 1.99 h
   without.
2. The docstring: `red_cause.py` LIMITS says *"The probe budget (`MAX_PROBES`) bounds the cost, not the window"*.
   It bounds the COUNT. A probe of a 2-minute static-scan test costs about 2.5 min, and one of a 285 s test about
   5.5 min, so count is not cost. That is a scope gap, not an explanation (R4 (c)).
3. Provenance and its scope: `research/R-CL599-close-results-reach.md` §4's break test priced the cost at
   *"about 20 s a probe measured, so at most about 20 minutes on a close"*. That 20 s was ONE probe of a fast node
   (the F10 replay). Its scope did not cover a slow node, nor the per-commit selection, which runs before any
   probe. The figure was right for its one measurement and wrong as a bound.
4. Consumer: the close runner's two slots (`close_queue`). Every hour a close localises, it holds a slot.
5. Store: as 1.
6. Ledger: no disposition for CL-878 (logged 2026-11-19 by A9; not folded).

## Measured (own stores; `research/measure_cl878_close_localisation.py`, read-only, re-runnable)

Over the live tree's queue record, 2026-11-06..19:

| What | Figure |
|---|---|
| finished runs / with localisation | 114 / 42 |
| median hours, with / without localisation | 2.12 / 1.99 |
| reds located; window size min / median / max | 94; 18 / 165 / 916 commits |
| test-cause labels | ENV 46, UNKNOWN 64 (55 of them "over the 4-red budget"), PEER 31, OWN 1 |
| probes, total; per located red, median | 592; 2 (most reds read ENV at the head probe) |
| **turns located that an EARLIER finished run had already located (same node, same commit)** | **13 of 32** |
| **probes spent re-locating them** | **224 of 592 (38%)** |

The repeats are the same few peer turns, located again by close after close. `test_protocol_lens.py::test_k17...`
was located to b5ca0201 in 14 to 15 probes by F125-200, F169-201 and F96-191. `test_cl351_cache_pair_journal...` was
located to bd42c7ad in 20 to 22 probes by F142-139, F114-135, F96-136 and F175-137.

Per-probe cost, measured on this tree (2026-11-19):
- `vault_path.committed_copy` (one vault clone): 11.9 s.
- The linked checkout: 4,000 files outside data/ and artifacts/, about 630 MB; about 20 s by a `git archive`
  extract of the whole tree (902 MB, 32 s).
- pytest start: about 3 s.
- The red node itself: protocol_lens k17, 2 s; f98 census, 133 s; cl351, about 120 s; test_done_index's red node,
  285 s.

`test_select.select` is called once per window commit FOR EVERY RED, recomputing the same answer: 1.5 to 1.7 s a call
warm, 22 s cold. At about 350 code commits that is about 9 min a red, or about 37 min for a 4-red close, before any
probe runs. That silence is what follows the PREVIOUS red's "locating" line, which is where the fault's
"still in that one localisation" reading of F80-203 came from (it cannot tell selection from probing).

Estimate for the long runs: F142-139 made 59 probes, about 2.5 min each, so about 2.5 h; selection for 4 reds adds
about 0.6 h; together about 3 h of 12.5 h. F114-135 made 61 probes, about 2.5 h of 6.5 h. Grade D; the output
carries no timestamps, so this is an estimate and not a reading.

## Differential

- **G1 (the row's own reading): localisation is the bulk of a close's hours.** Against it: the medians (2.12 h
  against 1.99 h) and the estimate (25 to 45% on the long runs). It is a large share on the tail, not the bulk.
  The rest is checks T and G (R-F140-close-cost §2: about 7.7 slot-hours a side for gates).
- **G2: the cost is invisible.** No time is printed for any phase, so G1 cannot be read from the record, only
  estimated. Confirmed by reading every run file.
- **G3: localisation does the same work again.** Selection runs per red per commit; a turn proven by one close is
  re-bisected by the next (38% of probes). Confirmed by measurement.
- **G4: count is not cost.** `MAX_PROBES` bounds probes, and the probe cost runs from about 35 s to about 5.5 min.
  Confirmed. A time bound would be a NEW NUMBER in the path that decides labels, and labels decide CL-611's rerun
  eligibility.

What separates them: the record (G2, G3 measured), the docstrings (G4), and the medians (G1 is partial).

## Gap (R3)

**Missing:** (a) a record of what localisation costs, per red and per close, in the close's own output; (b) any
memory of a turn already proven, inside a close (selection) or across closes (the turn itself). **Today, without
them:** every red re-runs the selector over every window commit, every close re-bisects turns that peers' closes
already located, and nobody can read from the record how long any of it took.

**What the mechanism does that the check does not require:** the hint is re-proved at this close's own commits (the
pair and its confirming re-run), so a turn that does not apply here falls through to the unchanged bisection. It
also works past the bisection budget: a window over 1,000 commits that today reads UNKNOWN "over the budget" can
still be located when a proven turn applies to it.

## Classification

Governance tooling. No money, venue order, universe, compliance, append-only rewrite or external send.
`HINT_PROBES` = 4 is structural (the pair and its one confirming re-run, the same guard bisection already uses),
not a tuned figure. **A wall-time budget on localisation is NOT built.** It would be a new number deciding labels,
and labels gate CL-611's ruled re-run. It is proposed to Hussain below.

## Pre-mortem: "this failed in a month: why?"

1. A hint named a wrong commit. Guarded: a hint is never accepted without its pair reading green then red, twice,
   at this close's commits (H1, H4, plant H5).
2. The record of earlier causes was read from a torn or partial close row. Guarded: `close_queue.fold` already
   tolerates torn rows; a hint is only a guess to test.
3. A stale hint on every red cost MORE than today. Bounded: at most `HINT_PROBES` more probes per red (H3).
4. The timing lines broke a reader of the close output. Guarded: they are plain `  red cause:` lines, the prefix the
   queue already ignores; `RED CAUSE ` lines keep their shape and gain one key, `seconds`.
5. Selection memo returned a stale selection. It is per close, keyed by commit sha. A commit's paths cannot change.

## Research (graded)

| Grade | Source | What it says here |
|---|---|---|
| A- | Henderson, Dorward, Nickell, Johnston, Kondareddy, *Flake Aware Culprit Finding*, ICST 2023 Industry (Google; research.google/pubs/pub52048) | culprit finding as Bayesian search with PRIOR information over the commits, robust to flakes. A proven earlier turn is the strongest prior there is. Kept: try the prior first, keep the flake guard. Not built: the full Bayesian search (R-CL599 §6's E item stands) |
| A- | Najafi, Rigby, Shang, *Bisecting commits and modeling commit risk during testing*, ESEC/FSE 2019, DOI 10.1145/3338906.3338944 | predicting the likely culprit and testing it first (TestTopK) cuts executions on failing batches. Kept: test the likely commit before bisecting |
| A- | An and Yoo, ESEC/FSE 2021 IVR (graded in R-CL599 §2) | filtering commits by what the test reaches cuts the search. Unchanged; the memo keeps its answers, it does not change them |
| B | Trunk merge queue changelog, 2026-01-02, "test caching for batch failure isolation" (a vendor documenting its own product, which it sells) | reuses results already run during isolation instead of rerunning them. Shaped the per-close selection memo |
| A- | Haben et al. 2023 (graded in R-CL599 §2): **argues the other way** | reusing a label instead of judging each failure excused about 76% of fault-triggering failures. Applied directly: a hint is never a label. It is re-proved by probes, and the plant H5 shows what reuse-by-label would do |

## Reconciliation

- **Code:** bisection from scratch per red; selection per red; no timing; `MAX_PROBES` counts.
- **Vault/record:** CL-599's break test promised about 20 min a close. CL-611's ruled re-run reads labels
  (PEER/ENV), so anything that changes labels touches a ruling.
- **Research:** prior-first culprit finding (Henderson, Najafi) and never-reuse-a-label (Haben) agree once the
  prior is re-proved.
- **Why they disagree:** the 20-minute figure is a stale document. Its one fast probe was taken as a bound (cause:
  an assumption scoped to one measurement). The build changes no label's meaning. It reaches the same label in fewer
  probes or, past the budget, a located label where today reads UNKNOWN.

## Pre-registration (committed with `scripts/mc_cl878_turn_hint.py` before any build code)

The gate's docstring carries H1 to H5 verbatim, with its seeds 878 and 20261119 and a fresh day seed. The build is
adopted only if H1 to H4 pass on the shipped `find_turn` and the plant is RED on H5. Then:
`red_cause.find_turn(..., hint=)`; `locate_test_red(..., hint_sha=)`; in `close_causes`, the selection memoised per
commit, hints read from the queue record's earlier causes (a located test cause naming a commit in this window,
plus that commit's first parent as an event so the pair is exact), elapsed seconds and probe counts per red on the
log line and on the cause, and a closing line with the localisation total. In `tools/handoff_check.py`, UTC phase
stamps at the edge (the clock is read there and threaded in, S8).

## Break-test (seven items)

| Hazard | Reading |
|---|---|
| reused holdout | no fitted parameter. The MC worlds are generated; the measurement is the record's own |
| hindsight labels | a hint comes only from runs FINISHED before this close starts, and is re-proved at this close's commits |
| small N per cell | 2,000 worlds per cell; H1 is judged on combined standard errors |
| uncounted trials | every gate run is stated in the results section below, the first included |
| cost differences | a bad hint costs at most 4 probes (H3); a good one saves 8 to 16 |
| a settled ruling it re-opens | none. R-F91-7 stands (a cause excuses nothing); CL-611's eligibility rule is untouched; a time budget is NOT built, because it would be one |
| an existing module it duplicates | none. The hints come from `close_queue.fold`'s causes and no store is added; the probe is `default_probe`; the selector is `test_select` |

**Proposed, not built (Hussain's):** a wall-time budget on a close's localisation (for example, stop starting new
reds after a set time and read the rest "not located: over the time budget"). It would change labels, and so
CL-611 eligibility. The timing lines this build adds are the evidence for setting one.

**Agreement:** see the section of that name, appended after the build.

## Results after the build (2026-11-19, appended; nothing above is changed)

**Plants on HEAD a2711644, before the build:** 15 of the 17 nodes in `tests/test_cl878_close_localisation_cost.py`
FAILED (every RED plant and its satellites: `hint` and `prior_causes` did not exist), and both GREEN twins
PASSED (`test_twin_bisection_without_a_hint_is_unchanged`, `test_twin_close_causes_names_the_peer_turn`). **After:**
17 collected, 17 passed.

**MC gate, every run counted:** run 1, seeds 878 and 20261119: PASS, no H1 to H4 failure in any of 18 cells. Run 2,
`--plant`, seed 878: H5 RED as required; the plant named the wrong commit in 100% of wrong-hint worlds in every cell,
against bisection's 0 to 5.65%. Run 3, fresh seed 2026111916 (the run day 20261119 is already a fixed seed, so the
hour was appended): PASS. Readings (seed 878):
- With a correct hint, a red costs 6.0 probes at flake 0, against bisection's 9.7 / 11.7 / 13.3 at n = 50 / 200 / 600.
- A wrong or near-miss hint costs at most 4 more probes than bisection's maximum (H3), and names no wrong commit at
  flake 0 (H4).
- At flake 0.10 the correct-hint arm names the wrong turn LESS often than bisection (1.1 to 1.95% against 3.5 to
  5.65%), since it never walks the long chain a flake can derail.

**Replay on the record (no new probes):** the 13 repeated turns cost 224 probes. Re-proved as hints they would
cost 13 x 6 = 78, so about 146 probes (25% of the record's 592) are saved. At about 2.5 min a probe for these
nodes (f98 census, cl351), that is about 6 probe-hours over 2026-11-10..19. Selection falls from (reds x commits)
calls to (commits). On F142-139's 4 reds over about 300 commits, that is about 1,200 calls down to about 300,
roughly 24 minutes at 1.6 s a call.
Every one of the 13 repeats lay inside the later close's window, since that close located it there. **Not
replayed:** a real probe at a real pair. The probe makes a git worktree, and in this estate a session makes one
only through `tools/worktree.py`; the MC and the git-fixture tests drive the shipped functions instead.

**Agreement:** the three legs agree on the mechanism and disagree on one figure. The code re-did work (selection
per red, bisection per close). The record measured it: 38% of probes, and the time per red invisible. The research
(Henderson; Najafi) says test the likely culprit first, and Haben says never reuse a label, and the build does both.
**The disagreement:** the fault row reads localisation as "the bulk" of a long close. The record supports 25 to 45%
on the long runs and almost nothing at the median (2.12 h against 1.99 h). The rest of a long close is checks T and
G, which this build does not touch. The phase lines this build adds are what will settle the split; until a
week of them exists, the 25 to 45% is an estimate (grade D), not a measurement.
