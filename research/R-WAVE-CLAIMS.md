# R-WAVE-CLAIMS — research waves for every cluster, build claims at function level, a commit route that cannot revert

*Opened 2026-10-09. Hussain's ask (verbatim): "wave 1 is good as it gives me
multiple cluster to build. all the waves after that are single clusters. what i
need is waves 2,3,4..etc to have proper waves created as well which can then
maybe change once wave 1 is finished. i dont want the session to sit idle while
im solving rulings." The break test was summarised to him and he approved the
build: "yes".*

Grades: **A** peer-reviewed and replicated (or a normative standard, said) ·
**B** practitioner-measured or vendor-documented, self-published by someone with
an interest (say what) · **C** marketing or anecdote · **E** worth
pre-registering.

Gate: `scripts/mc_wave_claims.py` (R24 literal; four RED plants, a green base,
fixed seeds 20261009 and 20261010, fresh seed 777 also green). Artefacts:
`artifacts/wave_claims_2026-10-09/`. Built: `tools/fold_clusters.py`
(`build_waves`, `research_layer`, `claim_units`, `HUB_CLAIMS`),
`adaptive_apex/governance/fold_claims.py`, `adaptive_apex/governance/safe_commit.py`,
`tools/fold_claim.py`, `tools/safe_commit.py`; tests `tests/test_wave_claims.py`.

---

## 1. Route (R4), in order

| step | what it says | outcome |
|---|---|---|
| 1 own data | `fold_clusters.py --waves` on 2026-10-09: 20 live clusters, 17 waves, sizes [4,1,1,…]; 10 of 20 have an open row in the rulings queue; 16 of 20 name `loop_background.py` | the complaint is reproduced: after wave 1 every wave is one cluster |
| 2 the tool's own docstring | `waves()`: "Greedy packing into waves of mutually non-conflicting clusters", by FILE, ruling-blind | the cause is named: the hub is one unit, and a blocked cluster holds its place |
| 3 provenance and its scope | `TIER_GATE` is Hussain's ruling of 2026-10-06 ("we do tier 1 and 2 first then tier 3s"); `alone` is the map's judgement | both kept; the ruling's scope over RESEARCH is his (Q2) |
| 4 who consumes | `scripts/mc_orchestration.py`, `scripts/mc_cluster_status.py`, `scripts/mc_wave_claims.py` call `waves()`; `tools/gen_build_orders.py` `order()` ORDERS but does not pack | `waves()` kept byte-for-byte as the legacy view; `order()` needs no shared logic |
| 5 the store of what happened | `git log -p` on the hub since the F19 refactor (5d1bf01): four attributable commits | under-declaration measured, §2 |
| 6 the ledger | the commit route: `tools/stage_ledger.py` proves the LEDGER and stages into the shared index; nothing guards a code file's blob | the revert in §3 case 2 has no guard today |
| 7 external research | §4 | reached only after 1–6 |

## 2. Leg 1 — MEASURED on this tree

- **Hub function claims, derived from data (git, read-only, AST-mapped).** Since
  the refactor: 9440a34, 4720237, 63f614e, 54eef37 (346b10c excluded, a
  whole-tree WIP). `judge_survivor` was touched in 3 of 4; the import block in 3
  of 4; module constants in 3 of 4. **2 of 4 touched an existing function their
  rows' Where cells did not name** → p_underdeclare ≈ 0.5, n = 4 (tiny; swept
  0..1). Over the file's 33-commit life: `main` 22, `judge_survivor` 11.
- **A mechanical claim derivation was tried and REFUTED**: spurious and missing
  functions, ten Where cells citing pre-refactor line numbers. So `HUB_CLAIMS`
  is a declared FORECAST and the claim at build start is the truth.
- **The live two-layer view, 2026-10-09** (`py -3.14 tools/fold_clusters.py
  --waves`): research layer 19 clusters, 10 ruling-blocked to station 3; build
  waves [F02 F06 F22 F60], [F09 F29], [F13], [F21 alone], [F38 tier 3]. The
  break test's snapshot predicted [F02 F50 F06 F22 F60], …; the one difference
  is F50, folded by commit 35e0f1c between the snapshot and the build.

