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

## 13. Dated addition, 2026-11-18 ~19:10Z: STEP 1 of four, each option broken ALONE

The four steps are owed because the build READS addendum 1147's ruled words (amos-assistant,
2026-11-18: an ask goes to Hussain only after all four, one commit each). The build stays IN
FORCE meanwhile, as recorded.

**The question each option answers:** does another live entry under the actor's declared name
count toward the CL-656 refusal?

**The options:**

- **O1, as built:** a non-bg entry carrying `parkedJobId` does not count, unless the actor is
  itself parked.
- **O2:** it does not count only if its `parkedJobId` equals the actor's `jobId` (the row's
  first idea).
- **O3:** it does not count if its session has no transcript of its own.
- **O4, the status quo:** every live namesake counts.
- **O6:** only a namesake whose registry `status` is "busy" counts.

The script is Appendix E, run against the six cases below and the live registry
(`~/.claude/sessions`, 16 entries at the run).

| case | should count? | O1 | O2 | O3 | O4 | O6 |
|---|---|---|---|---|---|---|
| 2026-11-17 row: bg actor, viewer parked on its own job | no | ok | ok | ok | BREAKS | ok |
| 2026-11-18: bg actor, viewer parked on a RESPAWNED job | no | ok | **BREAKS** | ok | BREAKS | ok |
| two working windows | yes | ok | ok | breaks* | ok | breaks* |
| the viewer itself acting | yes | ok | ok | breaks* | ok | breaks* |
| two viewers | yes | ok | ok | breaks* | ok | breaks* |
| bg beside a working window | yes | ok | ok | breaks* | ok | breaks* |

\* **These rows are fixture artefacts and are NOT counted as breaks.** O3 and O6 read live files
(a transcript, a `status`) that the synthetic entries lack. Each is broken below by its own
mechanism instead:

- **O3 breaks on two counts.**
  - A working window before its first turn has no transcript yet, so it does not count. Two
    fresh windows under one name pass, which is a collision.
  - A terminal that worked and then parked HAS a transcript, so it still counts, and the bg
    session is refused. Today's 25584 has none, but a resumed-then-parked terminal would.
- **O6 breaks because `status` is an instant.** Every working window is "idle" between turns,
  and the live registry shows all of today's sessions idle at the run. Two windows collide
  whenever one is between turns.
- **O2 breaks on the measured respawn** (25584 parked on a8cd58dd, live job 4d40a3f0).
- **O4 breaks on both recorded instances,** and on a THIRD found by this run: `A8`, terminal
  45360 parked on 96efd048, which is the live bg 61344's own job. O4 refuses A8's commits today.
- **O1 holds on every case.** Its own break is pre-mortem §7 (iv): a terminal detached from its
  job that keeps `parkedJobId` and then works. That cannot be read on our stores (no such entry
  exists), and it is bounded. The terminal acting counts every namesake, so it is refused. The
  bg session beside it is allowed, so the collision is one-sided and never two commits.

**Where step 1 leaves the reading:** O1 is the only option unbroken on the stores. O4 (Hussain's
ruled words read literally) breaks on three live instances. Step 2 fetches the sources at the
breaks.

### Appendix E — step 1's script, verbatim (run 2026-11-18 ~19:05Z)

