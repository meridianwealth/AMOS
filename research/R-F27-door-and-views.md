# R-F27 — the door's number, lead and hand, and the status view (F27, CL-641, CL-642, CL-645, CL-657)

Session A4, worktree wt-A4, 2026-11-11, F27-FAULT-INTAKE#5 (handed by
amos-assistant on Hussain's pasted brief). Base dd96c089. Every claim below
names its file and quote (R4's form).

## Route (R4)

**CL-641.** `adaptive_apex/governance/fault_intake.py`: *"if not (re.match(r"no\b", nr) or nr.startswith("**YES**"))"*;
`adaptive_apex/governance/ruling_record.py` `_lead_ok`: *"re.match(r"(?:\*\*)?YES(?:\*\*)?(?=\s|$)", cell.strip())"*;
`adaptive_apex/alerts/rulings.py` `ruling_cell`: *"live = re.sub(r"[*`_]+", "", _STRUCK.sub(" ", cell or "")).strip()"* then
*"re.match(r"yes\b", lead, re.I)"*. Step 2 (the docstrings) answered: `_lead_ok` says *"the writer accepts what the
sitting accepts"* — its own stated contract — and it does not, on two forms. Clause (a): three owners of one
reading, disagreeing, IS the finding. Step 5 (the store of what happened) widened it: the row named the colon form,
which is gone from the log (re-spelled by hand, vault ebf1aaa9 and ef3b8b79), but the measurement below found the
SAME disagreement live on a second form, the struck lead.

**CL-642.** The row says *"the newest hand event decides the binding, so a session ... reads 'bound to no tree'
after the door hands it a cluster"*. Step 2: `adaptive_apex/governance/session_binding.py` `bindings`,
*"if e.get("event") == "handed" and e.get("tree"):"* — a hand with no tree NEVER replaces a binding, unchanged
since ed56f6d1 (2026-10-28). Step 5: the board, `data/governance/assignments/assignments.jsonl`, lines 781-782 bind A7
and A6, lines 783 and 786 are the door's tree-less hands; replaying `session_binding.check` on the board's prefix
ending at line 783 reads `ok=True` for A7 in wt-A7. The transcripts hold the symptom's source: A7's and A6's
SessionStart hook text, *"SESSION A7: bound to no tree on the board (ARCH-06 28.F(i))\nOPEN HANDS: none"* — "OPEN
HANDS: none" proves the hook ran BEFORE both the bound row and the hand were written. **The row's mechanism does not
survive the routing; it was a stale startup snapshot read as a live reading.** Clause (b) still applies to what is
left: the door's hand records neither a tree nor the line, against §28.F(i) and 28.D (*"the hand records the TREE
the session works in and the LINE as read at the hand"*, `assignments.hand`'s own comment), and a session with NO
earlier binding is stranded by it.

**CL-645.** `tools/fold_clusters.py`: the `--status` branch, *"for n, w in enumerate(waves(), 1):"*; the `--waves`
branch, *"B = build_waves(set(blocked))"*. The code's own comment: *"`waves()` above is KEPT AS IT IS and is the
`--waves --legacy` view: `scripts/mc_orchestration.py`, `scripts/mc_cluster_status.py` and `scripts/mc_wave_claims.py`
measured on it"*. Clause (a): two owners of "what is safe to start together". Step 4 (who consumes): the three gates
call `FC.waves()` directly (`scripts/mc_cluster_status.py` lines 114-121, `scripts/mc_wave_claims.py` line 195), and
nothing parses `--status`'s text — so the status view can move without moving any gate's figure.

**CL-657** (logged this session through the door, at amos-assistant's word; A1 found it). `fault_intake.py`:
*"DOOR_LOCK = REPO / "data" / "fault_intake" / "fault_log.md.lock""*; `tools/log_fault.py`:
*"CLUSTERS = REPO / "tools" / "fold_clusters.py""*. Step 5: the board records F156 issued twice (A5's
F156-DISCOVERED-BASIS-MISATTRIBUTED, A10's F156-SERIAL-TEST-UNGATED, withdrawn to F157) and F158 twice (A3's
F158-VRP-PATH-CACHE-KEY, A1's F158-S28F-OBSERVED-REFUSALS, withdrawn to F159), both 2026-11-11.

## Differential

- CL-641: (i) the colon form only — refuted, the live log has none and two struck-lead rows disagree today;
  (ii) the readers diverge on ANY lead the sitting normalises (markup, struck text, case) — supported by the
  measurement. The fix must be one predicate, not a colon special case.
- CL-642: (i) the door's hand unbinds — refuted by the code and the replay; (ii) the door's hand records no tree,
  so a session with no prior binding is stranded and the hand is not self-describing — true; (iii) the hook's
  startup line is read as live — true, and the cause of the symptom.
- CL-645: (i) `--status` should be deleted in favour of `--waves` — rejected, `--status` carries DONE, WAITING and
  the known-failure state `--waves` does not; (ii) one shared computation behind both — chosen.
- CL-657: (i) the lock alone — refuted by the gate's P2 (a shared lock over per-tree keys still duplicates);
  (ii) the taken set alone — refuted by P3 (a shared read outside a common lock races); (iii) both — the fix.

## Gap (R3)

- **CL-641:** missing — ONE owner of "does this cell lead with YES". Today: the sitting routes CL-203 and CL-465 to
  Hussain as owed and `tools/record_ruling.py` cannot write his answer to either (measured below).
- **CL-642:** missing — the door's hand carries no tree and no line. Today: a session handed through the door with no
  other binding cannot commit or claim, and the hand is not a self-describing §28.F(i) record.
- **CL-645:** missing — one computation of the build waves. Today: the resume view packs ruling-blocked clusters into
  wave 1-2 and calls them "safe together".
- **CL-657:** missing — a number and a lock shared by every tree. Today: any two doors in two trees can issue one
  number; even the CL id read is unserialised across trees.

**What the mechanisms do that the checks do not require:** the CL-641 predicate also repairs the struck-lead rows no
check named; the CL-642 hand records the line (28.D) as the CLI hand does; the CL-657 taken set counts withdrawn and
moved-to numbers so a renumbered cluster's old number is never reissued; the CL-645 view prints WHY each blocked
cluster is blocked and says so when the sitting is unreadable.

## Classification

None of the four touches money, a venue order, the universe or compliance, a §51/§46.3 amendment, an append-only
rewrite, an external send, or a new number in a decision path. All four rows read *Needs a ruling: no*. No HALT class.

## Pre-mortem

"These fixes failed in a month — why?" (a) a reader that normalises the cell differently is added (a fourth owner):
guarded by `test_one_predicate_every_reader_agrees` over every measured lead form. (b) a cluster is created by hand,
never through the door, in an unsynced tree: the taken set reads the board and the live tree file, not other
worktrees' uncommitted files — named as a LIMIT. (c) the live root resolves wrong from a release: the door never
runs from a release (it writes tracked files), and `live_root` is the one resolver. (d) the status view's ruling
read is slow or fails: it says UNREADABLE, as `--waves` does.

## Research, graded

| Grade | Source | Finding | Used for |
|---|---|---|---|
| A | Thomson and Schinazi, RFC 9413 *Maintaining Robust Protocols* (IAB, 2023), §4.1, §5, §5.1, read 2026-11-11 | tolerated variance *"can become entrenched, forcing other implementations to be tolerant of those errors"*; *"It is far more efficient in the long term to fix one isolated bug than it is to deal with the consequences of workarounds"*; *"Intolerance toward violations of specification improves feedback"* | CL-641: the door (the writer) stays strict |
| A | Postel, RFC 761 §2.10 / RFC 1122 §1.2.2 — **the source that argues the other way** | *"be conservative in what you do, be liberal in what you accept from others"* | CL-641: the readers |
| A | Bishop and Dilger, *Checking for Race Conditions in File Accesses*, Computing Systems 9(2) 131-152, 1996 | the binding of a name to an object can change between check and use (TOCTTOU) | CL-657: a read outside the common lock races; CL-642: a startup snapshot is a check whose use comes later |
| A | git-worktree manual, DETAILS and REFS (git-scm.com/docs/git-worktree), read 2026-11-11 | a linked worktree shares *"everything except per-worktree files such as HEAD, index"*; refs are shared, working files are each tree's own | CL-657: a tree's `fold_clusters.py` is its own until committed |
| A | Microsoft, *LockFileEx* reference, read 2026-11-11 | the lock is on *"the specified region"* of one file via its handle | CL-657: two paths are two locks |
| B | Hunt and Thomas, *The Pragmatic Programmer* (selling the book), DRY | every piece of knowledge has one authoritative representation | CL-645 and CL-641 shaped, not decided |

**Decided on A; B shaped.** RFC 9413 and RFC 1122 disagree about READERS and agree about WRITERS. The reconciled rule
here: the one WRITER (the door) is strict — the canonical `**YES**` then whitespace — and every READER (the sitting,
the recorder) uses ONE predicate, the sitting's own normalisation, because what the sitting routes to Hussain must be
recordable. That is RFC 9413 §5's point read for this estate: the harm was never tolerance, it was two readers
tolerating DIFFERENT things.

## Reconciliation

- Code vs vault (CL-642): the vault row states a mechanism the code never had — a STALE reading of a session-start
  snapshot, recorded as a defect claim. The code is right about binding; the record was wrong about why.
- Code vs ruling (CL-645): the ruling (2026-10-09, two layers) was built into `--waves` and never into `--status` —
  UNBUILT INTENT in the resume view.
- Code vs ruling (CL-657): §28.F (2026-10-28, worktrees per session) overturned an ASSUMPTION the door was written on
  (2026-10-07: one tree, so a repo-relative lock was a global one).
- Code vs code (CL-641): `_lead_ok`'s docstring states the intended contract (accept what the sitting accepts); the
  regex was a narrower restatement of it — the one-predicate fix makes the docstring true.

## Measured on this tree

- CL-641, measured on the vault log at 2026-11-11 (652 rows): (door YES, sitting YES-lead, recorder) agree on 650;
  the two that disagree are CL-203 and CL-465, both a struck lead, and `ruling_record.recover_lead` on each with the
  vault history reads *"REFUSED the cell's `**YES** — ...` lead is gone"*. Lead forms: no 405, `**YES** —` 88,
  `no —` 82, `**YES** -` 23, `no -` 20, `**YES** *` 6, `**YES**` 3, `~~**YES**~~ R` 3, others singly.
- CL-642, measured: board lines 781-788 and the replay above; the two SessionStart hook outputs in the project
  transcripts (the A7 and A6 startup records, 2026-11-11).
- CL-645, measured: see the row's evidence (the two views at one HEAD); the tests below reproduce it on a planted
  sitting.
- CL-657, measured on the board: F156 and F158 each issued twice, 2026-11-11.

## Simulation

The race is the door's own gate, `scripts/mc_fault_intake.py --cl657` (R24 declarations C1-C5 pre-registered in the
leg's own header before its first run): real OS processes, each in its own planted worktree folder with its own
clusters file, over one planted board, 6 worlds x 4 processes per arm per seed. It began as a separate
`scripts/mc_cl657_door_number.py`; `tests/test_fault_intake.py`'s HC-39d census (*"nothing under `adaptive_apex/`
and no loop or runner in `scripts/` imports it"*, exempting the door's own gate) read the new script as an
unattended caller, so the leg moved INTO the door's gate rather than widening the census (R3: nothing about the
check changes to fit the build).

**Results** (2026-11-11, artifact under `artifacts/` named `mc_fault_intake_cl657.json`, the fresh-seed run):

| seed | T fixed: duplicate worlds | P1 per-tree lock + keys | P2 shared lock, per-tree keys | P3 per-tree lock, shared keys |
|---|---|---|---|---|
| 20261007 (fixed) | 0 of 6 | 6 of 6 | 6 of 6 | 6 of 6 |
| 7 (fixed) | 0 of 6 | 6 of 6 | 6 of 6 | 5 of 6 |
| 20261111 (fresh) | 0 of 6 | 6 of 6 | 6 of 6 | 5 of 6 |

GREEN: C1 (no duplicate under the fix, 0 of 18 worlds) and C2 (every fixed world issued 501-504 contiguously) hold;
each plant duplicates on every seed (C3-C5), so the leg can see both halves of the fault separately. **The
measurement settles the differential:** neither the shared lock alone (P2) nor the shared record alone (P3) is the
fix; P3's 10 of 12 against P1's 12 of 12 is the race window a think-time leaves, which a common lock closes.

**The plants on the base code** (dd96c089, exported by `git archive`, this file's tests copied in): 30 of 40 node
fail there for the defect each names — the recorder reading False on the struck and colon leads, the door accepting
`**YES**:`, the door writing a second F-number end to end, the hand carrying no tree, the given shared tree not
refused — and the twins pass (the RULED-text lead not read as YES, an unbound session still handed, the assistant's
binding never carried, the binding surviving a tree-less hand). After the fix: 43 of 43 pass.

## Break-test before adopting (addendum 411's seven)

- **Reused holdout / hindsight labels / small N per cell:** no statistic is estimated; the gate's verdicts are
  counts of duplicates, where the fixed arm's bar is zero, not a rate.
- **Uncounted trials:** the gate's design was fixed before its first run; any change after a run is appended below.
- **Cost differences:** none; no charge moves.
- **What the race leg cannot see** (named, LIMIT): a cluster written by hand into another worktree's
  `fold_clusters.py`, neither handed on the board nor landed in the live tree. Every door-created cluster is handed
  in the same act (a new cluster has no OPEN assignment, so `assign_to` is required, OWNER_UNNAMED), so the door's
  own clusters are all seen; a hand-written one is outside the door by definition.
- **A settled ruling it re-opens:** CL-641 keeps the door's existing rule (lead with `no` or `**YES**`) and only
  refuses a non-whitespace character straight after `**YES**`; no ruled cell form is retired. CL-645 keeps `waves()`
  and `--waves --legacy` exactly as the three gates measured them. CL-642 follows 28.F(i) and CL-580 (the shared
  tree is refused for an engineering hand), and never carries the assistant's governance binding.
- **An existing module it duplicates:** CL-641 adds no reader — it makes two readers call the sitting's one; CL-642
  reuses `session_binding.bindings`, `where` and `is_shared_tree`, and `promotion.read_line`; CL-645 reuses
  `build_waves`, `ruling_blocked` and `ruling_queue_ids`; CL-657 reuses `door_lock` and `live_root`.

## Agreement

**Agreement:** code, ruling and research agree on all four once the reasons are found — one reader of the lead (the
code's own docstring and RFC 9413), one wave computation (the 2026-10-09 ruling), a hand that records its tree
(28.F(i)), one lock and one number space (§28.F's worktrees, git's own per-tree working files). They DISAGREED on
CL-642's mechanism, and the record lost: the fault row described a snapshot as a defect.
