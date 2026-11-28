# R-CL658 — the live dispatcher, stages (a) and (b): the next approved cluster, and the hand in one act (F160, CL-658)

*Session A10, 2026-11-11. Handed by Hussain in the assistant session ("okay give it to A10 to build it"), relayed by
amos-assistant. The measurement behind the design is `research/R-LIVE-DISPATCHER.md` (commit 48ae51a3); this note
records the build, what it found that the research did not, and its own simulation. Grades as addendum 411: **A**
peer-reviewed and replicated, **B** practitioner and self-published (what is sold, named), **C** anecdote, **E**
worth pre-registering; figures **D** (our measurement) or **E** (a priori).*

## Route (R4)

The claim: *"a free session waits for a person to hand it the next cluster"*, with its file and quote:
`research/R-LIVE-DISPATCHER.md` section 1, *"five sessions submitted closes between 15:13 and 15:56 and none had a new
hand by about 16:05, so the latency is at least 0.8 h"*. Step 1 (our cached data) answered it: the assistant's
hand times and the close queue's submission times. Steps 2 to 6 were read for the mechanism, not the claim: the
board (`adaptive_apex/governance/assignments.py` `hand`) writes a hand only when a person types it;
`tools/fold_clusters.py` `build_waves` orders the clusters but hands nothing; no record holds an approved batch.
Step 6 found the two design rulings unanswered (section 8, Q1 and Q2 of the research). External research (step 7)
was the research note's.

**A document claim the code contradicts, found at step 2.** The research's inventory reads: `tools/hooks/session_start.py`
*"prints binding, open hands, progress, rules at startup, resume, clear and compact"*. The hook's own wiring,
`.claude/settings.json`, carries the matcher `"startup|resume|compact"`, and `research/R-F121-agent-law-hooks.md`
records it as ruled: *"The SessionStart matchers are the ruled three; `clear` and `fork` are not presented."* So the
research's Q2 design, *"on his `/clear` the hook prints the hand"*, would print nothing. Clause (a): the
contradiction is the finding. The cause is an inventory row that described the intended behaviour, not the wired one.

## Differential

1. **The pick rule is the gap.** Separated by the research's paired simulation: a ready-first pick is −2.3%
   makespan against wave order, CI [−3.7, −0.9]%, and starves clusters (D). Rejected as the gap.
2. **The hand latency is the gap** (the human loop: the close is submitted, the brief is pasted, the hand and the
   tree are recorded). −8.5% to −11.6% at 0.75 to 1.0 h (D, research), re-measured here (Simulation). **Taken.**
3. **The claim waits on the bookkeeping files are the gap.** 35 of 38 claim waits (D, research). Real, and the
   research names its fix as stage (c), "the close does the fold", which changes the close's check R. Out of this
   hand's scope by the brief; untouched.

## Gap (R3)

**Missing:** (i) a record of what Hussain approved to be handed, so every hand is a relayed message; (ii) an answer
to "what should this free session take next" that is not the assistant reading `--waves` by hand; (iii) the hand
as ONE act (today: `tools/worktree.py add`, then `tools/assignments.py hand --tree`, then the brief pasted); (iv)
anything that tells a cleared session what it was handed. **What the system does today in their absence:** the
assistant composes each hand from the board and the waves, Hussain relays it, and a session learns it from the
pasted brief.

**What the mechanism does that no check requires:** it reads the close queue to decide FREE (a session with a
submitted close is free, one whose close came back red is not); it forecasts the build-start claim against the
claims held now and names the holders of the fold's bookkeeping files; it keeps or adds the session's own
worktree and syncs a kept one; it reads A4's in-flight `fold_clusters.next_view` (CL-645) once it lands, so the
dispatcher and `--status` cannot order the waves differently.

## Classification

No money, venue order, universe, compliance, section 51 or 46.3 amendment, append-only rewrite or external send. No
number enters a decision path: the pick is an order, not a threshold. **Two choices are Hussain's** (the research's
Q1 and Q2), built as the brief's stated defaults and PROVISIONAL:

- **R-CL658-1, the approved batch's form.** A dated, ordered list of cluster keys with his word quoted verbatim, in
  `data/governance/dispatch/batches.jsonl`, appended through `tools/dispatch.py batch approve` by amos-assistant
  alone: the writer refuses any other declared Claude Code session, and allows an act from no Claude Code session
  (his own terminal), as `session_binding.actor_refusal` does. The newest standing batch governs; a batch is never
  rewritten, only withdrawn with a reason. The dispatcher never hands outside it.
- **R-CL658-2, what starts a session.** `/clear`, then the session begins with `/build-method`, whose tool
  (`tools/build_method.py`) now prints **YOUR NEXT CLUSTER** for a dispatched hand. The start hook prints the same
  line at startup, resume and compact. **Changed from the brief's default**, which had the hook print it after
  `/clear`: the hook does not run on `/clear` (Route), and adding `clear` to its matchers would re-open R-LAW-1's
  ruled three and write `.claude` settings, both his. The skill route needs neither.

