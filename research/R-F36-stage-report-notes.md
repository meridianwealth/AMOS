# R-F36 — work that travels INSIDE a ledger block: what the stager must name, and what it cannot

*2026-10-08. Cluster `F36-STAGE-REPORT-NOTES`: CL-133, tier 3. A REPORT
repair — the superset proof in `adaptive_apex/governance/ledger_stage.py`
(F21 / CL-103, addendum 612) is sound and is not changed. No ruling is needed
or raised: the row reads `eng | no`, and the record carries none.*

Grades: **A** peer-reviewed and replicated · **B** practitioner-measured,
self-published by a seller · **C** marketing or anecdote · **E** worth
pre-registering here.

---

## 1. Station 1 — the row re-measured, and what it did not say

| The row said | Measured 2026-10-08 | Outcome |
|---|---|---|
| `prove_stageable` builds `travelling` from new headings only | confirmed by reading `ledger_stage.py` :122 | LIVE |
| `1bf1784` adds "4 dated lines", 3 of them peers' notes | the diff adds **28 lines, 23 non-blank, in 4 hunks under 3 blocks**: 19 under 626 (the committer's own), 1 under 627, and under 630 two dated-correction notes plus **one struck correction** of a span. The row counted NOTES, not lines | RESTATED |
| (not stated) how often | replayed over **every consecutive pair of the 607 ledger commits**: **257 pairs** added text inside an existing addendum, and in **120** of them the heading report read zero. Counting the preamble as a block (it was the whole ledger before addenda existed) raises the hidden pairs to **205** | the defect is ROUTINE, not an edge |
| (not stated) a heading corrected IN PLACE | the live ledger carries one, line 34139: `## Addendum ~~315~~ 316`. The shared heading pattern `citation_check.ADDENDUM_HEAD` (`^## Addendum (\d+)\b`) cannot match it, so **addendum 316 is invisible to every reader that splits the ledger**, and its text reads as part of the charter session's 315 | a SIBLING fault, logged through the door as **CL-138** (§6) — a shared parser is a check, so R3 keeps it out of this build |