```python
"""CL-767 step 1: each option for 'is this namesake a second session?' read
alone against (a) the two recorded instances and (b) today's live registry."""
import json, glob, os, collections, sys
sys.path.insert(0, r'C:\dev\AdaptiveApex\wt-A10')
from adaptive_apex.governance import session_identity as SI
PROJ = os.path.expanduser(r'~\.claude\projects\C--dev-AdaptiveApex-Adaptive-Apex-OneClick-Prod')
def transcript(sid): return os.path.exists(os.path.join(PROJ, f'{sid}.jsonl'))
def raw(pid):
    try: return json.JSONDecoder().raw_decode(open(os.path.expanduser(rf'~\.claude\sessions\{pid}.json'),encoding='utf-8').read().lstrip())[0]
    except Exception: return {}
# options: does the OTHER entry o count against actor a?
OPT = {
 'O1 parked field present (built)': lambda a,o,live_jobs: not (o.parked and not a.parked),
 'O2 parked id == actor job':       lambda a,o,live_jobs: not (o.parked_job_id and o.parked_job_id == a.job_id),
 'O3 no transcript of its own':     lambda a,o,live_jobs: transcript(o.session_id) if o.session_id else True,
 'O4 status quo (every namesake)':  lambda a,o,live_jobs: True,
 'O6 only a busy namesake counts':  lambda a,o,live_jobs: raw(o.pid).get('status') == 'busy',
}
def E(pid,kind,job=None,parked=None,sid=None): return SI.Entry(f'{pid}.json',pid,'X','user',sid or f's{pid}',1,'cli',kind=kind,job_id=job,parked_job_id=parked)
CASES = [  # (label, actor, other, should_count)
 ('2026-11-17 row: bg actor, viewer parked on its job', E(80476,'bg','3d7fb0eb'), E(11548,'interactive',parked='3d7fb0eb'), False),
 ('2026-11-18: bg actor, viewer parked on a respawned job', E(45420,'bg','4d40a3f0'), E(25584,'interactive',parked='a8cd58dd',sid='0855f23c-eb29-4c7d-b512-0a6305c4286d'), False),
 ('break: two working windows', E(1,'interactive'), E(2,'interactive'), True),
 ('break: the viewer itself acting', E(25584,'interactive',parked='a8cd58dd'), E(45420,'bg','4d40a3f0'), True),
 ('break: two viewers', E(3,'interactive',parked='j1'), E(4,'interactive',parked='j2'), True),
 ('break: bg beside a working window', E(45420,'bg','4d40a3f0'), E(5,'interactive'), True),
]
for name, f in OPT.items():
    res = []
    for lab, a, o, want in CASES:
        try: got = f(a, o, None)
        except Exception as e: got = f'ERR {e}'
        res.append(('ok' if got == want else 'BREAKS') + f' [{lab}]')
    print(name); [print('   ', r) for r in res]
es, unread = SI.read_registry()
groups = collections.defaultdict(list)
for e in es:
    if e.declared and SI.is_alive(e): groups[e.name].append(e)
print('LIVE registry now:', len(es), 'entries,', sum(1 for g in groups.values() if len(g) > 1), 'names with >1 live entry')
for n, g in groups.items():
    if len(g) > 1:
        print('  ', n, [(e.pid, e.kind, e.job_id, e.parked_job_id, raw(e.pid).get('status'), transcript(e.session_id)) for e in g])
```

## 14. Dated addition, 2026-11-18 ~19:35Z: STEP 2 of four, sources fetched and QUOTED at each break, and a CORRECTION to §8, §9 and addendum 1315

### 14.1 The vendor's own text, read in full

Source: https://code.claude.com/docs/en/agent-view.md, fetched 2026-11-18 at about 19:25Z, all
146,212 characters across two reads. Grade **A**: the vendor's official documentation. The
vendor sells the product, and these rows describe its own fixes.

> **v2.1.260** — "When you background a session, your other sessions' agent listing shows the
> conversation once, as its background session, and their messages to it no longer reach the
> terminal you moved it from. Before this release, that terminal could stay listed as a second
> interactive session under the conversation's name, and a session that had messaged the
> conversation before the move kept delivering to that terminal."

> **v2.1.246** — "When you background a named session, Claude Code lists it once ... Before this
> release, the terminal you pressed ← in could appear in `claude agents --json` as a second
> session under the same name"

> "To check which kind of session you're in, run `/status`. The `Session kind` row reads
> `background job · attached` or `background job · unattended` in a background session,
> depending on whether a terminal is attached, and `interactive` in any other session."

> "Detaching never stops a background session: ←, Ctrl+Z, /exit, and double Ctrl+C or double
> Ctrl+D all leave it running."