## Pre-mortem

Assume it failed in a month. (1) Sessions were handed clusters whose claims waited for hours: the forecast says so
at hand time and the session researches while it waits, but nothing re-picks; stage (c) is what removes most such
waits. (2) A cleared session never saw its hand: it did not start with `/build-method`; the OPEN HANDS line still
names the cluster at the next startup. (3) The batch went stale and the dispatcher handed nothing: correct by
design, and `next` says why. (4) Someone wrote the batch file by hand: the writer is the only refusal; a raw edit is
not prevented, and the batch's quote is the audit (a limit). (5) A dispatched session was bound to the shared tree:
the one act never hands into the shared tree; it adds the session's own worktree first (28.F).

## Research, graded

| Grade | # | Source | Finding |
|---|---|---|---|
| A | 1 | Graham, *Bounds on multiprocessing timing anomalies*, SIAM J. Appl. Math. 17 (1969) | list scheduling: any idle machine takes the next task of a fixed priority list; makespan within (2 − 1/m) of optimal, with no barrier |
| A | 2 | Valiant, *A bridging model for parallel computation*, CACM 33 (1990) | a barrier makes every superstep wait for its slowest member: the cost the research measured as −42% |
| A | 3 | Blumofe and Leiserson, *Scheduling multithreaded computations by work stealing*, JACM 46 (1999) | idle workers PULL work; provably efficient. The dispatcher's "a free session pulls the next approved cluster" |
| A | 4 | **Contrary:** Smith, *Various optimizers for single-stage production*, Naval Res. Logistics Q. 3 (1956), and the starvation and aging treatment in Silberschatz et al., *Operating System Concepts* | a smarter pick (shortest or ready first) beats first-come on mean flow time; a priority pick starves without aging (It argues the other way and was tested: on MAKESPAN the research measured −2.3% only, and starvation. Our port found no gain either (D 20.5 h vs M_fast 20.2 h)) |
| B | 5 | Anderson, *Kanban* (Blue Hole Press, 2010) | a pull system works only with an explicit, written policy of what may be pulled (The author sells Kanban training and consulting. It shaped R-CL658-1: the batch is the written pull policy) |
| A | 6 | Claude Code hooks reference, as read in `research/R-F121-agent-law-hooks.md` (2026-10-28) | SessionStart matchers include `clear`; the estate wired and ruled three, not `clear` (for what runs; the ruling is R-LAW-1) |

## Reconciliation

Code, vault and research agree that the pick should be wave order, that the claim at build start is the safety
layer (`fold_claims.decide`), and that a session works in its own tree (28.F). **They disagree once:** the research
note says the start hook runs on `/clear`; the code and the ruled R-LAW-1 say it does not. The cause is a stale
inventory row (it described the intended behaviour). Resolved by moving the announcement to the skill's tool,
which every build already begins with (addendum 1134's route, CL-646), rather than re-opening R-LAW-1.

## Measured on this tree

- `tools/dispatch.py next --session A3` against the live records: 8 s; no batch stands, so it names that and hands
  nothing.
- A scratch batch of five keys in reversed wave order, against the live board, waves and claims (a scratch live
  root): it picked **F84-QUOTE-SAMPLER-SESSION (wave 5)** over earlier-listed keys; skipped F12 as *OPEN to
  adaptive-apex-oneclick-prod-2f*; forecast the claim would **WAIT on A7/F98-IN-PLACE-STORE-WRITES**; and named
  A4's and A6's holdings on `fold_clusters.py`, `id_registry.py` and `test_one_register.py` as the fold's waits.
  A batch whose keys were all done or held read *"has nothing left to hand"*.
- `.claude/settings.json`: both SessionStart entries carry `startup|resume|compact` (pinned by
  `test_twin_the_hooks_ruled_matchers_do_not_include_clear`).

## Simulation

`scripts/mc_live_dispatcher.py`, ported from the research's scratch simulation and run THROUGH the shipped
`dispatcher.pick_next` (I5). World: the research's snapshot (58 clusters, 8 ruling-blocked, waves
[10, 5, 5, 4, 1, 19, 4, 2]), S = 10, 60 paired seeds; parameters and their bases in the script's docstring.
Artifacts under `artifacts/live_dispatcher_2026-11-11/`.

| run | W barrier | M today | M_fast (the build) | D ready-first | M_fast vs M, mean [95% CI] | verdict |
|---|---|---|---|---|---|---|
| fixed seeds | 47.2 h | 24.5 h | 20.2 h | 20.5 h | 14.5% [12.4, 16.6] | GREEN |
| fresh seed 7 | 48.1 | 24.2 | 19.9 | 19.9 | 16.8% [15.0, 18.5] | GREEN |
| `--live` (46 clusters, 8 blocked) | 40.9 | 21.3 | 19.2 | 19.2 | 10.2% [8.4, 12.2] | GREEN |

