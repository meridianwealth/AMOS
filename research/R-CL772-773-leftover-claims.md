# R-CL772-773 — the leftover check reads what a tag CLAIMS, and the nightly reads every block

F91-SESSION-ACCOUNTABILITY, rows CL-772 (register I60 `HC-LEFTOVER-GATE`) and
CL-773 (register I61 `HC-LEFTOVER-NIGHTLY`). Session A2, worktree wt-A2,
2026-11-18. Both rows: owner eng, Needs a ruling `no`.

## Route (R4)

- **CL-772 claim:** `adaptive_apex/governance/handoff_check.py` `check_leftovers`
  reads only *"bad = [i for i in items if not _tagged(i)]"* and
  *"if not known_cl(f"CL-{n}")"*: a tag's shape and that its id was issued.
  FIX_DRILL.md's 2026-10-13 addition (addendum 700) says more: rule 2, *"A
  leftover that needs Hussain is a row whose "Needs a ruling" cell says so —
  never only a sentence in the ledger, which the sitting can miss"*; rule 1(a),
  a fix *"lands only in files this build already changes for its own row — its
  own diff"*. Register I60's acceptance: *"a `RULING CL-n` whose row does not
  say it needs a ruling; a `FIXED CL-n` must name files inside the build's own
  diff"*.
- **CL-773 claim:** `adaptive_apex/health/assignment_health.py` `assess`
  re-verifies only *"v = verify_f(cluster)"* per CLOSED assignment, i.e. one
  closing addendum per cluster; rule 4: *"The nightly reads the block and
  reopens a finished row holding an untagged line or a dead id."*
- **Step that answered:** step 2 (the failing thing's own docstring: check L's
  module docstring lists tag shape and issued ids only) and step 6 (the ledger:
  addendum 700 and the register rows I60/I61, both ruled "yes" 2026-10-13).
  No contradiction between owners; an unbuilt intent.

## Check what exists

`tools/capability_inventory.py --check leftover`: `governance/handoff_check.py`
(the check), nothing else reads LEFTOVERS. `--check ruling_needed`: no module;
the cell's one reader is `alerts/rulings.py` `ruling_cell` / `yes_lead` (CL-641:
every reader of the cell shares it). Where-paths: `fault_intake.where_paths`.
Activity of an id: `id_registry.Issuance.is_active` (ACTIVE or STRUCK). Commit
landing: `handoff_check.git_landed` (dates only; a sha twin was added).

## Differential

1. **RULING leg.** (a) the row's cell must lead `**YES**` (`yes_lead`);
   (b) the cell's class by `ruling_cell` is anything but NOT_OWED, OR the row is
   no longer open. Measured (below): (a) refuses 25 tags on rows since settled
   (CL-693, CL-696, CL-711, CL-742, CL-679), whose asks are moot, and would
   reopen closed clusters for history; (b) refuses only an OPEN row whose cell
   reads `no`, the one state where the sitting cannot see the ask. **(b) taken.**
2. **FIXED leg, "the build's diff".** (a) the commits the addendum cites;
   (b) those plus the commit that LANDED the addendum; (c) the close range
   (`close_range`). Measured: (a) holds 27 of 33 FIXED tags, (b) 32 of 33. An
   addendum lands in the build's own commit and cannot cite its own sha, which
   is why (a) misses. (c) exists only inside the close's gate leg G and not in
   the nightly; (b) is computable from the block alone. **(b) taken.** "Names
   files" is read as the ROW's Where paths, not paths in the line's free text:
   33 of 33 real FIXED lines name a mechanism, not a path.
