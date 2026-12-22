# R-CL643-1, extended for CL-1553: does a background session's name, recorded by the registry as "peer", hold a hand? The four steps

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

## 2. Step 2 — sources, fetched and quoted from full text, graded

Read 2026-12-22 through the web-fetch agent. Per addendum 1833: full text or NOT USED. No abstract is leaned on.

| Grade | # | Source, as read | Verbatim, as used |
|---|---|---|---|
| B | S1 | Claude Code **Sessions** page, https://code.claude.com/docs/en/sessions, read in full (grade B: the vendor documenting its own product; it sells Claude Code) | *"Generated title: if you don't name a session, Claude Code generates a session title for it. The title is a short summary of your first prompt, written by a background request to the small/fast model"*; *"Default display name: the working directory's name plus a two-character suffix, for example `my-app-3f`"*; *"Accepting a plan replaces the generated title with a title based on the plan."* |
| B | S2 | Claude Code **Agent view** page, https://code.claude.com/docs/en/agent-view, read verbatim to character 119,835 of 141,621; the version-history tail was summarised only, and nothing below rests on that tail (grade B, same interest) | *"Pass `--name` to set the session's display name in agent view instead of the auto-generated one"*; *"The session is named automatically from the prompt; rename it later with `Ctrl+R`."*; **namesakes:** *"If a different background session on the list already has the conversation's name, Claude Code numbers the new row's name, such as `my-session (2)`, and leaves the existing row's name alone."*; **the job record:** `~/.claude/jobs/<id>/state.json`, *"Read it through `claude agents --json` instead of parsing the file"* and *"The files under `~/.claude/jobs/<id>/` are not a stable interface."* |
| B | S3 | Claude Code **CLI reference**, https://code.claude.com/docs/en/cli-reference, read verbatim to character 39,942 of 54,510 (grade B, same interest) | `--name`, `-n`: *"Set a display name for the session, shown in `/resume` and the terminal title. ... `/rename` changes the name mid-session"*. `--bg`: *"Start the session as a background agent and return immediately."* |
| B | S4 | Kleppmann, *How to do distributed locking*, https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html, 2016, read in full (grade B: a practitioner, self-published; sells the book *Designing Data-Intensive Applications*). **ARGUES THE OTHER WAY** against any check made before an act | *"You cannot fix this problem by inserting a check on the lock expiry just before writing back to storage."*; *"Note this requires the storage server to take an active role in checking tokens"* |
| — | S5 | Gray and Cheriton, *Leases*, SOSP 1989, doi:10.1145/74851.74870 | **NOT USED.** The Stanford copy returned 404 and the ACM PDF returned 403. Asked of amos-assistant for the reading list. |
| — | S6 | Saltzer, *Naming and Binding of Objects*, LNCS 60, 1978 | **NOT USED.** No full text was reached. R-CL643's earlier citation of it is not re-used here without the text. Asked of amos-assistant. |

**What the sources settle, and what they do not.**
- **`nameSource` and `"peer"` are in no vendor page read** (S1 to S3). The registry is undocumented, as R-CL643 measured. The vendor documents the job record (S2) and calls it *"not a stable interface"*. That breaks O3 a second time: it would rest the commit route on a store the vendor tells readers not to parse.
- **A generated name is a documented, ordinary thing** (S1, S2: a default name, a generated title, a plan-accept title). A background session started WITHOUT a name gets one from its prompt (S2). Every such name is a short summary or a directory name plus two characters, so it is never a board name such as `A12` that has a bound tree. That is the property O2 relies on, and it is the incident class of R-CL643 (a derived name that equalled a board name, back when sessions ran in the shared tree).
- **S2's namesake rule cuts both ways.** Two background sessions given one name are renamed `A12 (2)` by Claude Code itself. `A12 (2)` has no bound tree, so O2 refuses it, and CL-656's namesake refusal still covers two live A12 entries. An interactive A12 next to a background A12 is not renumbered (the rule names background sessions), and CL-656 refuses that pair as it does today.
- **S4 bounds every option equally.** The route reads the registry at the act, and a session can change between that read and the commit. That limit is R-CL643's, stated there. No option here widens it.
- **No source explains why A12, A8 and A5 read `"peer"` while A1 and A7 read `"user"`.** It stays UNMEASURED (step 1).

## 3. Step 3 — options refined, and the recommendation

