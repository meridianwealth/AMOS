# R-CL767 — a terminal parked on a background job is counted as a second session under its name

Session A10, worktree wt-A10, 2026-11-18. F119-S28-RELEASE-FLOW, row CL-767 (K00:design).
Taken FIRST at amos-assistant's order: the defect refused every commit by amos-assistant
(the crash-repair ledger note, two door rows, and batch 5 waited behind it).

## 1. Route (R4)

The claim, with its file and quote: `adaptive_apex/governance/session_identity.py` `reading()`
refuses the acting session when `namesakes()` returns any other live entry under its name:
*"REFUSED under ... as amended by ledger addendum 1147 (CL-656): 1 other live session(s) also run
as 'amos-assistant' (pid 25584)"*. That is the live reading for the bg session 45420, taken
2026-11-18 about 17:25Z.

- Step 1 (our cached data): `~/.claude/sessions/*.json`, read in section 5. Pid 25584 is
  `kind` "interactive", `parkedJobId` "a8cd58dd", and has no transcript of its own.
- Step 2 (its own docstring): *"Two windows running under one name were equally invisible"*.
  The refusal exists for WINDOWS DOING WORK.
- Step 4 (who consumes it): `session_binding.actor_refusal`, with `refuse_namesakes=True`
  (session_binding.py:252). That is the commit, claim and close routes.
- Step 6 (the ledger): addendum 1147 rules the refusal for "two windows under one name".

The defect claim survives. The reading counts a viewer as a window doing work.

## 2. Check what exists (S3, S4)

- `tools/capability_inventory.py --check parked` returns no reader of the registry's parking.
- A grep for `parkedJobId` across `adaptive_apex/`, `scripts/` and `tools/` finds no reader.
- `read_registry` read neither `kind`, `jobId` nor `parkedJobId`.
- Callers of `namesakes`: `session_identity.reading`, `tools/hooks/session_start.py:156` (it
  prints), and `scripts/mc_cl643_session_identity.py` (through `reading`).

## 3. Differential (step 4)

Three candidate gaps, and what separates them:

- **G-a. Parking is unread.** The registry records the viewer as parked, and the reading never
  looks at that field.
- **G-b. Liveness is wrong.** Pid 25584 is a dead process on a reused pid.
  Separated by measurement: `is_alive` matches its `procStart` (134394906551460686), and
  `tasklist` shows the process present. It is alive. G-b is rejected.
- **G-c. The terminal does work.** A display terminal that also runs tool calls would be a real
  second writer. Separated by the store: session 0855f23c has NO transcript under
  `~/.claude/projects/`. Its registry file's `updatedAt` stopped at 15:51:16Z, twenty seconds
  after it started. It has never taken a turn. G-c is rejected for this instance; the build
  must still not trust parking blindly (twin 3 below).

G-a stands.

## 4. Gap (R3)

**What is missing:** the identity reading has no notion of a VIEWER. Claude Code leaves an
interactive terminal registered, under the session's name, while that terminal only displays a
background job.

**What the system does today in its absence:** it refuses the one session that does work. Two
recorded instances:

- 2026-11-17: the register row, 11548 parked on 3d7fb0eb, the live job.
- 2026-11-18: 25584 parked on a8cd58dd, while the live job was 4d40a3f0.

The operator's workaround is to close the terminal and run `claude attach`.

## 5. Measured on our stores

Measured with `~/.claude/sessions/25584.json` and `45420.json` (fields other than
the messaging socket), at 2026-11-18 about 17:20Z:

| pid | kind | name (source) | jobId | parkedJobId | startedAt (Z) | updatedAt (Z) |
|---|---|---|---|---|---|---|
| 25584 | interactive | amos-assistant (user) | — | a8cd58dd | 15:50:56 | 15:51:16 |
| 45420 | bg | amos-assistant (user; formerly rename-amos-assistant) | 4d40a3f0 | — | 15:51:27 | 17:35:57 |

`claude agents --json` lists only 4d40a3f0, and `~/.claude/jobs/` holds only 4d40a3f0. **The
parked id names a job that no longer exists:** the job was respawned 31 s after the terminal
parked (the 15:46Z crash; restarts change the address).

**This breaks the obvious fix**, which would ignore an entry whose parkedJobId equals the actor's
jobId. That holds on the 2026-11-17 shape and misses today's.

## 6. Classification (step 6)

