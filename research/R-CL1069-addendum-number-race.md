# R-CL1069 — a ledger addendum's number is chosen by hand and nothing reserves it (F21, CL-1069)

Session A5, 2026-12-04. Row: vault `05-build/open-items.md` CL-1069 (needs_ruling: no). Cluster
F21-GOVERNANCE-TOOLING.

## Route (R4)

**The defect claim, with its file and quote.** `adaptive_apex/governance/ledger_stage.py` `prove_stageable` refuses
a collision only after the fact: *"new duplicate addendum number(s) ... — renumber before committing; after, it is
permanent"*. Nothing anywhere issues the number: `tools/capability_inventory.py --check renumber` and `--check
reserve` name no allocator for ledger addenda (fault ids have one, `fault_intake.next_id` under `door_lock`; W5).
And `adaptive_apex/governance/safe_commit.py` `plan` refuses a ledger built on a ledger that has since moved:
*"changed since your base ... — your blob was built on the old file; rebuild it on the current HEAD"*.

1. **Our own data:** step 10 below. The row's own measurement (A13, F10 / CL-1061, 2026-12-04): 5 landings lost,
   three to a number a peer took mid-commit (1615, 1616, 1617) and two to a dated note whose base moved.
2. **The failing thing's own docstring:** `landing_turn.py`: *"While a route landing holds it no other route landing
   can move the line, so the CAS succeeds."* The turn is taken AFTER the bytes were built and the dry run pinned
   them. It serialises the landings but does nothing about bytes built on an older line. `ledger_stage` says
   *"renumber before committing"*, so renumbering is the declared remedy, and it is done by hand.
3. **Provenance and scope:** CL-874 (landing turn) was scoped to the CAS race, and CL-103/F21 (ledger stager) to
   proving the bytes. Neither scope covers choosing the number.
4. **Who consumes the value:** the number is cited BEFORE the ledger lands, in build and fold commit messages, in
   vault Status cells (`ledger addendum N`), in `fix_loop.py record --addendum N`, and in fold records. A
   renumbered addendum leaves those stale: ledger line 94843 (*"The messages of commits d99696e, efcaffd, dbb7c06
   and 3921836 say 1037 and cannot be changed"*), d9080152 (*"cell corrected to 1111"*), ab1bef39 (*"my renumbering
   script rewrote"* the block's own number).
5. **The store that records what happened:** git history of `MILESTONE_LEDGER.md` (step 10).
6. **The ledger:** no ruling on how a number is allocated. amos-assistant confirmed 2026-11-16 the by-hand practice
   *"renumbered to the newest number plus one at write time"* (ledger line 102725). That records what was done. It
   is not a ruling that forbids issuing numbers.

**Answered at step 4 (clause a):** two owners disagree. The route tells a builder to renumber, while the number is
already cited in records that cannot be changed. The defect claim SURVIVES.

## Differential

- **G1, the number is unreserved:** two sessions write the same N+1. Evidence: three of A13's five losses were
  number collisions, and the duplicate refusal in `prove_stageable`.
- **G2, the bytes are stale:** a ledger built on line L0 is refused once the line moves to L1, whatever its number.
  Evidence: two of A13's five losses were dated notes, which carry no number. A reservation alone would not have
  saved them.
- **G3, the turn is too short:** take the landing turn before writing. Rejected. It would hold the one turn
  through a builder's write, dry run and review (minutes), which is the convoy CL-874's simulation measured at
  three times today's load.

Separating evidence: the dated-note losses rule out G1 alone, and the number collisions rule out G2 alone. Both
gaps are real, and they compound: a renumber is itself a re-write that has to land again.

## Gap (R3)

**Missing:** (1) an ISSUER for addendum numbers, so a number is fixed and owned the moment it is first chosen (and
first cited); and (2) a landing that re-applies the caller's OWN ledger lines onto the line as it stands when the
turn is held, instead of refusing because peers appended meanwhile.

**Today, in their absence:** each builder reads the newest number, writes N+1, cites it, and lands. A peer that
lands first takes N+1 (a duplicate refusal) or just moves the line (a stale-base refusal). The builder syncs,
renumbers by hand, re-runs the dry run and lands again, and every citation already made stays wrong.

**What the mechanism does that the check does not require:** the number is fixed BEFORE it is cited, so citations
never go stale. A dated note (no number) also survives a moving line. `status` shows every open and abandoned
reservation, so a gap in the numbering is explained, not mysterious. The rebase is proven on bytes (the exact
multiset of HEAD's lines plus the caller's delta), never a line union.

## Classification

Not money, a venue order, the universe or compliance. No §51/§46.3 amendment. No append-only rewrite: the rebase
only re-applies the caller's own appended or inserted lines, and is refused if any HEAD line would move. No
external send. **No new number in a decision path:** the issuer has no threshold, and a reservation has no expiry,
deliberately (see the pre-mortem). Engineering.

## Pre-mortem

Assume this failed in a month. Why?
1. **Sessions keep picking by hand.** A hand-picked number that is reserved by ANOTHER session is refused at
   landing, and the refusal names `tools/addendum_number.py take`. An unreserved hand-picked number lands as today,
   with a printed hint. That keeps backward compatibility with addenda already in flight.
2. **Abandoned reservations leave gaps.** This is accepted, as with PostgreSQL and Oracle sequences, and the reason
   is the citation: a number handed out may already be cited, so it is never handed back. The ledger already
   carries gaps (986, 1196, 1207) and 37 order inversions, and no test requires contiguity (measured below).
   `release` records an abandonment and `status` lists it.
3. **The rebase silently merges something wrong.** It is accepted only when (a) both sides are pure appends at the
   end of file, (b) `git merge-file` reports a clean merge, or (c) its ONLY conflicts are two pure insertions at
   one point (an empty base section in the diff3 output: two dated notes at the end of one block), ordered the way
   an append is, the line's lines then the caller's. In every case the result's lines must equal, as a
   multiset of BYTES, HEAD's lines plus the caller's delta, and `prove_stageable` then runs on the result as
   before. A peer's in-place strike near the caller's note conflicts and is refused, as today.
4. **The dry-run pin refuses the rebased bytes.** The pin is compared by rebasing the PINNED blob onto the same
   head: identical bytes mean the reviewed delta is unchanged.
5. **Two reservations land out of order** (1625 before 1624). This is already tolerated (37 inversions).
   `citation_check.newest` reads the last block, which is the caller's own after the rebase.

## Research, graded

Research leg run 2026-12-04 (research-leg agent). Kung & Robinson's own text could not be extracted (scanned PDFs),
so it is carried second-hand and flagged. The B rows are vendor or project specifications: they state designed
behaviour and measure nothing, so they shape the build and do not decide it.

| Grade | Source | Verbatim | For this build |
|---|---|---|---|
| B | (a spec, not a measurement; the PostgreSQL Global Development Group sells nothing) PostgreSQL docs, Sequence Manipulation Functions, postgresql.org/docs/current/functions-sequence.html | "To avoid blocking concurrent transactions that obtain numbers from the same sequence, the value obtained by nextval is not reclaimed for re-use if the calling transaction later aborts." ... "PostgreSQL sequence objects cannot be used to obtain "gapless" sequences." | Supports issuing the number before the commit, never handing it back, and accepting gaps |
| B | (a spec; Oracle sells the database) Oracle 19c SQL Reference, CREATE SEQUENCE | "When a sequence number is generated, the sequence is incremented, independent of the transaction committing or rolling back." / "NOORDER ... This is the default." | Supports allocation that does not depend on the commit. Order across sessions is not guaranteed, and that is accepted here too |
| B | (a spec, sells nothing) — ARGUES THE OTHER WAY: PostgreSQL docs, CREATE SEQUENCE, Notes | "any numbers allocated but not used within a session will be lost when that session ends, resulting in "holes" in the sequence." | Reservations leak. Answered in pre-mortem item 2 |
| C | (the YugabyteDB account; sells a distributed SQL database) — ARGUES THE OTHER WAY: Pachot, dev.to "No-gap sequence in PostgreSQL and YugabyteDB" | "you must accept that having multiple sessions asking for the next value for one sequence will have to queue to get their number" | Gapless numbering queues writers. Not leaned on (C). This build is gapped, and its queue is a millisecond lock, not the landing |
| B | (a spec; the Git project sells nothing) gitattributes, merge driver "union" | "This tends to leave the added lines in the resulting file in random order and the user should verify the result. Do not use this if you do not understand the implications." | Rules out a line-union rebase. This build uses a plain clean 3-way merge plus a byte multiset proof |
| B | (a spec; the Git project sells nothing) git-merge-file | "A conflict occurs if both <current> and <other> have changes in a common segment of lines." | Two end-of-file appends always conflict in merge-file, hence the explicit both-append fast path |
| A | (SECOND-HAND: Kung & Robinson 1981, via Brewer's CS262a notes) people.eecs.berkeley.edu/~brewer/cs262/Concurrency.html | "Gives rise to starvation. Solve by having starving transaction write-lock the whole DB!" | Optimistic retry starves long transactions. Flagged: Fox's summary disputes that K&R discussed starvation |
| A | (SECOND-HAND: Agrawal, Carey & Livny 1987, via Brewer) — ARGUES THE OTHER WAY: same | "optimistic wins with think times 5 & 10 secs. Blocking still wins for 1 second think time." | Optimistic can win at low contention. Our landing rate (step 10) is not low, and the cited number cannot be retried |

**Scope (from the leg):** the sequence documentation covers a number whose only consumer is the database. Ours is
exported into immutable commit messages before the ledger lands. That strengthens the case against retry and
renumbering, which the OCC literature assumes is invisible outside the transaction.

## Reconciliation

- **Code** (what runs): `prove_stageable` refuses duplicates and `plan` refuses a stale base, so the remedy is a
  hand sync and renumber. **Vault** (what was ruled): W5 already rules that a FAULT id is never picked by hand (the
  door issues it). No ruling covers addendum numbers, and the assistant's 2026-11-16 confirmation records the
  by-hand practice. **Research:** issue before commit and accept gaps, never union-merge.
- **Where they disagree, and why:** the code's "renumber before committing" assumes the number has not left the
  ledger yet. The estate's practice cites it in commit messages and vault cells first. That is an *unbuilt intent*:
  the fault door's issuer was never extended to the ledger's own numbers.
- **Store location:** the reservations live under git's COMMON dir (`amos-addendum-numbers/numbers.jsonl`), as the
  landing turn's lock does, so every worktree shares one store and no `git clean -x` reaches it. They are
  coordination state, not evidence: the ledger is the record of what landed.

## Measured on our stores (derived from data, the stores named)

`git log --since=2026-11-01 -- MILESTONE_LEDGER.md` on this tree, 2026-12-04 ~16:40 UTC: **1104** ledger commits.
The peak hour carried **23** (2026-11-13T19). Days carried 42 to 122. Of the 1559 addendum headings in
`MILESTONE_LEDGER.md` at 890d20ab: **41** missing numbers (3 since 900: 986, 1196, 1207), **37** order inversions
or duplicates in file order, and one in-place renumbered heading (~~315~~ 316). Since 11-01, **13** commits name a
renumbering in their message. The row's own measurement (A13, 2026-12-04): 5 landings lost in one session's day,
with dry runs of 14-21 s and commits of 24-82 s.

## Pre-registration (`scripts/mc_cl1069_addendum_race.py`)

Committed WITH the gate and before any scored run.

- **World (E, chosen a priori, none fitted):** 6 to 15 sessions, 2 hours, ledger landings arriving at 8 to 30 an
  hour (the measured 23 is inside the range). A lag runs from choosing the number to landing (write 30-300 s, dry
  run 14-21 s, commit 24-82 s, from A13's figures). 70 per cent carry a new addendum and 30 per cent a dated note.
  Each lander cites its number in one other record when it chooses it.
- **Arms**, the same drawn arrivals for each: **S** (today: pick the newest+1, and on any landing since the base,
  refuse, then sync, renumber and retry), **R** (reserve only), **B** (in-turn rebase only), **RB** (the build:
  reserve plus rebase). Each arm drives the SHIPPED `addendum_number.take` / `landing_reasons` / `rebase` on
  scratch stores and byte ledgers.
- **Seeds:** fixed 1069 and 20261204, 300 worlds each, then ONE fresh OS-drawn seed, printed.
- **RED criteria (the plants must fire):** S loses landings > 0 AND leaves stale citations > 0. R loses landings > 0
  (dated notes and moved lines). B leaves stale citations > 0 or duplicate refusals > 0.
- **GREEN criteria (RB):** lost landings = 0; stale citations = 0; duplicate numbers landed = 0; every landed
  ledger equals the line's ledger plus exactly the lander's block (byte check) on every landing.
- **Stated limit, reported, no criterion:** RB's gaps from abandoned reservations (at a drawn abandonment rate of
  0-5 per cent).
- **Bound (E, chosen a priori):** a lander refused 20 times gives up, counted as `gave_up`, so every world ends.
- **Unscored smoke, declared:** a 2-world run on seed 7 was used to make the script work. It found two world
  defects and one design defect, each fixed BEFORE this pre-registration: (i) identical synthetic note text read
  as a correction carried twice (CL-144), so notes now carry distinct text; (ii) no retry bound, now the 20-try
  bound; (iii) two notes at one point conflicted in `git merge-file`, now case (c) of pre-mortem item 3. Seed 7
  is not a scored seed.
- **Declared: one run VOIDED, unread.** A run on seeds 1069 and 20261204 began at about 17:14Z, against a
  pre-registration pinned only by sha256 in the fix_loop builder log, because F21's ALONE claim could not be held.
  Two things voided it. ask_readiness dates a pre-registration by its commit. And the commit route then refused
  two defects whose fixes changed the pinned bytes: the gate's artifact write did not go through
  `gate_report.write_record`, and the grade cells did not use the plain A/B/C form. It was stopped before any
  output was read and its folder was deleted. The scored run is the first one after the commit that lands this
  pre-registration.
- **Verdict rule:** GREEN only if every RED criterion fires AND every GREEN criterion holds, on the fixed seeds and
  on the fresh seed. Any failure is recorded as it falls. No criterion, world or weight is changed after a scored
  run.

**Simulation leg:** scripts/mc_cl1069_addendum_race.py

**Agreement:** the store measurement and the graded research agree that the number must be fixed when it is first
used (the sequence documentation) and that our landing rate is not the low-contention regime where optimistic
retry wins (Agrawal et al., second-hand). They disagree on order: the research accepts out-of-order allocation,
and the ledger's readers take the newest as the last block. Answered: after the rebase, the caller's block is
always last at its own landing. The simulation's verdict goes in a Results section once it has run.

*Dated line, 2026-12-04 ~21:50Z (A5):* CL-1069 moved from F21-GOVERNANCE-TOOLING to **F192-LEDGER-NUL-BYTE** (Hussain
"yes", board commit 21a7feae, batch B-2026-12-04f). The cluster named in this note's header is F21 as it stood when
the note was written; the build, the addendum, the fold and the close are F192's.

## Results (against the pre-registration 2f50427f)

The scored run is the one the pre-registration names: the first run after commit 2f50427f, started at
2026-12-04T17:19:30Z on 2f50427f, fixed seeds then one fresh seed, 300 worlds each, ended at 21:45:33Z, both
exiting 0. The outputs are kept whole: `research/cl1069/mc_fixed.out`, `mc_fixed.json`, `mc_fresh.out` and
`mc_fresh.json`.

**Declared, one duplicate run, stopped unread.** At 18:25Z, after a context clear, I read the empty `mc_fixed.out`
as a dead run and started a second chain with the same arguments. At 18:50Z I found the 17:19Z process still alive
(it prints only at the end) and stopped the duplicate. Its redirect had truncated `mc_fixed.out`, which then held 0
bytes because the scored run had written none. The duplicate wrote no artifact and no output was read. The scored
run's own outputs were written after that, at 20:58Z and 21:45Z.

| Seed | Arm | Landed | Lost | Stale citations | Gave up | Gaps |
|---|---|---|---|---|---|---|
| 1069 | S (today) | 10424 | 50327 | 4192 | 794 | |
| 1069 | R (reserve only) | 10424 | 50327 |  | 794 | 212 |
| 1069 | B (rebase only) | 11139 | 16060 | 4105 | 79 | |
| 1069 | **RB (the build)** | **11218** | **0** | **0** | **0** | 212 |
| 20261204 | S | 10155 | 44565 | 3999 | 684 | |
| 20261204 | R | 10155 | 44565 |  | 684 | 192 |
| 20261204 | B | 10744 | 14469 | 3913 | 95 | |
| 20261204 | **RB** | **10839** | **0** | **0** | **0** | 192 |
| 1147018773 (fresh) | S | 10225 | 42385 | 4024 | 559 | |
| 1147018773 | R | 10225 | 42385 |  | 559 | 183 |
| 1147018773 | B | 10744 | 12221 | 3920 | 40 | |
| 1147018773 | **RB** | **10784** | **0** | **0** | **0** | 183 |

("Lost" counts refused landing attempts. A lander retries up to the bound of 20, so lost exceeds landed. A cell the
gate did not report is left blank and is not a zero. RB's zeros come from the gate's own checks: lost = 0 and
stale = 0 are checked, and gave-up = 0 follows from lost = 0, because a lander gives up only after 20 refusals.)

**Verdict: GREEN, on both fixed seeds and on the fresh seed.** Every RED criterion fired: S lost landings and left
stale citations, R lost landings, and B left stale citations. Every GREEN criterion held for RB: 0 lost, 0 stale
citations, 0 duplicate numbers landed, 0 byte-check failures.

**Findings read off the table, no criterion changed:**
- **Reserve alone (R) saves no landing.** Its landed and lost counts equal S's on every seed. Its stale citations
  are not reported (the gate's R criterion is about losses only); by construction its number is fixed when issued. But the stale-base refusal still costs every landing it cost before. That is G2 of the Differential,
  confirmed. A reservation without the rebase would not have saved A13's day.
- **Rebase alone (B) cuts lost landings by about 70 per cent but leaves the citations stale** (3913-4105 per seed):
  G1 confirmed. Only the two together reach zero.
- **The stated limit, gaps:** RB leaves 183-212 numbers unused per 300 worlds, all from drawn abandonments. They are
  listed by `status` and never reissued, as pre-mortem item 2 accepts.

**Scenario check:** the research covered abandonment (holes), out-of-order allocation and union-merge disorder. Holes
are measured above. Order: RB lands a later-issued number before an earlier one whenever the earlier lands later,
which the ledger already tolerates (37 inversions), and its own block is last at its own landing. Union disorder
cannot arise because no union merge is used (`_merge_file` never passes `--union`). One scenario the simulation does
not cover is a peer's in-place edit next to a dated note. That is refused, and is pinned by
`tests/test_cl1069_addendum_number.py::test_an_overlap_with_the_peers_change_is_refused_and_nothing_lands`.

**Simulation leg (planted run):** tests/test_cl1069_addendum_number.py

## Build (F192 / CL-1069)

- `tools/safe_commit.py`: `ledger_rebase` re-applies the caller's ledger change onto the line's head INSIDE the
  landing turn. Its base is `--base` or the claim's head for a `--blob`, and the tree's HEAD for a linked
  worktree's own file. A refusal from `addendum_number.rebase` is the landing's refusal. The dry-run pin binds the
  caller's OWN bytes, which is pre-mortem item 4's comparison: re-applying the same bytes onto the same head is
  deterministic. `ledger_reasons` adds the issuer's refusal and prints its hint. `_ledger_forward` replaces a
  linked tree's ledger with the landed bytes only when that copy is byte for byte the caller's change.
- `adaptive_apex/governance/safe_commit.py` `plan(bases=)`: a per-path base. A path rebuilt on the line's own head
  is not stale, and `worktree_landing_reasons` skips it.
- `tools/addendum_number.py`: the door for `take`, `release` and `status`. The clock is read at the door and
  threaded into the issuer (S8).
- **What the mechanism does that the check does not require (R3):** the number is fixed before it is first cited,
  and a dated note survives a moving line as well. The pin still binds the reviewed delta across the rebase, and a
  linked tree is brought forward without a manual sync.
- **Plants:** 11 route tests in `tests/test_cl1069_addendum_number.py`, run through `tools/safe_commit.py`'s own
  `main` in throwaway repositories. Run against HEAD 73484955's `tools/safe_commit.py` (a scratch overlay), 7 are
  RED (the peer landing after the build, the peer landing between the dry run and the commit, the overlap reason,
  the held number, the unissued-number hint, the worktree plan, the tree copy brought forward). Their twins are
  green there.