Plants, each RED on its own invariant only: `--plant-ignore-batch` (I1: 652 out-of-batch hands under M_fast, 2,370
under W, over a 15-cluster batch); `--plant-lifo` (I2: 659 starvation violations under M_fast); `--plant-no-latency`
(I3: the interval is [0, 0]); `--plant-honour-system` (I4: 590 overlapping concurrent builds under M_fast).

**Where the port disagrees with the research, stated:** (1) the gain is 14.5% at 1.0 h against the research's
11.6%, and 10.2% on today's live register; the port models the bookkeeping only as a 5-minute fold lock, not as
claim waits. The research's 15% bar is reported, never gated (`bar_15pct_met` is false at the fixed seeds).
(2) Ready-first starved NO cluster in the port, against 0.10 to 0.15 a run in the research: wave-mates' declared
touch sets are disjoint here, so a skipped cluster is rarely skipped twice. **The recommendation does not move**:
ready-first is no faster either (20.5 h against 20.2 h), and ties go to the simpler practice. The I2 plant was
therefore changed from ready-first to a newest-first pick, which is a real starvation fault; that change is
recorded as a trial.

## Break-test before adopting (addendum 411's seven)

- **Reused holdout:** none; the gate runs fixed AND fresh seeds, and the live register.
- **Hindsight labels:** the world is the research's 2026-11-11 snapshot, fixed before this build; `--live`
  re-derives it from the register.
- **Small N per cell:** 60 paired seeds; the durations rest on n ≈ 9 hands (the research's limit, carried).
- **Uncounted trials:** two gate runs before these were void (a cluster was marked finished at hand time, and a
  ruled cluster was never re-packed into the waves), both fixed and re-run; the I2 plant changed once (above).
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. R-LAW-1's three matchers are untouched (the reason the announcement moved
  to the skill); Hussain's 2026-10-19 "no" to a blanket lift holds, because a batch is one approval of named
  clusters, quoted; addendum 1134 and 28.F are kept (asks go through amos-assistant; the one act adds the
  session's own tree and never hands into the shared tree).
- **An existing module it duplicates:** none. `build_waves`, `claim_units`, `fold_claims.decide`,
  `worktrees.add` and `sync`, `assignments.hand` and `close_queue.fold` are called, not copied; the wave view
  routes through A4's `next_view` once it exists. `tools/capability_inventory.py --check dispatch` found nothing.

## Suite (closure set, `test-select-4`)

Before, at the base 9483a973 in a scratch export: the 11 pre-existing test files the change reaches, **237
collected, 237 passed**. After, in `wt-A10`: 12 files, **282 collected, 282 passed**, the delta being the 45 tests
of `tests/test_cl658_live_dispatcher.py`. The ten census tests that walk every gate and store writer: 192 passed.

## Agreement

**Agreement:** code, ruling and research agree on wave order as the pick, the claim as the safety layer, and the
session's own tree; they disagreed on whether the start hook runs on `/clear`, which the code and R-LAW-1 settle
(it does not), so the announcement is carried by the `/build-method` skill's tool, and the hook carries it only at
startup, resume and compact.

## Limits

- The batch file is refused only through the writer; a raw edit of the live store is not prevented.
- The forecast is at basename level, conservative on a shared basename, and is never a decision.
- Nothing re-picks a session whose claim waits; the dead-holder sweep of the research's section 3 is not built here.
- Stages (c) and (d) are not built.

## Dated note, 2026-11-11 — R-CL658-2 RULED option (b)

Hussain ruled R-CL658-2 in the assistant session, "yes to both", option (b), against this note's recommendation (a)
(ledger note under addendum 1151, 6d1c4bc1), and said "yes" at A10's terminal to A10 making the settings write.
`.claude/settings.json`'s session-start entry now carries `startup|resume|compact|clear`; the close-rearm entry keeps
R-LAW-1's three, because the dispatch line does not need it. After /clear the start hook prints YOUR NEXT CLUSTER by
itself; `tools/build_method.py` still prints the same line where every build begins. The pin moved with it:
`test_the_start_hook_runs_on_clear_so_a_cleared_session_reads_its_hand` (the session-start entry has `clear`) and
`test_twin_the_rearm_hook_keeps_r_law_1s_three_matchers` replace the test that pinned its absence. Expected and
not a defect: `repo_watch` fingerprints the hook settings and will read the change as HOOKS_CHANGED on the next run.
The Gap, Classification and Agreement sections above are left as written: they record what was true and recommended
before the ruling.
