# R — Git with many agents, and a working / live split that promotes cleanly

*Session amos-assistant, 2026-10-27. Research only: no code, no commit, no vault register row. Written at
Hussain's request: "do an extensive research on using git with multiple LLM agents ... how we can cleanly have a
working and live split with also pushing the working split to live ... keep the live ready version separate right
after we've been through a build and right before we take on a new session ... research what we are missing, what
we need not just in terms of code but in terms of governance as well."*

---

## 0. The short answer

**His proposal is right about the shape and wrong about the cause.**

- Building the live copy FROM A COMMIT is not the wrong approach. It is the standard one: *"only build your binaries
  once"* (Humble & Farley, carried from `research/R-CL244-release-model.md` §5), *"the same artifact that was tested
  is what is being deployed"* (Thoughtworks, §2 below). The export, the junctions, the stamp, `verify`, `adopt`,
  `rollback` and the adopt authority (F109) are all sound and are kept.
- What is missing is **a named LIVE-READY line that is separate from the working line, advanced only when a whole
  commit has passed the gate, and advanced BEFORE new work starts.** Today the working branch and "what is
  live-ready" are the same ref (`m14/kc4-spa-and-library-backtesting`), there are **zero tags** in the repository,
  and the gate runs AFTER a commit is picked for release, on a batch of 60 to 90 commits at a time. Both release
  attempts since 2026-10-17 failed on that batch, and 7 or 8 of the 11 "new failures" are tests that read live
  state, git or the ledger rather than code (§1.4).
- The refinement therefore keeps the export and changes the REF it is built from, and adds a RULE for when the ref
  moves. In the literature this is the forty-year-old *Not Rocket Science Rule* (§2.2): a line of code that always
  passes its tests, advanced only by a tested fast-forward. In his words: "push the live-ready version first, then
  keep building."
