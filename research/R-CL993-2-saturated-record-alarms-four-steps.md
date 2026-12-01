# R-CL993-2 — the record-and-diff health questions are saturated alarms: four steps

Session A8, worktree wt-A8, 2026-12-01. F20-HEALTH-ESTATE, row CL-993 (the K03
built-not-called plant missed on fixed seed 1). Follows
`research/R-CL993-benchmark-copied-a-worktree.md` section 8 (commit 5fe438bf) and
ledger addendum 1466, which routed CL-993 to its real cause: HC.reach is a
saturated alarm. Policy for an alarm is four steps before a build (addendum 1466,
"Nothing built for the saturation"). A health-checker upgrade: no ruling wait
(Hussain, 2026-10-05), unless an option retires or closes register rows.


## 1. Step 1 — the claim routed, the class measured, and every option broken alone on our stores

### 1.1 The defect claim, with its file and quote (R4 form)

`adaptive_apex/health/reach.py`, its docstring: *"So the lists are RECORDED the
first night, and what the nightly raises is a module or a function that has
JOINED them since ... The record shrinks when something is wired; it never
grows by itself — a new unreached module is named until a recorded act accepts
it."* And `reach_receipt`: `"; ".join(named[:6]) + more`.

Against it, the live store that records what happened (R4 step 5), measured
this session on `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/health/harness_ledger.jsonl`:
HC.reach read AMBER on **54 of 54** nights since 2026-10-04, its count rising
6 -> 206 against a record dated 2026-10-02 that has never moved. No "recorded
act" that accepts an entry exists: `tools/capability_inventory.py --check "reach
accept"` returns no module, and no file under `adaptive_apex/`, `scripts/` or
`tools/` writes `reach_state.json` other than `reach_receipt` itself (Grep of
`reach_state|STATE_BASENAME`, this session). The docstring's acceptance act is
an **unbuilt intent** (addendum 411's second cause).

So a new unreached module joins a list of 206 already named, behind a constant
AMBER, and past the `[:6]` truncation no receipt text carries it. That is why
the benchmark's K03 plant (`fold_agreement.py`, in the list) is graded MISSED:
`benchmark._alarms_naming` counts a receipt only if its text names the plant.

### 1.2 It is a class, not one question (R4 (a): measured, not assumed)

`reach.py`'s record-and-diff shape is copied in three siblings. Each freezes a
first-night record, raises what joined since, never re-bases, and truncates its
names. Measured on the same live ledger, this session:

| Question | File, the truncation | AMBER nights | Count, first -> last | Nights the count ROSE |
|---|---|---|---|---|
| HC.reach | `health/reach.py` `named[:6]` | 54 of 54 | 6 -> 206 | 28 of 53 |
| HC.field_reach | `health/field_reach.py` `named[:40]` | 54 of 54 | 16 -> 283 | 40 of 53 |
| HC.blank_field | `health/blank_fields.py` `named[:6]` | 51 of 54 | 587 -> 35 | 18 of 53 |
| HC.structure | `health/structure.py` `joined[:6]` | 51 of 53 (1 SKIPPED shadow, 11-30) | 5979 -> 21 | 10 of 52 |

"Nights the count rose" is a LOWER bound on nights with at least one new
arrival: a night where an arrival and a wiring cancel reads flat. All four are
the same mechanism; a fix that touches only `reach.py` leaves three alarms
saturated by the same cause. The three siblings are a fault of their own, logged
through the door (section 1.6), and joined to this cluster.

### 1.3 What the reach list actually holds (the false-positive share)

`entries()` is "the daemon manager's standing loops, and the nightly". A module
a `tools/` script imports, run by sessions every day, reads UNREACHED. Measured
on the live `reach.json` of 2026-12-01 (121 unreached; 16 new since the
record), each module looked up by `git grep` of its dotted path or its short
name in an import line, over `tools/` and `scripts/`:

| | imported by a `tools/` file | by a `scripts/` file only | by neither |
|---|---|---|---|
| all 121 unreached | 23 | 11 | 87 |
| the 16 new since the record | 11 | 2 | 3 |

The three new with no user: `governance/append_census.py`,
`governance/store_read_census.py`, `research/mechanism_proposer.py`. The match
is by name and may over-count a user (a short name shared with another module);
it is an upper bound on the false-positive share, measured, not a proof that
each of the 13 is really run. Even so: **13 of the 16 arrivals that saturate
HC.reach are modules a session's tool or a script imports**, which the
docstring's own LIMITS already name ("a module only such a script uses reads
unreached"). The universe is a second, separate cause of loudness; any option
that leaves it alone will raise on most nights for the estate's ordinary
tool-building.

### 1.4 The options, each broken ALONE on our stores

**O1 — diff against last night, not against the first-night record.** AMBER
only when something is unreached tonight that last night's `reach.json` did not
list; the detail names those first, untruncated; the backlog since the record
is reported as a count.
- *Break 1, still loud:* measured above, the count rose on at least 28 of 53
  nights (reach) and 40 of 53 (field_reach). O1 alone still raises on most
  nights; it narrows each alarm to what is new, but does not quieten the
  question.
- *Break 2, raised once, then silent:* an item raised one night and not acted
  on joins the backlog and is never raised again. The docstring's "named
  until a recorded act accepts it" is dropped, not built.
- *Break 3, a missed night:* if the nightly does not run (or the report is
  torn), the next night diffs against an older report: correct, the window is
  only wider. If NO report exists, every item reads new: one storm night.
- *Break 4, the benchmark:* the copy's `reach.json` is last night's live
  report, so a plant module is new against it and named. A control run in the
  same copy names whatever the live tree gained during the day (on 2026-11-17,
  24); `_alarms_naming` sets aside what the control also names, so this is
  noise, not a false catch.

**O2 — re-base the record every night.** The same raise as O1, and the record
becomes tonight's list.
- *Break:* everything O1 breaks, and the backlog count is lost: no reader can
  say what has been unreached since when. The "since the record of" clause the
  receipts carry today would always name yesterday.

**O3 — build the acceptance act the docstring promises.** A tool records an
accepted entry (who, when, why) into the state; the question raises every
unaccepted entry until accepted.
- *Break 1, the backlog:* 206 + 283 + 35 + 21 = 545 entries to triage before
  the first GREEN night. Until then each question is exactly as saturated as
  today; O3 alone changes nothing for weeks.
- *Break 2, the rubber stamp:* a bulk accept of 545 clears the alarm by fiat.
  Nothing in O3 alone stops it.
- *Break 3, it is the intent:* the only option the code's own docstring
  names. A settled design it re-opens: none.

**O4 — untruncated names, frozen record kept.** Every receipt names all it
holds.
- *Break:* the benchmark would grade K03 CAUGHT (the plant is in the list) on
  a question that is AMBER whether the plant is there or not. That is building
  the check, not the gap (R3): the alarm still says nothing new each night,
  which is the storm the docstring itself warns of. Dropped unless joined to
  an option that makes the AMBER mean something.

**O5 — two tiers: what is NEW raises; the backlog is a dated count.** O1's raise
(new since last night, untruncated, first), plus the frozen record kept as a
backlog that the receipt reports as a count with its oldest date, and O3's
acceptance act to shrink it.
- *Break 1:* inherits O1's "still loud" (28 to 40 of 53 nights) — but each
  raise names only that night's arrivals, so a reader and the benchmark can
  tell tonight's from the backlog. Measured cost of the loudness: open in
  step 3.
- *Break 2:* inherits O1's raised-once-then-silent for anything not
  accepted — the backlog count still carries it, and a backlog that grows is
  itself visible. Whether a growing backlog should raise is a threshold, a NEW
  NUMBER; in a health question it is no delegation-interval class, but it is
  chosen a priori and must be stated as such.

### 1.5 Not yet decided

Which option, and whether the reach universe (`entries()`) should carry
`tools/` — a second gap the step 1.3 measurement sizes — are step 3's.

### 1.6 Door

The siblings (HC.field_reach, HC.blank_field, HC.structure) are drafted at
the door, `tools/log_fault.py --draft` (dry run: "conforms", class K00:design,
cluster F20-HEALTH-ESTATE, owner module `adaptive_apex/health/field_reach.py`).
The `--write` waits: A9 / F230 holds `FAULT_CLASS` and `CLUSTERS`
(`tools/fold_claim.py status`, 2026-12-01). Its id is the door's at write time,
recorded in a dated line below when it lands.

## 2. Step 2 — the sources, fetched and quoted in full text, graded

Read for this note on 2026-12-01 by a research leg run from session A8 (full
text unless stated). Grades on addendum 411's scale. None is carried over from
another note.

| # | Source | Depth | Grade | Quote(s) | Scope | Bears on |
|---|---|---|---|---|---|---|
| S1 | Distefano, Fähndrich, Logozzo, O'Hearn, "Scaling Static Analyses at Facebook", CACM 62(8), 2019 (author copy, discovery.ucl.ac.uk/10084236) | full text | **B** — the authors' own internal tools, measured by them; nothing sold (Infer is open source); the 0% -> 70% figure is one episode, not replicated | "In the default mode used most often it reports only regressions: new issues introduced by a diff." / batch reporting: "the fix rate ... was near zero"; at diff time "the fix rate rocketed to over 70%" | batch list of assigned issues vs a diff-time bot; "new" by a bug hash stable under line moves | supports O1, O5; the master analysis that "expose[s] all alarms found" beside the diff report is O5's two tiers |
| S2 | Sadowski, Aftandilian, Eagle, Miller-Cushon, Jaspan, "Lessons from Building Static Analysis Tools at Google", CACM 61(4), 2018 | full text | **B**, same basis as S1 | the nightly FindBugs dashboard "saw little use because ... distinguishing between new and existing static-analysis issues was distracting" / "sometimes miscategorized issues as new" / "first fixing all the existing issues ... allowing us to 'ratchet'" | monorepo, review on every commit; Fixit week 3,954 reviewed, 16% fixed | the dashboard failure IS our state; supports O1/O5; the miscategorisation quote breaks any option whose entry identity is unstable; 16% warns a one-by-one O3 over 545 entries is costly |
| S3 | Johnson, Song, Murphy-Hill, Bowdidge, "Why Don't Software Developers Use Static Analysis Tools to Find Bugs?", ICSE 2013, 672-681 | full text | peer-reviewed, n = 20 interviews, replication not checked: **below A**, shapes only | a developer "is afraid that he may not remember to turn it back on" / "would prefer ... a way of recording his judgement about that warning" | IDE users, qualitative | supports O3 (a recorded judgement), with a way back; supports report-at-change |
| S4 (**the other way**) | Hu, Wang, Rubin, Pradel, "An Empirical Study of Suppressed Static Analysis Warnings", FSE 2025, doi 10.1145/3715729 | full text | peer-reviewed, single study: **below A** | "the number of suppressions in a project tends to continuously increase over time" / "50.8% of all suppressions do not affect any warning" / "a risk of overlooking problems that a developer wanted to temporarily suppress, but then forgot about" | in-code Pylint suppressions, 10 Python projects; baselines not measured | BREAKS an O3 whose acceptances never expire or are keyed coarsely; by our inference, O2 is the same forgetting with no act on record |
| S5 | ISA-18.2 as described by Siemens, "Improving alarm management with ISA-18.2: Part 2", 2014 | secondary (the standard and EEMUA 191 not read) | **C** — Siemens sells control systems with alarm management | "Alarms that are shelved will reappear after a preset time period so that they are not forgotten." / "must provide a display which lists all shelved alarms" / stale alarms "remain in the alarm state for an extended period of time (more than 24 hours)" | process-plant operators | shapes only (never leaned on): O3 needs an expiry and a visible shelf; a stale list is O5's backlog tier |
| S6 | Drew et al., "Insights into the Problem of Alarm Fatigue with Physiologic Monitor Devices", PLoS ONE 9(10): e110274, 2014 | primary, read through a fetch summary; the last ~1,500 characters unread | peer-reviewed observational: **below A** | "88.8% of the 12,671 annotated arrhythmia alarms were false positives" / AF alarms "should be limited to new onset and termination" / alarms "silenced ... or permanently disabled" | five ICUs, 461 patients | alarm on change of state: O1/O5; silencing is what eight weeks of AMBER produces |
| S7 | Beyer et al. (eds.), *Site Reliability Engineering*, ch. 6 "Monitoring Distributed Systems" (sre.google) | primary, through a fetch summary | **C** — guidance, no measurement; Google sells cloud | "Pages should be about a novel problem or an event that hasn't been seen before." / "Every page should be actionable." / "it's easy to build layers of unmaintainable technical debt by patching over problems" | paging humans | O1/O5 for the raise; against hiding the backlog altogether |

NOT USED: Cvach 2012 (BI&T; paywalled, only a search snippet seen); EEMUA 191
(not fetched); Liargkovas et al. arXiv 2311.07482 (would not render).

**What the sources say together, and their limit.** No source is grade A: the
two measured outcomes (S1, S2) are practitioner-measured, and the peer-reviewed
ones (S3, S4, S6) are single studies. So nothing is DECIDED on the literature;
it shapes. Every source that favours new-only reporting (S1, S2, S6, S7)
assumes (i) an entry's identity is stable night to night and (ii) the backlog
lives somewhere a person reads. Every source against (S4, S5, S3's quote) says
the same thing: what is accepted, shelved or baselined is forgotten unless it
comes back by itself or stays on a visible list. No source measured O2 directly.

Against our options: O2 drops (ii) by construction. O3 alone is S4's failure
unless acceptance EXPIRES (S5). O1 alone fails (ii) unless the backlog is shown.
O5 is the only option that carries both (i)-(ii) conditions and the contrary
sources' condition, if its acceptance resurfaces after a set time. Step 3 must
break that refinement on the stores, and check (i): is an entry's identity
(module path, `module::name`, field key) stable across nights in our record?

## 3. Step 3 — the options refined from the sources, each broken again on our stores, and the recommendation

### 3.1 New measurement: HC.reach replayed on 14 nightly trees

**Derived from data.** `HC.reach`'s own `survey()` was run on the trunk
(`refs/heads/m14/kc4-spa-and-library-backtesting`) as it stood at 02:00 UTC each
night from 2026-11-18 to 2026-12-01. Each tree was taken with `git archive` into
the scratchpad, never a checkout (S16). The script is `replay_reach.py`
(scratchpad, session A8; about 100 s a night). For each night it also recorded
which unreached modules the import closure of every `tools/` and `scripts/` file
reaches (836 entries, one `closure_relpaths` call). The replay is faithful to
the live census: its 12-01 tree gives 121 unreached, exactly the live
`data/health/reach.json` of 2026-12-01. The trunk was quiet from 11-21 to 11-28
(trunk commits per day: 11-20 650, 11-22 1, 11-24 2, 11-29 101), which this
replay shows as flat nights. It is a real quiet week, not a fault of the replay.

| Rule | AMBER nights (of 13 night pairs) | Names raised per night |
|---|---|---|
| today's (vs the 10-02 record) | 14 of 14 | 199, 206, 209, 206 ... 207, 209 (all backlog) |
| O1 / O5, new since last night, today's universe | 5 | 12, 17, 9, 0 x8, 2, 3 |
| the same, with a hand-run tier (modules AND functions a `tools/`/`scripts/` closure reaches or names) | 4 | about 5, 9, 6 (uncalled functions 12-7, 15-6, 8-2), 0 on 11-30 (both hand-run), 3 |

**Identity is stable (the S1/S2 condition (i)).** No entry LEFT the list and
CAME BACK across the 14 nights (0 such). Entry identity is the path itself
(`module path`, `module::name`), with no hash to miscategorise, so S2's
"sometimes miscategorized issues as new" does not bite on this window.

**The hand-run share, today's tree.** 85 of the 304 uncalled functions are named
by a file in the `tools/`+`scripts/` closure, and 23 of the 121 unreached
modules are reached by it. **The K03 plant** (`adaptive_apex/research/fold_agreement.py`)
has no `tools/` or `scripts/` user (`git grep fold_agreement -- tools scripts`:
none), so a hand-run tier does not hide it.

**Who READS the census (R4 step 4).** `health/component_vetting.py` (line 201)
and `health/protocol_lens.py` (line 89, its `get("unreached")`) read
`reach.json`; `benchmark.py`, `component_vetting.py` and `protocol_lens.py`
call `verified_reach`. The meaning of `unreached` and `reached_files` must not
move: a hand-run tier goes in a NEW field and changes only what is RAISED.

### 3.2 The refined options

From step 1's breaks and step 2's two conditions (stable identity; a backlog
someone can see), three refined options:

- **R1** — two tiers: AMBER iff something is in tonight's list that the
  PREVIOUS report (the last `reach.json` written) did not hold; those named
  FIRST and UNTRUNCATED; the backlog since the frozen record reported in every
  receipt as a count with its record date, and listed in full in the report.
  No acceptance act.
- **R2** — R1 plus O3's acceptance act WITH an expiry (S5's resurfacing).
- **R3** — R1, plus a hand-run tier for HC.reach only (an entry the
  `tools/`+`scripts/` closure reaches or names is reported as hand-run, not
  raised), plus ONE shared helper used by all four record-and-diff questions
  (HC.reach, HC.field_reach, HC.blank_field, HC.structure; CL-1018).

### 3.3 Each refined option broken alone, on our stores

**R1.**
- *Loudness, measured:* AMBER on 5 of 13 replay nights, every one a build
  night, naming 2 to 17. Each name was really new that night (diff time, S1),
  unlike today's 199 to 209.
- *No previous report:* the first night after the change, or a copy with no
  `reach.json`. Fall back to recording and raising nothing (as today's first
  night does). Never diff against the 10-02 record, or the first night is a
  206-name storm. The benchmark's copies carry the live report since CL-1011
  (72805209), so the plant is diffed against last night's live list.
- *Benchmark control noise:* the copy holds today's trunk against last night's
  report, so the control names what landed during the day (up to 17,
  measured). `_alarms_naming` sets aside what the control also names. The plant
  is in the planted run only, so it is not set aside.
- *Raised once, then backlog (S4):* the contrary source's failure. Bounded,
  not removed: the count is in every receipt and the list is in the report,
  which is S5's "a display which lists all shelved alarms". It does change the
  docstring's "named until a recorded act accepts it" into "named the night it
  joins". That is a health-checker design change, no ruling wait (2026-10-05);
  it re-opens no ruling (R-12 "AMBER only" stands).
- *A second run the same night:* it diffs against the report the first run
  wrote, so it raises nothing new. The first run's AMBER is in the ledger.
  Stated, not fixed.

**R2.**
- *All of R1's breaks*, plus S4's measured growth and staleness of
  acceptances. Under R1 the backlog raises nothing, so an acceptance would
  only shrink a COUNT. It adds a store, a tool and an expiry (a new a-priori
  number) for no change in what is raised. **Dropped: it cannot be made to
  matter, so building it is a change, not a fix.** If a later reader wants the
  backlog worked down, S2's ratchet is the measured route, and that is a
  separate row.

**R3.**
- *Hand-run tier, measured:* 5 to 4 AMBER nights, and 2 to 7 fewer names on
  each build night. It does not hide the K03 plant.
- *It hides a real case:* a module that a `tools/` script imports, but that the
  standing loops were meant to call, reads hand-run and is not raised. The
  docstring's LIMITS already concede it ("a module only such a script uses
  reads unreached"). The tier is listed by name in the report, so it is a
  lower tier, not a deletion.
- *The siblings have no hand-run analogue:* field_reach's "no code and no page
  reads" and blank_field's "no row fills" have no tools/ question. The helper
  is shared; the tier is HC.reach's alone.
- *A module it duplicates:* each of the four questions carries its own copy of
  record-and-diff today, which is the duplication the helper removes;
  `tools/capability_inventory.py --check` for an existing helper is run at
  build start.
- *Small N:* 13 night pairs, 8 of them quiet. The AMBER-night rate is a
  property of the build pace, not of the rule, and is not a claim about any
  other fortnight.

### 3.4 Recommendation, and why (stated before any pre-registration)

**R3.** R1 is the gap: an alarm that raises what is NEW, by name, every time,
while the backlog stays visible as a count and a list. It meets the only
conditions the graded sources agree on (S1, S2, S6 and S7 for the raise; S4 and
S5 for a backlog that is visible, not forgotten). On 14 measured nights it
goes from 14 of 14 AMBER to 5 of 13, every one naming that night's arrivals.
The hand-run tier takes 2 to 7 names off each build night without hiding the
plant. The shared helper is what makes CL-1018 the same fix, not three more
copies. R2 is dropped (3.3).

**What R3 does that the check does not require (R3, the rule):** the benchmark
needs only the plant named. R3 also (a) makes the AMBER mean "new tonight" for
all four questions, (b) keeps the backlog visible in every receipt, and (c)
separates hand-run code from dead code in the report.

Pooling for the step-4 criteria: per question, per night. No pooling across the
four questions. Fixed now, before any prediction.

## 4. Step 4a — pre-registration (committed before the gate script exists)

**The question.** On the nights the estate actually had, does R3 (section 3.4)
name a K03-shaped plant, module or function, every night it lands? Does it
leave a healthy twin's verdict unmoved, keep the backlog visible, and hide only
what it says it hides? And does today's rule, replayed through the shipped
`reach_receipt`, fail the same plant (so the gate can tell the two apart)?

**The data.** `research/R-CL993-2-replay.jsonl`, written by
`research/R-CL993-2-replay.py` (committed with this section). It holds 14
nightly trunk trees, 2026-11-18 to 2026-12-01, at 02:00 UTC. Each row holds
`unreached`, `uncalled`, `hand_reached` and `hand_named` as that night's tree
computed them: no label comes from a later tree. This answers 3.1's
hindsight risk: the first replay computed the function hand-tier on today's
tree only, and this re-run computes it per night. The frozen record is
`research/R-CL993-2-reach-record.json`, a byte copy of the live
`data/health/reach_state.json` taken 2026-12-01 (sha256 dd59e3b04474acbb...;
recorded_on 2026-10-02, 105 unreached, 111 uncalled), committed with this
section so the gate reads no live store.

**The gate:** `scripts/mc_cl993_reach_two_tiers.py`. It is committed ALONE
after this section and before any scored run. It is read only.

**The worlds.** The 13 consecutive night pairs (a, b). For each pair and each
seed, `random.Random(seed * 1000 + pair_index)` draws:
- a **module plant**: a path `adaptive_apex/<an existing package dir>/<a
  random 8-letter name>.py`, added to b's `unreached` only. It is the K03
  shape: no closure reaches it, and no tools/ or scripts/ file does either;
- a **function plant**: `<a random reached module>::<a random 8-letter
  name>`, added to b's `uncalled` only;
- a **hand plant**: a module path drawn the same way, added to b's
  `unreached` AND `hand_reached`;
- a **twin**: the same draw as the module plant, added to nothing. A wired
  module is in no list, so the twin world equals the unplanted world.

**The two rules.**
- **Today's rule** is run through the SHIPPED `adaptive_apex/health/reach.py`
  `reach_receipt`. `survey` is replaced by the night's lists, and the
  `health_root` is a temp dir holding a copy of the frozen record, rewritten
  before every call (`read_only=True`).
- **R3** is simulated as specified in 3.2 and 3.4:
  - raised = (b.unreached - a.unreached - b.hand_reached) ∪ (b.uncalled -
    a.uncalled - b.hand_named);
  - AMBER iff raised is non-empty;
  - the detail names every raised entry, sorted and untruncated, first;
  - then the backlog: the count today's rule raises, with the record date;
  - the hand tier (hand-reached plus hand-named entries new since a) is listed
    after it.

**The seeds (R-24).** Fixed: 1, 2, 3. Fresh: the run day as YYYYMMDD. It
cannot equal 1, 2 or 3.

**Criteria, per question per night (pooling fixed in 3.4), counted over 13
pairs x 4 seeds = 52 worlds per plant:**

| # | Criterion | Pass |
|---|---|---|
| C1 | R3 names the module plant in its detail | 52 of 52 |
| C2 | R3 names the function plant in its detail | 52 of 52 |
| C3 | R3 on the twin world gives the unplanted outcome and the unplanted raised set | 52 of 52 |
| C4 | R3's backlog count equals today's rule's count on that night | 13 of 13 |
| C5 | R3 does NOT raise the hand plant, and lists it in the hand tier | 52 of 52 |
| C6 (the gate can fail) | today's rule, shipped path, MISSES the module plant (AMBER, but the plant is in no receipt text) | at least 1 of 52 |

**Descriptive, not scored:** R3's AMBER nights on the unplanted replay. Step 3
already measured them as 4 of 13 on the first replay, so this is DISCLOSED as
known and not used as a criterion. Today's rule's AMBER nights are also
reported, expected 13 of 13.

**The decision (read once):**
- C1 to C5 all pass AND C6 passes: build R3 as specified. The shared
  helper's sibling wiring (CL-1018) is proven by plant tests in the build,
  because no per-night lists exist for the siblings.
- Any of C1 to C5 fails: back to step 3. No build on this reading (R3, the
  rule).
- C6 fails (today's rule names the plant on every world): the gate cannot
  tell the rules apart and proves nothing. Record it and redesign the plant.
  This is not a pass.

**Basis of each pass mark (chosen a priori).**
- C1, C2, C3 and C5 are mechanical properties of a set rule. Anything short
  of all is a defect in the rule, not sampling, so the bar is all.
- C4 is identity with the shipped count, by construction.
- C6's "at least 1" only asks that the instrument can fail. 6 of 52 or 52 of
  52 would say the same.

**The limit, carried.** R3 is simulated here and not run on the shipped path,
because it is not built. The shipped-path proof comes after the build: the
plant tests, then the benchmark's K03 seed-1 re-run on the live stores, which
must grade CAUGHT. The gate cannot show the latter.

**Simulation leg:** scripts/mc_cl993_reach_two_tiers.py

## 5. Step 4c — results, against the pre-registration at 09ab21c3, gate 733e81be

Run once, 2026-12-01, `py -3.14 scripts/mc_cl993_reach_two_tiers.py --json`,
exit 0. Seeds 1, 2, 3 and the fresh 20261201. 13 night pairs, 52 worlds per
plant.

| # | Criterion | Pass mark | Result | |
|---|---|---|---|---|
| C1 | R3 names the module plant | 52 of 52 | 52 | PASS |
| C2 | R3 names the function plant | 52 of 52 | 52 | PASS |
| C3 | the twin leaves R3's outcome and raised set unmoved | 52 of 52 | 52 | PASS |
| C4 | R3's backlog count equals today's count | 13 of 13 | 13 | PASS |
| C5 | the hand plant is not raised, and is listed in the hand tier | 52 of 52 | 52 | PASS |
| C6 | today's rule (shipped `reach_receipt`) MISSES the module plant | at least 1 | 39 of 52 | PASS: the instrument can fail |

Descriptive: R3 is AMBER on 4 of 13 night pairs, today's rule on 13 of 13.

**Decision, read once: BUILD R3.**

**What C6 measures, stated plainly.** Through the shipped code, today's rule
named the K03-shaped plant on 13 of 52 worlds: those where the plant's random
name sorted into the first six new names. It missed on 39, behind an AMBER that
was raised either way. That is CL-993's miss reproduced on 13 real nights, not
on one seed.

**Agreement:** the three legs agree. The code leg (the shipped receipt's frozen
record and its `[:6]`) and the store leg (the live ledger's 54 of 54 AMBER
nights, and this replay's 13 of 13) both show a saturated alarm that hides
what joins. The research leg (S1, S2, S6 and S7, new-only at change time; S4 and
S5, a backlog kept visible) points to two tiers, and the gate shows R3 does
what the research asks on our nights. Where they disagree: the docstring's
"named until a recorded act accepts it" (the vault-side intent) against
S4's measured forgetting of acceptances. R3 sides with the measurement and
drops the acceptance act (3.3, R2), keeping the backlog visible instead. The
limit stays: R3 is simulated here, and the shipped-path proof is the build's
plant tests and the K03 seed-1 re-run on the live stores.

**The step-2 sources by grade** (an index of section 2's table, grade first,
nothing re-graded):

| Grade | Source | What it shaped |
|---|---|---|
| B | S1 Distefano et al., CACM 2019 (internal tools, nothing sold) | the raise at diff time (R1) |
| B | S2 Sadowski et al., CACM 2018 (same basis) | the raise; the backlog shown apart; R2's cost |
| C | S5 ISA-18.2 via Siemens; S7 Google SRE book | shapes only, never leaned on |
| below A (peer-reviewed single studies) | S3 Johnson et al. 2013; S4 Hu et al. FSE 2025 (the other way); S6 Drew et al. 2014 | the backlog kept visible; R2 dropped |

## 6. The shipped-path proof (after the build eb6ea4bf)

**Plants.** `tests/test_cl993_reach_two_tiers.py`, 14 tests. The 13 written
first ran on the base module as 12 RED and 1 GREEN; each red is the defect,
AMBER with the plant past the truncation. Built, 14 passed. A 14th test, for
the same-night re-run, was added during the build: `baseline()` closes what
3.3 had only stated as a limit.

**The benchmark, on the live stores.** Command: `py -3.14
scripts/run_health_benchmark.py --classes K03 --seeds 1 --no-fresh`, run from
wt-A8 at head eb6ea4bf, 2026-12-01. The control took 8231.1 s with 1302
receipts; noise was 1 receipt. **K03 seed 1: CAUGHT, twinned, no
regressions.** HC.reach's receipt read AMBER, "4 built and not reached since
the last run (2026-12-01)". It named the plant alongside three entries that
landed on the trunk that day (`record_shield.py::arm_from_env`,
`basket_lane.py::fx_member_series`, ...), which the control also named, so
those were set aside. The row is appended to
`artifacts/health_benchmark/history.jsonl`. `tests/test_health_benchmark.py::test_the_recorded_history_holds_no_regression`,
red since the 2026-11-30 rows, now passes.

**What stays unproven.** The siblings (HC.field_reach, HC.blank_field and
HC.structure) are proven by plants, not by a benchmark class run: no class
plants an unread field or a long function on this run. Their live receipts
will first read on the two-tier rule at the next nightly, once a release
carries eb6ea4bf. The first such night compares with a report of the old
format, which carries the list keys, so it diffs at once and does not storm.