## 3. Leg 2 — the git proof, in a THROWAWAY repo (`scripts/mc_wave_claims.py --git-proof`)

| case | what happens | result |
|---|---|---|
| 1 disjoint functions, adjacent import inserts, HEAD-plus-mine at commit time + `update-ref` CAS | both commit | both edits survive; HEAD = working tree |
| 2 B's blob built from the OLD head; A commits first | CAS route | **B refused** (safe) |
| 2 same, through the SHARED index (`update-index --cacheinfo` + `git commit`) | shared route | **B accepted, A's committed edit silently reverted** |
| 3 B lifts a hunk carrying A's uncommitted line as context | anchor | refused (safe) |
| 4 same function, disjoint lines | both | both commit; **git detects nothing** — only a claim lock guards it |

## 4. Leg 3 — the literature (not re-read this session; paraphrased, never quoted)

| grade | source | what it says | how it is used |
|---|---|---|---|
| A | Coffman, Elphick & Shoshani, "System Deadlocks", ACM Computing Surveys 3(2), 1971 | deadlock needs mutual exclusion, hold-and-wait, no preemption and circular wait together; breaking any one prevents it | the yield rule breaks hold-and-wait at the moment a cycle would close |
| A | Rosenkrantz, Stearns & Lewis, "System level concurrency control for distributed database systems", ACM TODS 3(2), 1978 | wait-die / wound-wait: order requesters by start, let only one direction wait | our rule is a wait-die variant keyed on "is the holder itself waiting"; measured cost 0.28 aborts, 0.9h per programme |
| A | Kung & Robinson, "On optimistic methods for concurrency control", ACM TODS 6(2), 1981 — **the source that argues the other way** | validate at commit instead of locking; optimistic wins when conflicts are rare | adopted for EVERY file (the CAS at commit); rejected as the only guard on the hub, where 16 of 20 clusters contend and P3h measured 3.0 conflicts per programme |
| A | Mens, "A state-of-the-art survey on software merging", IEEE TSE 28(5), 2002 | textual merge cannot see semantic conflicts | case 4 reproduced it; hence a claim lock, not a merge tool |
| B | git documentation, `git-update-ref` (vendor-documented, the git project) | with an old value given, the ref is updated only if it currently holds that value | the CAS that makes a moved HEAD refuse |
| C | the practitioner claim "trunk-based teams rarely see merge conflicts" | conflicts are rare enough to ignore | not leaned on; refuted on the hub by P3h |

## 5. Leg 4 — SIMULATION (`scripts/mc_wave_claims.py`, 40 seeds, common random numbers)

Base: S = 4, a sitting every 24h, each ruling answered with probability 0.6 per sitting. Durations and cadence chosen a priori and swept.

| policy | makespan h (p90) | idle session-h | conflicting concurrent edits | deadlock aborts |
|---|---|---|---|---|
| P0 today (barrier waves) | 282 (346) | 924 | 0 | 0 |
| P1 ready-first | 200 (235) | 595 | 0.23 | 0 |
| P2 + phase split, file claims | 163 (228) | 417 | 0.35 | 0 |
| **P3 + function claims, enforced** | **151 (227)** | **364** | **0** | 0.28 |
| P3h honour system | 149 | 370 | **3.0** | 0 |

P3 < P2 < P1 < P0 at all 31 sweep points. Makespan does not move with S (P3:
160/152/152h at S = 2/4/8). Ruling cadence is the biggest lever (every 6h → 93h;
every 72h → 343h). Lifting station 4's refusal (P2o) was worse at every point.

## 6. Gap

What was missing, and what the system did in its absence: (1) waves ignored
rulings, so a blocked cluster held a wave slot and its file; (2) the hub was one
unit, so sixteen clusters serialised on a 2,587-line file; (3) no record said
which session edits what, so case 4 was unguarded; (4) the shared index let a
stale blob revert a committed edit (case 2). **What the mechanism does that the
check does not require:** the commit route refuses a moved HEAD for EVERY file,
not only the hub, and the lost-line check catches a revert by content even
without a claim.