3. **CL-773, "resolves".** (a) issued (today's `known_cl`); (b) issued and
   ACTIVE (not struck). (b) is the row's words (*"retired"*). Today every CL id
   is ACTIVE (833 of 833), so (b) changes no current verdict; it closes the
   hole for the next strike.
4. **CL-773, per block.** (a) widen REOPENED's verify to every addendum;
   (b) a separate kind, LEFTOVER_LOST, one per addendum with a bad block.
   REOPENED reopens an assignment (a ruled act); a block outside any closing
   addendum has no assignment to reopen, and I61 says the question *"runs in
   shadow until the detector gate admits it"*. **(b) taken.**

## Gap (R3)

- **CL-772:** missing: a check that a RULING tag's ask is visible to the
  sitting and a FIXED tag's fix is inside the build. Today a mis-tagged leftover
  passes check L, and the close records the cluster closed with an ask that
  lives only in a ledger sentence (measured live: CL-676 in addendum 1230).
- **CL-773:** missing: a nightly reading of every LEFTOVERS block. Today a bad
  line outside a closing addendum is read by nothing, ever (measured: 59
  addenda from 700 on hold one).

**What the mechanism does that the check does not require:** the RULING leg
reads the cell through the sitting's own reader, so a tag the sitting would
queue (CONDITIONAL, PROVISIONAL, UNREADABLE) passes and only an invisible ask
is refused; the nightly names the session from the addendum's heading so the
finding has an owner; `verify` shares one `is_commit` cache between checks A
and L.

## Classification (step 6)

None of the eight HALT classes: no money, venue order, universe, compliance,
§51/§46.3 amendment, append-only rewrite or external send. No NEW NUMBER in a
decision path: `LEFTOVER_RULE_ADDENDUM = 700` is primary-sourced (addendum 700
ruled the tags) and decides only which blocks a shadow question reads.

## Pre-mortem

Assume it failed in a month:
1. The close refused real clusters on the FIXED leg because a build's fix
   landed in an uncited commit (addendum 705's CL-252 shape). Mitigated: 0 of
   169 blocks from addendum 1100 on are newly refused; the refusal says how to
   fix (cite the commit).
2. The nightly's 59 findings drowned the receipt stream. It is SHADOW (SKIPPED
   receipts); one receipt per addendum, not per line.
3. A row's Where cell named no path, so a correct FIXED tag was refused.
   Measured: 0 such rows among tagged FIXED rows; the door now requires a path.

## Research, graded

- **B — Google SRE Workbook, "Postmortem Culture"** (sre.google/workbook/postmortem-culture/,
  read 2026-10-13 for R-LEFTOVER-ROUTE, re-read via that note): *"Without a
  formal tracking process, action items from postmortems are often
  forgotten."* Seller: Google sells cloud SRE services. Shapes: an item must sit
  on a tracked list the reader actually reads, here the sitting.
- **A — Harkema et al. 2009 (ConText), as cited in `alerts/rulings.py` and
  research/R-CL498-500-ruling-record-gaps.md; not re-fetched for this row.**
  Already the basis of `ruling_cell` (CL-499). Decides: reuse that one reader, never a new substring
  test (CL-132's history: a substring reader queued rows the cell said were not
  owed).
- **Against — B, Google eng-practices "Cleaning It Up Later"** (read for
  R-LEFTOVER-ROUTE): leaves what is fixed now to reviewer judgement, not a
  mechanical check. Rejected here for the reason that note records: one session
  is author and reviewer, so the test must be mechanical.
- **E:** whether the FIXED leg should also require the row's Status to read
  FIXED at close. Not built (rule 1(e) is a commit-time act; a later reopen
  would red history); worth a pre-registered measurement if a mis-FIXED row is
  ever found.

*Dated addition, 2026-11-18 (amos-assistant relayed that this note kept
`tests/test_r24_proposal_legs.py` red: R-24 (c) reads a graded source as a
first-column table row). The same sources as above, in the table form; none
added, none regraded:*

| Grade | Source | Interest named (B) | Use here |
|---|---|---|---|
| A | Harkema et al. 2009, ConText (as cited in `alerts/rulings.py`; not re-fetched) | — | decides: reuse the sitting's one cell reader |
| B | Google SRE Workbook, "Postmortem Culture" (read 2026-10-13, R-LEFTOVER-ROUTE) | Google sells cloud and SRE services | shapes: a deferred item must sit where it is read |
| B | Google eng-practices, "Cleaning It Up Later" (read 2026-10-13, R-LEFTOVER-ROUTE) | Google sells cloud and developer services | argues the other way: reviewer judgement, not a mechanical check |

## Reconciliation

- **Code:** shape and issued only; nightly reads closing addenda only.
- **Vault:** I60/I61 ruled the full checks 2026-10-13.
- **Research:** a deferred item is lost unless its tracker is the one read.

**Why they disagree:** an unbuilt intent (I60/I61 "until built, sessions apply
the rule by hand").

## Own measurement (on this tree, derived from data)

`research/measure_cl772_leftover_tags.py` over the ledger at eb1510a2:
547 LEFTOVERS blocks, 1,820 lines, 112 untagged, 0 dead ids.

| tag | class | n |
|---|---|---|
| RULING | cell asks (not NOT_OWED) | 142 |
| RULING | cell `no`, row settled | 25 |
| RULING | cell `no`, row OPEN (mis-tag) | 1 (CL-676, add. 1230) |
| FIXED | row file in cited + landing diff | 32 |
| FIXED | not in diff | 1 (CL-252, add. 705) |

Closed clusters whose closing addendum is 705 or 1230: 0 of 88, so the nightly
REOPENED leg reopens nothing new. Close-time legs over every block from
addendum 1100 on: 169 pass, 0 newly refused. Nightly LEFTOVER_LOST on the live
ledger: 59 addenda, 1.4 s.

## Simulation (step 13)

No figure, threshold or policy moves (the 700 start is primary-sourced), so
step 13 does not apply. The plants are the proof: 19 tests in
`tests/test_cl772_leftover_tags.py` and `tests/test_cl773_leftover_nightly.py`,
19 of 19 RED on HEAD (eb1510a2), GREEN after.

## Break-test before adopting

- Reused holdout, hindsight labels, small N, uncounted trials, cost
  differences: not a statistical claim.
- **A settled ruling it re-opens:** none; it builds I60/I61 as ruled. It does
  NOT widen the tag grammar (a tag with words inside its backticks, as in
  addenda 1230 and 1262, still reads untagged): changing the criterion to fit
  the build is what R3 forbids.
- **An existing module it duplicates:** none; reuses `ruling_cell`,
  `where_paths`, `Issuance.is_active`, `leftovers_lines`.

## Agreement

**Agreement:** code (after), vault (I60/I61) and research agree that a
leftover's tag must be true where it is read. **Where they still disagree:**
59 historical blocks hold lines the rule calls lost; the nightly names them in
shadow and reopens nothing (I61). Whether to correct them by dated notes is
listed as a leftover, not done here.

**Not run:** `fix_loop.py take`, `diagnose` and `contract` refuse door rows
("not a live row in the queue"), as for CL-701, CL-750 and CL-770; steps 4 and
11 are recorded in this note.
