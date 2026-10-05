# FIX DRILL — how every register row is built

**The one copy.** Ratified by Hussain 2026-10-05 (ledger addenda 585–587). The
handover (`HANDOVER_2026-10-05_fix_loop_agent.md`), the register's banner and
`CLAUDE.md` POINT here; none restates it. The tools enforce the steps marked
⛔ — `scripts/fix_loop.py` refuses the act when its artefact is missing — and
the checker audits the record nightly (`HC.fixloop.drill`), never your account.

The roles: **the checker opens and closes rows** (nightly, from its own
detectors); **you build**; **a blind reader** — a different session — checks
your diagnosis. You have no close verb.

| # | Step | The artefact (⛔ = the tool refuses without it) |
|---|---|---|
| 1 | **TAKE** the top row of `scripts/fix_loop.py queue` — exposure order, one at a time | `fix_loop.py take ROW` |
| 2 | **ROUTE** the defect claim through R4's seven steps, in order | the note's **Route** section: the claim with its FILE and QUOTE, and the step that answered ⛔ |
| 3 | **CHECK WHAT EXISTS** | `tools/capability_inventory.py --check <term>` per noun; a newest-mtime Glob before any absence claim |
| 4 | **DIFFERENTIAL** — at least two candidate gaps and the evidence that separates them (premature closure is the commonest judgement error — Graber 2005) | the note's **Differential** section ⛔; `fix_loop.py diagnose ROW --klass K.. --locus PATH --gap TEXT --alt TEXT` ⛔ |
| 5 | **NAME THE GAP** (R3): what is missing, what the system does today in its absence | the note's **Gap** section ⛔ |
| 6 | **CLASSIFY** against the delegation interval — money, a venue order, the universe or compliance, a §51/§46.3 amendment, an append-only rewrite, an external send, or a NEW NUMBER in a decision path: **STOP, park the row for the sitting** | the note's **Classification** section ⛔ |
| 7 | **PRE-MORTEM** — "assume this fix failed in a month: why?" (prospective hindsight — Mitchell, Russo & Pennington 1989) | the note's **Pre-mortem** section ⛔ |
| 8 | **RESEARCH**, graded: primary sources first; **A** peer-reviewed and replicated · **B** practitioner-measured, self-published (say what they sell) · **C** marketing or anecdote · **E** worth pre-registering. At least one source that argues the other way. Decide on A, let B shape, never lean on C | `research/R-<row>-<slug>.md` with a graded source table ⛔ |
| 9 | **RECONCILE** code (what runs), vault (what was ruled) and research (what is known); where two disagree, say WHY | the note's **Reconciliation** section ⛔ |
| 10 | **MEASURE ON OUR STORES** | the note's own-measurement leg ("measured on this tree" / "derived from data", the store named) ⛔ |
| 11 | **CONTRACT** — before the fix, write what WILL go quiet, what must NOT move, and by when; the checker scores it at closure | `fix_loop.py contract ROW --quiet QID --unmoved QID --by DATE` ⛔ |
| 12 | **PLANT FIRST** — a RED plant (the fault) and a GREEN twin (same path, healthy), written before the fix; the plant run on HEAD and seen to fail | two test nodes |
| 13 | **SIMULATE** where a figure, threshold or policy moves: `scripts/mc_<slug>.py` with an `R24` literal, plants RED, healthy green, fixed AND fresh seed; then check it misses no scenario the research covered | the note's simulation leg ⛔ |
| 14 | **BREAK-TEST BEFORE ADOPTING**: reused holdout · hindsight labels · small N per cell · uncounted trials · cost differences · a settled ruling it re-opens · an existing module it duplicates. Fix what breaks; **drop the fix if it cannot be made honest** | the note |
| 15 | **TRIANGULATE** — where the three legs agree and, above all, where they DISAGREE | the note's `**Agreement:**` line ⛔ |
| 16 | **BLIND READ** — on the top quarter of the queue, and on every row while `HC.fixloop.drift` is AMBER, a different session reads `fix_loop.py pack ROW` (it carries no diagnosis) and names the gap from one assigned perspective — `consumer`, `store` or `ruling`; a disagreement takes a second reader; two disagreements send the row to the sitting | `fix_loop.py read ROW --reader ID --perspective P --klass K.. --locus PATH --gap TEXT` (the reader's verb) ⛔ |
| 17 | **BUILD THE GAP, NOT THE CHECK** (R3) — state what the mechanism does that the check does not require | the change |
| 18 | **PROVE** — `fix_loop.py prove ROW --plant N --twin N --note research/R-…md` RUNS both tests; `scripts/fix_blast.py` (nothing else moved); the FULL suite, collected and passed recorded before and after | ⛔ refuses without 4, 11, a conforming note (2,4,5,6,7,9,10,13,15) and — where required — an agreeing blind read |
| 19 | **RECORD** — an addendum with `RULINGS:` and `FILES.` seams, `tools/verify_citations.py` PASS, the register row's cells, `tools/register_order.py --write` | the addendum |
| 20 | **COMMIT** — explicit paths; the ledger staged WHOLE after proving the disk is a line superset of HEAD (CL-103); every check INSIDE the `&&` before `git commit` (a `grep -c` cannot be a gate: it exits 1 on zero) | the commit |
| 21 | **LINK** | `fix_loop.py record ROW --commit SHA --addendum N` ⛔ (git must know the commit) |
| 22 | **WATCH, DON'T CLOSE** — the checker closes after 3 GREEN run days and scores your contract; `HC.fixloop.claimed` or `HC.fixloop.contract` AMBER on your row means your judgement was wrong: go back to step 2 | — |
| 23 | **LEARN** — a fault a HUMAN found becomes a benchmark planter class; a correction of your own names the step of this drill, or of R4, that was skipped | the addendum |

A row parked at step 6, sent to the sitting at step 16, or dropped at step 14
is a correct outcome, recorded as such. A row built with a step missing is not.

**The laws** — R1, R2, R3, R4 (verbatim in `CLAUDE.md` and in the handover),
R-24 (two-way ratchets and triangulation, addendum 549) and the standing rules —
govern every step. **What this drill cannot do, stated:** it checks that the
judgement was written, that a second reader agreed, and that the prediction
came true; it cannot make a judgement right. The floor under a wrong judgement
is a reader (research/R-DRILL-default.md §3 B5, research/R-JUDGE-audit.md).
