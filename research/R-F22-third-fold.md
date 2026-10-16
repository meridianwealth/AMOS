# R-F22-third-fold — four harness and daemon rows: CL-233, CL-234, CL-236, CL-244

*F22 `HARNESS-HYGIENE`, third fold. Session adaptive-apex-oneclick-prod-49,
2026-10-16. The gate is `scripts/mc_f22_third_fold.py`; its record is
`artifacts/mc_f22_third_fold_2026-10-16/result.json`. The literature leg was
read from source by a research agent (pypdf on the PDFs, raw RST/HTML/source
otherwise); every quote below was in the text it read.*

The cluster's mechanism, in its own words: *"harnesses and daemons that
contaminate what they measure"*. Each row is a place where that is still true.

---

## 1. Route — R4, each claim with its file and its quote

| Row | The defect claim (file, quote) | Step that answered |
|---|---|---|
| CL-233 | `scripts/counterfactual_cost_rejudge.py` `_init_worker` arms only `pw.install_open_audit(live_pool)`; the write fence (`adaptive_apex/research/write_fence.py`) is never imported | 2 (the fence's own docstring: *"A path any OTHER module binds ... is written live and nothing says so"*) — then 1, our own run (§2) |
| CL-234 | `tests/frozen_stores.py`: *"One choke point - `builtins.open`, `os.path.getmtime`, `os.path.getsize` - so it catches every reader"* | 2 then 1: the docstring's claim against a measured `build_l` (§2) |
| CL-236 | `adaptive_apex/health/lineage_probe.py` `record_cycle` writes four keys; the live lineage ledger holds 3,200 creation rows at the no-op gate's pinned tick | 4 (who consumes: the graph reads SETS) and 5 (the store) |
| CL-244 | `scripts/daemon_manager.py` `_source_fingerprint`: *"Catches BOTH committed changes and uncommitted on-disk edits — so `ensure` restarts a loop within one cycle of ANY change to code it runs"* | 2 then 5: the creation loop's own `run_start` record |

Clause (b) holds for none of them: every step-5 store answered.

## 2. Measured on this tree — station 1 restated three of the four rows

**CL-233.** Driven in-process with the fence armed strictly over 12 sampled
real candidate cells, the worker made **every cell `no_data`**: the market
cache's reader takes `locked_append.pair_lock`, which opens a `.rwlock`
sidecar in `a+b` and calls `os.makedirs(..., exist_ok=True)` on the existing
cache folder, and the strict fence refuses both. So the row's remedy — "arm the
fence" — is false as written: armed as the other harnesses arm it, the fence
destroys the measurement it guards. The audit event carries FileIO's
normalised mode `'a+'`, not `'a+b'` (measured on CPython 3.14; the first
exemption I wrote missed it and the second trace showed it). With the opt-in
coordination mode, over 30 sampled cells biased to instruments the loop has
judged (seed 20261016): **30 of 30 hermetic — 20 reached the full judge, 3
were pilot-killed, 7 stopped at the toll — and nothing was refused.** The row
holds: no live write is traced to the re-judge today; the gap was the missing
fence, and a fence that could be armed at all.

**CL-234.** The row says *"no emitter read is unfrozen today"*. Measured on a
real `l_emitter.build_l` under the old freeze: 142 opens went through it, but
**84 `os.path.exists` calls and 2 `os.listdir` calls on `data/` did not**
(`l_emitter.py` `_tail_jsonl` callers and the dossier listing at line 2251).
The row's pathlib finding holds and is wider than it says.

**CL-236.** The row's counts reproduce (3,200 rows at tick 20260930; 15
contiguous runs). Two things it does not say: (i) **the planted rows move no
verdict** — the measured dependency graph is built from sets, and edges,
writers, readers and single-writer breaches are identical with and without
them; only the raw event count in the c48 and Q48.G1 detail strings moves.
(ii) **They CAN be voided by a rule after all**, because file order dates a
row: the first 10 (line 6430) are the real loop's cycle on 2026-09-30, written
before the harness existed; the other **3,190** sit among tester rows of
ticks 20261007 to 20261013, exactly the harness's life from its first commit
(`5d1bf01`, 2026-10-07) to its hermetic fix (`3395ef5`, 2026-10-13 09:42).

