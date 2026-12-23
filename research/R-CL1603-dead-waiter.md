# R-CL1603 — a stopped WAITER holds the claim queue behind it (F247, session A14, 2026-12-23)

Row: CL-1603 (vault `05-build/open-items.md`, logged by A12 through the door 2026-12-23 at amos-assistant's ask),
joined F247-CLAIM-RULING-CHECK-NEW-CLUSTER by mechanism (the FIFO queue of CL-930 / CL-1466 and the liveness
reader of CL-1521). Owner eng, needs ruling no. Close F247-20261222T205410Z-615 cancelled under the join rule
(amos-assistant, 2026-12-23).

## Route (R4)

**Claim, with its file and quote.** `adaptive_apex/governance/fold_claims.py`, `decide`: every earlier waiter
whose `want` overlaps is appended to `reserved` after only the seq, overlap and `_reaches` tests — no reading of
whether its session runs; `fold`, release branch: *"An empty list is a waiter whose way is clear
(`tools/fold_claim.py status` says to re-claim); it keeps its place."* `adaptive_apex/governance/build_progress.py`
`dead_holders` is called by `scripts/fix_loop.py` with `st.active.values()` only.

1. Own cached data (the live claims ledger, read-only, `research/data/R-CL1603/measure_dead_waits.py`,
   output `measure_2026-12-23.txt`): 609 wait episodes; 27 with both ends timed (CL-1521's `at`, since
   2026-12-22 ~21Z); 15 of those had a later waiter queued behind them. A13/F345 waited 13:32:26Z -> 17:06:50Z
   (3.6 h) with 4 claims behind it. **The heartbeat cannot tell this waiter from live ones:** A12/F35 (3.4 h)
   and A3/F268 (4.0 h) were equally quiet (no tool call of their window in any whole hour of the episode) and
   were alive, idle on a wait. A13's own job timeline (`~/.claude/jobs/f2e52687/timeline.jsonl`) has nothing
   between 13:57:06Z and 17:06:44Z, and its registry entry now (pid 74328) started 17:06:21Z under the SAME
   session id f2e52687: the process stopped and was resumed. A7's release at 14:13:41Z told A13; a live A13
   would have re-claimed. Step 1 answers: the defect is real and is the queue's reading of a STOPPED process,
   not of silence.
2. Docstrings: `fold` says the waiter "keeps its place" — deliberate for a LIVE waiter (it will re-claim when
   told, CL-926 part 4). `dead_holders` says "Every HELD claim" — a scope, not a decision against waiters.
   `claim_liveness` (CL-1521) says a stale-claim rule acting on SILENCE needs a bound and is a ruling.
3. Provenance and scope: CL-930's FIFO queue (Gray & Reuter 1993 ch. 7-8) and CL-1466's (PostgreSQL lmgr) both
   assume the waiters are live processes; in both sources a waiter that dies leaves the queue. The scope was
   never "a waiter whose process has gone".
4. Consumers: every claimant (`decide`), `status`, `dead-holders`, amos-assistant (who declines to release a
   wait by hand in another session's name).
5-6. The store (step 1) and the ledger (addendum 1875, CL-1521's LEFTOVER "a release on SILENCE needs a ruled
   bound") agree. The defect claim survives, narrowed to a stopped PROCESS.

## Check what exists (S3)

`capability_inventory.py --check`: "dead waiter" (none), "pid_alive" (`governance/build_progress.py`), "session
registry" (`build_progress`, `session_identity`, `stall_reader`), "notify_release" (`session_state`),
"abandoned" (unrelated). Read: `session_identity.read_registry` and `is_alive` (F134 / CL-643: the entry's process
is running AND has the entry's `procStart`, so a reused pid is not the session; a file with bytes after its
object is read for the object), `build_progress.registry_names` / `pid_alive` (by name, tasklist; a reused pid
reads LIVE), `session_state.waiters_on` / `post_notice` (the release notice), `clear_rule.observed_context`
(the `context` on a claim row IS the registry `sessionId` of the calling window). Built on these; nothing new
reads the registry or the process table.

## Differential

- **D1 a stopped waiter reads like a live one** (the row): the queue and the reports never ask the OS. Evidence
  for: A13's case (step 1): process gone for ~3 h, its wait reserved for 4 claimants.
- **D2 a live but IDLE waiter that is never woken.** The waiters behind A13 (A6, A3, A12) were alive and idle:
  nothing told them anything, because nothing happened to the key they queued behind. Evidence: their windows
  were quiet for 2.8-3.4 h (job timelines) and they acted within minutes of 17:05Z, when A13 came back and
  claimed. D2 is a CONSEQUENCE of D1 here, but it means a fix that only stops the reservation, without telling
  the claims behind, leaves them idle anyway.
- **D3 silence in general** (CL-1521's LEFTOVER): a waiter that runs but never re-claims. Separating evidence:
  A12 and A3 were as silent as A13 and were live; silence would have dropped them wrongly. Not built: it needs a
  bound, a NEW NUMBER (FIX_DRILL step 6), and the row itself says the OS's word needs none.
- Taken: D1 with D2's notice. D3 stays a LEFTOVER of CL-1521.

## Gap (R3)

Missing: a reading of a waiter's process, and an act on it. Today a waiter whose session has stopped keeps its
place and reserves the units it wants against every later claimant, new or extending, until that session comes
back and re-claims or someone releases it in its name by hand; `dead-holders` never lists it; `status` shows it
SILENT; and the claims queued behind it are never told when it goes.

**What the mechanism does that the check does not require:** it tells every claim queued behind a dropped wait
to claim again (the check needs only the reservation gone); it acts at the moment a stopped waiter would start to
block (a release that tells it, as well as any claim); it gives an outside caller the same act (`drop-gone`); and
it writes who dropped what, on which reading, on the row.

## Classification

Not money, a venue order, the universe, compliance, a §51/§46.3 amendment or an external send. Append-only: the
drop is a new `release` row; nothing is rewritten. **No new number in a decision path:** STOPPED is the
operating system's word through the existing reader (`session_identity.is_alive`, creation time checked), never
a duration. Acting in another session's name: the drop row records `dropped.by` (the claimant, releaser or
caller), so it is never written as the waiter's own act. The asymmetry (waiters dropped, holders reported) is a
design choice inside the row's own scope ("A waiter whose process is GONE"), not a new policy on holders.

## Pre-mortem

"In a month this failed because...":
(a) **a live waiter was dropped.** Routes: the registry misread (a torn file) — guarded: any unreadable file
makes the reading incomplete and nothing is dropped; a session claiming under a name the registry does not carry
— guarded twice: its WINDOW must also be absent; measured live 2026-12-23: every claims name since 12-16 is a
live registry name, 152 of 156 wait rows carry a window; an access-denied OpenProcess reads as not running —
same-user processes only, in this estate. Cost if it happens: the waiter loses its PLACE only (it holds
nothing), and re-claims at the back. No unit is ever granted to two holders by this: `decide` is unchanged.
(b) **a resumed session found its wait gone.** That is the point (A13 resumed and claimed at once, as a ZooKeeper
client re-creates its znode after session expiry); its build resumes from its own note, which re-claims.
(c) **nobody claims or releases, so nothing drops.** Then every live session is waiting on something; the
`drop-gone` verb is the outside act, and `dead-holders` now lists the waiter. Reported in the simulation.
(d) **the extra row keys broke a reader.** The drop is a `release` row (every fold reads it as before);
`dropped`, `told`, `told_error` are extra keys, as `told` already is on releases.
(e) **a dead HOLDER still blocks.** Yes: out of scope by design (it may have worktree edits). `dead-holders`
reports it, as since CL-615.

## Research (graded; full text, read in full this session unless stated)

| Grade | Source | What it says | Scope |
|---|---|---|---|
| A | Hunt, Konar, Junqueira & Reed 2010, "ZooKeeper: Wait-free coordination for Internet-scale systems", USENIX ATC, §2.1, §2.4, §4.4 (full text, usenix.org/legacy/event/atc10/tech/full_papers/Hunt.pdf, sha256 743d56888f7b698c) | The lock queue is ephemeral sequential znodes: "processes that crash will automatically cleanup any lock requests or release any locks that they may have" (§2.4); the client behind "waits for deletion of the znode that either has the lock or will receive the lock before this client's znode", woken "when a lock is released or a lock request is abandoned", and must then re-check (§2.4). Death is session expiry on a TIMEOUT (§2.1, §4.4) | a coordination service with session heartbeats; clients that hold and wait alike |
| B (self-published; sells a book, DDIA) | Kleppmann 2016, "How to do distributed locking" (blog, full text, martin.kleppmann.com, sha256 8cf7f237e65cdbba) — **argues the other way** | "timeouts are just a guess that something is wrong"; a lease expiring under a paused HOLDER is unsafe without fencing; but "Only liveness properties depend on timeouts or some other failure detector" in a sound design | locks for correctness; pausable holders |
| A | Burrows 2006, Chubby, OSDI §2.8 (full text read 2026-12-22 for R-CL1521, cited there) | liveness is the session's; locks remain valid while the session does | as R-CL1521 |
| NOT USED | Chandra & Toueg 1996 (JACM), Aguilera, Chen & Toueg 2000 (crash-recovery failure detection) | full text not reached this session; not leaned on | |

Hunt et al. graded A: peer-reviewed (USENIX ATC) and replicated in practice (the recipe is ZooKeeper's and
Curator's lock; not replicated in this run). **Decide on A:** a crashed process's lock REQUEST leaves the queue,
and the one behind it is woken to re-check. **Let B shape:** a timeout is a guess, so the act keys on the OS's
own process table, not on silence; and Kleppmann's hazard is a falsely expired HOLDER, which is why holders are
left alone here — a dropped waiter holds nothing a paused process could misuse. The commit-time check
(`fold_claims.check_commit`, a commit by a session without a claim is refused) plays the part of his fencing
token: a waiter dropped wrongly cannot commit until it claims again.

## Reconciliation

Code (what runs): a waiter is kept until its own session acts; liveness is read only for holders, only by
`dead-holders`, by name and tasklist. Vault (what was ruled): CL-930 and CL-1466 built a FIFO queue (built as
ruled), CL-926 part 4 tells waiters on a release, CL-1521 left release-on-silence for a ruled bound; nothing
ruled that a dead waiter keeps its place. Research: a dead requester's place is removed and the next one woken.
**Where they disagree, why:** the code's "it keeps its place" is right for a live waiter and silently assumed
every waiter live — an assumption the queue's own sources never made (an unbuilt intent of CL-930/CL-1466, not an
overturned one). ZooKeeper also frees a dead HOLDER; this estate does not, because a holder's worktree may hold
uncommitted edits (CL-615 reports and never releases) — a deliberate difference, stated.

## Measured on this tree

Live root stores, read-only, 2026-12-23 ~18:00Z (`research/data/R-CL1603/measure_dead_waits.py` ->
`measure_2026-12-23.txt`; `live_read_2026-12-23.txt` through the built code): the A13 episode above; the registry
read whole (18 entries, 17 running); 5 held and 6 waiting on the board, 0 waiters read as gone (every waiting
session runs). Derived from data: the claims ledger, the heartbeat, the job timelines and the registry, named.

## Pre-registration (fixed before `scripts/mc_cl1603_dead_waiter.py` is written; committed alone before any run)

Worlds (all a priori, chosen to make dead waiters common enough to measure, not to match the estate's rate):
6 sessions, 4 files, 300 ticks. Each tick, a live session with no task starts one with probability 0.3 (1-2
files, uniform), claims through `fold_claims.claim` on a temporary ledger, holds 1-5 ticks, releases through
`fold_claims.release`. A waiting session re-claims ONLY when it has a pending notice (`session_state.pending`) —
the estate's own wake rule, not polling. Each live session dies with probability 0.02 per tick and is resumed
after 20-60 ticks under the SAME window id; on resume it re-claims its task if it had one. A dead holder keeps
its hold (both arms). Arms: SHIPPED passes the world's exact registry reading (`gone`), PLANT passes none (HEAD).
Seeds fixed 1603, 1604; 200 worlds per seed; `--seed` for a fresh one.

Gated:
- **G1 safety** (both arms): never two active holders on one unit; never an active alone claim beside another (0).
- **G2 no false drop** (SHIPPED): no drop row names a session alive at that tick (0).
- **G3 materiality:** the mean over worlds of LIVE-WAITER-TICKS-BEHIND-A-DEAD-WAITER (a tick on which a live
  session waits and some key in its recorded holders is a waiter whose session is dead) is lower SHIPPED than
  PLANT by more than 2 standard errors of the paired per-world difference, on every fixed seed.
- **G4 the plant bites:** PLANT's mean of that count is above 0 on every fixed seed.
Reported, not gated: drops, notices, mean wait, and "stranded" ticks (a live session waits, no live session
holds or will act, so no event can drop the dead waiter: what `drop-gone` is for).

## Simulation

**Simulation leg:** scripts/mc_cl1603_dead_waiter.py

Written after the pre-registration above was committed; its results land in a section of their own, against
that commit, whichever way they go.

**Agreement:** the code, the vault and the research agree that a waiter whose process has stopped should leave
the queue and the claim behind it be told (ZooKeeper's recipe; the queue's own sources; the row); they disagree
on holders, where this estate keeps a dead holder's units (CL-615) and ZooKeeper frees them, for the worktree
reason stated; and the store disagrees with any silence rule, since live waiters were as silent as the dead one.

## Results, against the pre-registration committed with the gate at 5a407789 (one run, both fixed seeds)

Output `research/data/R-CL1603/gate_2026-12-23.txt`, exit 1. **Verdict as registered: FAIL, on G2 alone.**

| Clause | Seed 1603 | Seed 1604 | As registered |
|---|---|---|---|
| G1 safety (both arms) | 0 unsafe | 0 unsafe | PASS |
| G2 no false drop (SHIPPED, read at the END of the tick) | 4 of 2,172 drops | 3 of 2,160 drops | **FAIL** |
| G3 live-waiter-ticks behind a dead waiter, mean SHIPPED vs PLANT | 44.8 vs 504.9; paired diff 460.1, se 8.0 | 47.0 vs 529.1; paired diff 482.1, se 8.0 | PASS (57x, 60x 2 se) |
| G4 the plant bites (PLANT mean above 0) | 504.9 | 529.1 | PASS |

Reported: stranded ticks 19,193 / 19,433 SHIPPED vs 33,273 / 33,733 PLANT; mean live wait ticks 115,209 /
115,455 vs 157,809 / 159,266 (totals over 200 worlds); notices 17,227 / 16,844 vs 13,533 / 13,300.

**What the seven G2 counts are (diagnosed, not re-gated).** `research/data/R-CL1603/diag_g2.py` re-ran seed 1603's
200 SHIPPED worlds and read each drop AT THE MOMENT IT WAS WRITTEN: 2,172 drops, **0** naming a session the
reading showed running (`diag_g2_2026-12-23.txt`); the gate's G2 reads liveness at the END of the tick, and the
4 it counts are sessions that were stopped when dropped and resumed later in the same tick. That is the
restart race of pre-mortem (b), the A13 case to the second (a claim at 17:06:00Z would have dropped a wait that
the process resumed at 17:06:21Z to find gone), and it costs the waiter its place only: G1 is 0 in both arms, so
no unit was ever granted twice. No point-in-time reading can close that race; the pre-registration's G2 words
("alive at that tick") counted it, which is the mis-specification, stated here and not amended (no second run).

**Decision (FIX_DRILL step 14).** Adopted, with the G2 failure carried in the addendum as registered: the clause
that failed measures a race whose only cost is the waiter's queue place, which the resumed session regains by
re-claiming, while G3 cuts the time live claims spend queued behind stopped ones by about 91% on both seeds
(derived from the gate's own output above). Stranded ticks remain (about 58% of PLANT's): those are queues
where no live session claims or releases, which only an outside caller can clear (`drop-gone`); reported, not
built further here.
