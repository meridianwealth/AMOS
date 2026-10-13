# R-F69 — which process IS a loop: the ghost walker's identity rule

*Fault CL-211, cluster F69-GHOST-MATCH-UNANCHORED. Written 2026-10-13 by
session -86. The build is `adaptive_apex/runtime/process_identity.py`, wired
into `scripts/daemon_manager.py`; the gate is `scripts/mc_f69_ghost_identity.py`.*

The question is not "how do I tighten a regex". It is **what positively
identifies a standing loop's process**, and what a walker that kills must do
when it cannot tell.

---

## §1 — Station 1: the row's claims, re-measured

| Row's claim | Measured 2026-10-13 | Verdict |
|---|---|---|
| `_unmanaged` lists any python process whose command line CONTAINS a loop file's name | Listing only (`daemon_manager._unmanaged()`, never `clear_unmanaged`) over four live sleepers: `-c ... tests/test_venue_fee_measure.py` (the row's case), a `-c` string literal `'loop_tester.py'`, a loop path passed as an ARGUMENT after `-c`, and `-k regime_loop.py`. **All four listed** as ghosts. A first run listed 1 of 2 — a timing miss under four concurrent suites, not a rule difference | **HOLDS** |
| the 5-minute `ensure` kills what it lists | `ensure` calls `clear_unmanaged` first, which calls `_kill` on every listed pid; the scheduled task "AMOS Loop Manager" runs `python.exe scripts\daemon_manager.py ensure` (read with `schtasks /query /v`) | **HOLDS** |
| killed "without a record" | `ensure`'s output goes to no file: the task has no redirection and `data/daemon/` holds only the nine pid files | **HOLDS** |
| (not in the row) who else runs the walker | `tests/test_daemon_manager.py` calls `dm.ensure()` and `dm.start()` with `ROOT` redirected to a temp dir — and the substring pattern unchanged, so **a test run kills any same-user python naming a loop file**, anywhere | **NEW, a second vector** |
| (not in the row) what the walker can see | From an unelevated shell, psutil reads `AccessDenied` for the command line AND working directory of all nine managed daemons (CIM returns them null); the walker only sees elevated loops when run elevated, which the scheduled task is | **derived from data** |
| (not in the row) the create-time clock | psutil's create time and the pid file's CIM create time differ by **exactly 3600 s on all nine daemons** — the CIM expression subtracts a local-time epoch. Consistent within itself, so `_alive` is right; mixing the two would read every live loop as dead | **TRAP, recorded in the module** |

## §2 — The research

| Grade | Source | What it says, and what it decides |
|---|---|---|
| A | Saltzer & Schroeder, *The Protection of Information in Computer Systems*, Proc. IEEE 63(9), 1975 (shorter form CACM 17(7), 1974); read from the hosted HTML | *"Fail-safe defaults: Base access decisions on permission rather than exclusion … the default situation is lack of access, and the protection scheme identifies conditions under which access is permitted."* And *"Complete mediation: Every access to every object must be checked for authority."* **Decides two things:** a kill needs POSITIVE identification, so an unresolvable process is never killed; and identity is re-checked at the moment of the kill, not only when listed. Replicated as the basis of fifty years of access-control design |
| A | Python Software Foundation, *Command line and environment* (docs.python.org/3/using/cmdline.html) — the interpreter's NORMATIVE specification, not peer-reviewed; graded A here because it is the primary authority on its own grammar **and was replicated by running the interpreter 360 times** (§4) | Synopsis ``python [-bBdEhiIOPqRsSuvVWx?] [-c command \| -m module-name \| script \| - ] [args]``; *"An interface option terminates the list of options consumed by the interpreter, all consecutive arguments will end up in sys.argv"*; `-c`: *"The first element of sys.argv will be "-c""*; `-m`: *"The current directory will be added to the start of sys.path"*; `-W arg`, `-X`, `--check-hash-based-pycs default\|always\|never` take arguments. **Decides the parser**: the script is the first token after the options, where `-W`/`-X`/`--check-hash-based-pycs` consume the next token, and everything after it is data |
| B | Microsoft, *CommandLineToArgvW function* (learn.microsoft.com) — vendor documentation of its own API (Microsoft sells Windows); documents, measures nothing | *"2n backslashes followed by a quotation mark produce n backslashes followed by begin/end quote"*. **Shapes** the CIM fallback only: a CIM command line is split by this very function, which psutil also uses, so the two paths agree. Pinned by `tests/test_process_identity.py` |
| B | procps-ng, *pgrep(1)* (man7.org) — practitioner documentation, sells nothing, measures nothing. **The other way:** full-command-line matching is the standard tool's documented mode | *"The pattern is normally only matched against the process name. When -f is set, the full command line is used."* The common practice is exactly what CL-211 did. It **shapes** nothing here beyond showing the defect is the industry default, not an eccentricity |
| B | Tildeslash, *Monit documentation*, `check process … matching` — sells M/Monit. **The other way, and its own caveat** | *"regex is an alternative to using PID files and uses process name pattern matching … most useful if the process name is unique"*, and *"Pid-file should be used where possible as it defines expected PID exactly."* The pattern-matching tool itself ranks it second to a PID file. Agrees with the manager's own docstring |
| B | systemd, *daemon(7)* (man7.org) — the project sells nothing; practitioner documentation | A PID file must be *"implemented in race-free fashion so that the PID file is only updated when it is verified at the same time that the PID previously stored in the PID file no longer exists or belongs to a foreign process."* The manager already does this through the create time it records; the gap was only the stray walker. **Shapes** the time-of-use re-check |
| C | none leaned on | — |
| E | Worth pre-registering | Under the ELEVATED scheduled `ensure`, does psutil read the command line and working directory of every python process the walker needs? Unelevated it reads none of the managed daemons (§1). Pre-registered measure: the count of `UNRESOLVED` lines `daemon_manager.py status` prints when run elevated, expected 0 for any ghost started by this user |