> "Background sessions don't need any terminal open to keep working."

### 14.2 CORRECTION: §8's "Against" paragraph, §9's "the vendor's fix claim is overturned for our path", and addendum 1315's "Our measurement overturns the fix claim for this path" OVER-READ the source

Those passages are left standing, as the append-only rule requires. This section corrects them,
and a ledger note under 1315 strikes the ledger's sentence.

The vendor's fix is to the **agent listing** (`claude agents --json`, and cross-session
messaging). It is not a fix to the per-pid registry `~/.claude/sessions/<pid>.json`, which the
docs never describe. Measured today with `claude agents --json`, three runs, 1,385 to 1,434 ms
each:

- 12 rows (10 interactive, 2 background);
- `amos-assistant` ONCE, as background (45420);
- `A8` ONCE, as background (61344);
- neither parked terminal, 25584 or 45360, appears.

**The vendor's claim HOLDS on its own surface.** The defect is that our identity check reads a
different, undocumented surface, which still carries the terminal. This was found at step 2,
and that is the step doing its job: the research leg's summary had been leaned on without the
full text.

### 14.3 A new option the source supplies, broken ALONE (step 1's rule: options that appear later)

**O7: count namesakes from the vendor's listing (`claude agents --json`), not the pid registry.**

- **For:** it rests on a documented surface. The `kind` values "interactive" and "background"
  are in the docs. It classified both live instances right, and A8's.
- **Breaks:**
  - **A side effect in a decision path.** The same page: *"run `claude agents` or `claude --bg`
    in your shell to start a fresh supervisor"*. For macOS and Linux only, v2.1.295 says
    *"when `claude agents` exits while no supervisor is running, it doesn't start a new one on
    its own"*. Windows is not named. A commit route that calls the listing can START the
    background service: an outward act taken to answer a question.
  - **Cost.** About 1.4 s per call (measured, n=3), on every commit, claim and close.
  - **Availability.** A real `claude` call is refused under pytest (CL-593). The route would
    need a fake in every test, and the listing is unreadable while the supervisor restarts. The
    docs say `claude attach` waits through that; the listing's behaviour there is not
    documented.
- **O7 is broken as the PRIMARY reader.** It survives as a cross-check that a human can run.
  Step 3 weighs that.

### 14.4 The design principle at the breaks

Source: Saltzer and Schroeder, *The Protection of Information in Computer Systems*, Proc. IEEE 63(9),
1975 (revised from the 1973 SOSP paper and CACM 17(7), 1974), fetched at
https://www.cs.virginia.edu/~evans/cs551/saltzer/. Grade **A**: peer-reviewed and replicated as the
canonical design-principles reference.

> "Fail-safe defaults: Base access decisions on permission rather than exclusion."
> "the default situation is lack of access, and the protection scheme identifies conditions under
> which access is permitted."

How each option reads against it:

- **O1** grants the exemption only on a POSITIVE, identified condition: `parkedJobId` present
  on a non-bg entry. With the field absent or renamed, the refusal returns. That is fail-safe
  in the paper's sense.
- **O3 and O6** grant on an ABSENCE or an instant: no transcript yet, not busy right now. That
  is the exclusion-shaped error the paper warns tends to *"allow access unnoticed"* (summary of
  the same paragraph).
- **O7** is fail-safe only if an unreadable listing refuses. Its break is the side effect, not
  the default.

**Against O1** (the source argued the other way): the permission rests on an UNDOCUMENTED field.
The paper's principle is about who decides; it does not vouch for the evidence. If Claude Code
ever left `parkedJobId` on a terminal that works, O1 would permit the bg session's acts
unnoticed. Step 1 bounds this, because the terminal itself is still refused, so two commits
never land. The bound is ours, not the source's.

### 14.5 Where step 2 leaves it

