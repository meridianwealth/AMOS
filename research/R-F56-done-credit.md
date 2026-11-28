# R-F56 — a done-claim is verified by a commit that CONTAINS it, not by one that merely touched a file it names

*2026-10-09. Cluster `F56-DONE-CREDITED-TO-ANY-COMMIT`, one row: **CL-160**
(class K06, eng, no ruling required). Exclusive file:
`adaptive_apex/governance/done_index.py`. **R3 governs: this repairs a CHECK,
so it is its own act** — nothing rides along with it, and no build of anyone
else's moves in it.*

Grades: **A** peer-reviewed and replicated · **B** practitioner-measured,
self-published by a seller (say what) · **C** marketing or anecdote · **E**
worth pre-registering here.

---

## 1. Station 1 — the row re-measured on this tree, and it was LARGER than it said

| The row said | Measured 2026-10-09 | Outcome |
|---|---|---|
| one instance: `CR-TRUSTED-PREFIX` (L31) credited to `346b10c`, a WIP snapshot of 11:08 that "does not contain" `trusted_series.py` | **still live a day later**: `adaptive_apex/series/trusted_series.py` is untracked and `git log --all` on it returns NOTHING — no commit in any ref has ever held it. `git show 346b10c --name-status` holds `scripts/loop_background.py` (M) and not the module. The row reads BUILT-AND-VERIFIED | LIVE, CONFIRMED |
| (one instance) | **five** rows read BUILT-AND-VERIFIED while naming a file no commit has ever held: `CR-TRUSTED-PREFIX` (3 such files), `CR-CROSS-ASSET-SCALES` (2), `CR-CROSS-ASSET-COMOVEMENT` (2), `CR-MILESTONE-SCORE` (5), `CR-EXECUTOR-WRITES` (4). Four are credited to `346b10c`, one to `af3bcbb` (an F36 commit) | LIVE, RESTATED ×5 |
| "CLAIMED-UNCOMMITTED 0, so the state that should have fired read zero" | confirmed: `tools/done_index.py` reports 160 BUILT-AND-VERIFIED, 0 CLAIMED-UNCOMMITTED | CONFIRMED |
| "the more shared the file a row names, the weaker the check" | confirmed in kind: **97 of 160** verified rows name a tracked file that is dirty RIGHT NOW (`scripts/loop_background.py`, `adaptive_apex/governance/id_registry.py`, `adaptive_apex/health/benchmark.py` …) — a file several sessions edit daily | CONFIRMED |

**Station 1 corrected my own first reading too.** I first read `git log --
trusted_series.py` as returning `346b10c`; the line was the `git show`
format string of the next command. Checked per file, the module has no
history at all — which is the stronger fact.

**The five questions.** (1) The row RECOMMENDS no remedy, only that tightening
is "its own act with a before-and-after" — this note is that act. (2) The row
makes one ABSENCE claim ("`git log -- trusted_series.py` returned nothing"):
re-run with `--all`, it HELD. (3) It cites no store field. (4) It PARSES
(`tools/id_namespace.py --check CL-160`). (5) Its own logic survives its
measurement — the remedy below was MEASURED against three alternatives and
two of them were refuted by our own history (§3).

## 2. Research — linking work to commits

