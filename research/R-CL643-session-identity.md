# R-CL643 — who is acting: a declared name read against the session that runs the act (F119, CL-643)

Session A1, 2026-11-11. Cluster F119-S28-RELEASE-FLOW#4, handed by amos-assistant on Hussain's pasted brief.

## Route (R4)

THE CLAIM, with its file and quote. `adaptive_apex/governance/shell_law.py` `declared_session`, step 2 (as at
8dc7cfa0): *"if isinstance(d, dict) and d.get("sessionId") == sid and d.get("name"): return str(d["name"]),
"session_registry""* — it returns the registry's name whatever the registry records about where the name came
from. The fault row (vault `05-build/open-items.md`, CL-643): *"on 2026-11-11 a fresh session's generated name was
adaptive-apex-oneclick-prod-21 and the hook bound it to F118 while prod-9e was the real prod-21"*.

Steps run: (1) our data — the registry under `~/.claude/sessions/` read on 2026-11-11 (13 entries; every live one
carries `nameSource`, "user" for the eleven named sessions, "derived" for the dead `claude -p` session
adaptive-apex-oneclick-prod-1b); (2) the docstring of `declared_session` itself says the registry is a fallback,
*"UNDOCUMENTED: measured on this machine on 2026-10-28 (`nameSource` "derived" for the engineering sessions, which
are never started with a name)"* — so the function's author SAW the derived source and took the name anyway;
(3) provenance and scope: R-F121-4 (addendum 940) made the registry a fallback for the shell record's attribution,
before addendum 1004 made explicit names the rule; (4) consumers: `tools/hooks/session_start.py` (`binding`,
`progress_lines`), `pre_tool_use.py`, `pre_compact.py`, `session_end.py`, `close_rearm.py`; (6) the ledger:
addendum 1004 (*"let's do A1,A2,A3.. so on"*) is the ruled rule, and nothing enforces it — the row's own words.
Step 2 answered: the defect claim SURVIVES; the docstring explains the source, never the value (clause (c)).

## Differential

1. **The hook reads the wrong source** (a generated name is taken as declared). Separates by: a registry entry with
   `nameSource` "derived" returns its name from `declared_session` at HEAD — reproduced by
   `test_plant_a_generated_registry_name_is_not_a_declared_name` against the old body.
2. **The routes cannot tell who acts** (they read only the `--session` the model typed). Separates by: a session
   whose generated name is a board name, typing that name, passes `session_binding.check` when the name's hand
   records this tree — the board has no way to know two processes are behind one name.
3. Alternative considered and rejected as the gap: **the board should key on Claude Code's session id**. Rejected
   by the record: addendum 1004 rules a cleared session restarts under the SAME name with a NEW session id and
   keeps its hands, so the id is not the durable identity; the name is.

Both 1 and 2 are the gap; 1 alone would leave the route open to a session that copies a printed name.

## Gap (R3)

MISSING: a reading of *which Claude Code session runs an act* and *whether its name was declared*. WHAT THE SYSTEM
DOES TODAY IN ITS ABSENCE: it takes whatever name the registry or the model supplies, so a fresh unnamed session can
inherit another's hands at start and land under them, and two windows under one name are invisible.

What the mechanism does that the check does not require: it OBSERVES the acting session by process ancestry on
every route act, guards pid reuse by creation time, detects (does not refuse) another-name declarations and live
namesakes for 28.F(iii), and records what it saw on every commit as a `Session-Observed` trailer beside
`Commit-Session`, so the history carries both the declaration and the observation.

## Classification

Not money, venue, universe, compliance, an append-only rewrite or an external send. It adds ONE refusal to the
commit and claim routes: an act whose observed session carries a generated name. That is read as 28.F(ii)'s
existing *"by a session with no hand"* under 28.F(i)'s *"a session's identity is its declared name"* — a generated
name is not declared, so it holds no hand — and as enforcement of addendum 1004. **R-CL643-1, self-resolved,
PROVISIONAL**, routed to amos-assistant. The two acts 28.F(iii) classes *"DETECTED, not prevented"* (another
name declared; two live sessions under one name) stay detections: promoting them to refusals would amend
28.F(iii), which is Hussain's, and is raised with a recommendation, not built.

## Pre-mortem

Assume this failed in a month. Why?
- **Claude Code changes the registry** (undocumented): drops `nameSource` → every entry reads "source unrecorded",
  treated as declared (the older shape, kept so the existing test of that shape stands) and NAMED; renames it to
  another word → reads GENERATED and refuses named sessions loudly, not silently.