**RECOMMENDATION: O2.** A registry entry whose `nameSource` is `"peer"` counts as DECLARED when, and only when, it is a background session (`kind` `"bg"`) and its recorded `cwd` is the worktree the board binds to that very name (`session_binding.bindings`, compared through `session_binding.canon`). Every other non-`"user"` source stays generated, as R-CL643-1 has it. The change to R-CL643-1's text, for Hussain: ~~a name counts only where the registry says `"user"`~~ → *a name counts where the registry says `"user"`, or says `"peer"` for a background session started in the tree the board binds to that name.*

**Why, in one line each:**
- It cures F1. The three sessions refused today (A12, A8, A5) each sit in their bound tree. Measured on the live registry and the board.
- It keeps R-CL643-1's purpose. A generated name (a summary title, a directory name plus two characters, `name (2)`) is never a board name with a bound tree (S1, S2). The vouching adds nothing that a generated name can meet.
- It keeps CL-656 (addendum 1147). A vouched entry is declared, so it counts as a namesake, and two live sessions under one name are still refused.
- It reads nothing new. The registry entry's `cwd` and `kind` are already in the store the route reads (`kind` since CL-767), and the binding is the board the route's tree check already reads. O3 was dropped because it reads a store the vendor calls *"not a stable interface"* (S2) and separates no case O2 gets wrong.

**Refinements, each from a break in step 1:**
- R1. **Fail closed.** If the board cannot be read, nothing is vouched and the reading NAMES that (`unread`). The result is today's rule, not an open door.
- R2. **Name the basis.** The commit trailer and the refusal text say `peer, vouched by its bound tree`, so a reader can count how often the extension decides.
- R3. **No other source is widened.** `"derived"`, `None`-with-a-name (the older shape, already declared and named) and any new word stay exactly as they are.
- R4. **The tree check still runs.** O2 only lets the identity reading through. `session_binding.check` still refuses an act from any tree other than the hand's.

**What could make O2 wrong (for step 4 to test):** (i) a generated name that equals a board name inside that name's bound tree; (ii) a pair of live sessions under one name where O2 lets one act; (iii) a launcher-started session in its bound tree still refused. Step 4's bars are chosen a priori: O2 is GREEN only if (i) and (ii) let through **0** acts and (iii) refuses **0**, on two fixed seeds and one fresh seed. Under the same worlds, O0 must be RED on (iii) and O1 RED on (i).

**The ruled half of the same build, not part of this ask:** `launcher.IDLE_S = 10 * 60` (R-CL935-1 RULED, addendum 1870, *"10 minutes"*) and `NIGHT_CAP = DAY_CAP = 5` (addendum 1881, *"lets jump restarts to 5 per session"*). These are built plainly.

## 4. Step 4 — pre-registration (committed before the gate exists)

**Gate:** `scripts/mc_cl1553_peer_name.py`, committed ALONE after this section, with an `R24` literal at its head. Research only: it imports no estate module that this ask would change. Each arm is a pure function written inside the gate:
- `o0`: `"user"` or no source → declared;
- `o1`: also `"peer"`;
- `o2`: also `"peer"` when `kind == "bg"` and `canon(cwd) == canon(bound[name])`.

The route outcome for an act is: REFUSED when the acting entry is not declared, or when another live declared entry shares its name (CL-656); otherwise ALLOWED.

**Worlds.** 400 worlds per seed. Each world holds 15 board names `A1..A15`, each bound to `C:/dev/wt-A<k>`, plus `amos-assistant` bound to the shared tree. It draws 12 to 20 live registry entries from these generators, each a priori, with probabilities stated in the gate:
- G1, a board-named background session in its bound tree (source `"user"` or `"peer"`, half each, as measured: 4 user and 3 peer of 7);
- G2, a board-named interactive session in its bound tree (`"user"`);
- G3, a background session with a generated title (summary words, S1/S2), in a bound tree or the shared tree, source `"peer"`, `"derived"` or none;
- G4, a default name, `<dir>-<2 hex>` (S1), source `"derived"` or `"peer"`;
- G5, a namesake: a second live entry under a board name that is already live, either renumbered `A<k> (2)` (S2, background) or the same name (interactive beside background);
- G6, a board-named background session started outside its bound tree (shared tree or another worktree), source `"peer"`;
- G7, the R-CL643 incident shape: a generated name that equals a board name, in the shared tree, source `"derived"` or `"peer"`.

Every entry acts once.

