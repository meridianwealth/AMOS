# R-CL1071 — an evidence snapshot that can record a live store's absence (F58 / CL-1071)

Session A4, worktree wt-A4, 2026-12-04. The row is vault `05-build/open-items.md` CL-1071, logged by A11
through the door while landing addendum 1622 (F268). It is dispatched into F58, and amos-assistant relayed
Hussain's "okay do it" the same day.

## 1. Route (R4, in order; the step that answered)

**The claim, with its file and quote.** `adaptive_apex/governance/evidence_snapshot.py` `citations`, as it
stood at 890d20ab: *"A token whose commit holds no such store: UNHELD."* `adaptive_apex/governance/ledger_stage.py`
`snapshot_citations` refuses one's own NO_TOKEN and UNHELD citations. A snapshot holds only files that
exist: `read_consistent` returns `(None, "absent")` and `_take_once` puts the path in `not_captured`. When no
other store changed, `_take_once` writes no commit at all (`if not blobs: return snap`). So an addendum whose
evidence is the absence of a store cannot be landed with that store's path in its text.

- Step 1 (our cached data): the evidence branch in the live tree. See §9.
- Step 2 (the failing thing's own docstring): the module docstring says a snapshot holds *"each snapshotted
  store"* and is silent about a store that does not exist. Silence is not an explanation (clause (b)).
- Step 3 (provenance and its scope): the CL-167 ruling (addendum 665, note of 2026-10-12) reads *"ledger
  citations point at the snapshot"*. Its scope is stores that left git. It does not say an absent store may
  not be cited.
- Step 4 (who consumes the value): `tools/safe_commit.py` (refuses), `ledger_stage.snapshot_citations` (the
  refusal), `scripts/run_health_checker.py` (the weekly take: AMBER on `not_captured`),
  `governance/store_floor.py` and `live_tree.evidence_manifest` (read `stores` only).
- Step 5 (the store that records what happened): the ledger itself. Addendum 744 carries *"this store does not
  exist to be snapshotted - its absence IS the citation - so the path became prose"*. Addendum 1622 carries
  *"a snapshot cannot hold"* the T2 live-order store.
- **Step 5 answered.** The defect claim survives: two landed addenda record the workaround, in their own words.

## 2. Check what exists (S3)

- `tools/capability_inventory.py --check "evidence snapshot"`: five modules, none recording an absence.
- `--check absent`: 216 modules match the word, none of them the evidence branch's.
- The only existing absence signal is the manifest's per-snapshot `not_captured`, and it is not usable as one.
  It is written only when that same take also captured something. It is not carried to the next snapshot. No
  reader resolves a citation against it. Its one consumer is the nightly's AMBER.
- No module was duplicated. The record extends `evidence_snapshot.py` in place.

## 3. Differential

- **(a) The snapshot cannot record an absence (the locus is the writer).** `_take_once` drops it into a
  per-take `not_captured` and writes no commit when nothing else changed. This is what the row's own
  measurement shows: "UNCHANGED ... NOT captured ... absent", with a token naming the parent snapshot.
- **(b) The citation check is too strict (the locus is the reader).** On this reading the stager should admit
  a path cited with any token whenever the file is absent. Separating evidence: the reader cannot tell "absent
  at the time of the claim" from "absent now", and the stager runs at commit time, not claim time. Admitting on
  current absence would let a store deleted AFTER an addendum's claim pass silently, which is the exact
  reference-rot the check exists for. So (b) alone is wrong. The reader must read a dated record, so the
  writer must make one.
- **(c) A ledger-text rule ("say absent stores in prose").** This is what 744 and 1622 did. It loses the path
  the claim is about. The row names that loss as the harm.
- **Chosen: (a), with the reader taught to read the new record.**

## 4. Gap (R3)

**Missing:** a dated, carried record on the evidence branch that a named live-store path was looked for and was
not there, and a citation state that resolves to it.

**What the system does today in its absence:** it refuses the addendum, and the author rewords the path out of
the ledger line (744, 1622).

**What the mechanism does that the check does not require:**
1. Each absence carries its `first_checked_on` and its latest `checked_on`, and is carried across snapshots.
   A citation therefore says how old the absence is.
2. The absence record is dropped the moment the store is captured. An old snapshot's citation stays ABSENT,
   which is true of its day, and a new one reads HELD.
3. A store the branch held that later vanishes is still named `not_captured`, so the nightly's lost-store
   AMBER does not go quiet.
4. The record is kept out of `stores`, so the restart floor and the drift receipt never read an absent path as
   a store with rows.

## 5. Classification

This changes no money path, venue order, universe, compliance rule, §51/§46.3 text or ruled number. It does
not rewrite any append-only store: the evidence branch gains commits and none is rewritten. Nothing is sent
outside. A governance-tool build, inside the delegation interval. Nothing is parked.

## 6. Pre-mortem

*Assume that a month from now this fix has failed. Why?*

- **A typo path recorded "absent".** True of the typo, and harmless: the citation names the typo, and the
  record cannot be mistaken for a held store. The D/E class check already refuses a path outside the
  snapshot classes.
- **A store deleted on purpose, then cited as "never existed".** The record says "checked on D", never
  "never existed". The vanished case is also named `not_captured`, and the take prints it as LOST.
- **Absence records grow without bound.** One entry per path ever named. They are only entered by hand at an
  addendum, and the nightly never adds one.
- **A reader of the manifest's `stores` key now sees something new.** It does not: the key is separate,
  pinned by `test_the_absence_is_kept_apart_from_the_stores_the_floor_reads`.
- **Re-checking the same absence on the same day writes a commit each time.** It does not: pinned by
  `test_the_same_absence_on_the_same_day_writes_nothing_new`.

## 7. Research, graded (searched 2026-12-04)

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Klein et al. 2014, *Scholarly Context Not Found*, PLOS ONE 9(12): e115253 (carried from `research/R-F45-cl397-cl581-root-and-struck.md`) | cited material must be preserved where the citation points, or the reference rots | why the CL-167 check exists; it is not about absence |
| A | Zittrain, Albert & Lessig 2014, Harvard Law Review Forum 127:176 (carried from the same note) | preserve at the moment of citing | the snapshot is taken at the addendum, and so is the absence record |
| A | Altman & Bland 1995, *Absence of evidence is not evidence of absence*, BMJ 311:485 (PMID 7647644) | **argues the other way**: a failure to find is not proof of non-existence; report what was looked for and what bounds the conclusion | the record says "looked for at this path, on this date, not there". It never says "never existed", and the date bounds it |
| B | Web-archive practice: the Internet Archive and Archive-It replay the original status, an archived 404, with its capture datetime in the TimeMap (arXiv 2108.05939; blog.archive.org). The interest is not commercial: academic and non-profit archive authors, who build that tooling | an archive records "not there at time t" as a dated capture in its own right, beside content captures | the same shape: a dated absence entry beside the held stores, resolved by the same lookup |

Decided on A (preserve at citation; scope the absence claim to its check). B shaped the layout (absence as a
dated capture beside content captures).

## 8. Reconciliation

- **The code** (what runs) cannot record an absence and refuses the citation.
- **The vault and the ledger** (what was ruled): CL-167 asks citations to point at the snapshot. Addenda 744
  and 1622 show authors forced to drop the path.
- **The research** (what is known): an absence is citable only as a dated observation (Altman & Bland), and
  archives record it as such.
- **Why they disagree:** an unbuilt intent. The ruling never contemplated an absent store, and the snapshot
  was built for files.
- **The reconciled picture:** the snapshot records dated absences, and the citation resolves to them.

## 9. Measured on our stores

Measured on the live tree's `evidence/live-stores` at d901d632 on 2026-12-04, read-only through `git show`:

- **116 snapshots.** The newest (addendum 1623) holds 196 stores.
- Across all 116 manifests, exactly one recorded a `not_captured` absence: 2026-11-19, `manual`,
  `data/loop_state/bg_basket_refusals.jsonl: absent`. That record was in its snapshot only by luck: the same
  take captured one other store, so a commit was written. It was not carried to the next snapshot, and no
  citation could resolve to it.
- `data/tester/live_orders.jsonl` is absent from the live tree (`ls`: no such file), which is the store of
  1622's claim.
- Ledger: two addenda record the rewording workaround (744 at line 84750; 1622 at line 119812).

## 10. Simulation leg

No figure, threshold or policy moves, so the leg is a planted run.

**Simulation leg (planted run):** tests/test_cl1071_absent_store_evidence.py

- **Plant:** `test_cl1071_plant_an_absent_store_cited_with_its_snapshot_is_admitted`. RED on HEAD 890d20ab,
  where it was measured: `s.commit` was None, and the citation read UNHELD.
- **Twin:** `test_cl1071_twin_a_present_store_cited_with_its_snapshot_is_held`. GREEN on HEAD and after.
- **On HEAD:** 8 of 12 tests in the file failed. The 4 passing were the twin, the two "must not loosen"
  guards (NO_TOKEN, a snapshot that never looked reads UNHELD) and the class check.
- **After the build:** 12 of 12 passed, and `tests/test_f58_live_stores.py` passed 25 (1 deselected by its
  lane), together 37 passed.
- **Scenarios from the research, each pinned:**
  - absence is scoped to its check date (re-check test);
  - a store born later (the store-born test; the old citation stays ABSENT);
  - a store deleted after being held (the vanish test);
  - no evidence from a snapshot that never looked (UNHELD).

## 11. Break-test before adopting (drill step 14)

- **Reused holdout, hindsight labels, small N per cell, cost differences:** not applicable. No figure is
  fitted or chosen.
- **Uncounted trials:** one design built. The alternatives (b) and (c) are rejected on the record in §3.
- **A settled ruling it re-opens:** none. CL-167's "citations point at the snapshot" holds unchanged: the
  token still must name a snapshot on the branch, and that snapshot must have recorded the path.
- **An existing module it duplicates:** none. `not_captured` was per-take, uncarried and unread by citations,
  and it keeps its nightly role.

## 12. Triangulation

**Agreement:** The three legs agree that the absence needs a dated record on the branch. The research says an
absence is only citable as a dated observation. The measurement shows two addenda losing their path and one
uncarried absence. The planted run shows the record resolves the citation while every refusal the check made
before still refuses. Where they disagree: the measurement shows a `not_captured` absence already existed once
(2026-11-19), which might read as the mechanism already existing. It does not: that record was uncarried,
written only by luck of another capture, and unread by the citation check.