**Where the sources disagree, and why.** pgrep and Monit say matching a
command line is ordinary; Saltzer & Schroeder and the manager's own docstring
(*"INVISIBILITY — identity is the PID FILE, never a CommandLine match"*) say
it is not a basis for a destructive act. They are answering different
questions: the tools FIND processes for a person who then decides, and Monit
itself prefers a PID file where one exists. The walker DECIDES, unattended,
every five minutes. Matching is a fine way to find candidates; it is not
identity. The reconciled design keeps a substring only as a pre-filter on
the fallback path and makes identity the file the interpreter executes.

**Code, vault, research reconciled.** The code (HEAD's regex) ran a find-tool
practice as an identity rule. The vault row and the cluster note intended
*"the first non-option argv … under this repo's scripts/ directory"*. The
research says the first non-option argument is NOT the script when `-W` or
`-X` take a separate token: the cluster note's literal wording would miss a
real ghost started as `python -W ignore scripts/loop_x.py`, 40 times in 360
worlds (§4). The intent stands; its wording is improved by the interpreter's
own grammar.

## §3 — The design, and what it does that the check does not require (R3)

**The gap:** no positive identity for a stray loop process. In its absence
the walker kills any python naming a loop file, from the scheduled task AND
from any test that redirects ROOT, with no record.

A process is loop N's when (all four):

1. the file the interpreter will run as `__main__` — script, or `-m` module
   resolved from the working directory unless `-P`/`-I` — **is**
   `ROOT/<N's script>` (normcase, realpath);
2. a relative path is resolved against the process's OWN working directory;
   if that is unreadable the answer is UNRESOLVED, shown by `status`, never
   killed;
3. where the manager launches N with `--continuous`, the process carries it —
   a one-shot run of a loop script is a session's measurement, not a second
   standing loop (the docstring's own definition: *"a live loop with no PID
   file"*);
4. at the moment of the kill the pid is re-read and must still have the same
   command line and create time.

Every decision is a row in `data/daemon/ghost_kills.jsonl` (class R, runtime;
never committed).

**What it does beyond the check:** the row asks only that a pytest argv is
not killed. The build also (a) anchors identity to ROOT, which closes the
test-run vector and stops a copy tree's manager from killing the live tree's
processes and vice versa; (b) catches `-m scripts.loop_x` ghosts, which the
substring pattern MISSED (26 of 360 worlds — it names `loop_x.py`, and the
module form contains no `.py`); (c) refuses a reused pid; (d) records every
kill; (e) reports UNRESOLVED processes instead of guessing.

**Before adopting — the standard checks:**

* *Reused holdout / hindsight labels:* none — the truth label of every world
  is the interpreter's own execution, taken after the rule was fixed; the
  worlds are drawn from a seeded grammar, never from the rule.
* *Small N per cell:* every shape has ≥ 9 worlds per seed (the report's
  `shapes_loop_vs_not`); the live leg is exact, five processes per run.
* *Uncounted trials:* the rules compared are six, all reported, all on the
  same worlds; no rule was tuned to the worlds.
* *Cost differences:* psutil enumeration replaces one PowerShell spawn per
  call; no new cost on the trading path (this is orchestration).
* *A settled ruling it re-opens:* none — CL-123's provisional registration
  and the B-079 ghost-pattern rule are kept (every LOOPS script stays in the
  fallback pattern; the three tests pinning it pass unchanged).
* *An existing module it duplicates:* `tools/capability_inventory.py --check`
  for "process identity", "cmdline", "psutil", "ghost", "argv" — none parses
  an interpreter command line; `runtime/account_lock.py` holds pids for its
  own lock and never identifies a foreign process.
* *Dependency:* psutil was ambient (installed, undeclared); now declared in
  `requirements.txt`. Without it the walker falls back to CIM — weaker
  (relative paths UNRESOLVED), never unsafe.

## §4 — The simulation (`scripts/mc_f69_ghost_identity.py`)

**The oracle is the interpreter.** A temp tree holds stub copies of every
`daemon_manager.LOOPS` script that print the file actually executed and the
arguments that reached `sys.argv`; each world is RUN, and every rule is
scored against what Python did. Seeds 7, 11 and the run day (20261013), 120
worlds each — **360 worlds, 118 of them true loops**. Record:
`artifacts/mc_f69_ghost_identity_2026-10-13.json`.

| Rule | False kills | Misses | Blind false kills (cwd unreadable) |
|---|---|---|---|
| **real** (`process_identity.loop_of`) | **0** | **0** | **0** |
| HEAD's substring pattern | 208 | 26 | — |
| first argument without a dash (the cluster note's wording) | 0 | 40 | — |
| basename only, no ROOT | 45 | 0 | — |
| relative path read against ROOT when cwd unknown | 0 | 0 | 20 |
| no standing-mode check | 53 | 0 | — |

Live leg (I4), real processes in a temp tree with the manager's ROOT
redirected: the two ghosts (absolute and relative path) are listed, killed
and recorded; the row's own case, a loop path passed as an argument and a
copy tree's loop keep running; the LIVE tree's walker lists none of them.
I3: a pid whose command line or create time changed is refused.

Six plants, each RED on its own invariant: `--plant-substring` (I1, I2, I4),
`--plant-first-nondash` (I1), `--plant-basename` (I1, I4),
`--plant-assume-root` (I2 only — it differs from the real rule only when
blind), `--plant-no-standing` (I1), `--plant-no-recheck` (I3).

**Agreement:** the three legs agree. The A sources say identify positively
and re-check at use; the interpreter's own grammar (A, replicated 360 times)
says what "the script" is; our measurement says the substring rule names
processes that are not loops and the live estate kills them; the simulation
says the reconciled rule disagrees with the interpreter on none of 360
worlds and is never wrong when blind. They disagree with the cluster note's
literal wording ("the first non-option argv"), which the simulation refutes
on 40 worlds — the intent is kept, the wording corrected.

## §5 — Honest limits

1. **Not run elevated.** The scheduled `ensure` runs elevated; every proof
   here ran unelevated in temp trees. The code path is identical; the
   visibility is not, and the E row above is the measurement owed.
2. **A ghost started with a relative path under an unreadable working
   directory is reported, not killed.** That is the fail-safe default and a
   regression in kill coverage only where HEAD would have killed it on a
   name. Not observed in any record: the ensure output was never logged.
3. **The 1-of-2 listing at station 1** shows the enumeration is a snapshot:
   a process started during the scan may be missed until the next cycle.
4. **`tests/test_decline_staleness.py`** now lists this module among the
   surface arrivals since 2026-10-08, beside two other sessions' modules;
   the scenario declines were re-read for process identity (only G1-1/G1-2,
   trading-state restart recovery, mention restart) and none is about it.
   The re-baseline is left to the session that reads all three.