**Questions, read per arm, with bars chosen a priori (step 3):**
- **Q1 (iii)** acts by G1 entries refused. O2 must refuse **0**. O0 must refuse **> 0** (RED).
- **Q2 (i)** acts by G3, G4 and G7 entries ALLOWED. O2 must allow **0**. O1 must allow **> 0** (RED).
- **Q3 (ii)** acts under a name two live declared entries share, ALLOWED. O2 must allow **0**.
- **Q4** acts by G6 entries ALLOWED by the identity reading. Reported, not a bar: the tree check refuses them one step later (R4).
- **Q5, the store leg**, read-only: the live registry (`~/.claude/sessions`) and the live board (`data/governance/assignments/assignments.jsonl` through `session_binding.bindings`), read by the gate's own arms. Reported: which live entries each arm vouches. Expected under O2: exactly the board-named `"peer"` background entries in their bound trees (A12, A8 and A5 at step 1). A vouched entry that is not board-named in its bound tree is a FAIL.

**Seeds:** 1553, 20261222, and one fresh seed drawn from `secrets.randbits(32)` at run time and printed. **GREEN** for O2 means Q1, Q2 and Q3 all meet their bars on all three seeds and Q5 shows no FAIL. **Material** (the recommendation falls): any O2 bar missed on any seed. **Plant check:** O0 must be RED on Q1 and O1 RED on Q2 on every seed, or the gate cannot see the fault and is itself void.

## 5. Results (gate 5ccb88bc, as pre-registered at e75f165d)

**Simulation leg:** scripts/mc_cl1553_peer_name.py (R24 literal at its head; record `artifacts/mc_cl1553/run_5ccb88bc.json`, sha256 bb6c3f8b40c5dec0, console `artifacts/mc_cl1553/run_5ccb88bc.out`). Run 2026-12-22 about 21:56Z on seeds 1553, 20261222 and the fresh seed 1258585715, 400 worlds each.

| seed | arm | Q1 refused / G1 acts | Q2 allowed / generated acts | Q3 allowed / shared-name acts | Q4 allowed / out-of-tree bg |
|---|---|---|---|---|---|
| 1553 | o0 | **778 / 1510** | 282 / 2277 | 0 / 365 | 0 / 602 |
| 1553 | o1 | 0 / 1510 | **1094 / 2277** | 0 / 947 | 530 / 602 |
| 1553 | o2 | **0** / 1510 | 282 / 2277 | **0** / 472 | 0 / 602 |
| 20261222 | o0 | **823 / 1631** | 309 / 2218 | 0 / 415 | 0 / 608 |
| 20261222 | o1 | 0 / 1631 | **1081 / 2218** | 0 / 1034 | 542 / 608 |
| 20261222 | o2 | **0** / 1631 | 309 / 2218 | **0** / 592 | 0 / 608 |
| 1258585715 | o0 | **866 / 1681** | 328 / 2220 | 0 / 301 | 0 / 700 |
| 1258585715 | o1 | 0 / 1681 | **1080 / 2220** | 0 / 906 | 626 / 700 |
| 1258585715 | o2 | **0** / 1681 | 328 / 2220 | **0** / 473 | 0 / 700 |

**Verdict, read strictly against section 4: RED.** The plants hold on every seed: o0 is RED on Q1 and o1 is RED on Q2, so the gate is not void. o2 meets Q1 (0 refused) and Q3 (0 allowed) on all three seeds. **o2 MISSES Q2's bar of 0** on every seed (282, 309, 328). By section 4's own words the recommendation, as stated, FALLS.

**What the miss is, from the gate's own by-source split** (reported, not a bar):
- Every Q2 act o2 allows carries NO recorded source (`None`: 282, 309, 328).
- o0, today's rule, allows exactly the same counts, with the same source, on every seed.
- So the peer extension adds **0** allowed generated acts on any seed. o1 adds ~~773 to 812~~ 752 to 812 (`peer`; corrected 2026-12-22, `tools/verify_claims.py` read WRONG: the fresh seed gave 752), which is what it was built to show.

The miss is R-CL643's own older-shape rule (`session_identity.Entry.generated`: *"An entry recording no source at all is an older registry shape and reads as declared"*), which O2 does not touch. Section 4 set Q2's bar over all generated names when it should have set it over the change. That is a mis-set bar, and it is recorded here, not re-set (R3).

**It is also a live finding.** The registry holds one such entry now: `76164.json`, a daemon "spare" named `ab7af9ff` with no `nameSource`, kind bg, cwd wt-A14. Today it reads declared. It holds no hand only because `ab7af9ff` is no board name. A generated name with no recorded source that equalled a board name would pass the identity reading under today's code, with or without O2. That is a defect in the existing rule, raised as its own row, not folded into this ask.