**CL-244.** Reproduced and quantified. Of the creation loop's 42 recorded
starts, **9 ran a loop file matching no committed version** (2 of 3 on
2026-10-16). The median run lived **5.1 minutes**; the fastest any run reached
its first judge was **6.6 minutes** (7 runs reached one: 6.6, 6.8, 11.0, 20.3,
350.1, 543.0, 579.9 minutes) — so 24 of 45 runs died before they could judge.
**And it happened to this fold:** the tester loop is writing lineage rows with
this fold's `run` stamp, so it restarted onto `adaptive_apex/health/graphs.py`
while that edit was uncommitted; the creation loop restarted at 13:25, 13:30
and 13:35 the same day.

## 3. Differential and the gap (R3)

| Row | Candidate gaps | What separated them | THE GAP |
|---|---|---|---|
| CL-233 | (a) the fence is missing; (b) the fence cannot be armed on a live-cache reader | the strict trace: (b) is true, so (a) alone cannot be fixed | a fence that refuses what the worker must not write and allows what it must (a content-free lock), and a verdict policy for a refused cell |
| CL-234 | (a) three names patched; (b) the claim of coverage is unchecked | the measurement: a wider patch alone would leave (b) — the next unpatched name is again invisible | a freeze over every name pathlib and os look up, AND a tripwire that proves no read got past it |
| CL-236 | (a) the past rows; (b) rows carry no writer | (b) is why (a) needed a dating argument at all | an attributed writer on every row, and an append-only, hash-checked void |
| CL-244 | (a) restarts too often; (b) restarts onto uncommitted code; (c) no check of the new code | the record: the restarts that hurt are (b), and the two crashes are (c)'s shape | replace a running loop only onto committed code that passes a preflight; never refuse a start |

## 4. Classification — the delegation interval

None touches money, a venue order, the universe or compliance; none is a §51
or §46.3 amendment, an append-only rewrite (the void is an append) or an
external send. CL-244 changes WHEN the standing loops pick up new code, which
is operations, not a decision path: no new number decides anything. The
self-resolved readings in §9 are PROVISIONAL and go to amos-assistant.

## 5. Pre-mortem — "assume each fix failed within a month: why?"

- **CL-233:** a new live write the worker needs (a second lock shape) is
  refused and every cell reads `not_hermetic` — the run then measures nothing,
  loudly. Mitigation: the tally names the count, and `fence_refused` names the
  path.
- **CL-234:** a reader binds `open` at import (`from io import open`) before
  the patch — the tripwire records it as a bypass and the coverage test goes
  red, which is the point.
- **CL-236:** a future harness writes at a different pinned tick — the rule
  is pinned to 20260930 and will not see it; the `run` stamp now attributes it
  instead.