The change touches no money, venue order, universe, compliance, §51 or §46.3 amendment, append-only
rewrite, external send, or new number. It NARROWS a ruled refusal (addendum 1147) by READING what
"another live session runs under the name" means: a viewer that runs nothing is read as not a
session running. **This is a reading of ruled words, so it goes to amos-assistant as a
provisional, with this break-test (addendum 718), not as a ruling.**

## 7. Pre-mortem (step 7)

"A month from now the fix has failed. Why?"

- **(i)** A parked terminal was used for work while the bg session also worked, and both
  committed. Answer: the exemption covers the OTHER entry only. The parked terminal acting
  counts every namesake and is refused (twin 3). Two parked terminals refuse each other (twin 4).
- **(ii)** Claude Code stops writing `parkedJobId`, or renames it. The reading then falls back
  to today's behaviour: refuse, never allow. That fails safe.
- **(iii)** A bg entry carries a stale `parkedJobId`. Only a non-bg entry is read as a viewer
  (twin 5).
- **(iv)** A detached terminal keeps `parkedJobId`. This is unmeasured, and it is not reachable
  as a silent collision: that terminal acting is refused under (i).

## 8. Research (step 8)

| # | Source | Grade | Finding, quoted |
|---|---|---|---|
| 1 | code.claude.com/docs/en/agent-view.md, changelog row v2.1.260 | A (official docs; the vendor sells the product, and the row is a fix note) | when you background a session, "that terminal could stay listed as a second interactive session under the conversation's name" (fixed in that release) |
| 2 | same page, v2.1.221 row | A | `/status` shows "background job · attached" or "background job · unattended" in a background session, and "interactive" in any other |
| 3 | same page | A | "Background sessions don't need any terminal open to keep working." |
| 4 | the docs, searched for `~/.claude/sessions/<pid>.json`, `parkedJobId`, `jobId` | — | **silent**: the registry is undocumented (28.G already records this) |
| 5 | a claudeissues.com item, July 2026, on attach crash-loops | C | not fetched, not leaned on |

**Against:** source 1 says the vendor FIXED the second-listing in v2.1.260. We run 2.1.327
(both registry files carry `version` 2.1.327) and the second listing is present. Either the fix
does not cover the respawn path, or it covers a different listing (agent view, not the pid
registry). The build therefore cannot rely on the vendor's fix, and it reads the field directly.

## 9. Reconciliation (step 9)

- **Code** (what runs): the namesake count includes every live declared entry.
- **Vault** (what was ruled): addendum 1147 refuses "two windows under one name".
- **Research:** a viewer terminal is a known vendor artefact that the vendor says is fixed and
  that we measure present.

Why they disagree: an unbuilt intent. 1147's subject is windows doing work, and the code had no
way to tell a viewer apart. The vendor's fix claim is overturned for our path, by our own
measurement.

## 10. Simulation leg (step 13)

No figure or threshold moves. The policy change is exhaustively enumerable over the four entry
kinds that matter: actor bg or interactive, crossed with the other entry parked or unparked,
interactive or bg. Each cell is a plant or a twin in `tests/test_cl767_parked_viewer.py`; this
note's cases are §5's two measured shapes plus the five break cells:

- two working windows: refused;
- bg beside a working window: refused;
- the viewer acting: refused;
- two viewers: refused;
- a bg entry carrying a parked id: refused.

There is no sampling to Monte Carlo.

## 11. Build (step 17)

`Entry` gains `kind`, `job_id`, `parked_job_id` and `parked`. `read_registry` reads them.
`namesakes` takes `parked=`. `reading` leaves parked viewers out of the count for an actor that
is not parked, and NAMES them as a detection.

**What the mechanism does that the check does not require (R3):**

- it names the viewer, with its pid and its parked job, on every reading, so the operator still
  sees it;
- it keeps the refusal live for the terminal itself and for two viewers;
- it reads parking by the field's presence, so a respawned job (today's shape) is covered and not
  only the row's shape.

## 12. Proof

- The plants were RED on HEAD (`test_plant_end_to_end_...` refuses with the live message) and
  are GREEN on the build.
- `tests/test_cl767_parked_viewer.py`: 9.
- With `tests/test_session_identity.py` and `tests/test_session_start_hook.py`: 66 collected,
  66 passed.
- The live registry, read through the build: 45420 DETECTED (the viewer named), 25584 REFUSED.

**Agreement:** the code, the vault and the research agree on what the refusal is for (windows
doing work). They disagree on one fact: the vendor says the viewer listing is fixed, and our
store shows it is not. The build rests on our measurement.