**Q5, the store leg: uninformative at run time.** Between step 1 (about 21:50Z) and this run (about 21:56Z), A12, A8 and A5 were each renamed and now read `"user"`. So no live entry read `"peer"`, o2 vouched none, and none failed. Step 1's measurement stands as the store evidence (3 of 7 board-named bg sessions refused while they read `"peer"`).

**A gate defect, recorded and not cured before these results (G1):** `store_leg` puts the live root first on `sys.path`, so `gate_report` was imported from the live tree and wrote the record under the LIVE tree's `artifacts/`. Both files were this run's own, untracked. They were moved to this tree byte-identical (cmp) and the live copies removed.

**Agreement:** the three legs agree that a background session in its bound tree should not be stopped by a `"peer"` source:
- the store: 3 of 7 such sessions were refused, each in its own bound tree;
- the vendor: `--name` sets the display name, and `nameSource` is undocumented;
- the simulation: o2 refuses 0 of 1,510 to 1,681 such acts and lets no shared-name act through.

They DISAGREE on whether the identity reading is safe against generated names. The simulation shows that the no-source admission, which predates this ask, lets generated names through at the same rate under o0 and o2. The vendor documents generated titles as ordinary (S1, S2). The store holds one no-source spare today. O2 neither causes nor cures that, so the recommendation stands as O2, presented with the Q2 miss and with the no-source admission raised as a separate row.

## 6. Step 1 (b) — Hussain's added condition, each reading broken alone on our stores

**The condition** (Hussain, relayed by amos-assistant 2026-12-22, verbatim): *"can w atleast have it so there's one builder in one worktree at one time at the time of claim? i dont want a situation where our project gets jeopardized"*. The assistant's specification: when the claim, commit or close route accepts a background session's name by its bound worktree, it must ALSO refuse if more than one live Claude session (any name, any kind, spares excluded) has that worktree as its cwd at that moment. CL-656's namesake refusal stays.

**Measured, 2026-12-22 about 22:05Z, live registry, read-only.** 16 distinct cwds among the live entries. Two hold more than one live entry:
- `wt-A14`: `77816.json` A14 (bg, `"user"`, busy) and `76164.json` `ab7af9ff` (bg, no source, **`"spare": true`**, idle).
- the shared tree: `amos-assistant` (interactive, `"user"`), `live-review` (interactive, `"user"`), `49112.json` `1e267e6a` (bg, no source, **`"spare": true`**), and `81736.json` named `amos-assistant` (bg, NO source, status `shell`, not a spare).

A spare is a pre-started daemon process waiting to become the next background session (the daemon log calls them `(spare)`: *"bg spawned ab7af9ff (spare)"*). It runs no conversation and makes no act. The registry marks it with `"spare": true`. Every other entry read carries no `spare` field.