- O1 stands, on a fail-safe reading, with its evidence surface named as undocumented.
- O7 is the documented surface, broken as primary by its side effect.
- O2, O3, O4 and O6 stay broken (§13).
- Step 3 refines and recommends.

## 15. Dated addition, 2026-11-18 ~20:30Z: STEP 3 of four, refined and restated, with the RECOMMENDATION

### 15.1 The question for Hussain, restated

Addendum 1147 (CL-656) rules: the commit, claim and close routes REFUSE an act *"while another
live session runs under the acting session's own declared name"*.

When Claude Code moves a session to the background, the terminal it came from stays alive in
the pid registry under the same name. It is parked on the job: it runs no turn and holds no
tool call. Is that terminal "another live session" under 1147?

### 15.2 The options after steps 1 and 2

| option | holds on the stores? | broken by |
|---|---|---|
| O1 as built: a non-bg entry with `parkedJobId` is a viewer; it does not count, unless the actor is itself parked | yes, on all 3 live instances and 4 break cases | its own pre-mortem §7(iv), bounded one-sided |
| O2 parked id equals the actor's job | no | the 2026-11-18 respawn |
| O3 no transcript | no | fresh windows collide; a parked terminal that once worked still blocks |
| O4 status quo (1147's words read literally) | no | refuses the one working session in 3 live instances (amos-assistant twice, A8) |
| O6 only "busy" counts | no | status is an instant |
| O7 the vendor listing as reader | classifies right | can start the supervisor from a commit route; ~1.4 s a call |

### 15.3 Refinements taken from the breaks

- **R-a (from 14.2): name the surface honestly.** O1 reads an undocumented registry field. The
  build's docstring and detection already name the field. This step adds nothing to the code.
  The note and the ask SAY it is undocumented (28.G already records the registry as such).
- **R-b (from O7): a human cross-check, not a route reader.** When the reading names a viewer,
  `claude agents --json` is the command an operator can run to see the vendor's own count. The
  detection line could print that command. The fix does not CALL it, which keeps the side
  effect out of the decision path. This is a wording change only, held for step 4's result
  rather than built now.
- **R-c (from Saltzer and Schroeder): keep the default a refusal.** If the field is absent,
  renamed, or on a bg entry, the namesake counts. That is unchanged from the build.

### 15.4 RECOMMENDATION

**Confirm O1 as the reading of 1147.** A terminal parked on a background job is not "another
live session" in the ruling's sense. The ruling's own words are *"two windows under one name
collide on claims, commits and closes"*, and a parked terminal holds no claim, commit or close.

The REASON, in one line: O1 is the only option unbroken on our stores. It refuses every
collision the ruling exists for: two working windows, a bg session beside a working window, the
viewer itself acting, and two viewers. It frees the session that does the work in all three
live instances measured. It fails safe if the vendor changes the field.

**What would change the recommendation:** step 4's simulation finding any interleaving in which
O1 lets two acts under one name land within one landing window. The pre-registration names that
as the overturn condition.

### 15.5 What the mechanism does that the check does not require (R3), restated

It names every viewer, with its pid and its parked job, on every reading. It keeps the refusal
for the viewer acting. It reads a respawned job, not only the row's shape.

## 16. Dated addition, 2026-11-18 ~20:45Z: STEP 4 of four, PRE-REGISTERED. The simulation is committed with this section BEFORE its first run

**Script:** `scripts/mc_cl767.py`. It is compile-checked only and has NOT been run. Its docstring
carries the model. Its `R24` literal carries the plants, the green arm and the decision. In
summary:

**The model.** Entities live under one declared name through seeded events: a window opens; a
working window is backgrounded (it becomes a parked terminal plus a bg entry); a respawn
replaces the bg entry with a new job id while the parked id goes stale, as measured; a parked
terminal detaches and works again; an entry closes; an entity acts.

**Two worlds, because the vendor docs are silent on the field after a detach:**

- **world C:** a detach clears `parkedJobId`;
- **world K:** a detach KEEPS it. This is the adversarial world: a working terminal that still
  looks parked.

**O1 is decided by the SHIPPED `session_identity.reading`** (b26aa65e). O4 strips parking and goes
through the same code. O2 is a stand-in for job-id equality.

**Measures:**

- **collision:** an allowed act while another entity that landed an allowed act within the last
  5 steps is still alive and working;
- **false refusal:** a refusal while the actor is the only working entity under the name.

**Figures, each with its basis (R1):**

- seeds 7, 11, 767 and 31117: the estate's usual three, plus a fresh one;
- 2,000 runs × 60 steps per seed, option and world: chosen a priori, over 10^5 acts per cell;
- WINDOW = 5 steps: chosen a priori, the span of one landing (dry run, commit, sync);
- the event weights are in the script: chosen a priori so that every event occurs many times
  per run; this is not a measured rate.

**Hypotheses, read in this order:**

- **Plants first.** H3: O4 has false refusals > 0. H4: O2 has false refusals > 0. If either is
  GREEN, the model does not reach the case, NO verdict is read, and the model is repaired by
  section and re-pre-registered.
- **H1 (hard):** O1 has 0 runs with a collision in world C, on every seed.
- **H1b (hard):** the same in world K.
- **H2:** O1 has 0 false refusals in both worlds.

**Decision, pre-registered:**

- CONFIRM O1 iff the plants are RED and H1, H1b and H2 hold on every seed.
- **Overturn:** any O1 collision withdraws the step-3 recommendation and goes back to step 3.
- If H2 fails, O1 is refined (which shape is refused alone is read from the run) before any ask.

## 17. Dated addition, 2026-11-18 ~20:55Z: STEP 4, the FIRST RUN of the pre-registered gate (b4963cf0) is NOT CONFIRMED. H1b and H2 fail in world K, and the pre-registered overturn is APPLIED: the step-3 recommendation is WITHDRAWN

Run with `py -3.14 scripts/mc_cl767.py` at b4963cf0, 19.5 s. The output follows, per seed: acts,
runs with a collision, false refusals.

| seed | O1 C | O1 K | O2 C | O2 K | O4 C | O4 K |
|---|---|---|---|---|---|---|
| 7 | 0 col, 0 fr | 65, 38 | 0, 3381 | 29, 3283 | 0, 7832 | 0, 7403 |
| 11 | 0, 0 | 69, 24 | 0, 3205 | 32, 3561 | 0, 7087 | 0, 7439 |
| 767 | 0, 0 | 73, 67 | 0, 3287 | 35, 3367 | 0, 7641 | 0, 7371 |
| 31117 | 0, 0 | 72, 74 | 0, 3341 | 41, 3184 | 0, 7679 | 0, 7335 |

(Seed 7's O1 world K row, 65 and 38, is read from the full log. The first draft of this table
left it blank, because only the tail had been read.)

**What reads, in the pre-registered order:**

- **Plants:** H3 is RED on every seed: O4 refuses the lone working session about 7,500 times per
  cell, which is the defect reproduced. H4 is RED: O2 misses respawns about 3,300 times. The
  model reaches the case, so the verdict is read.
- **H1 HOLDS** on every seed. In world C (a detach clears `parkedJobId`), O1 has 0 collisions
  and 0 false refusals.
- **H1b FAILS** on every seed. In world K (a detach KEEPS it), O1 has about 70 runs per 2,000
  with a collision.
- **H2 FAILS** in world K: 24 to 74 false refusals.

**Why, read from the model.** In world K, a terminal that detached and works still LOOKS parked.

- It is invisible to every other session under the name. A new bg session started beside it
  (another window backgrounded) is ALLOWED while the terminal is working, and that is a
  collision.
- §7(iv) claimed the risk was one-sided because "the terminal acting counts every namesake, so
  it is refused". That holds only while a bg namesake is alive. A detached terminal acts alone,
  lawfully, and a later bg session is then not refused against it. **§7(iv) was wrong, and the
  pre-registered gate is what found it.**
- The false refusals: a working terminal that still looks parked counts every namesake, so it is
  refused by a mere VIEWER beside it.

**Pre-registered consequence, APPLIED:**

- The step-3 recommendation (confirm O1) is WITHDRAWN, and the work goes back to step 3.
- O1 is SAFE iff Claude Code clears `parkedJobId` when a parked terminal detaches (world C).
  The vendor docs are silent on the field (§14), and no detach has been observed on our stores.
- **The build stays IN FORCE as ruled by amos-assistant.** Its exposure is now stated: in world
  K, a collision under one name is possible. That needs a detach while still parked, then a new
  bg session under the same name, within one landing.

**What settles C versus K is ONE MEASUREMENT, not more simulation.** Take a parked terminal
(today, 25584 for amos-assistant or 45360 for A8). Detach it so it works again, and read its
`~/.claude/sessions/<pid>.json` before and after. That is an act at Hussain's own terminal, so
it goes to amos-assistant as a request. If `parkedJobId` clears, O1 is confirmed by H1. If it
stays, step 3 refines O1, and the candidate there is a viewer test that also needs the
terminal's `updatedAt` to be frozen since parking (§5: 25584's stopped 20 s after its start).
That candidate is itself to be broken alone first.


