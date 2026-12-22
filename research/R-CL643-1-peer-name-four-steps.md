# R-CL643-1, extended for CL-1553: does a background session's name, recorded by the registry as "peer", hold a hand? The four steps

**Four-step: step 1 of 4**

Session A15, worktree wt-A15, F252-HANDSOFF-LAUNCHER #3, row CL-1553. Handed by amos-assistant on 2026-12-22 (Hussain fast-tracked CL-1553: "yes").

The question. `adaptive_apex/governance/session_identity.py` counts a name as declared only where the registry's `nameSource` is `"user"` (line 60, `USER = "user"`). Any other recorded source is generated, so `reading` refuses the act (*"A generated name is not a declared one and holds no hand"*). Claude Code 2.1.331 records some background sessions' names with `nameSource` `"peer"`. The launcher (`adaptive_apex/governance/launcher.py`, `argv_start`: `["claude", "--bg", "-n", session, START_PROMPT]`) starts every session it launches as a background session, so a launched session can stop at its first commit, claim or close until Hussain types /rename.

## 1. Step 1 — each option broken alone, on our stores

### What was measured (2026-12-22, about 21:50Z, read-only, this machine)

**The session registry** (`~/.claude/sessions/*.json`, 19 files, 18 live). All 15 interactive entries read `"user"`. The eight background entries:

| registry file | name | nameSource | started (registry) | named since | daemon job flags (`~/.claude/jobs/<jobId>/state.json` `respawnFlags`) | job's own `nameSource` |
|---|---|---|---|---|---|---|
| 20560 | A12 | **peer** | 21:44:00 | 21:44:00 | `-n A12 --model opus` | user |
| 51936 | A8 | **peer** | 21:43:08 | 21:43:08 | `-n A8 --model opus` | user |
| 80200 | A5 | **peer** | 21:42:47 | 21:42:47 | `-n A5 --model opus` | user |
| 23596 | A1 | user | 21:42:05 | 21:42:05 | `--model opus --name A1` | user |
| 78016 | A7 | user | 21:21:28 | 21:21:28 | `--model opus --name A7` | user |
| 77640 | A11 | user | 21:26:47 | **21:41:28** (after Hussain's /rename) | `--model opus --name A11` | user |
| 77816 | A14 | user | 21:08:21 | **21:15:25** (after /rename) | `--model opus --name A14` | user |
| 76164 | ab7af9ff | *(none)* | 21:15:33 | 21:15:33 | a daemon "spare", no job flags | — |

Every background entry's `cwd` is its own worktree (`C:\dev\AdaptiveApex\wt-<name>`). The spare's cwd is wt-A14.

**Three facts the table settles, and one it does not.**
- F1. Right now three live, working, board-named background sessions read `"peer"` (A12, A8, A5). Each was named at its start: `nameSince` lies within 0.11 s of `startedAt`. Under today's code each of them is refused at its first commit, claim or close.
- F2. The daemon's own record of every one of the seven jobs says `nameSource` `"user"` and carries the name the starter typed. The registry and the daemon disagree for A12, A8 and A5.
- F3. **A background session's name can be replaced by a GENERATED title.** A14 was started with `--name A14` at 21:08:14, and its `formerNames` reads `f327-cluster-ruling-review` (until 21:14:45) then `apply-cl-1409-build` (until 21:15:25), then A14 again after Hussain's /rename. Those two are conversation titles, not names anyone typed. Which `nameSource` they carried is not recorded (`formerNames` has no source field). The CL-1553 row records A14 reading `"peer"` at about 21:15Z, which is inside that window.
- **Not settled:** what makes the registry write `"peer"`. It is not the flag. A11 was started with `--name` and read `"peer"` until /rename (the CL-1553 row: pid 39940, then 77640), while A1 and A7, also started with `--name`, read `"user"`. `"peer"` is undocumented (the registry also carries `peerProtocol` and `peerFeatures`). The cause is UNMEASURED and no option below depends on it.

**The launch record** (`data/governance/launches.jsonl` on the live tree) does not exist. None of these eight was started by `tools/launcher.py --run`. Every start above was a typed command.

### The options, each broken alone

- **O0 — keep today's rule (`"peer"` is generated).** BROKEN by F1: 3 of the 7 board-named background sessions are refused now, and each restart re-rolls it. The launcher stops being hands-off. The stall moves from "waiting for /clear" to "waiting for /rename", which is the CL-1553 row exactly.
- **O1 — treat `"peer"` as declared, everywhere.** BROKEN by F3. A background session can carry a generated title, and the one case on record of a background `"peer"` reading falls inside A14's generated-title window. If a generated title can read `"peer"`, O1 lets a generated name hold whatever hand matches it. That is the defect R-CL643-1 exists to stop (its incident: a derived name that equalled a board name). Even if no title ever collides, O1 drops the only witness the route has that someone chose the name.
- **O2 — accept `"peer"` only when the entry is a background session (`kind` `"bg"`) AND its `cwd` is the worktree the board binds to that very name** (`session_binding.bindings`). Tried against F1: A12, A8 and A5 each sit in their own bound tree, so all three pass. Tried against F3: a generated title (`f327-cluster-ruling-review`) is bound to no tree, so it holds nothing. It would pass only if a title were exactly a board name AND started in that name's bound tree. Tried against two sessions sharing one name: a vouched `"peer"` entry becomes declared, so it COUNTS as a namesake, and CL-656's refusal (addendum 1147) still refuses an act while two live sessions run as A12. Breaks found:
  - (a) a background session started in its bound tree whose name is later replaced by a title is refused until /rename. That is correct: the title is not the board name.
  - (b) a background session started OUTSIDE its bound tree (say the shared tree) is refused. Correct by 28.F(ii) anyway: the tree check refuses it one step later.
  - (c) the cwd is the START directory, read once. A session that later works in another tree is not followed. The route's tree check (`session_binding.check`) still reads the act's own tree, so a mismatch is refused there.
  - (d) when the board cannot be read, nothing is vouched, so the result is O0 (fail closed, named).
- **O3 — accept `"peer"` when the daemon's job record for the entry's `jobId` says `nameSource` `"user"` with the same name.** Tried against F1: all three pass. Against F3: the job record keeps the TYPED name (A14), so a title in the registry does not match it and is refused. BROKEN on cost and reach: it reads a second undocumented store (`~/.claude/jobs`). An interactive session has no job. And it changes nothing O2 gets wrong on this record: no measured case separates O2 from O3.
- **O4 — change the launcher's start flag (`-n` to `--name`).** BROKEN by A11: started with `--name`, read `"peer"`.
- **O5 — launch with a first prompt of `/rename <name>`, then `/build-method`.** Not measured: whether a background session runs a slash command given as its start prompt the way a typed /rename does is unknown, and starting sessions to find out is an act on the estate. It also relies on the session's first turn, which the route cannot see.

Left for step 3: O2, with O3 as its possible tightening. O0, O1 and O4 are broken by measurement, and O5 rests on an unmeasured act.