## 7. Differential — the five breaks and their fixes

1. *"Research claims no files" is false* — stations write notes, scripts, gates,
   plant tests. **Fix:** research claims no EXISTING code file; its writes are
   new files and register rows; each note records the HEAD it measured
   (`--researched-at`).
2. *A re-verify scoped to the claim misses blind touches* (I3 plant RED).
   **Fix:** at build start every surface file is diffed WHOLE since
   `researched_at` (`safe_commit.changes_since`, printed by `fold_claim.py
   claim`), and the commit-time check maps the staged change to functions and
   refuses outside the claim.
3. *Incremental claim extension deadlocks* (P3 hung on seed 3). **Fix:** wait
   only on a holder that is not itself waiting; otherwise YIELD
   (`fold_claims.decide`).
4. *The commit route matters* (case 2). **Fix:** HEAD-plus-mine at commit time,
   landed only by `update-ref <new> <old>` (`safe_commit.land`); an explicit
   blob needs its base and is refused when the path moved since.
5. *The honour system is not enough* (P3h, case 4). **Fix:** the lock enforces
   at commit (`fold_claims.check_commit`); constants claimed by name; the import
   block unclaimable and shared.

**Found WHILE building, and fixed in the same build:**

6. *The shared-index defect happened to this build, live.* While these files
   were uncommitted, commit d9a2c82 (F59) carried this session's
   `tools/fold_clusters.py` edits into HEAD under its own message (a
   whole-file commit from the shared tree); 8482b47 then reverted them by
   accident (a stale whole-file copy), and 1cbeee9 restored them. Measured
   from `git show <commit>:tools/fold_clusters.py` for each of the five
   commits that touched the file. No fix beyond the route itself: it is the
   evidence for it.
7. *A wrong `--base` defeats the stale-blob refusal.* This session's own
   first dry run passed the CURRENT head as the base of a blob built on a
   head twelve commits older; the plan was accepted and would have reverted
   the commits above. **Fix:** an explicit blob that drops a line BOTH HEAD
   and the working tree carry is refused whatever the base says
   (`safe_commit.plan`; `test_a_stale_blob_is_refused_even_under_a_wrong_base`).

## 8. Pre-mortem

- A session commits with plain `git commit` and bypasses everything. The tool
  governs the sessions that use it; the kickoff must say so.
- `HUB_CLAIMS` drifts as the hub moves. It only packs the forecast; the claim
  and the commit check read the real AST.
- Gap lines (comments) are charged to the NEXT node; a comment block above a
  function a peer holds will refuse. Blank lines are charged to nothing.
- A hook added later: the route runs `pre-commit`, `commit-msg` and
  `post-commit` through `git hook run`; none exist on 2026-10-09.

## 9. Reconciliation

Code (what runs), vault (what was ruled), research (what is known) agree on the
tier gate and `alone`; the code was silent on rulings, and the literature's
optimistic-versus-pessimistic split is reconciled by contention: optimistic
validation (CAS) everywhere, a pessimistic claim only where 16 of 20 clusters
contend.

## 10. Classification

Governance tooling (the fold programme's own machinery), not a fault-log fold;
no CL row is closed by it.

## 11. Hussain's questions (not resolved here)

- **Q1 row split** — may a blocked cluster's ruling-free rows build before the
  ruling? Measured −2% makespan, −11% idle, doubled attribution, sign flips
  across the sweep. Not built.
- **Q2 tier-gate scope** — does the tier gate hold back tier-3 RESEARCH or only
  builds? Built as builds only, PROVISIONAL; the difference is ~2h, on F38.

**Agreement:** all four legs agree that ready-first plus the phase split carries
most of the gain (measured P0→P2 −42%), that function claims add ~7% and only
when enforced (the honour system measured 3.0 conflicts, the literature on
semantic merge says git cannot see them, case 4 reproduced it), and that the
commit route must compare-and-swap (case 2 reproduced the silent revert). They
disagree on nothing tested; the under-declaration rate rests on n = 4 and the
durations are a priori, both swept.
