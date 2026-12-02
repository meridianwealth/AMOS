# R-CL1035 — a release that cannot say what it waits for, so the dispatcher re-hands it (F160, CL-1035)

Session A5, 2026-12-02. Row: vault `05-build/open-items.md` CL-1035 (needs_ruling: no). Cluster F160-LIVE-DISPATCHER.

## Route (R4)

**The defect claim, with its file and quote.** `tools/assignments.py` `release` prints *"it is pooled and may now
be handed again"*, and `adaptive_apex/governance/assignments.py` `release` writes a `closed` row whose only reason
is the free-text `why`. `dispatcher.pick_next` reads no free text: it skips a cluster only when it is pooled
(`fold_pooled`), held, disputed, deferred, ruling-blocked and researched (`fold_clusters.ruling_blocked`, which
reads *"cluster key -> its OPEN rows the sitting holds"*), and nothing else.

1. **Our own data:** the live board (step 10 below). 136 of 139 dispatcher re-hands after a release since 11-01
   came with no record move at all between the release and the re-hand.
2. **The failing thing's own docstring:** `release` says *"The cluster returns to the pool, held by nobody, for
   the dispatcher to offer"*: re-offering is its declared behaviour, so this is not a bug in `release` alone.
3. **Provenance and scope:** CL-911 (`assignments.py` module docstring) says *"a release reads as 'free to
   hand'"* and built `pooled` for HUSSAIN's word only (`pool_refusal`: *"a pooling is recorded by
   amos-assistant alone, on Hussain's word"*). So the only stop that exists is scoped to his word.
4. **Who consumes the value:** `dispatcher.read_world` -> `pick_next`, called from `tools/dispatch.py` and
   `close_queue` submit (`hand_on_submit`): every close submit hands.
5. **The store that records what happened:** the board. F257 was released by amos-assistant *"nothing in it is
   buildable until K1 (F118/A7) and K2 (F74/A6) land"*, then handed by *"dispatcher at A9's close submit
   F14-20261202T183044Z-416"* and *"dispatcher at A12's close submit F171-..."* and *"dispatcher at A15's close
   submit F263-..."*, each time *"the first approved cluster in build order (wave 1)"*: it read READY, because
   its wait is two PEER clusters, which no ruling record carries.
6. **The ledger:** addendum 1535: nine clusters pooled by Hussain's *"pool them ys"*, the only stop available,
   costing his word for an engineering fact.

The step that answered: **5** (the board), with **3** naming why nothing else could: R4 clause (a), the release's
words and the pick's reading are two owners that disagree.

## Differential

- **H1 — the release cannot record its waits (the build).** A releaser who knows *why* nothing is buildable has
  no field the pick reads. Predicts: re-hands after a "waits on" release, whatever the wait's kind.
- **H2 — the pick's own `blocked` is too narrow, and could be widened by inference** (rows with a READY ask or a
  provisional build read as waiting on him). Predicts: bounces only on ruling-kind waits. **Separated by the
  board:** F257 waits on peer clusters (K1/K2) and F85 on his IBKR account act (R-CL286-3), which no rulings
  record carries; F71's CL-789 is his external act. H2 cannot see those. It is the gate's arm H2.