## R-24 (c) graded leg, restated (dated addition, 2026-11-19, session A10)

*Added at amos-assistant's word after CL-863 (21097e96): `tools/r24_conformance.py` reads a graded row only when the GRADE is the row's first cell. The sources below are already in this note above, with their grades; they are restated here in that form, nothing is re-graded upward, and where an earlier grade sits above the A/B/C/E scale (addendum 411) it is corrected here and said.*

| Grade | Source | Quoted | Where above |
|---|---|---|---|
| A | Saltzer & Schroeder, The Protection of Information in Computer Systems, Proc. IEEE 63(9), 1975 | "Fail-safe defaults: Base access decisions on permission rather than exclusion." | section 14.4 |
| B | code.claude.com/docs/en/agent-view.md, changelog row v2.1.260 (the vendor's own documentation; the vendor sells the product). **Graded A in the table above; corrected to B here**, because addendum 411's A is peer-reviewed and replicated, and B names the seller | "that terminal could stay listed as a second interactive session under the conversation's name" | source table, row 1 |

## 18. Dated addition, 2026-11-19 ~15:10Z: the first detach observation does NOT separate world C from world K

**Four-step: step 3 of 4** (re-opened by s17's applied overturn. The verdict waits on the s17 measurement, and no ask is sent).

**Observed (relayed by amos-assistant from Hussain's terminal):**
- Before: A1's terminal, pid 27168, recorded `parkedJobId` 8d7b92a1.
- Hussain DETACHED and then EXITED that terminal. After that, `~/.claude/sessions/27168.json` is GONE.
- A new interactive "A1" (pid 14088) is parked on job 025363e5. The bg A1 is pid 22324.

**Read (R4 clause (b): silence is not an answer).**
- s17 asks what `parkedJobId` reads on a terminal that detaches and STAYS ALIVE, working again. World K is exactly that terminal still looking parked while it works.
- This observation shows only that an EXITED terminal leaves no entry. That is true in both worlds, and an exited terminal cannot collide in either.
- Nothing was read between the detach and the exit.
- The new pid 14088's parking is a fresh attach and says nothing about a detach.
- **Neither world is ruled out.** The build stays in force with s17's exposure stated.

**Still needed:** a parked terminal (14088 today) detached and NOT exited, one prompt typed so it works, and `~/.claude/sessions/<pid>.json` read for `parkedJobId` and `updatedAt`. This was asked of amos-assistant 2026-11-19 ~15:00Z.
- If `parkedJobId` is absent: world C, O1 confirmed by H1, and one ask.
- If it is still present: world K, and step 3 refines O1 (s17's `updatedAt`-frozen candidate, broken alone first).