**Readings of the condition, each broken alone:**
- C0. **Count every live entry with that cwd.** BROKEN: wt-A14 reads 2 now (A14 and its spare), so A14 would be refused for a process that does nothing. The spare is exactly the false refusal the assistant named.
- C1. **Count live non-spare entries with that cwd** (spare means `"spare": true`). wt-A14 reads 1 and A14 acts. A second builder, of any name or kind, started in wt-A14 makes 2 and both are refused. Breaks found:
  - (a) a spare that becomes a session drops its `spare` flag and counts from then on. That is the right moment.
  - (b) a parked interactive terminal viewing a bg job (CL-767's viewer) shares no cwd entry of its own unless it was started there. When it was, it counts. That is stricter than CL-767, and Hussain's words ask for strict.
  - (c) the shared tree holds two or more non-spare sessions by design (amos-assistant, live-review). C1 must therefore apply only where the route accepts a name BY ITS BOUND WORKTREE (the vouching path), or every assistant act would be refused. Scoped that way, it does not reach the shared tree's `"user"`-named roles.
- C2. **Apply C1 to every act, not only the vouched path.** BROKEN by (c): the shared tree's two roles would be refused on every commit. Hussain's words are scoped to a builder in a worktree.
- C3. **Apply C1 to every act whose cwd is a WORKTREE bound to an engineering session, whatever the name's source.** This reaches the interactive builders too (15 of the 18 live sessions are interactive, all `"user"`). It matches the words *"one builder in one worktree at one time"* more fully than C1, which guards only the background path. No live case breaks it now: every worktree but wt-A14 holds one non-spare entry, and wt-A14's second entry is its spare.

Left for step 3: C1 (as specified) and C3 (the wider reading of his words). C0 and C2 are broken.

## 7. Step 3 (restated) — the recommendation with Hussain's condition built in

**RECOMMENDATION: O2 + C3.** This restates section 3. Section 5's results stand as the evidence for O2's half.

1. **O2, unchanged.** A `"peer"` name counts as declared only for a background session whose recorded cwd is the worktree the board binds to that name.
2. **C3, the hard condition.** The claim, commit and close routes REFUSE an act whose acting session started in a worktree bound to an ENGINEERING session (`session_binding.bindings`, role engineering, not the shared tree) while more than one LIVE, NON-SPARE registry entry has that worktree as its cwd. Live means `is_alive`, the pid and its creation time. Non-spare means the entry does not read `"spare": true`. Any name, any kind, any source counts.
3. **CL-656 stays as ruled.** Two live sessions under one declared name are refused wherever they are.
4. **Spares are named, not hidden.** A live spare in the tree is printed as a detection (*"a daemon spare, not a session, not counted"*), so it is neither a false refusal nor a silent hole. A spare that becomes a session loses its flag and counts from that moment.

**Why C3 over C1.** C1 guards only the background path. Hussain's words, *"one builder in one worktree at one time"*, name the builder, not how it was started, and 15 of 18 live builders are interactive. C3 is C1 extended to them. It costs nothing new to read: the cwd and `spare` are in the same registry entry, and the binding is the board the route already reads. **If he wants only what the assistant specified, C1 is the subset**, and the build differs by one condition.

**Refinements, from step 1 (b):**
- R5. The shared tree is outside C3 (break (c)). Its roles are bound by role, and the assistant's governance commits run there by design.
- R6. Fail closed on the condition. If the board cannot be read, the reading names it, and no vouching happens (R1). C3 then reads the cwd against a board it could not read, so it cannot apply, and it says so.
- R7. The refusal text names every counted entry (file, name, kind, pid) and every spare it skipped, so the collision can be found and closed.

**What could make it wrong (for the second step 4):**
- (iv) two non-spare sessions in one bound worktree where an act is ALLOWED;
- (v) a single builder in its bound worktree beside a spare where an act is REFUSED;
- (vi) a namesake in ANOTHER tree where an act is ALLOWED (CL-656);
- (vii) an assistant act in the shared tree, with its roles and spares, where it is REFUSED.

Bars, a priori: **0** on each of (iv) to (vii) for O2 + C3, on two fixed seeds and one fresh seed. O2 alone, without C3, must be RED on (iv) (the plant). C0, counting spares, must be RED on (v) (the twin).

## 8. Step 4 — pre-registration, second (committed before its gate exists)

**Gate:** `scripts/mc_cl1553_one_tree.py`, committed ALONE after this section, with an R24 literal carrying `same_path` and `seeds`. It imports no estate module (section 5's gate defect: its store leg is not repeated). Each arm is a pure function in the gate over one route outcome:
- `o2`: section 4's o2, then CL-656;
- `o2c3`: o2, then C3 (refuse when the acting entry's cwd is an engineering-bound worktree and more than one live entry without `spare: true` has that cwd), then CL-656;
- `c0`: o2c3 with spares counted.

**Worlds.** 400 per seed. 15 board names `A1..A15`, each bound to `wt-A<k>`. The shared tree is bound to the roles `amos-assistant` and `live-review`. The generators, each a priori:
- H1, one builder per worktree (bg `"peer"` or `"user"`, or interactive `"user"`);
- H2, a daemon spare in a worktree or the shared tree (`spare: true`, no source, a job-id name);
- H3, a SECOND non-spare session in an occupied worktree (any name: the board name, another board name, or a generated title; any kind);
- H4, a namesake of a live builder in ANOTHER tree;
- H5, the shared tree's roles (both interactive `"user"`), plus at times a no-source bg entry there.

**Questions and bars:**
- **Q6 (iv)** acts by a non-spare entry in a worktree holding two or more non-spare entries, ALLOWED. o2c3 must allow **0**; o2 must allow **> 0** (the plant).
- **Q7 (v)** acts by a lone H1 builder whose worktree also holds only spares, REFUSED. o2c3 must refuse **0**; c0 must refuse **> 0** (the twin's contrast).
- **Q8 (vi)** acts under a name another live declared entry in another tree also bears, ALLOWED. o2c3 must allow **0**.
- **Q9 (vii)** acts by the shared tree's `"user"`-named roles with no namesake, REFUSED. o2c3 must refuse **0**.

**Seeds:** 1553 and 20261222 fixed, plus one fresh seed from `secrets.randbits(32)`, printed. **GREEN** means every o2c3 bar is met on all three seeds and both contrasts (o2 on Q6, c0 on Q7) are RED on every seed. Otherwise the gate is VOID. **Material:** any o2c3 bar missed on any seed means the restated recommendation falls.

## 9. Results, second (gate 1dfa1a14, as pre-registered at cda84b3c)

Record `artifacts/mc_cl1553/one_tree_1dfa1a147.json` (sha256 99c83f76a6341b68), console `artifacts/mc_cl1553/one_tree_1dfa1a147.out`. Seeds 1553, 20261222 and the fresh seed 2246469439, 400 worlds each.

| seed | arm | Q6 allowed / two-in-a-tree acts | Q7 refused / lone builder beside spares | Q8 allowed / namesake acts | Q9 refused / shared-tree roles |
|---|---|---|---|---|---|
| 1553 | o2 | **544 / 1264** | 0 / 377 | 0 / 1337 | 0 / 729 |
| 1553 | o2c3 | **0** / 1264 | **0** / 377 | **0** / 1337 | **0** / 729 |
| 1553 | c0 | 0 / 1264 | **377 / 377** | 0 / 1337 | 0 / 729 |
| 20261222 | o2 | **596 / 1366** | 0 / 411 | 0 / 1341 | 0 / 725 |
| 20261222 | o2c3 | **0** / 1366 | **0** / 411 | **0** / 1341 | **0** / 725 |
| 20261222 | c0 | 0 / 1366 | **411 / 411** | 0 / 1341 | 0 / 725 |
| 2246469439 | o2 | **599 / 1345** | 0 / 413 | 0 / 1392 | 0 / 715 |
| 2246469439 | o2c3 | **0** / 1345 | **0** / 413 | **0** / 1392 | **0** / 715 |
| 2246469439 | c0 | 0 / 1345 | **413 / 413** | 0 / 1392 | 0 / 715 |

**Verdict: GREEN, read against section 8.** o2c3 meets all four bars on all three seeds. The plant holds: o2 alone lets 544 to 599 second-session acts through (Q6). The twin's contrast holds: counting spares refuses every lone builder that sits beside a spare (Q7, c0). So the restated recommendation **O2 + C3** stands.

**Agreement:** the store (wt-A14: one builder plus one spare), the vendor (spares are daemon processes, not sessions) and the simulation agree that C3 must skip spares and must not reach the shared tree's roles. They do NOT settle C3 against C1: the simulation scores C3, and C1 differs only on interactive builders, which Hussain's words cover. Section 5's disagreement on the no-source admission stands, and goes as its own row.

*Dated note, 2026-12-22 about 22:25Z (session A15; amos-assistant's addendum-1833 hand check): step 2's four USED sources were re-fetched RAW, with curl, the HTML stripped of tags, scripts and styles, and every quote checked as a verbatim substring.*
- *S1, `https://code.claude.com/docs/en/sessions`, sha256 061131efb02dc854 (425,020 bytes): 3 of 3 quotes found verbatim.*
- *S2, `https://code.claude.com/docs/en/agent-view`, sha256 61f38512669b7cb2 (864,568 bytes): 5 of 5 found. Two differ only by a space that tag-stripping leaves before punctuation (`Ctrl+R .`, `my-session (2) ,`). **Scope, read from the raw context:** the `(2)` numbering rule is stated for a conversation moved to the background (*"the same way /background does"*), and the "named automatically from the prompt" sentence for a session dispatched from agent view. Neither is stated for `claude --bg -n`. So step 2's use of the numbering rule as a guard against two `--bg -n A12` starts is an EXTRAPOLATION. C3 and CL-656 refuse that pair whatever Claude Code names it, so no recommendation rests on it.*
- *S3, `https://code.claude.com/docs/en/cli-reference`, sha256 d29b789498e3c278 (435,984 bytes): 3 of 3 found.*
- *S4, `https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html`, sha256 8cf7f237e65cdbba (42,424 bytes): 2 of 2 found.*

*S5 and S6 stay NOT USED. The pages are kept in the session scratchpad and are not committed (addendum 1833: cite by sha256).*