- **H3 — a release should park by default until the record moves** (no new field). **Refuted by the measure:**
  of the 136 unmoved re-hands, 69 ended OPEN or closed: wanted (a release for a session reason, "one cluster
  per session", a dead holder). Only the releaser knows which a release is. It is the gate's arm H3.

## Gap (R3)

**Missing:** a way for a release to record, in a form the pick can check, what every open row waits for, and a
reading that keeps the dispatcher from handing it until the record moves. **Today, in its absence:** every
release is re-offered at the next close submit; a session /clears, reads /build-method, finds nothing, and
amos-assistant releases it again (F257 five times on 12-02), until Hussain spends a word on a pooling.

**What the mechanism does that the check does not require:** (1) it WAKES by itself on the record (any later
board event on the cluster, a row joining or folding, a named row closed or `ruled`, a named peer finished), so
no one has to remember to un-park; (2) it refuses free-text waits at the writer, as CL-911 refused a free-text
ruling; (3) the pick names every standing park, with its release, whenever it hands nothing, so a wake that
nobody recorded stays in front of the coordinator; (4) `propose_batch` leaves parked clusters out of a drafted
batch with their words.

## Classification

Not money, a venue order, the universe or compliance; no §51/§46.3 amendment; no append-only rewrite (the park
is a field on the release's own new row); no external send; **no new number in a decision path** (no timeout,
deliberately: see Research). Engineering. A park is not a pooling and needs no word of his: it removes nothing
from his authority (`pool` stands; a typed `hand` is admitted and ends a park), so R-CL911-1 is not re-opened.

## Pre-mortem

Assume this failed in a month. Why?
1. **A lost wakeup:** he does the act, nobody records `ruled` or a row change, and the cluster stays parked
   forever (Lampson-Redell's naked notify). Answer: named in every empty pick's why with the release's date; the
   assistant's pool/unpool discipline already records his word on the board. Measured in the gate as a stated
   limit (`P_parked_after_unrecorded_wake`), not hidden.
2. **Releasers never pass `--waits-on`:** the bounce returns. Answer: the plain release now prints the hint.
3. **A wrong wait** (named a peer that is not the real blocker): the park lifts when that peer finishes and the
   cluster is handed again, once: the old behaviour, bounded.
4. **Row-id format mismatch** between the register (bare ids) and the park (`CL-n`): every park would lift at
   once. Answer: normalised in `read_world`, pinned by the plants' reading through `parked_reading`.

## Research, graded

Research leg run 2026-12-02 (research-leg agent; PDF fetches failed, so quotes are verbatim fragments of the
HTML texts it read).

| Grade | Source | Verbatim | For the park |
|---|---|---|---|
| A | Lampson & Redell, "Experience with Processes and Monitors in Mesa", CACM 23(2), 1980, s.4 (Lampson's HTML copy, bwlampson.site/23-ProcessesInMesa) | "A notify is regarded as a _hint_ to a waiting process;" ... "the waiter must reevaluate the situation each time it resumes." | Supports: a wake (any later event) is a hint; the pick re-reads the cluster from scratch |
| A | same, s.4.1 | "Since a notify is just a hint, it is always correct to use broadcast." | Supports waking on ANY later event on the cluster: an extra wake costs one re-read, never a wrong hand |
| A | same, s.4.1 (timeouts) — ARGUES THE OTHER WAY | "Associated with a condition variable is a timeout interval t." "A process which has been waiting for time t will resume regardless of whether the condition has been notified." | Against "no timeout". Not adopted: a timeout here is a new number in the decision path (step 6 STOP) and re-creates the bounce; the lost-wakeup risk is answered by visibility instead |
| A | same, s.4.2 "Naked notify" | "The wait will then be done and the notify from the device will be lost." | Names the risk: a wake written outside the record the wait is read against. Here the park and every wake are rows of the SAME board (one `pair_lock`) or the register the pick reads in the same pass |
| A (consensus standard, sells nothing) | POSIX pthread_cond_timedwait, pubs.opengroup.org | "It is thus recommended that a condition wait be enclosed in the equivalent of a "while loop" that checks the predicate." | Supports re-checking: the park is re-evaluated at every pick, never trusted |
| B (Magennis sells agile-forecasting consulting, training and a book through Focused Objective; Leopold sells lean/kanban consulting and books) — ARGUES THE OTHER WAY | Magennis & Leopold, InfoQ, "blockers-defects-process-improvement" | "A common technique used by teams is to add a red Post-it note with a brief reason to the blocked work ticket." "add a tick mark during each day's stand-up to count total days blocked." | Blocked work stays VISIBLE with its reason and age: adopted as the why naming every park with its release date; the daily count is not built (E) |
| C | Wikipedia, "Workflow pattern" (secondary for van der Aalst et al. 2003) | Deferred Choice ... "is rather determined by an event." | Suspended-until-event is a recognised primitive; not leaned on |

## Reconciliation

- **Code** (what runs): the pick reads pooled, held, disputed, deferred, ruling-blocked+researched, and nothing a
  release says. **Vault** (what was ruled): CL-911's pooling is his word; Hussain's 2026-12-01 no-idle rule
  (*"release them to the pool and they should be solving the rulings themselves first"*) puts MORE clusters
  through release, so the loop grows. **Research**: Mesa semantics (hint + re-check) fits; the timeout it
  carries is answered differently here.
- **Where they disagree, and why:** the vault's stop (pool) is scoped to his word, while the fact being recorded
  (nothing buildable now) is an engineering fact: an *unbuilt intent* — no record existed for it. The research's
  timeout vs this build's none: the literature's waiter is a thread that can afford a spurious resume; ours is a
  whole session window (a /clear and a /build-method read), so a timed wake is exactly the cost being removed.

## Measured on our stores (derived from data, the stores named)

`research/measure_cl1035_rehands.py` over the LIVE assignment board (`assignments.ledger_path()`), since
2026-11-01, measured 2026-12-02 ~22:40 UTC: **139** dispatcher hands of a cluster after its release; **3** had a
record move between (`ruled`); **136** had none. Of those 136, **67** ended in another release or a pooling (a
bounce) and **69** ended OPEN or closed (a wanted re-hand). Releases on 12-02 of F257, F85, F71, F72 each bounced
(F257 four dispatcher re-hands in one day).

## Pre-registration (`scripts/mc_cl1035_parked_release.py`)

Committed WITH the gate and before any scored run. A 5-world smoke on seed 7 was run to make the script work and
is unscored.

- **World and arms** as the gate's docstring states (E, chosen a priori, none fitted). Arms S (today), P (the
  build), H3 (park every release), H2 (the sitting widened, no park), each on its own scratch board, same acts.
- **Seeds:** fixed 1035 and 20261202, 200 worlds each; then ONE fresh OS-drawn seed, 200 worlds, printed.
- **RED criteria (plants must fire):** S bounces > 0; H3 refuses a wanted re-hand > 0; H2 bounces on act or peer
  waits > 0.
- **GREEN criteria (P):** bounces = 0; starved after a RECORDED wake = 0; wanted re-hands refused = 0; parks
  unnamed in an empty pick's why = 0.
- **Stated limit, reported, no criterion:** P's cluster-steps parked after a wake nobody recorded.
- **Verdict rule:** the gate is GREEN only if every RED criterion fires AND every GREEN criterion holds, on the
  fixed seeds and on the fresh seed. Any failure is recorded as it falls; no criterion, world or weight is
  changed after a scored run.

**Simulation leg:** scripts/mc_cl1035_parked_release.py

**Agreement:** the board measure and the graded research agree on the mechanism (a recorded wait, re-read on any
event); they disagree on the timeout, which the research carries and this build declines for the reason under
Reconciliation. The simulation's verdict is recorded in the Results section below once run.

## Results (scored after the pre-registration 4f0453af; nothing changed since)

Run 2026-12-02, the shipped build in the tree. Records: `artifacts/mc_cl1035_parked_release/run1_fixed_seeds.json`
(seeds 1035 and 20261202, 200 worlds each) and `run2_fresh_seed.json` (fresh seed 804155158, 200 worlds).
**GATE GREEN on both**: every RED criterion fires and every GREEN criterion holds.

| | fixed (400 worlds) | fresh (200 worlds) |
|---|---|---|
| S bounces (RED, > 0) | 4,436 (ruling 695, act 603, peer 3,138) | 2,356 |
| H3 wanted re-hands refused (RED, > 0) | 17,202 | 8,917 |
| H2 bounces on act or peer (RED, > 0) | 4,145 | 2,238 |
| P bounces / starved after a recorded wake / wanted refused / parks unnamed (GREEN, all 0) | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| clusters built, S vs P | 1,158 vs 2,269 | 556 vs 1,151 |
| **stated limit:** P cluster-steps parked after a wake NOBODY RECORDED | 1,195 | 604 |

**What the stated limit says, and why it is not a criterion.** In the world, 20 to 40 per cent of wakes are
never recorded, and a park does not see them: it is Lampson-Redell's lost notify, as the research named it. It is
bounded in practice by two things the build does: every empty pick's why names each park with its release, and
a typed hand ends a park at once. A timed wake would remove it at the cost the build exists to remove (one bounced
session window per tick), and is a new number in a decision path (Classification). The gap is carried forward as
LEFTOVERS, not closed by this row.

**Agreement (final):** the three legs agree that a recorded wait, re-read on any event, stops the bounce without
losing a wanted hand: the board measure (136 unmoved re-hands, 69 of them wanted), the graded research (Mesa
hint semantics, A) and the simulation (P GREEN on fixed and fresh seeds; H3 and H2 refuted as RED). They
DISAGREE on the timeout: the research carries one, the simulation measures what its absence costs (the stated
limit above), and this build declines it, for the reason under Reconciliation.
