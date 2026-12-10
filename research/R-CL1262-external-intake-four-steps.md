# R-CL1262-1: must every finding of a commissioned external report get a register disposition, and who carries the intake? The four steps, with CL-1228 (the door's duplicate screen)

Cluster F27-FAULT-INTAKE, rows CL-1262 (ruling-held) and CL-1228 (eng). Session A10, worktree wt-A10,
2026-12-10. The claim is refused while CL-1262's ruling is open (`tools/fold_claim.py`: "F27-FAULT-INTAKE is
ruling-blocked by CL-1262"), so this note carries R-CL1262-1's four steps and the build goes PROVISIONAL on it.
CL-1228 needs no ruling; it is researched here because both rows change the same door and the same measurement
answers both.

**Four-step: step 4 of 4**

## Route (R4, with file and quote)

The two defect claims, each with its file and quote:

- CL-1262, vault `05-build/open-items.md`: *"Findings in externally commissioned audit reports have no route to
  the fault door"*; the door, `adaptive_apex/governance/fault_intake.py`, takes *"a session's draft only; no
  reader of an external report or dossier case list"*.
- CL-1228, same file: *"The fault door admits a second OPEN row for a mechanism an OPEN row already carries"*;
  the door's own docstring says it *"Proposes clusters — never picks one. Three candidates by module overlap"*,
  and its only duplicate word is the withdrawal note for 1048 (*"a duplicate of CL-1047"*).