| Grade | Source | Finding (quoted from source) | Bearing |
|---|---|---|---|
| A | Śliwerski, Zimmermann & Zeller 2005, *When do changes induce fixes?*, MSR (the SZZ paper; read from the author-hosted PDF) | the bug report's date is used *"to distinguish between several fixes within the same change or to recognize false positives"*, and candidates are ruled out *"because they have been made after the bug was reported, i.e., they are no real causes for the bug. … Without the connection to the bug database, they would be false positives."* | the field's founding linker uses an IMPOSSIBILITY, not a likelihood, to reject a candidate. The analogue here is exact: **a commit cannot contain work in a file that no commit has ever held** |
| A | Bird, Bachmann, Aune, Duffy, Bernstein, Filkov & Devanbu 2009, *Fair and Balanced? Bias in Bug-Fix Datasets*, ESEC/FSE — **argues the other way** | *"Programmers fix bugs, but they only sometimes explicitly indicate (in the commit logs) which commits fix which bugs."* *"Typically, only some of the bug fixes in the source code repository are 'linked' in this way"*, and the linked subset is systematically biased | requiring a message link before crediting would REFUSE real work. Measured here (§3): a subject-line link rule leaves 56 of 160 genuinely built rows untied, among them the module's own pinned example `CPB-32a` |
| A | Nguyen, Nguyen, Nguyen & Nguyen 2012, *Multi-layered Approach for Recovering Links between Bug Reports and Fixes* (MLink), FSE | traditional pattern heuristics *"likely result in biased data with many false negatives, i.e. missing links"*; its remedy adds content layers, among them a name-based detector matching *"the names of program entities and system components"* in the bug record against the commit's changed code | motivated the CONTENT tier tried in §3 — a commit that INTRODUCES an identifier the row names. Refuted HERE for shared files: it tied `CR-TRUSTED-PREFIX` to `63f614e`, another session's fold, because shared modules share identifiers |
| A | Wu, Zhang, Kim & Cheung 2011, *ReLink*, FSE — **quoted via MLink's account, the original returned 403** | ReLink's three heuristics: *"1) time interval, i.e., a bug should be fixed after the creation and before the closure of a bug report; 2) text similarity …; and 3) the developers responsible for a bug are typically the committers"* | time and authorship, not text, carry most of a link. Here every commit has one author, so only time transfers — and the day grain already used is it |
| A | Herzig & Zeller 2013, *The Impact of Tangled Code Changes*, MSR — **CITED AND NOT QUOTED** (the host refused connections; only a search summary was seen) | (summary only) unrelated changes committed together make files appear related to work they are not | shapes NOTHING here. Consistent in kind with what WAS measured: `346b10c` is one commit of 2,357 changed paths sweeping several sessions' work |
| B | git documentation, `git-ls-tree` and `git-log` (the tool's authors; sell nothing) | `ls-tree -r --name-only <rev>` lists every path the revision holds; `log <rev> -- <path>` lists the commits reachable from it touching the path | the never-held test is these two calls, cached per revision |

**What the research settles, and what it does not.** It settles that an
explicit link is the precise signal (SZZ) and that it is incomplete and
biased (Bird; MLink), so a verifier may PREFER a link and may not REQUIRE
one. It also settles that time can rule a candidate OUT. It does not say what
to do when nothing links and nothing is impossible — that residual is stated
in §6, not argued away.

## 3. Own measurement (leg 2) — derived from data on this tree

All 160 BUILT-AND-VERIFIED verdicts at HEAD `b457bcc`, re-graded under each
candidate rule (scratch scripts; figures re-measured by the gate's real leg):

| Candidate rule | What it does to the 160 | Verdict |
|---|---|---|
| **R-dirty** — refuse when a named file has uncommitted changes | refuses **97**, including `CPB-32a` (the module's pinned known-good example, built in `9b0f0a2`) | **REFUTED** — shared files are always dirty |
| **R-link-body** — tie when the full commit message names the row's id, a CL id in the row, or a cited addendum | ties 144; ties `CR-TRUSTED-PREFIX` to `ca006f4` (an F39 commit whose body lists *"addenda 644 (F42), …, 648 (F43)"*) and `CR-MILESTONE-SCORE` to `32bea2e`, whose body says the opposite: *"until the owners of addenda 657-663 commit their evidence"*; `9440a34`'s body reads *"NOT in this commit: … addenda 657-660, 662, 663"* | **REFUTED** — bodies name addenda that are expressly NOT in the commit |
| **R-link-subject** — the same tokens, subject line only | ties 104, leaves **56** untied (39 touch-only, 17 content-only), including `CPB-32a`, nine rows of `7cad574` (*"Register groups C, D, E, F and G01 built: 17 rows"*) and the `HC-` rows of `9226ec2` | KEPT as evidence, REFUTED as a requirement (Bird's bias, measured) |
| **R-content** — the commit introduces an identifier the row names | rescues 17; ties `CR-TRUSTED-PREFIX` to `63f614e` (L32's fold) and four rows to the `346b10c` snapshot | **REFUTED** as a credit rule — shared files share identifiers |
| **R-anchor** — credit only from a file the claim CREATED | moves credit AWAY from the subject-linked commit in 7 rows and toward it in 2 (`CR-HOLDOUT-DISCIPLINE`: `63f614e`, its own commit → `346b10c`) | **REFUTED** — FILES lines name files other acts created the same day |
| **R-never-held** — a named file no commit reachable from the graded revision has ever held | fires on exactly the **5** rows of §1, and on no other | **ADOPTED** — an impossibility, as SZZ uses one |
| **R-tie-first-day** — among a file's commits on the first day on or after the claim (the grain the module already calls indistinguishable), prefer one whose SUBJECT names the row's id, its Seq or a Status-cited addendum | see the gate's real leg: credit moves only from an untied commit to a tied one | **ADOPTED** as a preference, never a requirement |

**Re-measured by the gate's real leg after the build** (474 rows, the register
read ONCE and graded both ways, because peers wrote a row between two separate
builds and the first run crashed on it): **15 verdicts moved, every one for a
stated reason, 0 unexplained.** Five moved BUILT-AND-VERIFIED → CLAIMED-
UNCOMMITTED on a never-held file (§1's five). Ten kept BUILT-AND-VERIFIED and
moved their credit from an untied first-day commit to a first-day commit whose
subject names the claim — among them `CR-GOV-READINGS` (`db23ff2` → `8b6cf39`,
its own F21 fold), `CR-CLUSTER-STATUS` (`faa0392` → `421e5d5`, *"F27 remainder
(CL-159, addendum 654, L34 CR-CLUSTER-STATUS)"*) and `CL-131` (`c580ff6` →
`3586486`). Verified by basis: **NAMED 0, LINKED 104, TOUCH 51**.

**A defect the gate found in the module itself.** `_dirty()` read `git status
--porcelain` through `_git`, which strips its output; the FIRST line
`" M scripts/x.py"` arrived as `"M scripts/x.py"` and `line[3:]` read
`"cripts/x.py"`. On this tree the first line is `" M .gitignore"`, read as
`gitignore`. Found because the dirty-refusal plant could not go RED; fixed by
reading the status unstripped, pinned by
`test_the_first_porcelain_line_is_read_whole`. It sits on the same
verification path (the CLAIMED-UNCOMMITTED half of `verify_item`), so it is
fixed in this act rather than logged and left.

## 4. Simulation (leg 3) — `scripts/mc_f56_done_credit.py`

Throwaway git repositories, one per world, truth known by construction; the
same synthetic row graded by the pre-F56 reader (both mechanisms switched off)
and by `verify_item` as shipped. Fixed seed 20261009, fresh seed 20261010,
and a repeat of the fixed seed whose planted table is **byte-identical**.

| World | Truth | Pre-F56 wrong | F56 wrong | F56 reads |
|---|---|---|---|---|
| CLEAN_LINKED | committed | 0/3 | 0/3 | VERIFIED, LINKED |
| CLEAN_UNTIED | committed | 0/3 | 0/3 | VERIFIED, TOUCH |
| PEER_SHARED_NEW_UNTRACKED (CL-160) | not committed | **3/3** | 0/3 | UNCOMMITTED |
| SNAPSHOT_BEFORE_BUILD (`346b10c`'s shape) | not committed | **3/3** | 0/3 | UNCOMMITTED |
| SNAPSHOT_CONTAINS | committed | 0/3 | 0/3 | VERIFIED, TOUCH |
| PEER_FIRST_SAME_DAY | committed, by the build | **3/3** (credits the peer) | 0/3 | VERIFIED, LINKED |
| NEW_FILE_NEXT_DAY | committed, by the build | **3/3** (credits the peer) | 0/3 | VERIFIED, LINKED |
| REVERTED (CL-101 regression) | not committed | 0/3 | 0/3 | NOT-VERIFIED |
| SHARED_DIRTY_COMMITTED (twin of the rejected rule) | committed | 0/3 | 0/3 | VERIFIED, LINKED |
| *SHARED_ONLY_UNCOMMITTED — residual* | not committed | 3/3 | 3/3 | VERIFIED, **TOUCH** (promise held 3/3) |
| *PEER_BODY_ADDENDUM — residual* | not committed | 3/3 | 3/3 | VERIFIED, **TOUCH, never LINKED** (held 3/3) |
| *PEER_UNTRACKED_CITED — residual* | committed | 0/3 | 3/3 | **UNCOMMITTED, the peer file named** (held 3/3) |

**36 worlds; pre-F56 errors 12, F56 errors 0 on the nine non-residual kinds.**
Plants, each run alone: `--plant-pre-f56` RED (4 errors at one per world),
`--plant-body-link` RED (the body tie read LINKED), `--plant-dirty-refusal`
RED (a committed build refused). **Two of the three plants were BLIND on the
first run** and the gate said so (*"1 of 3 plants RED"*): the body plant's
world wrote a RANGE (`899-900`) the subject parser never reads, so even the
plant could not tie — the world now writes a LIST as `9440a34` does; and the
dirty plant could not fire because of the `_dirty` defect above.

**Did the design miss a scenario the research covered?** One by one: SZZ's
date filter — the never-held rule is its impossibility form, and the first-day
grain is its date form; Bird's missing links — a link is preferred and never
required, and the untied world (CLEAN_UNTIED) verifies; MLink's false
negatives — measured and accepted, TOUCH is how they show; MLink's content
layer — tried and refuted here for shared files (§3), so no world relies on
it; ReLink's time interval — the first-day window; Herzig & Zeller's tangling
— SNAPSHOT_CONTAINS (a tangled commit that does hold the work verifies) and
SNAPSHOT_BEFORE_BUILD (one that does not, is refused when a never-held file
exists). **Not covered, and stated:** a tangled commit that touches the claim's
files and holds NONE of its work, when the claim names only pre-existing files
— that is SHARED_ONLY_UNCOMMITTED, the residual, and it reads TOUCH.

## 5. Break test before adopting

* **Reused holdout / hindsight labels:** the rule was chosen on the five live
  rows — hindsight — so the gate also runs nine world kinds the estate never
  logged, and the real leg requires every moved verdict to have a stated
  cause rather than counting hits.
* **Small N per cell:** 3 repos per world kind. Each world's truth is
  CONSTRUCTED and git is deterministic, so a kind's outcome is a property, not
  a rate; the fresh seed varies commit times and order only.
* **Uncounted trials:** seven candidate rules were measured (§3) and five
  refuted; all seven are reported. Nothing was selected on a score.
* **Cost differences:** one `git ls-tree` per graded revision, one `git log
  -1` per named file absent from it, and one `git log` per named file for the
  tie scan (blame only on tied candidates). The real leg grades 474 rows twice
  in about five minutes; the index alone is unchanged in order.
* **A settled ruling re-opened:** none. The 2026-09-25 narrowing (earliest
  commit, first day only) is KEPT — the tie scan never leaves the first day.
  CL-101's survival rule is KEPT and runs on every tied candidate. CL-111's
  leading-word claim is untouched.
* **An existing module duplicated:** none. Path resolution is still
  `citation_check.resolve_code_path`; survival is still `_survives`; the
  first-day walk is still `_touched_since_detail` for every untied credit.
* **Dropped:** R-dirty, R-link-body, R-content and R-anchor, each refuted on
  this tree's own history (§3). R-link-subject was dropped as a REQUIREMENT
  and kept as a preference.

## 6. Reconciliation — code, vault, research

* **Code vs vault.** The vault's design (`REG-36a`, the module docstring)
  says the verification asks *"does a commit touch the file it names?"* — the
  code did exactly that, so this was NOT unbuilt intent. The intent was
  under-specified: the docstring already named the day-grained limit
  (*"two commits on ONE day touching ONE named file are still
  indistinguishable"*) and did not name the cross-file one — a commit touching
  ONE named file standing in for work in ANOTHER. R4 clause (c) is why the
  declared limit could not be read as covering it: a declared gap bounds the
  absence it names, never a different error.
* **Vault vs research.** `REG-37c`'s schema puts *"the COMMIT"* in the
  `Verified by` column — the named-commit path, the exact check. The research
  agrees that an explicit link is the precise signal, and Bird et al. explain
  why the register mostly does not carry one: links are written sometimes.
  **NAMED 0 of 155** measured today — the schema's exact path is used by no
  live row.
* **Code vs research.** The research says links are incomplete and biased;
  our history adds a mode the papers do not discuss — commit BODIES that name
  addenda the commit expressly does not hold, written by the stager's own
  travelling-addenda convention. The subject-only rule is the reconciliation:
  the subject is where the estate names its act, the body is where it names
  everyone else's.

**Agreement:** the three legs agree that a file no commit holds cannot verify a
claim — SZZ uses an impossibility of exactly this form, our stores show it on
five live rows and on no row it should not touch, and the simulation reads
the pre-F56 rule wrong on 6 of 6 such worlds and F56 on none. They agree that
a link should be preferred and never required: Bird et al. and MLink predict
the missing links, our history measures 56 of 160 untied under a subject rule,
and the CLEAN_UNTIED world verifies. **They DISAGREE on content matching**,
recorded rather than smoothed: MLink measures a name-based layer improving
recovery on its projects, while on this tree it tied a claim to another
session's fold through a shared module — the literature's projects did not
have five sessions writing one file a day, so its rate does not transfer
here.

## 7. Rulings

* **None owed to Hussain.** CL-160's own row reads *Ruling: no*, owner eng.
* **R-F56-1 — SELF-RESOLVED, PROVISIONAL until his confirm, under the
  2026-10-01 delegation (addendum 477).** A BUILT claim naming a file that no
  commit reachable from the graded revision has held is never
  BUILT-AND-VERIFIED (UNCOMMITTED in the working tree, NOT-VERIFIED
  otherwise); within the first day, a commit whose SUBJECT names the claim is
  credited before an untied one; every credit records its basis and TOUCH
  credits are listed. **Classification:** inside the interval — it changes
  what a governance TOOL reports, decides nothing in a HALT class, re-opens no
  ruling, and its effect today is five rows reading UNCOMMITTED until their
  builders commit.
* **E — pre-registered, not run.** Over the next 30 days of folds: (1) every
  CLAIMED-UNCOMMITTED raised by a never-held file should turn
  BUILT-AND-VERIFIED on its OWN commit once committed — any that never does is
  a stranded build; (2) for each TOUCH credit, sample its commit and read
  whether it holds the claimed work — the rate is the residual's real size,
  which this note can state only as a bound (51 of 155 credits are TOUCH; how
  many are WRONG is unmeasured).
