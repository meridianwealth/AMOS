# R-CL1285: a FIXED row does not say whether its fix is in the code the loops run

Session A2, worktree wt-A2, 2026-12-24. Cluster F295-FIXED-NOT-ADOPTED, row CL-1285 (dispatched
from batch B-2026-12-24a). Base 818a4124c. Data: `research/data/R-CL1285/`.

## 1. Route (R4)

The claim, with its file and quote: the register row CL-1285 (vault `05-build/open-items.md`)
says *"Nothing records, per row, whether its build is an ancestor of the release in
releases/current, so FIXED means 'on the line', and every reader of the register (dispatcher, red
routing, nightly, a session) reads it as done."*

1. Our own cached data: the audit's measurement (R12, 2026-12-09) is in the row: 8 of 10 recent
   FIXED rows cite builds outside r20261207-0ba5bb7. Re-measured today (§5): the exposure has grown
   to 322.
2. The failing thing's own docstring: `tools/fold_clusters.py` `status_reads_open` and
   `adaptive_apex/governance/red_routing.py` `row_reads_open` read only *"Status cell, struck text
   removed, reads OPEN"*. Neither claims to say anything about adoption. Their silence is correct
   for what they are for (dispatch), and it is the gap for every reader of exposure.
3. Provenance and its scope: a release is *"a frozen, non-git export of a tested commit"*
   (`adaptive_apex/governance/live_root.py` docstring); the adopted one is
   `data/governance/releases.json` `current`.
4. Who consumes FIXED: the dispatcher and red routing (is there work to hand?), the close, the
   digest, a session or Hussain asking "is this exposure still live?". Only the last needs reach.
5. The store that records what happened: `releases.json` history: last adoption 2026-12-08
   (r20261207-0ba5bb7, addendum 1651); a newer release r20261223-7f9cd1f is BUILT, not adopted.
6. Ledger: no disposition on CL-1285; it was dispatched as an engineering row (`eng | no`).

Step 5 answered: the defect claim SURVIVES (clause b: no step explains it).

## 2. Differential

- **G1, no reader of reach (chosen).** Every input exists (row cells, release stamp, git
  ancestry) and nothing joins them. Evidence: `capability_inventory.py --check` on "adopted",
  "in the release", "is-ancestor", "adoption state": no module compares a row's cited build with the
  adopted release; `promotion.is_ancestor` exists for the promotion line only.