Step 2 of the routing (the door's own docstring) answers both: the door's checks are cell shape, Where paths,
Owner, ruling cell, a dated Evidence cell, a class and a cluster. Nothing in it reads another row's locus, and
nothing reads an external report. Clause (b): silence is not an explanation, so the claims survive. Step 5 (the
store) is measured below.

## Differential

- **G1, no intake record:** findings are read and some are logged, but nothing records which were taken in,
  covered by an existing row, rejected or deferred. Predicts: items with no row and no disposition, days after
  receipt.
- **G2, intake exists but its ids cannot be matched:** the findings are in the register under their bare ids,
  and the ids collide with register-row ids, so coverage cannot be read. Predicts: bare-id hits that are false.
- **G3, duplicates at the door:** the door logs a second row for a finding a row already carries, so coverage
  reads double. Predicts: OPEN row pairs citing one locus with no cross-reference.

The measurement (section 1) finds all three, and they are one gap seen from three sides: the door has no record
of WHERE a finding came from or WHICH open row already sits on its locus.

## Gap

What is missing: (1) a per-report record of every finding and its disposition, readable against the register;
(2) a door check that sees an OPEN row already citing the draft's locus, or the draft's external finding id.
What the system does today in their absence: a finding enters only if a session happens to draft it; a
second row on the same line is admitted silently, and neither row names the other.

## Classification

Governance tooling. No money, venue order, universe, compliance, §51 or §46.3 amendment, append-only rewrite or
external send. No new number in a decision path: the door's minimum reason length reuses
`NOT_JOINED_MIN_CHARS` (20, chosen a priori in 2026-10-08's clustering correction), and no alarm threshold on a
pending finding's age is introduced (that would be a new number; it is left as a leftover for the ruling).
The ruling part, WHETHER every external finding must receive a disposition and WHO carries it, is Hussain's
(the row's own cell: *"is Hussain's call"*): built PROVISIONAL on this note's recommendation.

## Pre-mortem

Assume in a month this failed. Likeliest reasons: (1) the intake list is seeded once and never read, so PENDING
items rot as before (answered by a reader that reports every PENDING item and every disposition the register
contradicts); (2) the locus screen cries wolf, sessions paste boilerplate reasons, and the cross-reference
becomes noise (answered by measuring its precision on today's 303 OPEN rows, section 1.2); (3) bare ids keep
colliding with register ids, so a "covered" reading is false (answered by qualified ids, section 1.1);
(4) the door's screen misses a duplicate that shares no line and no quote (stated as a limit; mechanism
sameness is the session's judgement, the door only shows what it can see).

## 1. Step 1: break each option alone, on our stores

Measured by `research/R-CL1262-gate/step1_measure.py` (read-only), run 2026-12-10 ~19:30Z on the vault working
copy's `05-build/open-items.md` (1,376 rows parsed, ids to CL-1381; 303 OPEN); output
`research/R-CL1262-gate/step1_run.log`. Derived from data.

### 1.1 What the stores show

- **External items with an independent citing row.** Of the 25 items CL-1262 names (seven R01 2026-11-30
  findings, A2's 14 group-1 dossier cases, four group-3 cases), every one is now cited, but for 18 of them the
  only citing row is CL-1262 itself. Seven have another row: FP09 (CL-1260), FP11 (CL-1278, CL-1291, CL-1357),
  FP25 (CL-1258), FP47 (CL-1337), E08 (CL-1332), E06 (CL-1328), and E04 (CL-1381, which is register row E04,
  not dossier case E04).
- **Namespace collision.** 7 of the 25 bare ids (L02, B02, I09, L01, I04, E04, D03) are ALSO register row ids
  (268 register-style ids in the vault table). L02 has nine "citing" rows (CL-57 onward), all of them register
  row L02. So a bare-id grep cannot tell coverage from collision for 28% of these items.
- **Sources named by word.** 73 rows say "dossier", 16 "Book C", 61 cite an "audit V-" id, 95 a "CASE"; one row
  (CL-1262) names the R01 external-connections report; no row names `amos-review-evidence`. Rows reach the
  register from the audit waves (12-09, 12-10), each drafted by a session; nothing lists what a report held.
- **Shared loci among OPEN rows.** 7 (file, line) loci are cited by more than one OPEN row, and 16 backticked
  code quotes of 25+ characters appear in more than one. Read by hand: CL-1118 / CL-1260 (both "no FX or pence
  conversion" on the live sizing, one in T2 and one in the bar loop) and CL-1180 / CL-1188 (the CL-1228 pair,
  `loop_bars.py:207`) overlap; CL-1109 / CL-1246 (nonce collisions vs. one key's undisclosed rights) and the
  four S1-6 rows on one line (CL-1122, CL-1160, CL-1174, CL-1182) are distinct defects at one site. Not one of
  the pairs names the other.
- **Duplicates the door already let in, found later by readers.** The 2026-12-10 depth challenge's compiled
  report (`audit/handbacks/depth_challenge/_REPORT_COMPILED.md`, lines 162, 194, 197) records CL-1343 as part
  duplicating CL-1361, CL-1338 as part duplicating CL-716 / CL-1168, and CL-1356 as sharing CL-1226's root:
  three more, each found by a person after landing.

### 1.2 The options for R-CL1262-1, each broken alone

- **O1, status quo (no intake record; sessions log what they find).** Broken: 18 of 25 items have no row of
  their own 10 days after the 2026-11-30 report, and the row that names them is a row ABOUT the gap. A finding
  can be rejected, covered or forgotten and the stores cannot say which.
- **O2, auto-log every finding as a register row on receipt.** Broken: the register is for confirmed defects,
  and the 2026-12-10 depth challenge re-read 52 items and found 8 of 23 claimed blocks NOT REAL and 24 of 45
  drafts NARROWER (compiled report, `audit/handbacks/depth_challenge/_REPORT_COMPILED.md`, as relayed in the
  assistant's wave record). Auto-rows would log the unconfirmed and re-log the covered (FP11 already has three
  rows), which is CL-1228's defect at scale.
- **O3, disposition only the report's high-severity findings.** Broken: what is below the cut is exactly the
  "forgotten" the row describes, and the reports' residual list carries `native_binding UNKNOWN` (CL-1262's
  Today cell), so a cut on the report's own severity leaves the rest unaccounted for.
- **O4, a per-report intake list, every finding listed on receipt, each with a disposition (ROW / COVERED /
  REJECTED / DEFERRED / PENDING), read against the register; the door takes a QUALIFIED finding id
  (`<report>:<id>`) into the row it writes.** Breaks found: (a) a list nobody reads rots (pre-mortem 1), so a
  reader is part of it; (b) bare ids collide (1.1), so the id must be qualified; (c) a DISPOSITION naming a row
  must be checked against the register (a row that does not exist, or is WITHDRAWN, is a false disposition);
  (d) the burden: the dossier alone has 167 cases (CL-1262), so seeding must be one act, PENDING by default.
  Each break has a fix inside the option; none is fatal.

### 1.3 CL-1228's options, each broken alone

- **D1, refuse a draft that shares a locus with an OPEN row.** Broken: precision is low (of the shared loci read
  in 1.1, two pairs overlap and the rest are distinct defects at one site), so a refusal would block real
  faults.
- **D2, warn only.** Broken: the CL-1228 pair would have been warned and logged anyway, with neither row naming
  the other; a warning leaves no trace in the register.
- **D3, require a stated relation per shared-locus OPEN row (>= 20 characters, the `not_joined` rule's length),
  and WRITE it into the new row**, so the cross-reference lands in a cell every reader parses. Break found: a
  boilerplate reason passes; the length rule cannot judge substance. Not fatal: the relation is then visible
  to the reader who decides, which it is not today.

## 2. Step 2: sources at the breaks, fetched and quoted

Fetched 2026-12-10 by a research-leg sub-agent of this session (full text where marked; PDFs read through a
text extractor, so some quotes are sentence fragments, each verbatim). Grades on addendum 411's scale.

| # | Source | Grade | Interest (B) | Read |
|---|---|---|---|---|
| S1 | IIA, Global Internal Audit Standards (2024), Standards 11.5, 14.4, 15.2 | B | the IIA sells certification and quality assessments | full text (https://www.theiia.org/globalassets/site/standards/globalinternalauditstandards_2024january9_printable.pdf) |
| S2 | GAO, Government Auditing Standards 2018 (GAO-18-568G), paras 8.30, 9.50-9.53 | B | US standards body, sells nothing | full text (https://www.nist.gov/system/files/documents/2018/11/28/693136.pdf) |
| S3 | NIST SP 800-53 Rev. 5, control CA-5 (Plan of Action and Milestones), p. 89 | B | US standards body, sells nothing | full text (https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf) |
| S4 | ISO 19011 clause 6.7, as quoted in J.P. Russell's column (2015) | C, second-hand | consultant | full text of the column; the standard itself NOT USED (not fetched, 403) (https://www.theauditoronline.com/conducting-the-audit-follow-up-when-to-verify/) |
| S5 | Borg, Runeson, Johansson, Mantyla, ESEM 2014, replication of Runeson et al. ICSE 2007 | A (replication) | | full text (https://mmantyla.github.io/2014_Borg_ESEM_pre_print_A%20replicated%20study%20on%20duplicate%20detection.pdf) |
| S6 | Bettenburg, Premraj, Zimmermann, Kim, ICSM 2008 | A- (peer-reviewed, no replication found) | | full text (https://people.csail.mit.edu/hunkim/images/b/b2/Papers_Bettenburg2008icsm.pdf) |
| S7 | Anvik, Hiew, Murphy 2005 (UBC TR-2005-20) | B (workshop paper; no seller) | | full text (https://www.cs.ubc.ca/sites/default/files/tr/2005/TR-2005-20_0.pdf) |
| S8 | Rakha, Bezemer, Hassan, TSE 2018 (argues the other way on recall) | A- | | full text (https://sail.cs.queensu.ca/data/pdfs/TSE2017_RevisitingThePerformanceEvaluationOfAutomatedApproachesForTheRetrievalOfDuplicateIssueReports.pdf) |
| S9 | Runeson, Alexandersson, Nyholm, ICSE 2007 | abstract-only, NOT USED (S5 restates its measured figure) | | abstract-only (https://lup.lub.lu.se/record/643449) |

**Q1, must every external finding be tracked to a disposition?**

- S3 names external reviews as an input to the tracked plan: *"Update existing plan of action and milestones
  [...] based on the findings from control assessments, independent audits or reviews, and continuous
  monitoring activities."* and *"Plans of action and milestones are useful for any type of organization to
  track planned remedial actions."*
- S1, Standard 15.2: *"Internal auditors must confirm that management has implemented internal auditors'
  recommendations"*, by a methodology including *"Updating the status of management's actions in a tracking
  system."* Risk acceptance is a recognised outcome (11.5): *"When the chief audit executive concludes that
  management has accepted a level of risk that exceeds the organization's risk appetite or risk tolerance,"*
  *"the matter must be discussed with senior management."*
- S2, para 9.52: where the auditee disagrees, auditors *"should explain in the report their reasons for
  disagreement"*: a rejection carries its reason.
- **Arguing the other way:** S1 itself scales effort, *"The extent of these procedures must consider the
  significance of the finding."* and *"Follow-up assessments may be performed for completed action plans
  selectively, depending on the risk's significance."*; S4: *"Audit organizations must consider the cost versus
  the benefit of a formal follow-up audit."*; S2 para 8.30 limits follow-up to findings *"that are significant
  within the context of the audit objectives."*
- What none says: no fetched source prescribes a per-finding disposition taxonomy (ROW / COVERED / REJECTED /
  DEFERRED); that is a design choice here.

**Q2, refuse a duplicate at intake, or link it?**

- S6: *"In this paper, we therefore propose to merge bug duplicates, rather than treating them separately."*
  and *"instead of discarding duplicate reports,"* *"they should rather be merged with the master report."*;
  measured on Eclipse, *"duplicates add on average 0.113 patches and 0.062 additionally patched files per
  master report"*.
- S7: *"Of these four categories, duplicates account for the largest percentage in both the Eclipse and Firefox
  projects."* (20% and 30% in its Figure 1). S5: duplicates are *"roughly 5%"* on Android.
- S5 on detection: the tool found *"about 40% of the true duplicates in a large project at the company"*, and on
  Android *"detecting 2,215 out of 16,050 cases where duplicates are listed among the top ten candidates"*; the
  candidates go to a person (*"a reasonable number of duplicate candidates for a developer to assess"*).
- **Arguing the other way (on how good detection is):** S8, *"the reported performance of approaches for
  retrieving duplicate issue reports is significantly overestimated in literature"*.
- What none says: no fetched source argues for automatic refusal at intake; every tool read presents candidates
  to a person.

**What the sources do to the options.** Q1: tracking every finding from an independent review is supported
(S3, S1); the argued-the-other-way sources bound the EFFORT of follow-up by significance, not whether a
finding is recorded, so O4's PENDING-by-default list (record all, dispose each, effort scaled by the disposer)
is consistent with both; O3's severity cut is what the contrary sources allow for verification effort, not
for recording. Q2: refusal (D1) has no support and detection is weak (S5, S8), so the door should show
candidates and record the link (D3), as S6 argues.

## 3. Step 3: refined options and the recommendation

### 3.1 What step 1 missed, found while refining

Step 1's exact (file, line) reading flagged CL-1180 with CL-1228 at `loop_bars.py:207`, but NOT CL-1180 with
CL-1188, the very pair CL-1228 names: CL-1188 cites the same code as *"`scripts/loop_bars.py` (`order_step`,
lines 205-211 ...)"*, a RANGE after a parenthetical. Measured 2026-12-10 on the vault working copy: the
register carries 125 range citations after a `.py` path (median span 9 lines; 105 of them span 30 lines or
fewer), 360 `x.py:N` citations and 268 "line N" citations after a path. So an exact-line screen misses the
register's own second-commonest form; the refined screen reads all three forms and matches overlapping spans.
That is the mechanism doing more than the check: the check (CL-1228's pair) needs only one range; the screen
reads every form the register uses.

### 3.2 The refined options

- **R-a (recommended for CL-1262): O4, the intake list.** One tracked list per commissioned report under
  `governance/external_intake/<REPORT>.json`: the report id, its date received, who carries it, and every
  finding with a disposition, PENDING by default, else `ROW CL-n`, `COVERED CL-n`, `REJECTED: <reason>` or
  `DEFERRED <YYYY-MM-DD>: <reason>`. Ids are QUALIFIED (`<REPORT>:<ID>`), because 7 of 25 bare ids collide with
  register row ids (1.1). A reader reads every list against the register: WRONG for a disposition naming a row
  the register does not hold or a withdrawn id, a REJECTED without a reason or a DEFERRED without a date; DUE
  for a DEFERRED whose date has come (the date is a parameter, never the clock); PENDING; CITED when a row
  carries the qualified id. The door accepts `sources` (qualified ids) in a draft, refuses an id no list
  holds, writes the ids into the row's Evidence cell and flips a PENDING entry to `ROW CL-n` inside its lock.
  **Who carries it (the ruling's second half), recommended:** the session that RECEIVES a commissioned report
  seeds its list on receipt, all PENDING; today that is amos-assistant, which receives every handback and
  relays every ask. Any session disposes an entry (through the door for ROW; through the tool, with a reason,
  for the rest). Effort follows S1's "significance" rule: the list records every finding; how hard each is
  followed up stays the disposer's judgement, as the contrary sources allow.
- **R-b: O4 without the door link** (list and reader only). Cheaper; but a row logged from a finding would not
  name it, and the list would have to be updated by hand, which is the drift O1 measured.
- **R-c (recommended for CL-1228): D3 refined.** The door reads the draft's loci (span-aware lines, code quotes
  of 25+ characters, qualified source ids), finds every OPEN row citing one, and refuses until the draft gives
  each a relation of 20+ characters (`related: {"CL-n": "..."}`); the relations are appended to the new row's
  Today cell, naming the row and what is shared, so the cross-reference lands in a cell every reader parses.
  Whether the quote leg ships is decided by the pre-registered fire-rate rule (section 4).

### 3.3 Break-test before adopting (addendum 411's seven items)

- Reused holdout, hindsight labels: the gate's HEAD arm is the CL-1228 pair, named BEFORE the screen was
  refined; the refinement (ranges) was found on the register's citation forms in general (3.1), and the
  pre-registration fixes the arm before the gate exists. The known-pair list is reported, deciding nothing.
- Small N per cell: 303 OPEN rows, six known pairs; the pairs are descriptive only.
- Uncounted trials: two screen variants were run on a synthetic register (exact lines; span-aware), both
  recorded here; no variant was run on the real register before the pre-registration.
- Cost differences: none (no trading figure moves).
- A settled ruling it re-opens: none. HC-39d's posture (*"The register is governance and no tool edits it"*)
  is kept: the door still writes only what its invoker supplies; the relation and the source ids are the
  invoker's words. The 2026-10-08 clustering correction is kept (membership by mechanism; the screen decides
  nothing).
- An existing module it duplicates: `fault_intake.propose_clusters` proposes CLUSTERS by module overlap; this
  screen relates ROWS by shared site, a different object. `capability_inventory --check` for "external audit",
  "intake list", "finding disposition": no module (run 2026-12-10).
- What breaks and is fixed: the bare-id collision (fixed by qualified ids); the exact-line miss (fixed by
  spans); boilerplate relations (not fixable by a length rule; stated as a limit, the relation is at least
  visible).

### 3.4 The recommendation

**Recommend R-a for R-CL1262-1** (every commissioned external report gets an intake list on receipt, every
finding PENDING until disposed; the receiving session, today amos-assistant, seeds it), **and R-c for
CL-1228**, each subject to the gate in section 4. Built PROVISIONAL: Hussain may rule a narrower intake (for
example, significant findings only), and the list's shape carries that as a REJECTED or DEFERRED reason without
code change.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl1262_intake.py` exists)

### 4.1 The world

The register as the vault working copy holds it when the gate runs (`05-build/open-items.md`, its sha256 and
row counts printed by the gate), read in memory; plants edit drafts, rows and intake lists in memory only.
Nothing is written. No clock: the intake reader's `on` is a parameter (the gate passes 2026-12-10).

### 4.2 The mechanisms under test (carried in the gate, moved unchanged into the library by the build)

- `loci(text)`: the keys a row or a draft cites. A (file, line) key in the three forms the register uses
  (`x.py:207`, `x.py:205-211`, and `x.py` followed within 40 characters by "line N" or "lines N-M"), kept
  only for spans of 30 lines or fewer (`MAX_SPAN`, chosen a priori as a function-sized span; measured
  2026-12-10, 105 of the register's 125 range citations span 30 or fewer, median 9). A backticked code quote
  of 25 or more characters with no file extension (`QUOTE_MIN`, chosen a priori: shorter quotes are
  identifiers, which recur across unrelated rows). A qualified external finding id `<REPORT>:<ID>`.
- `shared(draft, rows)`: every OPEN row citing a key the draft cites; line keys match when their spans
  overlap in the same file.
- `relation_problems`: every shared row the draft gives no relation of 20 or more characters
  (`MIN_RELATION`, the door's existing `NOT_JOINED_MIN_CHARS`); `relation_text`: the sentence the door appends
  to the new row's Today cell, naming each row, the shared keys and the relation.
- `intake_status(lists, rows, withdrawn, on)`: one reading per finding, OK / WRONG / PENDING / DUE, with
  CITED meaning a register row carries the QUALIFIED id.

### 4.3 The arms

Plants (each must read as stated, RED): P-DUP-LINE, P-DUP-QUOTE, P-DUP-SOURCE (a draft sharing a seeded
OPEN row's line span, quote or qualified id, with no relation, is asked for one naming that row);
P-ROW-ABSENT and P-ROW-WITHDRAWN (a disposition naming a row the register does not hold, or a withdrawn id,
reads WRONG); P-BARE-ONLY (a finding whose bare id alone is in the register reads PENDING, not CITED);
P-SOURCE-UNKNOWN (a qualified id no list holds is named). Twins (GREEN): T-RELATED (the same three drafts
with a relation per shared row pass, and each relation reads back from the composed sentence); T-FRESH (a
draft citing a span no OPEN row cites passes silent); T-QUAL (a disposition naming an existing row that cites
the qualified id reads OK and CITED). HEAD: leave-one-out over the OPEN rows must flag the CL-1228 pair,
CL-1180 and CL-1188.

### 4.4 Seeds

Fixed 1262 and 20261210; one fresh seed passed as `--seed`, distinct from both, chosen when the gate is run
and printed with the results.

### 4.5 The decision rule (fixed now)

- **D3 (the locus screen) ADOPT** if every plant reads RED and every twin GREEN on all three seeds AND the
  HEAD arm flags CL-1180 / CL-1188. Otherwise DO NOT ADOPT, and CL-1228 stays open on this reading.
- **The quote leg ADOPT** only if leave-one-out over the OPEN rows, with quotes, fires on at most half of them
  (`QUOTE_LEG_MAX_FIRE` = 0.5, chosen a priori: a check that asks on most drafts stops being read, which is
  the pre-mortem's reason (2)); otherwise the screen ships with lines and sources only.
- **O4 (the intake list and reader) ADOPT** if P-ROW-ABSENT, P-ROW-WITHDRAWN, P-BARE-ONLY, P-SOURCE-UNKNOWN
  read RED and T-QUAL GREEN on all three seeds.
- Reported, deciding nothing: the leave-one-out fire rates with and without quotes, and which of the known
  pairs (CL-1180/1188, CL-1118/1260, CL-1343/1361, CL-1338/716, CL-1338/1168, CL-1356/1226) are flagged and
  both OPEN.

No time series is read, so no feasibility block is owed (no decision counts; the register is read whole).

### 4.6 What is NOT claimed

The screen sees shared text, not shared mechanisms: two rows on one defect that cite different lines and no
common quote pass unflagged (pre-mortem (4)), and a flagged pair may be distinct defects at one site (1.1). The
door asks for the relation and records it; the judgement stays the session's. The intake reader reads
dispositions against the register; whether a COVERED row truly covers its finding is the disposer's claim.

## 5. Step 4 results, against the pre-registration at 3b6a7ed5 (gate committed alone at 305746d2)

Run 2026-12-10 by `py -3.14 scripts/mc_cl1262_intake.py --seed 31337` (fresh seed 31337, distinct from 1262
and 20261210), on the vault working copy's register (sha256 prefix 1af3b883945788fd, 1,377 rows, 304 OPEN);
output `research/R-CL1262-gate/gate_run.json`, exit 0.

- **Plants and twins.** On all three seeds every plant read as stated (P-DUP-LINE, P-DUP-QUOTE, P-DUP-SOURCE
  asked for a relation naming the seeded row; P-ROW-ABSENT and P-ROW-WITHDRAWN read WRONG; P-BARE-ONLY read
  PENDING and not CITED; P-SOURCE-UNKNOWN named the id) and every twin read GREEN (T-RELATED, T-FRESH,
  T-QUAL). The seeded line loci included a range (`loop_tester.py:295-324`) and single lines.
- **HEAD.** Leave-one-out flags CL-1180 with CL-1188: GREEN.
- **The quote leg.** Leave-one-out fire rate over the 304 OPEN rows: 0.2336 with lines and sources only (71
  rows), 0.3092 with quotes (94 rows), at or under the pre-registered 0.5: the quote leg ADOPTS.
- **Known pairs (reported, deciding nothing).** Of the five pairs with both rows OPEN, four are flagged
  (CL-1180/1188, CL-1118/1260, CL-1343/1361, CL-1356/1226); CL-1338/1168 is not (they share no cited span or
  quote: the mechanism-without-shared-text case section 4.6 names). CL-716 is closed.
- **Verdict by the pre-registered rule: D3 ADOPT, quote leg ADOPT, O4 ADOPT.**

### 5.1 What this does to R-CL1262-1 and CL-1228

The recommendation stands as stated in 3.4: R-a for R-CL1262-1 (built PROVISIONAL, Hussain's call on whether
every finding must be disposed and who carries the intake), R-c for CL-1228 with all three legs. About one
draft in three is expected to be asked for at least one relation (0.31 of today's OPEN rows share a site with
another), which is the price of the cross-reference; one known duplicate in five is still missed, so the
relation is a narrowing, as S5 and S8 found of every detector.

**Graded sources, by grade (the table of section 2, keyed for the conformance reader):**

| Grade | Source | Used for |
|---|---|---|
| A | Borg et al. ESEM 2014 (replication) | detection is partial; candidates go to a person |
| B | NIST SP 800-53r5 CA-5; IIA GIAS 2024 15.2; GAO-18-568G | independent reviews feed a tracked plan; reasons for rejection stated |

**Simulation leg:** scripts/mc_cl1262_intake.py

**Agreement:** the three legs agree that the door should link rather than refuse (the stores: most shared-site
pairs are distinct defects; the research: no source supports refusal, S6 argues merge; the simulation: the
relation route catches every plant and four of five live pairs) and that every external finding be recorded
(the stores: 18 of 25 had no row of their own; S3 and S1 track independent-review findings). They DISAGREE on
effort: the contrary sources (S1 "selectively", S4 cost versus benefit) bound follow-up by significance, which
the list carries as the disposer's judgement and which Hussain may narrow in his ruling.