- **CL-244:** a peer's abandoned uncommitted file in a hot closure defers
  every restart for days, so a committed fix never deploys. Measured in
  simulation: 25.4 hours a week behind HEAD on average; visible via `status`,
  the decision record and `HC.daemon_code` AMBER (fault CL-288 is that
  check's own repair).

## 6. Research — graded

| Grade | Source | What it says (quoted from the source) | Shapes |
|---|---|---|---|
| A | PEP 578 (Dower 2018) | *"hooks added from Python are only for the current interpreter"*; *"This is not sandboxing"* | the fence must be armed inside every worker (the initializer), and is a tripwire, not a boundary |
| A | CPython `Lib/multiprocessing/pool.py` | `worker()` runs `if initializer is not None: initializer(*initargs)` for each new process, including `_repopulate_pool_static` replacements | arming in `_init_worker` covers replacement workers (the agent also ran it: 6 of 6 fenced across 6 pids) |
| A | Zhang et al., ISSTA 2014 | *"59 (61%) of them arise due to access to shared static variables ... 4 (4%) ... access to the file system"* | file-system pollution is real but a minority; the fence plus the scratch root are both needed |
| A | Bell & Kaiser, ICSE 2014 | process isolation is common, and VMVM *"would be interesting to extend ... to also isolate state on disk"* | a process is not disk isolation: the scratch root is |
| A | CPython pathlib 3.12–3.14 source | `Path.open`: *"return io.open(self, ...)"*; `Path.stat`: *"return os.stat(self, ...)"* | the freeze must replace `io.open` and `os.stat` |
| A | `unittest.mock` docs, "Where to patch" | *"you patch where an object is looked up, which is not necessarily the same place as where it is defined"* | patch every name a reader looks up |
| B | pyfakefs docs (OSS; sells nothing — the tool's own documentation) | patches *"most file system related functions in the os and os.path modules; the pathlib module; the built-in open function and io.open"* | the minimum set for a complete fake |
| A | Freeman, Mackinnon, Pryce & Walnes, OOPSLA 2004 *(against)* | *"Programmers should not write mocks for fixed types, such as those defined by the runtime"* | the argument for a hermetic copy instead; not taken (§7) |
| A | Buneman, Khanna & Tan, ICDT 2001 | provenance is *"the description of the origins of a piece of data and the process by which it arrived"* | a row with no writer has no provenance |
| A | W3C PROV-DM (Recommendation 2013) | *"Invalidation is the start of the destruction, cessation, or expiry of an existing entity by an activity"*; *"Attribution is the ascribing of an entity to an agent"* | the void is an attributed invalidation; the `run` stamp is the agent |
| A | Helland, CIDR 2015 | *"All entries in a ledger remain in the ledger. Corrections can be made but only by making new entries"*; and against himself, §9: write amplification makes reading harder | append the void; the reader pays one hash per void |
| A | Overeem et al., JSS 2021 *(against)* | *"8 out of 19 systems allow events to change ... These systems do not satisfy the goal of a complete audit trail"* | rewriting is common practice and loses the trail; not taken |
| B | Fowler, "Retroactive Event" (ThoughtWorks; sells books and consulting) | *"insert a rejection event to the log ... Events marked as rejected are ignored by all further processing"* | the void's reader rule |
| A | Gray, Tandem TR 85.7, 1985 | *"If the program state is reinitialized and the failed operation retried, the operation will usually not fail the second time"*; *"Maintenance caused one third of the remaining outages"* | restart cures transients only; a half-edited file is a Bohrbug the restart loads deterministically |
| A | Candea & Fox, HotOS 2003 | *"To prevent reboot cycles ... it is possible to quiesce the system"* | the 5-minute restart cycle is a reboot cycle |
| A | Dumitraș & Narasimhan, Middleware 2009 | *"Errors in the upgrade procedure, such as broken dependencies, constitute the leading cause of upgrade failures"*; Imago *"performs an end-to-end upgrade atomically"* | a restart on every save is a non-atomic upgrade; commit is the atomic unit |
| A | Crameri et al., SOSP 2007 | *"the average failure rate is 8.6% and the median is 5%"* of upgrades (50 administrators) | test before replacing (the preflight) |
| B | Humble & Farley, *Continuous Delivery* 2010 (consultants) | *"it should be possible to exactly re-create them by running your automated build process from the correct revision in version control"* | run only what a revision holds |
| B | Beyer et al., *Site Reliability Engineering* ch. 8 (Google) | branching at a revision *"avoids inadvertently picking up unrelated changes"* | the exact hazard of a peer's WIP |
| A | Django `runserver` and Werkzeug reloader docs *(against)* | *"automatically reloads Python code for each request"* — and *"DO NOT USE THIS SERVER IN A PRODUCTION SETTING"* | reload-on-change is a real design, fenced to development |
| A | Armstrong, KTH thesis 2003 *(against, partly)* | *"The Erlang system allows for two versions of code for every module"*; releases *"revert back to a previous stable state"* | production hot-loading exists, by an explicit act with the old code kept — the shape of DEFER |

CITED AND NOT QUOTED, shaping nothing: Gambi, Bell & Zeller, ICST 2018; the
2009 GOOS book (the 2004 paper by the same authors stands in).

## 7. Reconciliation — code, vault, research

- **CL-233.** The vault (addendum 681 limit (a), 698 limit (6)) intended the
  fence here and named it undone. The code shows why it is not a one-line
  arm: the live cache's pair lock. The research (PEP 578) says arm per
  process. Reconciled: arm in the initializer and per cell, with an OPT-IN
  coordination mode, so no other harness's `hermetic` verdict (the no-op
  gate's I5 reads it) changes — R3.
- **CL-234.** The vault (F25) intended a total freeze; the code froze three
  names; the docs and pyfakefs list the full set. The contrary source
  (Freeman et al.) argues a hermetic copy instead: not taken, because the
  emitter reads stores under one root it does not take as a parameter, and
  copying the live `data/` tree per test would itself be a large read of a
  moving tree — the tripwire makes the patch's brittleness DETECTABLE, which
  answers the objection's substance.
- **CL-236.** The vault (698 limit (1)) said the rows could not be voided row
  by row; the store shows they can, by file order and the harness's dated
  life. Provenance theory says attribute, then invalidate by a new record.
  Overeem's contrary practice (rewrite in place) is refused by this estate's
  append-only rule and by the audit-trail cost it measured.
- **CL-244.** The code chose reload-on-change; that is the development-server
  design (Django, Werkzeug), and their own docs fence it to development. Every
  production source (Gray, Dumitraș, Crameri, Humble & Farley, Google) treats
  a code change as an atomic, versioned act. The vault had already ruled the
  manager's purpose as running loops "on current code"; reconciled, *current*
  means *committed*.

## 8. Simulation and the break test — `scripts/mc_f22_third_fold.py`

GREEN: four invariant groups (F fence, Z freeze, V void, D deploy), **6 of 6
plants RED, each on exactly its own invariant, two runs identical** (sha1
`6d1a8050eb79`); fixed seeds 7 and 11, fresh seed 20261016.

**D, the deploy policy (900 worlds of 7 days in 5-minute ticks).** The gated
policy against the disk-fingerprint policy, same seeded worlds: restarts 481.8
→ 25.4 a week; crashes 77.0 → 11.7; productive (past-the-lead) hours 76.5 →
119.3; no world with more crashes, more dead time or less productive time;
zero replacements onto uncommitted code; zero replacements onto broken code
the preflight could see. **The price, measured: 25.4 hours a week behind
HEAD.** Inputs: the lead-time distribution and the 0.53 save share are
DERIVED FROM DATA (the creation loop's own event record); session counts and
lengths, the broken-save rate (swept 2–15%), the broken-commit rate (1%), the
preflight's visible share (one half) and the transient crash rate (0.5 a day)
are CHOSEN A PRIORI and drawn per world.

**V, the void.** 120 seeded synthetic ledgers per run, each with the real
loop's own cycle on the harness's day and a real loop launched on a stale
date: precision 1.0, recall 1.0 over the identifiable rows; **680 of 22,170
planted rows are unidentifiable** (written before the real loop had advanced
past the pinned day) and are counted, not guessed. Plants: the general
per-task-monotonicity rule voids real rows (precision 0.71); the tick-only
rule voids the real cycle (0.89).

**The break test, applied to my own designs before adopting them:**
1. *The general void rule* — refuted on the live store: it also selects 190
   tester rows at tick 20260903, which are REAL (the tester's own progress
   ledger holds 43 cycles at `cycle_on` 2026-09-03; the stale launch literal
   was fixed in `efb7d7b`). The rule was narrowed to the harness's task and
   day.
2. *The strict fence on the counterfactual worker* — refuted by the trace
   (12 of 12 cells `no_data`). Replaced by the opt-in coordination mode.
3. *"Any static finding refuses"* — refuted on HEAD: the reader flags 1 of
   801 closure files (a guarded `"DECISION_TS" in globals()` lookup in
   `adaptive_apex/scenarios/apex_harness_m11.py`), which sits in three loops'
   closures and would have frozen them. Only findings NEW since the launch
   commit refuse.
4. *An import smoke as the preflight* — measured useless: all ten loop
   scripts import in under 0.3 s and write nothing, because their imports
   are lazy; neither recorded crash would have been caught. Replaced by the
   static unbound-global read, which matches both crashes' shape.
5. *My own gate* — its first world never contained the harness's day, so the
   tick-only plant could not go RED; and a fixture name used `hash()`, salted
   per process. Both fixed before the record was written.

**The seven pre-adoption checks.** Reused holdout, hindsight labels, small N
per cell, uncounted trials: not applicable — nothing here selects a strategy;
the counterfactual's withheld verdicts are counted in a tally key of their
own, never silently dropped. Cost differences: none. A settled ruling
re-opened: none — R-15 (planted-harness leaks are fixed harness-side, no loop
file edited) is kept: no loop file is edited, the lineage stamp is the
recorder's. An existing module duplicated: none — the fence is reused, not
copied; the void follows `data_gaps.Ledger.void`'s rule (append-only, reason
required) in the lineage ledger's own reader; the deploy gate reuses the
manager's own watch set and fingerprint.

## 9. Rulings — self-resolved, PROVISIONAL, routed to amos-assistant

- **R-CL233-1** a counterfactual cell whose run the fence refused anything has
  its verdict WITHHELD (`not_hermetic`, counted in neither `judged` nor
  `final_pass`); the coordination mode allows exactly a pair-lock sidecar and a
  mkdir of an existing folder, opt-in, and every other harness keeps the strict
  default.
- **R-CL236-1** the void rule — creation-loop rows at the no-op gate's pinned
  tick written after the loop had written a later tick — applied once to the
  3,190 rows; the `run` stamp is the writing script and process id, no clock.
- **R-CL244-1** a RUNNING loop is replaced only when its whole watched set is
  committed, with no cap on the deferral; a start is never refused, and one
  onto uncommitted code keeps its patch.
- **R-CL244-2** the preflight refuses a replacement only on a syntax error or
  an unbound module global that the launch commit's copy of the file did not
  have.

## 10. Limits, stated

(1) The parent of the counterfactual run is not fenced: its writes are the
deliberate record. (2) The freeze's tripwire sees opens and listings; a stat a
C extension makes raises no audit event. (3) A planted lineage row written
before the real loop advanced past the pinned day cannot be told from the
loop's own (680 of 22,170 in simulation; none on the live ledger, where the
selection is exactly the measured 3,190). (4) A dead loop starts onto
uncommitted code, recorded with its patch — refusing would trade a crash for an
outage. (5) The preflight sees two crash shapes; a committed Bohrbug of any
other shape is not caught. (6) Before the gate was live this session, the
tester and creation loops restarted onto uncommitted files (this fold's and a
peer's) — the gap demonstrated, not closed retroactively.

**Agreement:** the three legs agree on every mechanism and disagree, usefully,
in two places. On CL-244 the literature is unanimous for production
(release from a revision; restart cures transients only) and the
contrary sources agree once their own scope warnings are read; our data and the
simulation agree on direction and size (fewer restarts and crashes, more
productive time) and the simulation names the price the literature does not
quantify, 25.4 hours a week behind HEAD. On CL-234 the testing literature
splits (patch everything versus never patch the runtime); the measurement says
the patch was not merely brittle but already leaking, and the tripwire settles
the disagreement by making the patch's coverage checkable. On CL-236 the
provenance literature presumes rows can be identified; the store showed they
could be — by file order and the harness's dated life — but only by a narrow
rule, which the live tester rows refuted in its general form.
