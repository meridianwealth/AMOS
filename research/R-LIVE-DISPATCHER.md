# R-LIVE-DISPATCHER — handing the next cluster to a free session, measured

*Opened 2026-11-11 in the assistant session (amos-assistant). Hussain's ask, verbatim: "i like the idea of having a live dispatcher, can we look into it thoroughly and see how long it would take to launch it and start using it and also break test the proposal as well and see if it holds". It came after "but if we have 50 there would surely be a better way to do this so rather than waiting we assign the clusters which can get done". The proposal under test is option A of the brainstorm (a live dispatcher), with B (research never waits), C(i) (the close does the fold) and D (forecast touch sets) feeding it. Research only: nothing is built here.*

Grades: **D** our own measurement or simulation · **E** chosen a priori, stated · **A/B** as R-WAVE-CLAIMS.

---

## 1. Answer first

**The proposal holds only in part. The scheduling brain adds almost nothing. What pays is removing the waits around it.**

- **Barrier waves are the big loss.** Holding wave 2 until wave 1 is done is 42% slower than any no-barrier policy (D, this note §5; it replicates R-WAVE-CLAIMS's measured −42%). Today's practice is already close to no-barrier whenever a free session is handed the next cluster at once.
- **A clever "ready-first" pick does not beat simple wave order.** Picking the cluster with no file overlap first, instead of the next one in `--waves` order, is −2.3% makespan (CI −3.7% to −0.9%). That is under the 15% bar. It also raises idle session-hours and starves some clusters (0.10 to 0.15 violations a run, against 0 for wave order). **Ready-first is refuted as the policy.**
- **The real cost is hand latency, the human loop.** The loop is: the session submits its close, Hussain clears it, pastes the brief, and the assistant records the hand and tree. Measured today, five sessions submitted closes between 15:13 and 15:56 and none had a new hand by about 16:05, so the latency is at least 0.8 h. Cutting it to about 0.1 h is worth −8.5% to −11.6% makespan at 0.75 to 1.0 h (CI excludes 0). It does not depend on the pick rule.
- **The real waits on claims are the bookkeeping files.** Of 38 distinct claim-wait episodes on 2026-11-10..11, **35 (92%) were on the fold's bookkeeping files alone**: `id_registry.py`, `test_one_register.py`, `fold_clusters.py` and the benchmark's `FAULT_CLASS`. Only 3 were on code (D, the claims ledger). Ten folds ran in series between 14:46 and 15:49, about 5 minutes apart. C(i) removes these waits. It also removes the worst failure measured: a dead session holding the bookkeeping lock (+2.3 h with 3 h detection; 0 under C(i)).

**Recommended design:** a dispatcher whose pick is the **next approved cluster in `--waves` build order, regardless of conflict**. The session researches while it waits for a claim, which is B. Its value is doing the hand **in one act**, so Hussain's part shrinks to `/clear`. Paired with **C(i)**, it measured −11% to −14% makespan against today's practice at a realistic 0.75 to 1.0 h hand latency, with no starvation and no unsafe concurrent edit.

## 2. Inventory (CLAUDE.md: check what exists before you build)

`tools/capability_inventory.py --check dispatch` found nothing relevant (the alert queue, the vendor adapter and reach). `--check wave` names `fold_claims.py` and `safe_commit.py`; `--check claim` returned 236 modules, too broad to use. Read:

| piece | what it already does | dispatcher reuse |
|---|---|---|
| `tools/fold_clusters.py` `build_waves`, `claim_units`, `units_overlap`, `ruling_blocked`, `research_layer`, `HUB_CLAIMS` | packs the READY clusters, re-computed on every run, hub at function level; ruling-blocked clusters to stations 1-3 | **the pick order** (its flattened order) and the ready and blocked test, as is |
| `adaptive_apex/governance/fold_claims.py` `decide` (wait / yield, wait-die variant), `check_commit` | the claim taken at build start is the truth; a holder that is itself waiting makes you yield | **the safety layer**, unchanged: the dispatcher never needs to be right about conflicts, because the claim enforces them |
| `adaptive_apex/governance/assignments.py` + `tools/assignments.py` (`hand --tree`, `release`, `rebind`, `status`) | the board; a hand records the 28.D line and the tree | the dispatcher **writes through it**, never around it |
| `tools/worktree.py add` | makes and binds `wt-<session>` | called in the same act |
| `adaptive_apex/governance/close_queue.py` | the close: submit returns at once, detached runner, results to the assistant | **the event that frees a session**; C(i) adds the fold to it |
| `tools/register_order.py` (`--freed`) | orders register rows by what they free | the "frees" tiebreak already in `build_waves` covers it |
| `research/R-WAVE-CLAIMS.md`, `scripts/mc_wave_claims.py` | measured P0 barrier vs P1-P3 ready-first (−42%), function claims (−7%), honour system unsafe | the prior this note re-tests on today's 58 clusters |
| `tools/hooks/session_start.py` | prints binding, open hands, progress, rules at startup, resume, clear and compact | **where a dispatched hand is announced** after Hussain's `/clear` |
| `scripts/fix_loop.py dead-holders` | names claims whose holder is dead | the dead-holder sweep, run by the dispatcher |

**Genuinely missing:**
1. an **approved batch** record: Hussain's ranked list, with his word quoted;
2. a **`next` verb**: given a free session, the next approved cluster in order, skipping ones held or in flight;
3. a **one-act hand**: worktree, then hand with tree, then the session told;
4. the start hook printing **"YOUR NEXT CLUSTER"** on a `/clear`;
5. **C(i)**: the close writes the shared bookkeeping, not the builder.

## 3. Design

**When session S frees** (its close is submitted, the queue event), the dispatcher reads:
- the approved batch;
- the board (hands in flight);
- the claims;
- `ruling_blocked`.

It hands S the **first approved cluster in `build_waves` order** that is not handed, not done and not ruling-blocked. A ruling-blocked cluster is handed only for stations 1-3, research only, and does not hold the session past them.

- **Conflict is ignored at hand time on purpose.** The session researches (claims nothing) and takes its claim at build start, where `fold_claims.decide` waits or yields. Measured, this beats skipping conflicting clusters (§5).
- **Authority:** the dispatcher never hands outside the approved batch. That honours his 2026-10-19 "no" to a blanket lift and addendum 1134's routing. The batch is his act; each hand cites it. A batch-ignoring planted dispatcher handed 2,580 out-of-batch clusters in the simulation, and the batch-honouring one 0, so the check can fail and does not.
- **One act:** `worktree add` (if S has no tree), `assignments hand --tree --why "<batch id>, dispatched"`, then the start hook. On Hussain's `/clear` the hook prints the hand, its rows, `/build-method` and the ask route.
- **Dead sessions:** `fix_loop dead-holders` each time a session frees. A dead holder's claims are released and its hand is re-queued at the head of the batch.
- **Starvation:** wave order is first-come, so it cannot starve (0 violations measured). Ready-first needed an aging rule, and even with aging it starved 0.10 to 0.15 clusters a run.
- **C(i), the close does the fold:** the builder writes its disposition in a per-cluster file, and the close queue, already serial, applies it to the shared files before check R. No builder claims a bookkeeping file. This changes check R ("every row folded") into "the close folds, then R reads it". It also touches the exact-equality `FOLDED_CL_IDS` test and the door. That is the riskiest piece, so it gets its own break test.

## 4. Break-test method (pre-registered before the first run)

**World:** the live register on 2026-11-11, read only: 58 clusters with open rows, 8 of them ruling-blocked. The build waves had sizes [10, 5, 5, 4, 1, 19, 4, 2]. Snapshot: `disp_world.py`. The scratch scripts (`disp_world.py`, `disp_sim.py`, `disp_run.py`, `disp_run2.py`) live in the assistant's scratchpad, not the repo. Stage (a) ports them as `scripts/mc_live_dispatcher.py`.

**Parameters (R1):**

| parameter | value | basis |
|---|---|---|
| research per cluster | median 1.0 h | D, rough, n≈9: 2026-11-11 hand to close submit was 1.5 to 2.5 h for 1-2-row clusters; hand times known ±20 min from the assistant transcript |
| build per cluster | median 0.9 h | same basis |
| extra per open row | +35% | E, as R-WAVE-CLAIMS |
| duration spread | lognormal σ 0.4 | E, as R-WAVE-CLAIMS |
| fold hold on the bookkeeping lock | 5 min | D: the median gap of 10 consecutive fold commits on `id_registry.py`, 14:46-15:49 |
| undeclared touch | p 0.25 | D, n=4, R-WAVE-CLAIMS; swept 0 to 1 |
| ruling arrival | mean 6 h | E; swept 2 to 24 |
| hand latency | manual 0.33 / 0.75 / 1.0 h, dispatched 0.1 h | E; ≥0.8 h observed today |
| sessions | S = 10 | swept 5 and 15 |
| seeds | 60 paired seeds | common random numbers across policies |

**Criteria:**
- **C1:** makespan ≥15% better than today's practice, CI excluding 0.
- **C2:** idle session-hours lower, CI excluding 0.
- **C3:** zero concurrent builds whose TRUE touch sets overlap.
- **C4:** no cluster waits more than max(2× its barrier-wave wait, +4 h).
- **C5:** zero hands outside the batch, and the planted batch-ignoring dispatcher must read above zero.

Ties go to the simpler practice.

**Policies:**

| policy | what it is |
|---|---|
| W | barrier waves |
| M | today's practice: wave order, next to any free session, manual latency |
| M_fast | M at dispatched latency, **the recommendation** |
| M_fast_C | M_fast plus C(i) |
| D | ready-first plus aging, dispatched latency |
| D_slow | D at manual latency, to isolate the pick rule |
| D_noage | D without aging |
| D_C | D plus C(i) |

**Replay** of 2026-11-10..11 from the ledgers:
- **Recovered:** every claim, wait, yield and release event with its units and holders, by date and order but **without the time of day**. Also every close submission with its time, and every commit's time and session trailer.
- **Not recovered:** hand times (the assignment ledger keeps the date only) and claim times. So the replay attributes waits to files exactly and times them only through the fold commits. That is the limit of §1's 92% figure.

## 5. Results

| policy | makespan median h (hand latency 1.0 h) | note |
|---|---|---|
| W barrier | 61.9 | |
| M today | 36.9 | |
| M_fast | 32.6 | −11.6% vs M, CI [−12.4, −11.1]% |
| M_fast_C | 31.7 | −14.0% vs M, CI [−14.6, −13.5]% |
| D ready-first | 31.6 | −2.3% vs M_fast, CI [−3.7, −0.9]% |
| D_C | 30.6 | −2.1% vs M_fast_C |

At 0.75 h latency, M_fast is −8.5% and M_fast_C −11.0%. At 0.33 h they are −3.1% and −5.6%. So **C1's 15% bar is met only at the top of the latency range and only with C(i)**. On today's measured latency (≥0.8 h) the gain is about 11 to 14%, which is just under the bar. Stated as such: the proposal **narrowly misses C1**.

**C2 idle.** The simulator's idle count leaves out the hand-latency time, a limit found while reading the results. Corrected by adding hands × latency, at 1.0 h:
- M: about 114 h
- M_fast: about 78 h
- M_fast_C: about 76 h
- D: about 105 h

M_fast is lowest. Ready-first holds sessions waiting at claims in the tail.

**C3 safety:**
- With the claim enforced at build start: **0** unsafe concurrent builds, even when every build touches an undeclared file (p_blind 1.0).
- The honour-system plant: **7,542**. The safety rests on `fold_claims`, not on the dispatcher, exactly as R-WAVE-CLAIMS found.

**C4 starvation:**
- M_fast and M_fast_C: 0.
- D: 0.10 to 0.15 violations a run.
- D_noage: 0.18.

Ready-first fails C4; wave order passes.

**C5 authority:** batch of 15, honouring dispatcher 0 out-of-batch hands; planted batch-ignoring dispatcher 2,580. Holds.

**Plants:**

| plant | caught? |
|---|---|
| mis-declared files | yes, as a claim wait, never as a clash (C3) |
| semantic but not textual conflict (two clusters, different files, coupled meaning) | **not caught by the dispatcher, the claims or git** (Mens 2002, A; R-WAVE-CLAIMS case 4). The close's suite is the only backstop, as today. The dispatcher neither worsens nor fixes it |
| dead holder of a code claim | makespan 31.5 h vs 31.6 h at 3 h and 0.25 h detection: no material effect |
| dead holder of the **bookkeeping lock** | +2.3 h (33.6 vs 31.3) at 3 h detection; **0 under C(i)** (30.6 either way) |
| ruling-blocked | not handed for a build until its ruling arrives (by construction); slow rulings (mean 24 h) make every policy ruling-bound and the dispatcher worth ~0 (−0.3%). **Ruling cadence stays the biggest lever**, as R-WAVE-CLAIMS found |
| starvation | caught under ready-first (C4 fails); absent under wave order |
| out-of-batch hand | caught (C5) |

**Sweeps** (D against M at 0.33 h, for direction): the sign held at S = 5 (−11%) and S = 15 (−2.3%), at p_blind 0 and 0.6, and at ruling means of 2 h and 24 h. The scheduling gain shrinks as sessions grow past the number of ready clusters.

## 6. Where it breaks

1. **Ready-first is the wrong brain.** It starves and idles more than wave order; drop it.
2. **The 15% bar is not cleared by scheduling.** It is approached only by cutting hand latency, and only with C(i). Without C(i), the dispatcher is a convenience worth about 8 to 12%.
3. **Semantic conflicts are invisible** to every layer but the close's suite. Unchanged from today.
4. **The batch is a new governance record.** Its form is Hussain's to approve (§8 Q1).
5. **C(i) changes the close's R check** and the exact-equality fold test. That is a change to a check, so per R3 it needs its own break test and is never done in the same act as the dispatcher.

## 7. Time to launch

Basis (R1, D: git and ledger spans of comparable single-session builds):

| comparable build | what it was | span |
|---|---|---|
| F154 / CL-646 | start-hook lines | 12:56 to 14:46 on 2026-11-11, about 2 h |
| F148 / CL-615 | builder log plus a hook, with research and a gate | 14:06 to 23:59 on 2026-11-10, about 10 h |
| F140 | close queue and close cost | several hands over 2026-11-06..11, 42 commits; one row such as CL-617 or CL-628 is a few hours |
| F119 hand 1 | worktree and promotion tooling | about one day |

| stage | what | estimate | basis |
|---|---|---|---|
| (a) advisor | `fold_clusters.py --next --session S`: next approved cluster in build order, plus the exact hand and worktree commands; the assistant runs it by hand; plus port the simulation to `scripts/mc_live_dispatcher.py` | **one session, 2 to 4 h** (usable the same day) | F154's size plus a gate |
| (b) one-act dispatch | the batch record, the `next` verb doing worktree, hand and tree in one act, the start hook's "YOUR NEXT CLUSTER" on `/clear`, the dead-holder sweep | **one session, about 1 day (8 to 12 h)** | F148's size |
| (c) C(i) close does the fold | a per-cluster disposition file, the close applying it serially before R, the door and the exact-equality test adjusted, its own break test | **one session, 1 to 2 days** | F140's single-row hands are hours; this touches R plus three shared files, so the high end |
| (d) forecast touch sets | — | **not recommended now** | the pick rule is not where the gain is (−2.3%) |

**(b) and (c) touch different files** and can run in parallel, apart from both reading the close queue. Wall-clock from approval to full use is **about 2 days with two sessions**. Stage (a) is useful from the first afternoon.

## 8. Recommendation and Hussain's questions

**Recommend approving:**
1. **Stop barrier waves now** (no code). Hand the next approved cluster in `--waves` order to any free session at once. Sessions research while waiting for a claim.
2. **Build (a), then (b) and (c) in parallel.** Do not build (d) or ready-first.

**Q1, the batch form.** How does he approve a ranked batch? Suggestion: the assistant presents the next N clusters in build order and he answers once. The dispatcher cites that note on every hand and never hands outside it.

**Q2, the /clear.** May the start hook, on his `/clear`, announce the dispatched hand so he types only `/clear` and "go"? Or does he want to paste each brief as now? The latency saving depends on this.

**Q3, C(i).** May the close write the fold? It moves a step from the builder to the close, so check R reads the close's own fold.

## 9. Limits

- The durations are rough (n ≈ 9, hand times ±20 min).
- The replay times waits only through fold commits.
- The idle metric needed a post-hoc correction for hand latency, stated in §5.
- The world is one day's snapshot.
- This note's scripts are scratch, not a gate, until stage (a) ports them.