- **Ancestry breaks** (a tool runs commands through a broker process outside the session's tree): every act reads
  UNOBSERVED and is allowed — fail-open, named in the reading; the refusal then never fires.
- **A session pauses between the read and the act** (Kleppmann's objection, below): the reading is a snapshot; the
  refusal is per act and a lapse costs one act's check, which the trailer records.
- **Hussain types a route command from a plain terminal**: unobserved, allowed by design.
- **A peer copies another's name from its own tree**: detected, printed, trailered; not refused (28.F(iii)).

## Research, graded

| Grade | # | Source | What it says, as used |
|---|---|---|---|
| B | S1 | Claude Code CLI reference, code.claude.com/docs/en/cli-reference, read 2026-11-11 (grade B — the vendor documenting its own product (sells Claude Code)) | `--name, -n`: *"Set a display name for the session ... You can resume a named session with claude --resume <name>. /rename changes the name mid-session"*; `--fork-session`: *"When resuming, create a new session ID instead of reusing the original"*. Says nothing of generated names or the registry: both are undocumented, measured here |
| B | S2 | Claude Code hooks reference, read 2026-11-11 (grade B (same interest)) | common input carries `session_id`; the page as read does not document a session-name field, so `session_title` (documented 2026-10-28 per R-F121-4) is not relied on alone |
| A | S3 | Saltzer, *Naming and Binding of Objects*, in Operating Systems: An Advanced Course, LNCS 60, Springer 1978 (grade A — peer-reviewed, the standard reference replicated through every naming design since) | a name means something only in the CONTEXT that binds it; the same string bound in two contexts names two objects. A generated name and a board name are one string in two contexts — the incident exactly |
| A | S4 | Gray and Cheriton, *Leases: An Efficient Fault-Tolerant Mechanism for Distributed File Cache Consistency*, SOSP 1989 (grade A — peer-reviewed, replicated (Chubby, ZooKeeper, etcd)) | a holder's right is tied to a LIVE, time-bounded grant, not to a name alone; here the grant is the live process whose creation time matches the registry |
| B | S5 | Kleppmann, *How to do distributed locking*, martin.kleppmann.com, 2016 (grade B — practitioner, self-published; sells the book *Designing Data-Intensive Applications*) | **ARGUES THE OTHER WAY**: a liveness check is not mutual exclusion — a process can pause after the check and act after its grant lapses; only a fencing token checked by the resource closes it. Taken: the observation is a per-act snapshot, stated as a limit, and the durable record (the trailer) is the reader's check afterwards |
| B | S6 | Ellison et al., *SPKI Certificate Theory*, RFC 2693, IETF 1999 (grade B — standards-track experimental RFC, not replicated in deployment) | argues names are not identities and keys should be; the strong form (identity = session id) is overruled here by addendum 1004, which is why the name stays the identity and the PROCESS is the per-act witness |
| B | S7 | Microsoft, *Process Handles and Identifiers* and *GetProcessTimes* (learn.microsoft.com) (grade B — vendor documentation) | a process identifier may be reused after the process ends; the creation time distinguishes the processes. Measured here: the registry's `procStart` equals the process's own creation FILETIME (pid 18948, exactly) |
| A | S8 | The birthday bound (any probability text) (grade A — mathematics) | with k board names among 256 two-hex suffixes, one fresh unnamed start lands on one with probability k/256 |

Decided on A (S3, S4, S8); shaped by B (S1, S5, S7); no C leaned on. E: none needed — the exposure was measured.

## Reconciliation

The CODE ran `declared_session` taking any registry name and the routes reading only `--session`. The VAULT ruled
28.F(i) *"a session's identity is its declared name AND the tree"* and 28.F(iii) detection for false declarations;
addendum 1004 ruled explicit names. The RESEARCH (S3) says a string is a name only in its binding context and (S4)
that rights attach to a live grant. Why they disagree: an UNBUILT intent — R-F121-4 built the registry fallback for
attribution before addendum 1004 made explicit names the rule, and nobody revisited the fallback when the meaning of
"declared" tightened. The reconciled picture: the name is the identity (vault), it counts only where someone set it
(S3, 1004), and the live process is the per-act witness (S4), with S5's pause limit stated.

## Measured on this tree

- **Registry** (`~/.claude/sessions/`, 2026-11-11): 13 entries, 12 live; eleven `nameSource` "user", one dead
  "derived" (`claude -p`, entrypoint sdk-cli); one file carries bytes after its object (80652.json) — the old
  reader skipped it silently, the new one reads the object and names the file.
- **Ancestry** (this session, 2026-11-11): python ← py ← bash ← bash ← bash ← claude.exe (pid 18948 = A1's registry
  entry): six hops; `MAX_HOPS` 32 is a priori headroom.
- **pid reuse guard**: `procStart` 134388724121593816 = the creation FILETIME of pid 18948, exactly.
- **Exposure, derived from data** (`data/governance/assignments.jsonl`, the board, 814 rows): 19 prod-XX names on
  the board, **16 holding OPEN hands**, all two hex characters; a fresh unnamed start lands on a name with open
  hands with probability 16/256 = 6.25%. The simulation's draws read 7.21% (seed 643) and 5.63% (fresh seed).

## Simulation

`scripts/mc_cl643_session_identity.py`, R24 literal at its head. 400 worlds per seed, arms `legacy` (the old
reading) and `cl643`. Seed 643 and fresh seed 20261111 both GREEN on Q1–Q6; the legacy arm RED on Q1 (2,007 of
2,007 generated-session acts let through), Q3 and Q6 (555 of 555 generated names bound) — Q7, the gate sees the
fault. cl643: 0 of 7,458 clean acts flagged (Wilson upper 0.05%), 0 of 1,859 acts from no session refused (upper
0.21%), every other-name and namesake act detected and none refused, no stale reused-pid entry ever observed.

Scenarios the research covered and whether the gate misses them: S5's pause between check and act — NOT simulated
(the gate is a snapshot model); stated as a limit in the pre-mortem and the module. S7's pid reuse — simulated (Q4).
S3's one-string-two-contexts — the incident class, Q1/Q6. S1's `--fork-session`/`--resume` — a resumed session
keeps its name and gets the same or a new id; both are "user"-named entries, covered by Q2/Q3.

## Break-test before adopting (addendum 411's seven)

- **Reused holdout / hindsight labels / small N per cell / uncounted trials**: no statistical selection is made;
  the rule is structural and was fixed before the simulation ran. N per class ≥ 1,781 acts per seed.
- **Cost differences**: one registry read and one process snapshot per route act, measured 56 ms a reading
  (ten readings, this machine, 2026-11-11); the hooks' reading adds nothing beyond the registry read they already did.
- **A settled ruling it re-opens**: 28.F(iii) is NOT re-opened — both acts it names stay detections. R-F121-4's
  registry fallback stands for declared names. Addendum 1004 is enforced, not changed.
- **An existing module it duplicates**: `build_progress` reads registry liveness by pid for claims (injected
  `alive_f`) and `close_rearm.session_pid` maps a session id to a pid; neither reads the name's source, the process
  ancestry or creation time. `shell_law.declared_session` now delegates to `session_identity.declared`, so there is
  one owner of "declared".
- What broke and was fixed: the first draft treated an entry recording no `nameSource` as generated, which would
  have refused a session on any registry that drops the field and contradicted the existing test of the older shape
  (`tests/test_shell_law.py`); it now reads "source unrecorded", declared and named.

## Agreement

**Agreement:** the three legs agree that a generated name must bind nothing (vault 1004, S3, the registry's own
`nameSource`), and the simulation shows the refusal costs no clean act. They DISAGREE on how far to go: S6 and S4
would make the live process the identity and refuse every mismatch; the vault keeps the name as the identity and
28.F(iii) as detection while one account runs everything. The build follows the vault and raises the stronger form
to Hussain as a recommendation.

## The two pieces first left out, then built in this fold

- The start hook's NAME COLLISION line (`tools/hooks/session_start.py` `collision_lines`), printed only when
  another live session runs under the name — A6 released the hook after F154 (d89358cd) and warned the start text is
  near its budget, so a healthy start spends nothing on it.
- The nightly reader of `Session-Observed` against `Commit-Session` was logged through the door as **CL-649** (K07,
  this cluster) and built as `HC.governance.session_identity` (`adaptive_apex/health/release_promotion.py`
  `identity_receipt`), born in shadow, registered as F119c in `adaptive_apex/health/detector_changes.py`. Live
  reading 2026-11-11: 430 routed commits in a week, all before the trailer existed, all unobserved, no finding.

## CL-656 — the namesake refusal, as ruled (2026-11-11, ledger addendum 1147)

Hussain, after the CL-167-shape presentation at A1's terminal: *"recommendation taken and ruling given"*. Two live sessions under one declared name are REFUSED at the commit, claim and close routes. A session declaring another session's name stays DETECTED.

**Built:** `session_identity.reading` takes `refuse_namesakes`. `session_binding.route_refusal`, the one call of the commit, claim and close routes, turns it on. `session_binding.actor_refusal` (hand, bind, rebind, report, worktree add) does not, because those acts name a recipient and the ruling does not reach them.

**Re-scored:** `scripts/mc_cl643_session_identity.py`, Q3 split by the ruling. Q3 keeps other-name acts as detection; Q3b requires namesake acts to be refused. Seeds 643 and 20261111 are both GREEN: 2,370 and 2,463 namesake acts all refused, 7,458 and 7,648 clean acts flagged none. The legacy arm is RED on Q3b. Changing Q3 is not the check bending to the build: the ruling amended the specification it encodes, and the pre-ruling form is stated in the gate's own docstring.

**Agreement:** the vault's 28.F(iii) never listed two sessions under one name among its detections; it lists *"an agent declaring another's name from that agent's own tree"*. So the amendment adds a refusal and leaves that clause standing, which is what the ruling says.
