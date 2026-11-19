# R-CL874 — the commit route starves under load (F232 / CL-874)

Session A12, worktree wt-A12, 2026-11-19. Drill: FIX_DRILL.md. Claim taken at
c855a88b, tree synced to ed9010f2 (no surface file changed between them).

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/safe_commit.py`
`land`: *"a HEAD that moved in the meantime REFUSES rather than reverts"*, and the
refusal *"{branch} MOVED since {expected} — nothing landed ...; re-run on the new
HEAD"*. The fault row (vault `05-build/open-items.md`, CL-874): *"with 15 sessions
landing about once a minute a large commit can be refused indefinitely"*.

1. Own cached data: the working line's own log (measured below) answers it. The
   claim holds.
2. The docstring of `safe_commit`: the CAS is described as a safety property. Nowhere
   does it say how a refused caller ever wins, so silence answers nothing (R4 (b)).
3. Provenance and its scope: `research/R-F21-commit-route.md` §6 read Kung & Robinson
   1981 §7, *"in an optimistic approach, the major difficulty is starvation, which can
   be solved by using locking"*, and recorded it as AGAINST with *"the claims ledger is
   the lock"*. Its scope was wrong. The claims ledger locks FILES. Two commits with
   disjoint files still race on the one branch ref, and that race is the starvation.
   `research/R-GIT-MULTI-AGENT-AND-LIVE-PROMOTION.md` line 298 says *"Landings stay
   serialised by the route's moved-HEAD refusal, as now."* A refusal is not a
   serialisation. Nothing orders the retries.
4. Consumer: every session's landing. amos-assistant measured lost races today: A3 ~25,
   A9 18, A8 15, A10 4, its own door commit 4. Its message also reports three
   "exclusive windows" granted by message that in-flight retry loops breached.
5. Store: the git log (below).
6. Ledger: no disposition exists for CL-874 (logged 2026-11-19 and not folded).

The step that answered is 1/5, the own store. **The defect claim SURVIVES.**

## Measured (own stores, this tree)

- **Landing rate.** Derived from data: `git log --since 2026-11-19` on
  `m14/kc4-spa-and-library-backtesting` gives 147 landings, 12:00Z-hour 45, other busy
  hours 27-34. The median gap is 79 s (p25 55, p75 114), and 55.5% of gaps are under
  85 s. Of 154 landings to 14:40Z, 38 carry the ledger, 71 carry `.py`, and 45 are
  other.
- **Check window W.** Measured with the scratchpad profiler, which calls the route's own
  functions on blob-only plans and never lands or pins.
  - A `.py` commit (`safe_commit.py` + 1 line): `plan` 1.1-1.4 s, **census 42.7-43.7 s**,
    git_env 0.02 s, landed imports 9.7-10.0 s.
  - A ledger addendum (a HEAD-bytes blob + 7 lines): **`plan` 58.6 s**, ledger proof 3.1 s.
    cProfile puts it in `difflib.find_longest_match` called from `plan`'s `+a -r` count.
    That count runs `SequenceMatcher` UNTRIMMED over the 104k-line ledger, although
    CL-755's `align` (same module) trims the common head and tail for exactly this reason
    (*"the untrimmed diff did not finish a 400-commit replay in 590 s"*).
    `lost_lines` has the same untrimmed diff and runs only when `base != expected`.
    That is the retry case, so a retry is SLOWER than the first try.
  - The census (`commit_guard.census_regressions`) runs the whole-tree census twice, once
    on HEAD and once on the commit's tree. The census is per file: each finding is a
    function of one file's text and `gate_report`'s declarations
    (`record_writers`, `redirect_records`, `in_place_writers` each loop
    `for rel, s in sources`). So `after - before` can only differ on the commit's own
    files, unless the commit changes `gate_report` itself.

## Differential

- **G1: no ordering among landers.** The route has no turn. Its validation window is its
  whole check, so success is about exp(-rate·W), and each retry pays W again.
  Evidence for it: P0 in the simulation reproduces the fault (below). Under it, SHORTER
  W helps but does not end starvation as sessions are added.
- **G2: the check is needlessly slow.** W is ~55-66 s where ~10-16 s is attainable.
  Evidence: the census and the untrimmed count are 43 s and 55 s. Under G2 alone, a turn
  is unnecessary.
- **What separates them:** the simulation at 3× load. Shrink alone (P0 with short W) still
  refuses. A turn alone (P1, P3u) convoys and the queue diverges. Only the pair holds.
  **Both are real, and G1 is the gap. G2 is what makes the turn's hold short enough not
  to convoy.**
- Rejected: **G3, "callers should back off"**. A backoff in the caller still loses every
  race whose W exceeds the gap. And as the assistant measured, a hold granted by message
  cannot stop a loop already running.

## Gap (R3)

**Missing:** a TURN in the commit route. A landing acquires an exclusive, cross-session,
crash-released turn before it plans, and holds it through plan, checks and CAS, so no
other route landing can move the line under it. **What the system does today in its
absence:** it plans, checks for ~55-66 s, CAS-refuses on any peer landing, and hands the
retry to the caller. The caller re-runs everything against the new head, slower on a
retry because `lost_lines` runs untrimmed. Built and tested work sits uncommitted in a
worktree.

**What the mechanism does that the check does not require.** It names the holder (PID,
session, start) to every waiter. It bounds the wait and refuses with the holder named,
never hanging. It is released by the OS on a crash. It covers every repository the
route lands in (the vault through `--repo` takes that repository's own turn). It says
when a CAS still fails inside the turn, which means a mover OUTSIDE the route, and it
names that. It also shrinks the check (per-file census, trimmed counts), which every
landing gains, turn or not.

## Classification

Governance tooling. It involves no money, venue order, universe, compliance, §51/§46.3
amendment, append-only rewrite or external send. It puts **no number in a decision
path**: the turn's wait bound and poll are tooling constants, chosen a priori below. It
does not park.

## Pre-mortem — "this failed in a month: why?"

1. A holder hangs inside the turn, for example the import check at its 120 s budget or a
   wedged git, and every landing waits. *Mitigation:* the OS releases a dead holder. The
   waiter names the holder's PID and start, and refuses after the bound instead of
   waiting forever. The landed-imports budget already bounds the slowest leg.
2. The turn lives where some sessions do not look, so two turns exist. *Mitigation:* it
   is keyed to the repository's `git rev-parse --git-common-dir`. That is one directory
   for the main tree and every worktree. The tests prove a worktree and its main tree
   resolve the same lock.
3. The per-file census disagrees with the whole-tree census in some case not foreseen.
   *Mitigation:* the full census still runs whenever `gate_report` is in the commit. A
   replay over history compares both readings (pre-registered I4).
4. A mover outside the route (a hand `update-ref`, a promotion) still moves the line
   inside a turn. *Mitigation:* the CAS stays, the refusal names "outside the turn", and
   `HC.governance.commit_route` already names commits without the trailer.
5. Dry runs take the turn and block landings. *Mitigation:* a dry run never takes it.

## Research (graded)

The research leg was run 2026-11-19. **Every A quote below was read second-hand**: the
primary PDFs are image scans the fetcher could not extract, so the quotes come through
course notes or a reviewer's blog. That is stated rather than hidden.

| G | Source | Claim | Quote (as fetched) | Used how |
|---|---|---|---|---|
| A | (read 2nd-hand) Kung & Robinson 1981, ACM TODS 6(2) 213-226; via Brewer, Berkeley CS262 notes | optimistic validation starves long transactions; remedy is a lock | *"Gives rise to starvation"*; *"Solve by having starving transaction write-lock the whole DB!"* | FOR the turn. F21 read the same passage and scoped it to files |
| A | (read 2nd-hand) Agrawal, Carey & Livny 1987, ACM TODS 12(4) 609-654; via Acolyer | with limited resources blocking beats restart; **OTHER WAY:** at low utilisation restart wins | *"a blocking algorithm like dynamic two-phase locking is a better choice than a restart-oriented"*; *"if utilizations are sufficiently low, a restart-oriented algorithm becomes a better choice"* | Both halves are used. Our restart cost is W of CPU and a human's attention, and our utilisation is not low: 45/h × 60 s = 0.75 of the line |
| A | (read 2nd-hand; classic, no replication found) Blasgen, Gray, Mitoma & Price 1979, SIGOPS OSR 13(2) 20-25; via Acolyer | a hot lock forms a stable convoy behind the slowest holder | *"This is a stable phenomenon: new processes are sucked into the convoy"* | AGAINST a turn with a long hold. Reproduced by P1/P3u below; this is why the shrink is part of the build |
| A | (A-, read 2nd-hand; one company) Ananthanarayanan et al. 2019, EuroSys (Uber SubmitQueue) | a serial queue keeps the line green and caps throughput | *"This approach does not scale as the number of changes grows"* | Our hold is ~10-16 s, not a 30-min build: utilisation 0.15 at 1×, ~0.45 at 3× (simulated) |
| B | (GitHub sells the merge queue in paid plans) GitHub docs, "Managing a merge queue" | validate on base + changes ahead; capped concurrency | *"A merge queue creates temporary branches with a special prefix to validate pull request changes."* | Shaped only: a queue validates against the tip it lands on, which the turn gives |
| B | (unpaid maintainers, sell nothing) bors.tech | test the merge result, then copy to main | *"If the staging branch passes, then it is copied to the main branch"* | Same |
| A | (abstract only) Larson et al. 2011, PVLDB 5(4) | **OTHER WAY:** multiversion schemes beat locking for long transactions | paraphrase only | Does not apply: the contention is write-write on ONE ref, which multiversioning does not remove |
| E | own replay | refusal rate against W on our log | — | Run as the simulation below |

## Reconciliation

- **Code** (what runs): a CAS and no turn. `gate_slots.gate_slot` and
  `locked_append._lock` already give a crash-released cross-session OS lock with holder
  records. That is the estate's primitive, and it is REUSED, not duplicated.
- **Vault/ledger** (what was ruled): ARCH-06 §28.F(ii) refuses *"a landing that
  conflicts textually with the working head"*. Nothing rules that a refused landing must
  retry by hand. The turn changes no refusal §28.F names: textual conflicts, claims and
  stale bases are refused exactly as today.
- **Research** (what is known): optimistic + starvation → lock (K&R), with the convoy
  caveat (Blasgen).
- **Why they disagree.** Code and research disagree because of a scoped-away finding,
  F21 §6 reading "the claims ledger is the lock", plus a stale design sentence
  (R-GIT-MULTI-AGENT line 298). That is an assumption the load has since overturned:
  15 sessions, against the handful when F21 was written.

## Simulation

`scripts/mc_cl874_landing_turn.py` runs a discrete-event simulation over one Poisson
arrival stream per seed at the measured rate and class mix, at 1× and 3×. It runs FIFO
and an unfair (random-waiter) arm.

Seed 874, 1× (first run):

| policy | ledger first-run share | max runs | ledger latency p99 | turn wait p99 |
|---|---|---|---|---|
| P0 today | 0.289 | 13 | 897 s | — |
| P1 turn, unshrunk, optimistic first | — | — | 287 s | 146 s |
| P2 turn + shrink, optimistic first | — | — | 106 s | 16 s |
| **P3 turn held through the shrunk check** | 1.0 | 1 | **27 s** | 16 s |
| P3u P3 unshrunk | 1.0 | 1 | 232 s | 177 s |

At 3×, P0 refused 141,922 times for 1,218 commits, and the ledger never landed first
try. P1 and P3u diverge: p99 latency was 40,700 s and 21,739 s. P3's p99 was 46-70 s
FIFO and 51-113 s unfair.

**Reading.** The turn without the shrink convoys, which is Blasgen. The shrink without
the turn still starves at 3×. P3 is simplest and best: one run per commit, nothing
re-checked.

## Pre-registration (committed before any route code)

The build is P3. A landing (not a dry run) takes the turn, a cross-session OS lock under
`<git-common-dir>/amos-landing-turn/`. It holds the turn through `plan`, every check and
the CAS, then releases. The shrink has three parts:

- (a) `commit_guard.census_regressions` reads only the commit's own `.py` files on both
  sides when `gate_report` is not in the commit, and the whole tree otherwise.
- (b) `plan`'s `+a -r` count goes through `align`.
- (c) `lost_lines` trims the common head and tail before diffing.

Constants, chosen a priori:

- `TURN_WAIT_S = 900` s, more than 10× the simulated 3× p99 hold-plus-wait.
- A waiting line at most every 30 s.
- Poll 0.5 s, against a hold measured in seconds.

The criteria, fixed now:

- **I1:** in the MC, P3 at 1× and 3× lands every commit in one run with 0 refusals to the
  caller, on both fixed seeds, FIFO and unfair.
- **I2:** P3 turn wait p99 ≤ 60 s at 1× and ≤ 120 s at 3×.
- **I3 (plant):** P0 at 1×: ledger first-run share ≤ 0.5 and max runs ≥ 5.
- **I4 (equivalence):** on 40 historical commits touching `.py` (newest first from the
  working line, `gate_report` excluded), the per-file census and the whole-tree census
  return the same refusals. A single disagreement FAILS the shrink (a): it is dropped and
  the build ships with the full census.
- **I5:** on the same commits, trimmed and untrimmed `lost_lines` (base = commit^^,
  head = commit^, new = commit) are compared. Every disagreement is printed and read. The
  trimmed form ships only if each disagreement is a line in the common head or tail,
  which the untrimmed diff misaligned.
- **I6 (re-measure):** after the build, W for the two profiled commits is re-measured.
  The pre-registered expectation is a `.py` commit ≤ 16 s and a ledger addendum ≤ 10 s.
  If it is above, the MC is re-run with the measured W and the result recorded whichever
  way it goes.
- **Plants (tests):**
  - RED: two processes land through the route at once against one repository, without
    the turn. One of them is refused MOVED. Run on HEAD and seen to fail the "both land"
    assertion.
  - GREEN twin: the same two processes with the turn. Both land, in either order, and
    the second waited and named the first.
  - Further tests:
    - a worktree and its main tree resolve one turn;
    - a holder that dies releases;
    - a wait past the bound refuses, naming the holder;
    - a dry run takes no turn;
    - a CAS that fails inside the turn names an outside mover.

**Materiality.** I1/I3 are the fault itself. I4/I5 guard the shrink's honesty, and a
failure drops that part of the shrink, never the turn.

## Break-test (seven items)

| item | finding |
|---|---|
| reused holdout | The MC windows are profiled on ONE `.py` and ONE ledger commit. I6 re-measures after the build. The rate and mix are from one day (today's peak), which is stated |
| hindsight labels | none; the plant is the CAS refusal itself |
| small N per cell | 378 commits at 1× and 1,218 at 3× per seed, 2 fixed seeds |
| uncounted trials | P0, P1, P2, P3 and P3u are all reported, with FIFO and unfair arms. P3 was chosen after seeing P2, and that is stated here |
| cost differences | not trading. The cost is waiting, reported as p99 |
| settled ruling re-opened | §28.F(ii)'s refusals are unchanged. The CAS stays as a backstop. CL-275's census rule ("every finding HEAD already carries is inherited") is preserved exactly by the per-file reading, and I4 proves it |
| existing module duplicated | `gate_slots` / `locked_append` provide the lock primitive, and it is reused |

**Agreement:** see the section of that name, appended after the build.

## Results after the build (2026-11-19, appended; nothing above is changed)

- **I1, I2, I3 (MC).** `scripts/mc_cl874_landing_turn.py` PASSES on seeds 874 and
  20261119, FIFO and unfair. P3 lands every commit in one run with 0 refusals. The turn
  wait p99 is 16.5-18.3 s at 1× and 36.4-57.1 s at 3× (budgets 60 s and 120 s). The P0
  plant is RED: ledger first-run share 0.289, up to 13 runs.
- **I4 (census equivalence).** In the replay over the newest 40 working-line commits
  touching `.py` (`--replay 40`), the per-file and whole-tree censuses agree on 40 of 40.
  **Limit, stated:** none of the 40 carried a census finding, so the replay shows only
  that both readings agree on clean commits. The NEW-finding case is shown by the test
  `test_per_file_census_equals_whole_tree_census_on_a_planted_finding`, which plants a
  record writer and sees it refused.
- **I5 (trimmed `lost_lines`).** 0 disagreements on the same 40 commits.
- **I6 (re-measured W, same profiler and commits).**

  | commit | plan | census | imports | ledger proof | total | budget |
  |---|---|---|---|---|---|---|
  | `.py` | 0.96 s | 0.21 s | 9.07 s | — | ~10.3 s | ≤ 16 s, met |
  | ledger addendum | 2.39 s | — | — | 3.23 s | ~5.6 s | ≤ 10 s, met |

  Both totals are before interpreter start.
- **Plants.** `tests/test_cl874_landing_turn.py` has 12 tests, and all pass on the built
  tree.
  - `test_plant_two_landers_without_the_turn_one_is_refused_moved` reproduces the fault
    on the route's own `plan`/`land`.
  - Its twin, `test_twin_two_landers_inside_the_turn_both_land`, lands both.
  - On a HEAD export carrying only the new module and the test, three route tests FAIL:
    `..._takes_the_turn_...`, `..._refuses_when_the_turn_is_not_free` and
    `..._names_an_outside_mover`. That is the fix being needed.
- **Focused set** (`tools/suite_time.py focused --run` over the six changed paths):
  602 passed, 0 failed, 0 skipped. Collected = 602, since no other outcome was reported.

**Agreement:** the three legs agree. The code had no ordering, the research (K&R,
2nd-hand) says optimistic validation starves and the remedy is a lock, and our own
measurement and simulation reproduce the starvation and show the turn ends it.
**Where they disagree:** a turn alone is not enough. The convoy literature (Blasgen) and
our P1/P3u arms both say a lock held across a slow check diverges at load. That is why
the shrink is part of the build and not a later improvement. The one external source
that argues the other way, Agrawal et al. (restart wins at low utilisation), holds for
the quiet hours. The turn costs a free lock about 0 s, so nothing is lost there.