- **G2, the Status vocabulary lacks a word (rejected).** A word such as FIXED-ADOPTED would have to
  be written into hundreds of rows at every adoption (an append-only register edited wholesale by
  an act that is not a row's), and would be stale the moment a release is adopted or rolled back.
  The literature (§3) derives "deployed" from the deployed commit; nobody hand-enters it.
- **G3, the readers misread FIXED (rejected).** Reading a not-adopted FIXED row OPEN would hand
  finished work to a builder again; the work left is adoption, which is Hussain's act (CL-244).
  The dispatch reading is right for dispatch.

Separating evidence: G2 and G3 each move a reader that is right for its purpose; G1 adds the one
reading nothing gives.

## 3. Gap

Missing: a per-row REACH of a finished row's cited builds against the adopted release, and a
reader that says it. Today, in its absence: FIXED means "landed on the line"; the digest, the close
and every session read it as in effect; 322 FIXED rows (§5) cite only code the loops do not run,
and no line anywhere says so.

## 4. Classification

Inside the delegation interval. No money, venue order, universe or compliance; no §51 or §46.3
amendment; no append-only rewrite (the build writes no register cell); no new number in a decision
path (`NAMED_MAX` sets how many row ids a digest line prints, nothing else; `RECORD_PREFIXES` is a
reading rule, chosen a priori, §8). The digest is an existing send to Hussain's own channel; one
line is added to it, as CL-491, CL-717 and CL-1288 did.

## 5. Measured on this tree's stores

Derived from data: vault working copy `05-build/open-items.md` read by
`id_registry.build_index` at 2026-12-24 ~22:40Z; live tree HEAD 818a4124c; adopted release
r20261207-0ba5bb7 (commit 0ba5bb7ee, adopted 2026-12-08); built r20261223-7f9cd1f.
`py -3.14 scripts/fix_adoption.py` (output `research/data/R-CL1285/census.txt`, rows
`census.json`):

| FIXED rows (1,091) | n |
|---|---|
| LIVE (every cited code commit in the release) | 596 |
| NOT_ADOPTED (cites only code builds outside it) | 322 |
| PARTLY | 67 |
| OFF_LINE | 0 |
| UNCITED (no repo commit cited; unproven either way) | 106 |

Other finished words (BUILT, DONE, CLOSED, ...): 66 not adopted, 18 partly. Adopting the built
r20261223-7f9cd1f would make 281 of the not-live rows live; 192 wait on a release not yet built.
3,030 commits lie between the adopted release and HEAD.

Against the audit's ten rows (`audit_rows.txt`): CL-990 and CL-1090 LIVE, the other eight not live
(four NOT_ADOPTED, four PARTLY): **10 of 10 agree** on live versus not live. The four PARTLY rows
cite, in later dated notes, older commits as measured subjects (CL-1088 cites a3a080b5 and
8157d7a5 as the commits its fix was measured on); PARTLY still reads not live, so the label is
weaker than the truth there and never stronger.

The false-LIVE screen (`false_live_screen.txt`), the dangerous direction: of 306 FIXED rows whose
Status is dated after the 2026-12-08 adoption, **0 read LIVE** (282 NOT_ADOPTED, 19 PARTLY, 5
UNCITED). Of rows dated on or before it, 5 read NOT_ADOPTED (builds of 2026-12-05..08 committed
after the release's commit, which is right).

Disclosed: vault commit ids in a Status cell do not resolve in the repo and are dropped (an
8-character collision with a repo commit is about 3,000 / 16^8 per token, negligible). The 106
UNCITED rows are not checked by anything, here or before.

## 6. Research (graded)

The literature leg (a research-leg agent, this session) fetched every source below through
WebFetch, which returns fragments of at most 125 characters, and paraphrased part of the GitLab
source file. **None was read in full, so by the full-text rule (addendum 1833) none is USED**:
the build rests on the code and the measurement (sections 5 and 7), and the rows are kept so a
later session can read them in full. Accelerate (2018) is paywalled and was not read.

**Graded leg: none read in full**

| Grade | # | Source | Fragment seen | Used |
|---|---|---|---|---|
| B | S1 | GitLab Deployments docs, docs.gitlab.com/ci/environments/deployments/ (GitLab sells GitLab) | "the system calculates commit-diffs between the latest deployment and the previous deployment" | NOT USED (fragments only) |
| B | S2 | GitLab `link_merge_requests_service.rb` (GitLab) | "The cherry picked commits are tracked via `notes.commit_id`." (tool paraphrase around it) | NOT USED (fragments only) |
| B | S3 | GitLab issue 461036 (GitLab) | "fast-forward merges AND squashing ... no proper link between MR and deployment is created" | NOT USED (fragments only) |
| B | S4 | GitLab issue 538310 (GitLab) | "We assume that all deployments to an environment will be from the same branch." | NOT USED (fragments only) |
| B | S5 | GitHub REST Deployments docs (GitHub sells GitHub) | "Deployments are requests to deploy a specific ref (branch, SHA, tag)." | NOT USED (fragments only) |
| B | S6 | Atlassian, Jira deployments feature (Atlassian sells Jira) | teams must "reference work item keys in commits, branch names, and pull requests." | NOT USED (fragments only) |
| B | S7 | dora.dev four keys (Google's DORA programme; Google sells Cloud) | "from committed to version control to deployed in production" | NOT USED (fragments only) |
| C | S8 | Scrum Guide 2020, ARGUES THE OTHER WAY (Scrum.org sells training) | "The moment a Product Backlog item meets the Definition of Done, an Increment is born." | NOT USED (fragments only) |

What the fragments suggest, recorded as shape for a later full read and leaned on for nothing:
the trackers seen keep "done" and "deployed" as two states and derive the second from the deployed
commit; the counter-source defines Done without deployment, which argues against REDEFINING FIXED
(G2), not against reporting reach beside it. The squash/cherry-pick failure mode (S3) is checked
here on our own data instead: 0 OFF_LINE rows (section 5).

**Simulation leg (planted run):** tests/test_cl1285_fix_adoption.py

## 7. Reconciliation

Code (what runs): the loops run `releases/current` = r20261207-0ba5bb7; readers read FIXED by word.
Vault (what was ruled): CL-244's release model makes adoption a separate act, Hussain's GO; the
register calls a row FIXED when its build lands. Research: read only in fragments and not used (section 6); what it suggests does not
contradict the other two. Code and vault agree that the two states are separate; they
disagree only in that the code never computed the second. Why: an unbuilt intent. The release model
(addenda 717, 783) built the adopted state and the register built the done state; nothing joined
them, and while adoptions were frequent (2026-11) the lag was small enough to go unseen.

## 8. Pre-mortem and break-test

Assume this failed in a month: (a) the digest line is read as "all fine" when the census could not
run: `digest_lines` returns one UNREAD line naming the error, never a count (test
`test_no_adopted_release_is_said_never_read_as_all_live`). (b) A row reads LIVE because it cites an
old commit while its real build is uncited: screened (§5, 0 of 306); stays possible for a row whose
cell cites only old commits, which is why UNCITED and PARTLY are never folded into LIVE. (c) A
research or test commit cited beside the build makes a live fix read not live: CL-990 did exactly
that; record-only commits (every path under research/, artifacts/, tests/, or Markdown) are set
aside (`RECORD_PREFIXES`), and a row citing nothing else reads UNCITED, not LIVE. (d) A squash or
cherry-pick onto the line: reads OFF_LINE (0 today), said, never LIVE (GitLab 461036's mode). (e)
The digest slows the alert loop: three rev-lists, one cat-file and one `git log --stdin`, 5.9 s
on the live tree, once a day.

Seven checks: reused holdout, hindsight labels, small N per cell: no fitted figure, nothing
labelled after the fact (reach is ancestry). Uncounted trials: none. Cost differences: none. A
settled ruling it re-opens: none; CL-244's adoption authority is untouched, nothing is adopted or
proposed. An existing module it duplicates: `promotion.is_ancestor` asks one ancestry question for
the promotion line; `live_root.release_state` is read, not copied.

Simulation: not owed by step 13: no figure, threshold or policy moves. The replay against the live
stores and the audit's hand measurement (§5) is the evidence leg.

## 9. Build

`adaptive_apex/governance/fix_adoption.py` (reach, census, words), `scripts/fix_adoption.py` (the
census, `--row`, `--json`), one digest line in `adaptive_apex/alerts/rules.py` `digest`.
`tests/test_cl1285_fix_adoption.py`: 15 tests, RED on HEAD (`plants_on_head.txt`: collection
error, the module absent), green after. What the mechanism does that the check does not require: it
names, per row, the built release whose adoption would make the fix live, so the adopter sees
what an adoption buys; and it sets aside record-only commits so a cited note cannot hide a live fix.

**Agreement:** code and vault agree that done and adopted are two states, and the research fragments (not used) do not contradict them; the measured
leg agrees with the audit on 10 of 10 rows, and they DISAGREE on CL-990's path to that answer (the
audit counted the build only; the cell's research commit made the first reading PARTLY until
record-only commits were set aside) and on four rows the audit called NOT in the release, read here
PARTLY (later notes cite older measured commits). Neither disagreement changes live versus not live.

### Break test F295-FIXED-NOT-ADOPTED#1
- attack the check's own claim :: `research/data/R-CL1285/false_live_screen.txt` (the claim "never LIVE without proof" attacked on the 306 rows FIXED after the adoption: 0 read LIVE)
- include files I did not write :: `research/data/R-CL1285/census.txt` (every finished row of the live register, 1,091 FIXED cells written by other sessions)
- vary the world size :: `tests/test_cl1285_fix_adoption.py` (a 3-commit scratch repository) against `research/data/R-CL1285/census.txt` (the live tree, 3,030 commits past the release)
- try the obvious fix and show it is wrong :: `research/data/R-CL1285/audit_rows.txt` (counting every cited commit read CL-990 PARTLY although its build is live, which is why record-only commits are set aside) and `tests/test_cl1285_fix_adoption.py` `test_the_register_readers_still_read_a_fixed_row_as_not_open` (reading a not-adopted row OPEN would re-dispatch finished work)
- run it where I did not write the tests :: `research/data/R-CL1285/audit_rows.txt` (the R12 audit's independent hand measurement of 10 rows, 10 of 10 agree)
- reproduce on the unchanged code first :: `research/data/R-CL1285/plants_on_head.txt` and `research/data/R-CL1285/measure.txt` (measured before any build, at 818a4124c)
- walk it on the AST, not on a string :: NOT PERFORMED (the reader parses register table cells and git output, no source code; the Status cell is read through `id_registry.build_index`, the register's own parser, not a regex over the file)