- The multi-agent half has one dominant finding: **nine sessions commit into ONE working tree.** Every coordination
  tool this estate has built in the last three weeks — HEAD-plus-mine blobs, `fold_claim`, the `.rwlock`, the
  travelling-addendum rules, the "peer's uncommitted lines" test failures — exists to cope with that. The
  standard answer, which Anthropic's own documentation and every 2026 practitioner source give, is one git
  worktree per agent (§2.5). The estate already has the mechanism it needs to make a worktree work here (the
  release's junction set for `data/` and `artifacts/`).
- Governance is SILENT on all of it: ARCH-06 §28 names environments, §39 the clean release manifest, §12 the
  authority classes; none defines "live-ready", who may promote a commit to it, what a session owes before it starts
  new work, or which branch a session may commit to. Under §51.8 that silence authorises nothing, so §6 drafts the
  amendment (ground 51.1(a) SILENT and (e) EXTENSION) and the vault carries it as an unsigned DRAFT.

Everything below is the evidence for those six sentences, with the files and quotes.

---

**Agreement:** the graded sources (§2), the estate's own measurements (§1) and the diagnostic build's re-run (§1.4's
dated note, prod-07) agree that the gate failures are the environment around the export and not the code, and that
the missing object is a tested, named commit before export; they disagree with the request's premise that building
from commits is wrong (§3 item 5). One leg of this note was REFUTED after it was written: §4.4's junction set for
worktrees, by the simulation in `research/R-GIT-4-WORKTREE-SESSION-BINDING.md`, which replaces §4.4's second
sentence.

## 1. What exists today — measured on this estate, 2026-10-27

### 1.1 The repository shape

| Measured | Value | How |
|---|---|---|
| Branches, local | `m14/kc4-spa-and-library-backtesting` (every session commits here), `master`, `evidence/live-stores`, `sharia-task-branch`, `worktree-m0-ledger` | `git branch -a` |
| Tags | **0** | `git tag \| wc -l` |
| Live sessions | 9 engineering sessions plus this one, all started 12 days ago, all in the ONE working tree `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` | `ListAgents`; the session names carry no worktree |
| Commits per day, 2026-10-13..27 | 2, 22, 55, 46, 46, 4, 89, 49, 3, 15, 65, 78, 11 | `git log --format=%ad` |
| Commits through the commit route since 2026-10-20 | 188 of 190 carry the `Commit-Route: safe_commit` trailer | `git log --format=%(trailers:...)` |
| A merge or integration step | **none**: a commit lands on the shared branch the moment `safe_commit` runs; nothing runs the suite on the merged result before it lands | `tools/safe_commit.py` docstring: *"Commit explicit paths as HEAD-plus-mine; a moved HEAD REFUSES, never reverts"* — it proves bytes and refuses reverts; it does not test |
| Coordination layer | `tools/fold_claim.py` (file and function claims), `tools/safe_commit.py` (private index, HEAD-plus-mine blobs, revert refusal, census), `tools/assignments.py` (cluster hands), `MILESTONE_LEDGER.md.rwlock`, cross-session messages through this session | read |

### 1.2 The release model as built (CL-244, addenda 717, 783, 786–791; F109 addendum 874)

`tools/release.py`'s own docstring (read 2026-10-27): *"build: `git archive` of ONE commit into `<releases>/<release
id>` ... every exported file's blob id checked against the commit's tree, the stamp written last. Then ruling 1's
GATE, recorded on the stamp: the suite run INSIDE the release ... compared with the previous release's; a NEW
failure reads the gate FAIL. Then each CHANGED module's simulation gate ... adopt: the live tree's release state
names this release CURRENT and the `releases/current` junction is re-pointed."*

Ruling 717, verbatim: *"Adopt the release model ... a non-git export of a tested commit ... Releasing requires no
new test failures since the last release, each changed module's simulation gate passing, and a replay of recent
days showing which decisions change."* Cadence: *"weekly, plus urgent fixes in between."*

What the ruling and the build both leave undefined: **which commit is "a tested commit"** and **who decides**. In
practice `build --commit HEAD` takes whatever the shared branch holds at that instant.

### 1.3 The state of the releases

`py -3.14 tools/release.py list`, 2026-10-27:

```
r20261017-3ced892   exported 2026-10-17   gate PASS
r20261017-556c49d   exported 2026-10-17   gate PASS   <-- CURRENT  (environment UNRECORDED, pre-F108)
r20261020-0f2d6e1   exported 2026-10-20   gate FAIL   (9 new failures; 91 changed modules; mc gates failing)
r20261020-2cda514   exported 2026-10-20   gate FAIL   (11 new failures)
```

The current release is ten days old. Every build since (the receipt-chain lock CL-393, the void list CL-395, the
Kraken charge CL-398, the sealed suite F106, the adopt authority F109, the F15 premium route, F91, F93 ...) is in the
working branch and in no release. The scheduled task "AMOS Loop Manager" runs `releases\current`, so none of it
runs.

### 1.4 Why the two gates failed — read from the stamps, not guessed

`r20261020-2cda514/RELEASE.json`, `gate.new_failures` (11 nodes), classified against `tests/live_state_tests.json`
as it stands today (129 declared live-state tests, F106):

| Failing node | Reads | Class |
|---|---|---|
| `test_creation_cost_block_as_of.py::test_a_date_is_the_baseline...` | live cost blocks | **declared live-state** (F106 manifest) |
| `test_creation_cost_block_as_of.py::test_every_run_on_shape...` ×4 params | live cost blocks | **declared live-state** |
| `test_creation_reads_cost_block.py::test_the_loader_actually_loads...` | live cost blocks | **declared live-state** |
| `test_pending_expiry.py::test_gaps_longer_than_one_day_exist...` | live decisions store | live-state (CL-412, S-BG-7669 live gap) |
| `test_f91_session_accountability.py::test_q16c_the_git_reader_dates_a_real_heading...` | **git** | fails where there is no `.git` — the class `R-CL244-release-model.md` §8 names: *"a named set of tests fails only where there is no `.git`"* |
| `test_health_benchmark.py::test_every_logged_fault_has_a_class_and_no_class_is_invented` | `FAULT_CLASS` against the **vault** fault log | repo/vault race (the class CL-402 fixed on 2026-10-26 for the door tests) |
| `test_addendum_citations_are_quote_verified.py::test_every_code_path_the_newest_addendum_names_resolves` | the **ledger**'s newest addendum | ledger state |
| `test_cl132_sitting_ruling_route.py::test_the_tickets_tool_prints_the_conditional_watch` | tickets record | not classified here |

**Reading: at most 1 to 3 of the 11 are candidates for a code regression; 7 or more read state the frozen export
does not carry or carries differently.** The gate was measuring the export's environment, not the commit's code.
F106 (addendum 879, 2026-10-23) built the answer — the hermetic lane and the live lane, read-only on junctions,
`tools/sealed_suite.py` running one COMMIT in both — three days after these two releases were built. **No release
has yet been built with the sealed suite as its gate.** That is the first, cheapest thing to do, and it needs no
design change (§5, step 0).

*Dated note, 2026-10-27, later the same day (append, not a rewrite): step 0 was RUN.* Hussain handed the diagnostic
build to session prod-07 ("give it to prod 07"); it built `r20261027-21e165f` from commit 21e165fb with
`tools/release.py build --commit HEAD --on 2026-10-27` (release-acts chain row e801671bc175), gate **FAIL**, not
adopted, the scheduled task untouched. Its measured reading REPLACES the by-name classification above, which was
read from the stamp without re-running anything. Suite inside the release: 10,610 collected, 10,537 passed, 57
failed, 16 skipped; replay 0 of 15 decisions changed; environment SAME. Gate comparison: 17 regressions = 11
missing nodes (ruled retirements: F97 ×8 addendum 817, F14 ×3 addenda 768/800) + 5 vault + 1 declared
live-state. **Class of the 57 failing suite nodes, each re-run by prod-07 in a private clone with `GIT_*`
scrubbed: reads git 47 (44 pass once a `.git` is present; 3 depend on WHICH repo is the git), reads the vault 5
(the vault working copy carries the CPB- qualification uncommitted since addendum 430, so five tests pass only
on the working copy and fail on the committed vault the gate reads), declared live-state 3, live-state not
declared 1, pre-existing code failure 1 (`test_r24_proposal_legs`, fails at base too), code regression 0.** Of
242 MC gates selected, 142 GREEN, 72 RED: reads git 26, timeout 9 (the 180 s budget is below their runtime),
harness 3, network or EODHD key 3, **stale gate after a later fold 6** (each bisected to the fold commit:
mc_barclose at 2c2c6f8e F14; mc_cl207_cost_block_unit at 81d65f15 F12; mc_cl88_pool_witness at e23404c2 F05;
mc_f04_shape_map at 7fc530fc F67; mc_f50_forward_judge at db63e001 F50; mc_f59_regime_proposals at 48fe2413
F60), and 25 RED at their own landing code on today's state (ledger/vault/register readers 7; RED on its own
record at landing 3; live state not declared or absent from the estate copy 13; environment 2). The reading
confirms §0's premise more strongly than the stamp did: **zero code regressions in 60-plus commits; the gate
reads the environment around the export.** It also adds a class §1.4 did not have — a fold reruns its OWN gate
and never the other gates reaching the modules it changed, so six gates went stale and were found only at the
release build (prod-07's candidate fault a). Candidate faults a–f are held unlogged until Hussain names an owner;
the stale-gate repairs are a CHECK change and take §46.3's route, one per owning cluster, by R3.

### 1.5 What the coordination layer has cost — the record's own words

From this session's memory notes and the ledger, each a real incident in one shared tree: a `git stash` that reset
59 live ledgers; a renumbering whole-file replace that corrupted six of a peer's rows; blob commits reverting peers
(3ac1d95, 7e1e16d, f5ffcb1); the travelling-addendum deadlock; index damage making `git diff` lie; a peer's untracked
module passing in the tree and failing to collect at HEAD; `MILESTONE_LEDGER.md.rwlock`; the "peers' uncommitted
mid-edit lines" explaining 34 of 36 failures in prod-7a's 2026-10-26 suite run. None of these is a defect in any
session's work. **Each is the shared working tree.**

---

## 2. Research — graded, with what each source says and what it shapes

Grades as this estate uses them: A primary (the tool's own documentation, a peer-reviewed measurement), B a
practitioner source with a track record, C a vendor or blog post. Sources already graded in
`research/R-CL244-release-model.md` §5 (Humble & Farley; SRE ch. 8; Dumitraș; Crameri; Gray; Armstrong; Rossi;
Accelerate) are CARRIED, not re-graded.

### 2.1 Continuous integration — the mainline must stay healthy

| Grade | Source | Says (quoted) | Shapes |
|---|---|---|---|
| B | Fowler, *Continuous Integration* (martinfowler.com, 2024 revision; read 2026-10-27) | *"every developer should commit to the mainline every day"*; the CI service *"checks out the head of the mainline into an integration environment and performs a full build"*; *"Continuous Integration can only work if the mainline is kept in a healthy state"*; *"The whole point of Continuous Integration is to provide rapid feedback"* | This estate does the first (40–90 commits a day) and none of the rest: nothing checks out the head of the mainline and builds it before or after a landing. The nightly runs the suite on the tree, which is not the head of the mainline but the head plus nine sessions' uncommitted edits. |

### 2.2 The Not Rocket Science Rule — test the merge, then fast-forward

| Grade | Source | Says | Shapes |
|---|---|---|---|
| B | Mergify, *The origin story of merge queues* (read 2026-10-27); bors forum "Other apps that implement the NRSROSE" | Ben Elliston, early 2000s: *"automatically maintain a repository of code that always passes all the tests."* Graydon Hoare built bors (2013) for Rust: it *"merged the PR into a temporary branch and ran the full test suite. If the tests passed, Bors fast-forwarded main to that merge commit. If they failed, it reported the failure and left main unchanged."* Hoare: the approach *"is not rocket science ... just tedious to do manually, hence ripe for automation."* | **The exact mechanism his proposal describes.** A ref that only ever moves by a tested fast-forward IS "the live-ready version kept separate." Here the ref is `live-ready`; the test is the sealed suite plus the changed-module gates plus the replay; the fast-forward is the promotion act. |
| B | Graphite, *Bors, Google TAP and the merge queue*; Shopify Engineering, *Successfully merging the work of 1000+ developers* | merge queues serialise landings and test each candidate against the result of the ones before it; batching when the suite is slow | The suite here is ~15–25 min parallel (`-n 16`), ~1 h serial, against 40–90 commits a day: the rule cannot run per commit. §4 takes the batched form: a promotion attempt per day plus on demand, each attempt naming one commit. |

### 2.3 Trunk-based development: branch for release, or tag — never a branch per environment

| Grade | Source | Says (quoted) | Shapes |
|---|---|---|---|
| B | Hammant, trunkbaseddevelopment.com, *Branch for release* (read 2026-10-27) | Branch *"only when necessary, on incompatible policy, late, and instead of freeze"* (citing Wingerd & Seiwald); fixes go to trunk first: *"fix it there with a test, watch that be verified by the CI server, then cherry-pick that to the release branch"*; releasing from a tag on trunk is *"a decent optimization for many teams, if possible"*; in git, *"create a tag from the released commit before deleting the branch"* | The live-ready line is a TAG (annotated) or a branch that only fast-forwards. No fix is ever made on it; an urgent fix lands on the working line, passes the gate, and is promoted (ruling 717's "urgent fixes" is a promotion of one more commit, as `R-CL244` §5 already reads it). |
| B | Thoughtworks, *Enabling trunk-based development with deployment pipelines* (read 2026-10-27) | *"Anti-pattern #2 - Branch per environment ... encouraged by many CI tools that do not provide a true deployment pipeline"*; *"because you rebuild the artifacts for every branch, there is even more risk"*; *"the same artifact that was tested is what is being deployed"*; *"your mainline must always be in a state that it can be released to production"* | Confirms the export-from-one-commit is right and the fix is NOT a second branch that sessions edit. `live-ready` is never edited, only advanced; the export is built from it once. |
| B (carried) | Humble & Farley 2010; Beyer et al. (SRE) ch. 8 | *"Only build your binaries once"*; builds hermetic; branching at a revision *"avoids inadvertently picking up unrelated changes"* | the export stays; the sealed hermetic lane is the gate's correct form |

### 2.4 Promotion markers: tags are immutable, hooks refuse

| Grade | Source | Says (quoted) | Shapes |
|---|---|---|---|
| A | git-tag(1) (read 2026-10-27) | Annotated tags *"contain a creation date, the tagger name and e-mail, a tagging message, and an optional cryptographic signature"*; `-s` makes *"a cryptographically signed tag"*; on re-tagging: *"people MUST be able to trust their tag-names"* — use a new name, never move one | Each promotion is an annotated tag `live/r<date>-<sha7>` carrying the gate record's digest in its message; a tag is never moved; Hussain's adoption may be a SIGNED tag when the second account (F109, deferred) exists. |
| A | githooks(5), `pre-receive` and `update` (read 2026-10-27) | *"If the hook exits with non-zero status, none of the refs will be updated"*; the update hook *"executes once for each ref to be updated"*; both run only on push, in the receiving repository | The strong form of the promotion guard: a bare integration repository beside the tree whose `update` hook refuses any push to `live-ready` that is not a fast-forward of a gate-passed commit. Git has no hook that guards a LOCAL `git branch -f`, so the weak form (a tool as the one writer plus a nightly reader) is what the single-account estate can have today; the strong form waits on the second account (§6, R-GIT-6). |
| A | Anthropic, *Run parallel sessions with worktrees* (code.claude.com/docs/en/worktrees, read 2026-10-27) | *"Running each Claude Code session in its own worktree gives it a separate copy of the files to edit, so one session can build a feature while a second fixes a bug"*; worktrees *"share ... the repository's `.git` directory"*; `.worktreeinclude` copies gitignored files such as `.env`; isolation checks block edits and git redirects into the main checkout; *"On Windows, removing a worktree doesn't delete files outside it ... Claude Code deletes only the link and keeps the folder it points to"* | One worktree per session is the vendor's own recommendation, and the Windows junction note says the release's junction trick is safe inside a worktree. The `.git` is shared, so `safe_commit`'s private-index route still works unchanged. |

### 2.5 Many agents in one repository — the measurements

| Grade | Source | Says | Shapes |
|---|---|---|---|
| A | Xu, Subramanian & Karthik 2026, *AI Agent Pull Requests on GitHub: Frequency, Structure, and Merge Conflict Rates*, arXiv:2607.04697 (as reported by Vaughan 2026-07-28; abstract-level figures not re-read here) | 33,596 agent PRs, 2,807 repositories; *"40.2% of repositories contained agent-authored PR pairs with exact temporal overlap"*; textual conflict rate, 716 three-way merges: **cross-agent 41.7% (CI 33.1–50.9%) against same-agent 19.8% (16.8–23.2%)**; 84.4% of conflicts in source code | Two agents of different kinds on one repository conflict twice as often as one kind. Worktrees stop them clobbering each other's FILES; they do not stop MERGE conflicts. So file claims (`fold_claim`) stay, and the mixed-vendor case (his "a mix of claude code with other llms") is the case that most needs them. |
| A | *AgenticFlict* dataset, arXiv:2604.03551 (abstract read 2026-10-27) | *"142K+ Agentic PRs collected from 59K+ repositories"*; *"29K+ PRs exhibiting merge conflicts, yielding a conflict rate of 27.67%"*; *"noticeable variation across agents"* | roughly one agent PR in four conflicts; integration order and a rebase step are not optional at nine agents |
| C | Vaughan 2026-07-28 (practitioner write-up of the above) | recommendations: *"Scope each agent to a non-overlapping set of files or modules"*; *"Merge child PRs sequentially with rebases"*; run `git merge-tree` in a post-tool hook to catch conflicts early; agents *"can't see each other's branches or claim files"* without a protocol | This estate already has the claim protocol the paper calls for (`fold_claim`); what it lacks is the sequential, tested landing. `git merge-tree` is a cheap pre-landing check `safe_commit` could run. |
| C | Tembo, Augment, Mike Mason (2026 practitioner guides) | one worktree per agent; one integrator resolves a conflict, never two agents; collision hotspots are registries, config and routing tables | The hotspots named are this estate's `id_registry.py`, `benchmark.py`'s `FAULT_CLASS`, `fold_clusters.py` and the ledger — exactly the files the HEAD-plus-mine blob rules exist for. |

### 2.6 What was looked for and not found

- A git hook that guards a LOCAL ref update (`git branch -f`, `git update-ref`): none exists; hooks guard pushes.
  Hence the one-writer-plus-nightly-reader form in §4, the same form F109 chose for adopt ("detected, not
  prevented: one account runs everything").
- Any source recommending a branch that agents edit AND deploy from: none. Every source that addresses it calls it
  the anti-pattern.
- Hoare's original post (graydon2.dreamwidth.org/1597.html) timed out twice; the rule is quoted through Mergify and
  the bors forum, both of which link it. Grade B accordingly.

---

## 3. Reading his proposal against the record

> "keep the live ready version separate right after we've been through a build and right before we take on a new
> session. so before we build we can push the live ready version first and then keep building"

Decomposed:

1. **"keep the live-ready version separate"** — a second REF, not a second folder. Today there is one ref. The
   export folder is already separate and already frozen; what is not separate is the NAME of the commit that
   earned it. Fix: `live-ready` (a branch that only fast-forwards, or a series of annotated tags; §4 takes both,
   the tag as the record and the branch as the convenience, the same pattern as the release state file and the
   `current` junction in R-CL244-3).
2. **"right after we've been through a build"** — the gate runs when a build is COMPLETE and COMMITTED, on that
   commit, and if it passes, that commit is promoted. This is NRSR applied at build granularity rather than commit
   granularity. It is also what ruling 717's "a tested commit" meant and never defined.
3. **"right before we take on a new session"** — a session-start protocol: before a new cluster is handed, the
   state of the line is read; an un-promoted gate-passed HEAD is promoted first; a failed gate is attributed first.
   This is the "fix broken builds immediately" rule (Fowler) with the estate's own words: **a build waiting on
   promotion goes first**, the same precedence this session already applies to a build waiting on Hussain.
4. **"push the live-ready version first"** — in the estate's vocabulary, promote-then-export-then-adopt. Promotion
   is engineering's act under a rule (like `build`); export is mechanical; adoption stays Hussain's (F109). Nothing
   about who adopts changes.
5. **"building a live split from the commits is the wrong approach"** — disagreed, with the sources: the export
   must come from a commit, or it is not reproducible (§39: *"reproducible from a clean release manifest"*). What
   was wrong is that the commit was chosen first and tested second. Promotion reverses that order.

---

## 4. The design — three refs, three acts, one rule

### 4.1 Refs

| Ref | Who writes it | How it moves | What it means |
|---|---|---|---|
| `m14/...` (rename later to `work`; the rename is cosmetic and not proposed now) | every session, through `safe_commit` | as today | the integration line; may be red; where every build lands |
| `live-ready` | ONE writer, `tools/promote.py` (not yet built) | fast-forward only, to a commit on the working line whose promotion gate PASSED on that exact commit | "a tested commit" in ruling 717's sense; the only ref `tools/release.py build` may export |
| `live/r<date>-<sha7>` (annotated tag) | the same writer, in the same act | never moves (git-tag(1): new name, never re-tag) | the permanent record of each promotion, message carrying the gate record's digest and the sealed-suite record id |
| `releases/current` (junction) and the release state file | `tools/release.py adopt` under F109 authority | as today | what the loops RUN |

### 4.2 Acts, in order

1. **Land** — as today. Sessions commit to the working line through `safe_commit`. Nothing changes here on day one.
2. **Promote** — `tools/promote.py <commit>`: runs or reads the promotion gate for THAT commit and, on PASS,
   fast-forwards `live-ready` and writes the tag and one row on a promotion-acts chain (the same locked
   chain format as `data/governance/release_acts.jsonl`). The gate is the release gate re-ordered to run BEFORE
   the export is named: (i) `tools/sealed_suite.py` on the commit — the hermetic lane on its own fixtures and the
   live lane read-only on junctions (F106, built); (ii) the changed-module simulation gates by import closure
   (`release_gates.py`, built); (iii) the decision replay against the current release (built). A FAIL writes the
   row with every failing node attributed by changed module and promotes nothing. Promotion REFUSES a commit
   that is not a descendant of the current `live-ready` (no rewind) and a commit whose gate record is for other
   bytes (the digest rule F109 already applies to stamps).
3. **Export** — `tools/release.py build --commit live-ready` (one new refusal: `build` refuses a commit that is not
   `live-ready` or a promoted tag unless `--unpromoted` is said out loud and recorded, the `--interim` pattern).
   The gate it records is the promotion record it reads, so the suite is not run twice.
4. **Adopt** — unchanged. Hussain's authority (F109), `--interim` naming the retirements for the first one.

### 4.3 The one rule (the governance half, stated as a session's duty)

**Before a session takes a new cluster, the line is read.** If the working HEAD has a PASS gate record and is not
promoted, promotion goes first. If the newest promotion attempt FAILED, attributing its failures goes first and the
cluster whose module is named owns them. If `live-ready` is ahead of the current release by a promoted commit, the
export and the adoption ask are raised to Hussain in that hand. Only then is the new cluster handed. The assistant
session reads this at every hand and records it on the assignment row (`assignments.py hand` gains a `line` field
naming `live-ready`, HEAD and the newest promotion status at the moment of the hand).

Cadence: ruling 717's "weekly plus urgent fixes" is kept as the ADOPTION cadence. Promotion runs **at least once a
day** (~~the nightly already runs the suite; it runs the promotion gate on the committed HEAD instead of on the
tree~~ *struck 2026-10-28 by dated note: prod-2f measured while building CL-427 that the nightly runs only planted
acceptance nodes, never the suite, and that the task's PT1H limit is already outrun by a runner that ran to 04:13;
the promotion attempt is therefore a separate DETACHED run of the committed HEAD under an exclusive lock, launched
by the nightly's step 6zi, not a re-pointing of an existing suite run. The cadence ruled in R-GIT-3 is unchanged*)
and on demand at a build's close. A day whose HEAD cannot be promoted is a RED day, named in the nightly, and
the standing-failure baseline may only SHRINK (the F106 exemption rule applied to the gate's baseline: a failing
node is carried only by name with its fault id, and a fix deletes it).

### 4.4 Many agents: worktrees, staged

- **New sessions start in a worktree** (`claude --worktree <name>` or `git worktree add ..\wt-<name> -b s/<name>`),
  with the release's junction set applied to the worktree — `data/` and `artifacts/` as junctions onto the live
  tree, exactly `release.JUNCTIONS` — so the live stores stay ONE copy and the CL-167 guard sees the live root
  through `live_root.py`. `.worktreeinclude` carries `.env`. Nothing else in a worktree is shared.
- **Running sessions are not moved.** Nine mid-build sessions switching trees at once is the kind of act the
  2026-10-14 "crash residue" ruling exists for. They finish their clusters in the shared tree; each new hand goes
  to a worktree session. Over two to three weeks the shared tree becomes the integration checkout only.
- **Landing from a worktree** is `safe_commit` as today (it already uses a private index and explicit paths; the
  `.git` is shared, so nothing changes) PLUS one new pre-landing check: `git merge-tree` of the branch tip against
  the working HEAD; a textual conflict refuses the landing and names the peer (Vaughan's recommendation, cheap).
  Landings stay serialised by the route's moved-HEAD refusal, as now.
- **Claims stay.** The measurement in §2.5 is the reason: worktrees stop file clobbering and do nothing for merge
  conflicts, and cross-agent conflict rates double. `fold_claim` is the claim protocol the literature asks for.
- **Mixed vendors.** Everything above is plain git and plain files: any agent (Claude Code, Codex, another model)
  can run `fold_claim`, `safe_commit`, `assignments.py` and `log_fault.py`. What is NOT portable is the
  cross-session message channel this session uses; a non-Claude agent hands off by WRITING its report file and
  the assistant records it — the `assignments.py report --file` route already takes a file. Required of every
  agent regardless of vendor: the `Session:` trailer the route stamps, its `Co-Authored-By` line, and no commit
  outside the route (`HC.governance.commit_route` already names those).

### 4.5 What the bare-repository form adds, and why it waits

A bare `C:\dev\AdaptiveApex\integration.git` whose `update` hook refuses any non-fast-forward or un-gated push to
`live-ready` would make promotion PREVENTED rather than DETECTED. It needs a second identity that sessions cannot
write as — the deferred second Windows account of F109 (addendum 874). Until then a session with the one account
can `git branch -f live-ready` past the tool, exactly as it can re-point the `current` junction past `adopt`; both
are caught the same way, by a nightly reader comparing the ref with the chain (`HC.release.promotion`, modelled on
`HC.release.authority`). The strong form is R-GIT-6 below, blocked on the account.

---

## 5. Build order, if ruled

0. **No design change:** build one release from HEAD with the sealed suite as its gate, read why it fails, name
   each failure's class (live-state, git, ledger, code). This is the diagnostic build already asked for and
   measures §1.4's claim rather than reading it from two stale stamps. One session, about two hours.
1. `tools/promote.py` and the promotion chain; `tools/release.py build` refuses an unpromoted commit without
   `--unpromoted`; the nightly's suite run moves from the tree to the committed HEAD and records a promotion
   attempt; `HC.release.promotion` (shadow) compares `live-ready`, the tags and the chain. Gate
   `scripts/mc_git_promotion.py`: plants — a rewind of `live-ready`, a promotion of a FAIL commit, a tag moved, a
   build from an unpromoted commit — each RED.
2. `assignments.py hand` reads and records the line; `FIX_DRILL.md` gains the session-start duty (§4.3) by dated
   addition.
3. Worktree bootstrap: `tools/worktree.py add <name>` applying the junction set and `.worktreeinclude`;
   `safe_commit` gains the `merge-tree` pre-landing check; `live_root.py` verified from a worktree (it already
   answers through the stamp or its own root; a worktree has neither stamp nor live stores — measured, not assumed,
   in step 3's gate).
4. The bare integration repository and its `update` hook — after the second account.

Each step is one cluster, one session, one hand-off; none touches a scenario, a threshold, an order or the
scheduled task.

---

## 6. Governance — what is SILENT, and the appendix drafted for the vault

Read against ARCH-06 as the vault holds it (2026-10-27):

| Clause | What it governs | What it does not say |
|---|---|---|
| §28 Infrastructure and Deployment | environments LOCAL … RECOVERY; *"Configuration is executable behaviour: versioned, reviewed, hashed, approved, monitored and reversible"*; CI named as a Stage 0–1 component | what a RELEASE is, what "live-ready" means, how code moves from DEVELOPMENT to the environment the loops run in, which ref a session may commit to |
| §39 Conformance | *"The active implementation must be reproducible from a clean release manifest"*; change impact assessed across the blast radius; deterministic replay non-compensable | who may name a commit as the manifest's source, and when |
| §12 Governance and Authority | reserved human authority includes *"live-mode approval"*; delegated authority *"explicit, bounded, monitored, expiring and revocable"* | whether PROMOTION (naming a commit live-ready) is delegated to engineering, and under what bound |
| Ruling 717 / 783 (ledger) | the release model; weekly cadence plus urgent fixes; one owner until finished | which commit is "tested"; what a session owes before new work; the standing-failure baseline's direction |
| F109 / addendum 874 | who may ADOPT, on what authority | nothing about the step before adopt |
| §51.8 | *"Where this architecture is silent, no behaviour is thereby authorised."* | — this is why the gap is raised rather than filled by the code's current behaviour |

Grounds under §51.1: **(a) SILENT** — behaviour is required (code reaches the loops somehow) and none is
specified; **(e) EXTENSION** — a new object (the promotion act, the live-ready line) is added. Evidence under §51.2:
§1 above (measurements of this system, method stated) and the two FAIL stamps (a dated record of what occurred).
External research identifies the CLASS (§2) and is cited for that only, as §51.2 requires. Correction or
restatement under §51.4: an EXTENSION; no threshold, floor or criterion moves; the gate's content is the one ruling
717 already states.

The draft is at `~/Documents/AMOS-vault/03-decisions/DRAFT-ARCH06-Amendment-S28-integration-and-release-flow.md`,
headed DRAFT and UNSIGNED. Under this estate's standing rule it governs nothing until the dated ledger entry
records Hussain's ruling; the vault file is the narrative, the ledger entry would be the record.

---

## 7. Pre-mortem — "this failed within a month: why?" — and what refutes each

1. *A session promoted past the tool* (`git branch -f live-ready`). Refuted by the nightly reader: the ref's head
   is not on the chain → `HC.release.promotion` RED and a P1. Prevented only by the bare repository (step 4).
2. *The gate is slow, HEAD keeps moving, and `live-ready` is always a day behind.* Expected, and acceptable: the
   literature's cost of the rule is lead time (Accelerate, carried, *against*), and promotion is of ONE named
   commit, never "HEAD"; a day behind with a known identity is the trade ruling 717 already made.
3. *A worktree reads a stale or absent live store and a loop or test writes a second copy.* Refuted only by
   measurement: step 3's gate runs the F106 write census and the CL-167 live-tree test FROM a worktree before any
   session is started in one; the junction set is the same one eleven loops ran under for a day (R-CL244 §3.2).
4. *The standing-failure baseline grows until the gate passes everything.* Refuted by the shrink-only rule (§4.3),
   which is F106's exemption rule and already has its plant.
5. *Two agents of different vendors land contradictory changes that each pass alone.* Not refuted by anything in
   git: this is the 41.7% cross-agent rate. Mitigated by claims (kept) and by the gate running on the MERGED result
   (NRSR's whole point) rather than on each change alone.
6. *The tag message cites a gate record that was later rewritten.* Refuted by the chain format: the promotion
   record is a locked append with a digest, the same as `release_acts.jsonl`.

---

## 8. Rulings for Hussain — each ONE yes/no when presented, in this order

- **R-GIT-1 — Promote, then export, then adopt.** `live-ready` as the only ref `build` exports; promotion is
  engineering's act under the gate in §4.2; adoption stays his. *Recommend yes.*
- **R-GIT-2 — The session-start duty** (§4.3): a build waiting on promotion, an un-attributed FAIL, or a promoted
  commit without a release goes before any new hand; recorded on the assignment row. *Recommend yes.*
- **R-GIT-3 — Daily promotion attempt, weekly adoption**, standing-failure baseline shrink-only. *Recommend yes.*
- **R-GIT-4 — New sessions start in worktrees** with the junction set; running sessions finish where they are.
  *Recommend yes.*
- **R-GIT-5 — Mixed-vendor agents are admitted under the same route** (claims, `safe_commit`, trailers, file
  hand-off), no exception for any vendor. *Recommend yes.*
- **R-GIT-6 — The bare integration repository with a refusing hook** waits on the second account. *Recommend yes
  to the deferral; it is F109's own deferral.*
- **R-GIT-7 — The vault amendment** under §51.1(a) and (e), as drafted, with any edits he wants. *Recommend he
  reads the draft first; it is his to rule and it is an amendment, which is never engineering's.*

Said with these and not ruled: step 0 (a diagnostic release built with the sealed suite) needs no ruling, only a
session; it is the same build asked for on 2026-10-27 before this research.

---

## 9. Limits

- **No code was run on a worktree.** §4.4's claim that the junction set makes a worktree safe is an inference from
  R-CL244 §3.2 (eleven loops ran from a junctioned export) and from Anthropic's Windows note; it is step 3's job to
  measure it before any session relies on it.
- §1.4's classification is by test NAME against today's manifest, not by re-running the failures in a fresh
  export; step 0 replaces it with a measurement.
- Hoare's original post was not reached (timeouts); the rule is quoted at second hand from two sources that link it.
- The two arXiv papers are read at abstract level and through one practitioner summary; the 41.7% / 19.8% figures
  are as that summary reports them.
- This note proposes governance text; under §51.3 *"Engineering raises. The named governance authority rules."*
  Nothing here is in force.