The five station-1 questions: the row recommends a remedy ("count the added
lines per existing block whose text HEAD lacks, and name their blocks") — it
was break-tested (§4) and holds, with three refinements the row did not
foresee. It makes no absence claim. It cites a store (the commit) and it
replays exactly. It parses (`tools/id_namespace.py --check CL-133`: one
issuance, no register row yet).

## 2. Research

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Herzig & Zeller 2013, *The Impact of Tangled Code Changes*, MSR (Most Influential Paper, MSR 2023); replicated by Nguyen et al. 2013, Kirinuki et al. 2014/2016, Kochhar et al. 2014, Wang et al. 2019, Mills et al. 2020 — as listed by Herbold et al. below | commits routinely carry unrelated changes; "up to 15% of all bug fixes" tangled, and history analyses that assume one concern per commit mis-associate at least 16.6% of files (abstract, as indexed; the publisher's PDF refused the fetch — CITED AND NOT QUOTED for the figures) | a whole-file ledger commit IS a tangled commit by design (F21 chose the union). The report is what untangles it for the reader — so it must cover every kind of work that rides along, not only the kind with a heading |
| A | Herbold et al. 2022, *A Fine-grained Data Set and Analysis of Tangling in Bug Fixing Commits*, Empirical Software Engineering (arXiv 2011.06244v4, read from source) | quoted: *"Multiple prior studies established through manual validation that tangled commits naturally occur in code bases."* — and, **arguing against line attribution**: *"We find that about 11% of lines are hard to label leading to active disagreements between participants"*, with four labellers per line | the report names the BLOCK and the COUNT, never the author: if four people disagree on one line in nine, a tool that guesses whose line it is would be confidently wrong. The committer declares their own (`--note-under`) and reads the rest |
| A | Nugroho, Hata & Matsumoto 2020, *How different are different diff algorithms in Git?*, Empirical Software Engineering (abstract read from arXiv 1902.02467v3) | quoted: *"we obtained different values in 1.7% to 8.2% commits based on the different diff algorithms"*; they recommend Histogram over Myers | a line ALIGNMENT is an algorithm's opinion; a MULTISET per block needs none. Measured here (§4): the two disagree on 3 of 607 real pairs, and on each the multiset is right |
| A | Johnson, Song, Murphy-Hill & Bowdidge 2013, *Why Don't Software Developers Use Static Analysis Tools to Find Bugs?*, ICSE — **argues against adding output** | quoted (abstract): *"false positives and the way in which the warnings are presented, among other things, are barriers to use"* | a per-LINE dump would be ignored the way the commit message rule was ignored. One line per block, a count, and one paste-ready sentence |
| A | Tian et al. 2022, *What Makes a Good Commit Message?*, ICSE (arXiv 2202.02974) — CITED AND NOT QUOTED (read from an index summary only) | a good message says WHAT changed and WHY; roughly 44% of sampled messages lack one | shapes nothing decided here; recorded because it is the obvious next source for whether the paste line is used |

**Where the research says to be careful:** Herbold's 11% is about *which
concern* a line serves, labelled by people; ours is *which block* a line sits
in, which the file's structure decides — so it bounds what we may claim about
authorship, not about placement. Nugroho's 1.7–8.2% is over Java code, not
prose; ours is measured directly (§4) rather than borrowed.

## 3. Reconciling code, vault and research

- **Code** (`ledger_stage.py`): reports new headings; is silent on text inside
  a block. **Vault** (CL-133's row, the protocol's rule *"Name whose addenda
  travel in your commit message"*): intends that every peer's work riding
  along is named. **Research:** tangled commits are normal (A), so a union
  commit needs a reader; authorship cannot be read off text (A).
- **Why they disagreed:** unbuilt intent, not a stale document. F21 built the
  report from the unit it was proving (addenda), while the protocol's own
  note-under tool (`tools/fold_pending/note_under_addendum.py`) writes inside
  closed blocks on purpose; nothing read the two together until a committer
  did it by hand (`1bf1784`).
- **Decided on the reconciled picture:** name per block, count per block,
  split corrections from notes, never name an author.

## 4. Break test and simulation — `scripts/mc_f36_stage_report_notes.py`

Two candidates were run on planted worlds before anything entered the module:
**D1** a multiset of lines per block, blocks matched by (number, heading);
**D2** git's histogram diff with each added line mapped to its block.

**Three of my own checks were wrong and were caught by running them:**

1. The harness built HEAD's preamble from the SAME list it later inserted the
   planted line into, so "truth" claimed an addition HEAD already had — 135
   false errors that were the world, not the reader.
2. A planted "correction" could strike a line a planted peer note had just
   put at that position — a line HEAD never had, so a note, not a correction.
3. D1 keyed its output by number, so under a duplicated number (535's shape)
   the second block's count **overwrote** the first. That one was the
   candidate's, and is now a RED plant.

The real-history leg then found what no planted world had: **the struck
heading** (`70ccc83`, renumbering 315 to 316) read as **207 lines** under the
charter session's 315. Fixed by splitting a block at a struck heading and
pairing it with the HEAD heading whose words it keeps, under the estate's own
sanction mark and `kept_in` rule — the same rule the proof already uses. It
now reads one correction and 8 notes under 316.

A fresh seed then found the last: two blocks with the same number AND
heading and near-identical bodies — file-order pairing gave a copy the wrong
original and invented their difference as notes (**3 of 3,000 worlds**).
Fixed by pairing a duplicate group JOINTLY, on the pairing that loses the
fewest HEAD lines (an append-only block keeps its text), then adds fewest.

**Final gate, measured 2026-10-08:** GREEN on four seeds, 0 errors in
**12,000 worlds** (20261008, 1008, 4242, 99; 3,000 each), with every event
class exercised (peer notes, corrections, preamble, duplicates, moves, struck
headings, the caller's notes, false claims, CRLF). The logged instance
`1bf1784` reads exactly: yours `{626: 19}`, travelling `{627: 1, 630: 2 + 1
correction}` — what its committer found by reading the diff, and the tool
printed 0. Four plants, each RED (1,500 worlds): headings-only report **1,405**
errors; histogram alignment **535**; no struck split **312**; keyed by number
**7**. Real leg over all 607 pairs: the multiset and the histogram agree on
**604**; the three disagreements, each explained — `05a29b9` (the recovery
re-ordered blocks: histogram reads 242 added lines, the multiset none, and
none were added), `70ccc83` (the struck heading, above), `ee49e77` (text moved
within the preamble: the diff is +95/−43 and the multiset's 52 is exactly the
net new lines; the histogram's 87 counts moved lines).

**On the live tree today** (read-only, nothing staged): no text inside any
block; one peer's uncommitted addendum, 635, which the heading report already
names. The new code refuses nothing new except a `--note-under` claim whose
block gained no text.

## 5. Before adopting — the seven checks

Reused holdout / hindsight labels / small N per cell: not a statistical
decision; the planted worlds' truth is by construction and the real leg is
the whole history, not a sample. Uncounted trials: the four seeds and every
candidate are recorded here, the failed ones included. Cost differences: none
— a report. **A settled ruling it re-opens:** none; F21's proof is unchanged
and its 16 tests pass unmodified. **An existing module it duplicates:** it
reuses `split_addenda`, `classify_text_change`'s `_SANCTION` and `kept_in`
rather than writing a second parser or a second correction rule; the struck
heading split refines `split_addenda`'s blocks for this report only and
changes no other reader — that wider repair is the sibling fault.

## 6. What this does NOT do, and what is logged

- It cannot say whose a line is (§2, Herbold). A block holding both the
  caller's note and a peer's is reported as the caller's, with that limit
  printed beside it.
- It reads the COMMIT, not the commit MESSAGE: whether the committer then
  names the blocks is theirs. The paste line makes that one keystroke.
- **Sibling, logged through the door as CL-138** (K01, new cluster
  `F41-STRUCK-HEADING-PARSE`): a heading corrected in place is not a heading
  to `citation_check.ADDENDUM_HEAD`, so its block reads as the previous
  addendum's — and, measured while writing this note, the renumbering 315 →
  316 **collided again**: the charter session's own `## Addendum 316 — TIER B
  CLOSED` sits at line 34360, so the live ledger carries two addenda 316 and
  both duplicate-number checks count one. That repairs a shared parser and a
  check, so under R3 it is not taken here.

**Agreement:** the three legs agree. The research says a union commit needs a
reader that names everything riding along and must not guess authorship (A);
the measurement on our own history says the missing kind is routine (120 of
607 pairs, 205 with the preamble) and that a multiset reads the real cases an
alignment misreads (3 of 607, all explained); the simulation says the reader
is exact on 12,000 planted worlds and that each of the four ways it was first
written wrong goes RED. They disagree on one point, and it is recorded rather
than smoothed: the research would trust an alignment more than our history
does, because its corpus is code rather than an append-only ledger whose
blocks get re-ordered.
