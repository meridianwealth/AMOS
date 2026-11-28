# R-CL768 — the shell law reads a forbidden form behind a wrapper that takes options (F121-AGENT-LAW-HOOKS, CL-768)

Session A5, worktree wt-A5, base d1a92fb1, 2026-11-19. Handed by the dispatcher at A5's close submit of
F160 (F160-20261118T200456Z-269), from batch B-6b (Hussain, 2026-11-18: "yes").

## 1. Route (R4)

The claim, with its file and quote. The vault row CL-768 (`05-build/open-items.md`, at vault HEAD):
"`judge` takes the program from `_program`, which skips only argument-less wrappers (`_WRAPPERS`), so
`timeout 60 git stash` reads as the program `timeout` and no rule is matched."
The code at d1a92fb1, `adaptive_apex/governance/shell_law.py` `_program`:
"while i < len(toks) and (_ENV_ASSIGN.match(toks[i]) or _base(toks[i]) in _WRAPPERS): i += 1".

- Step 1, our own data: the transcripts (section 4). They hold 2,101 calls led by a wrapper.
- Step 2, the failing thing's own docstring: `_program` says "The program and its arguments, past env
  assignments and wrappers". It claims to get past wrappers, and it does not get past `timeout`.
- Step 3, provenance and scope: R-LAW-2 (addendum 941) rules the forms "on the full command text". It
  excludes nothing about wrapping. The only excluded thing is "a program that runs git itself".
- Step 4, who consumes: `tools/hooks/pre_tool_use.py` calls `SL.judge` (it refuses and records) and
  `SL.write_forms` (CL-763's role lane). `scripts/mc_f121_agent_law.py` is the gate.
- **Answered at step 2, clause (a).** The docstring says "past wrappers", and the code passes only name-only
  wrappers. CL-763's own docstring (`_past_timeout`) already names the same blind spot in `judge`. The claim
  SURVIVES, and it is wider than the row says (section 2).

Reproduced on d1a92fb1, before any edit (scratchpad repro768.py). 'git stash' gives git_stash. Each of
these gives [], meaning no rule matched:

- 'timeout 60 git stash'
- 'timeout -k 5 60 git stash'
- 'env -u FOO git stash'
- 'env -i git stash'
- 'sudo -u x git stash'
- 'nice -n 5 git stash'
- 'nice git stash'
- 'time -p git stash'
- 'exec -a x git stash'
- 'stdbuf -oL git stash'
- 'ionice -c3 git stash'
- 'xargs git stash'
- 'command -p git stash'
- 'timeout 60 bash -c "git stash"'
- 'GIT_DIR=x timeout 5 git clean -xfd'

'nohup git stash' gives git_stash, because `nohup` takes no options.

## 2. Differential

- **G1 (the row): `timeout` alone.** `judge` lacks CL-763's `_past_timeout`. Evidence against stopping here:
  the reproduction above. `env -u`, `nice -n`, `time -p`, `sudo -u`, `xargs` and `stdbuf` are blind in
  exactly the same way.
- **G2: every wrapper that takes an option or an operand.** `_program` skips a wrapper's NAME, never its
  OPTIONS, so the first option becomes "the program". Wrappers missing from the set (`nice`, `xargs`,
  `stdbuf`, `ionice`, `timeout`) are blind even when bare.
- **G3: a wrapper that hands on a command line, or moves the folder.** `env -S "git stash"` and
  `Start-Process -FilePath cmd -ArgumentList '/c git stash'` pass the command as ONE argument.
  `env -C DIR` and `Start-Process -WorkingDirectory DIR` change the folder git acts on. So even a correct
  program name would judge the wrong tree.
- **What separates them:** the reproduction refutes G1 as the whole gap. G3 is a real subset: the replay
  shows 24 Start-Process calls in this estate, most with `-FilePath cmd -ArgumentList '/c ...'`.
- **Two readers, one blind spot:** `write_forms` had its own timeout-only fix (`_past_timeout`, CL-763), and
  `judge` had none. Two unwrappings of the same text can only drift apart.

## 3. Research (graded)

The research leg was run 2026-11-19 by a research-leg agent. Every source was fetched in that run.
Manuals and standards are the vendor's own specification of its own tool. The A–E scale grades claims of
fact about practice, so a manual's syntax is graded A here: it is the definition, not a claim about it.

| Grade | Source | Quote relied on | Scope |
|---|---|---|---|
| A | POSIX XBD 12.2, Utility Syntax Guidelines (pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap12.html) | Guideline 10: "The first -- argument that is not an option-argument should be accepted as a delimiter indicating the end of options." Implementations "shall also permit applications to specify the option and option-argument in the same argument string." | These are guidelines. Attached values (`-n5`, `-oL`) must be expected. |
| A | GNU coreutils, timeout invocation (gnu.org/software/coreutils/manual/html_node/timeout-invocation.html) | "timeout [option]... duration command [arg]..." Value options: `-k`/`--kill-after=`, `-s`/`--signal=`. | GNU's timeout only. |
| A | GNU coreutils, env invocation (gnu.org/.../env-invocation.html) | value options `-u`/`--unset=`, `-C`/`--chdir=`, `-S`/`--split-string=`, `-a`/`--argv0=`; "The first operand that does not contain the character '=' specifies the program to invoke." | `-S` puts the command inside ONE argument. |
| A | POSIX nice, nohup, time, command, exec, xargs (pubs.opengroup.org/onlinepubs/9799919799/utilities/) | "nice [-n increment] utility"; "nohup utility"; "time [-p] utility"; "command [-p] command_name", where `-v`/`-V` mean "do not invoke command_name"; "xargs [-prtx] [-E eofstr\|-0] [-I replstr\|-L number\|-n number] [-s size] [utility]" | Bash's `exec -a` was not fetched (unsourced). It is included from bash's own `help exec`. |
| A | util-linux ionice (man7.org/linux/man-pages/man1/ionice.1.html) | "ionice [-c class] [-n level] [-t] command"; with `-p`, `-P` or `-u` it acts on running processes | With `-p`, `-P` or `-u` it runs NO command. |
| A | sudo manual (sudo.ws/docs/man/sudo.man/) | value options `-a -C -c -D -g -h -p -R -r -t -T -u -U`; "The -- is used to delimit the end of the sudo options." | `-h` alone means help. |
| A | Microsoft, timeout (learn.microsoft.com/.../windows-commands/timeout) | "Pauses the command processor for the specified number of seconds." "timeout /t <timeoutinseconds> [/nobreak]" | The NAME `timeout` is two programs here. |
| A | Microsoft, Start-Process (learn.microsoft.com/.../start-process) | `[-FilePath]` at position 0 (aliases PSPath, Path), `[-ArgumentList]` at position 1 (alias Args), aliases `saps` and `start`; "The cmdlet joins the array into a single string" | Splatted arguments (`@opts`) are not in the text. |
| B | Anthropic, Claude Code permissions (code.claude.com/docs/en/permissions). The seller: Claude Code subscriptions and API usage. | "The stripped wrappers are `timeout`, `time`, `nice`, `nohup`, and `stdbuf`, plus the shell builtins `command` and `builtin`"; "Stripping applies only when `xargs` has no flags"; "A deny or ask rule matches past any leading assignment" | A practitioner doing the same job: it strips the option-taking wrappers before matching a deny rule. `env` and `sudo` are not on its list. |
| B | The same page, arguing the OTHER way | a deny rule "isn't a security boundary around the program"; `bash -c 'rm -rf build/'` and `git -C . push` are named as forms a deny rule does not stop | A text deny-list is bypassable whatever its wrapper handling. |
| C | Bashfuscator README (github.com/Bashfuscator/Bashfuscator), an offensive tool that sells nothing | it produces code that "at runtime evaluates to the original input" with "the ability to bypass static detections" | The author's own claim. No measurement is given. |
| C | Outrata, Polak, Kopp, arXiv:2408.02637, read to abstract depth only (a preprint, not shown to be peer-reviewed) | "This variability forces most security solutions to create an exhaustive enumeration of signatures for even a single pattern." | About malware command lines. |
| E | A wrapper-and-option corpus run against the parser | — | Done here as the replay (section 4, section 9). |

**Agreement:** the manuals agree on one shape: wrapper, then options (some taking a value, attached or
separate, ended by `--`), then for timeout one operand, then the command. A parser that knows each
wrapper's value-taking options can reach the command. The B practitioner does the same for the five common
wrappers, and the A manuals add `env -u/-C/-S`, `sudo -u` and Start-Process, which this estate actually
types (section 4). **Disagreement:** the B and C sources say no text reader is complete. That is the limit
R-LAW-2 already carries ("a hook sees the command text, not the program"). It argues for stating the limit,
not for skipping the wrappers this estate types.

## 4. Own measurement (measured on this tree; the store is the transcripts)

`research/R-CL768-replay.py` read every Bash and PowerShell call in this project's Claude Code transcripts
(`~/.claude/projects/*AdaptiveApex*`, de-duplicated by file, time and text), using the code at d1a92fb1:

- **72,283 calls and 443,559 segments.** 2,101 calls (2.9 %) have a segment that a wrapper leads.
- The leading wrappers, counted by segment: timeout 1,680; time 421; xargs 83; env 83; Start-Process 26;
  nohup 3. No other candidate (sudo, nice, stdbuf, ionice, exec, watch, setsid, flock and others) leads a
  segment in this estate.
- The forms typed: `timeout N py ...` (865 calls); `time py ...`; `env -u GIT_DIR [-u ...] git worktree|add|init
  ...` (git behind `env -u`, blind on HEAD); `xargs grep|cat|sed|sh -c`; and
  `Start-Process -WindowStyle Hidden -FilePath cmd -ArgumentList '/c ...'`.
- Of the 2,101 calls, only 4 had any match on HEAD.

## 5. Gap (R3)

**What is missing:** one reading of a simple command that gets past every wrapper this estate types, or its
manual defines, to the command that actually RUNS. That includes the wrapper's options and operand, a
command line it hands on whole, and a folder it moves to. **What the system does today without it:** the
first option or the duration becomes "the program". `judge` then matches no rule, so a ruled form runs
unrefused and leaves no row in `data/governance/shell_refusals.jsonl`. `write_forms` gets past `timeout`
only. **What the mechanism does that the check does not require:** the row names `timeout` alone. The
mechanism covers every option-taking wrapper from the manuals, Start-Process and `env -S`. It moves the git
target with `env -C`, `sudo -D` and `-WorkingDirectory`. It treats a wrapper that runs nothing (Windows
`timeout /t`, `command -v`, `ionice -p`) as the program itself. And it gives ONE unwrapping to both readers.

## 6. Classification

Governance tooling: the refusal hook's parser. It does not touch money, a venue order, the universe or
compliance, and it is not a §51 or §46.3 amendment, an append-only rewrite or an external send. It adds no
NEW number to a decision path. The forms and the clause are R-LAW-2's own, unchanged. It does move WHAT IS
REFUSED: since ENFORCE_FROM (2026-11-04) a match exits 2. **Provisional P1:** a ruled form behind a wrapper
refuses from landing, like the same form unwrapped, with no second report-only week. This is surfaced to
Hussain through amos-assistant. The evidence for it is the false-refusal count of section 9.

## 7. Pre-mortem

"Assume this fix failed within a month: why?"

1. **A false refusal stops sessions.** For example, an ordinary command behind a wrapper read as forbidden
   because an option value was taken as the program: `xargs -I{}` where `{` is a separator. Guarded by the
   ORDINARY x wrapper twins and by the after-replay's labelled diff (section 8).
2. **Two `timeout` programs.** Windows `timeout /t 5` read as GNU timeout would make `/t` the program.
   Guarded: an operand that is not a DURATION means it runs nothing.
3. **A wrapper not in the table** (`watch`, `setsid`, `flock`, `chrt`) stays blind. It is stated as a
   limit, and the replay's candidate list shows none of them in use here.
4. **A command line in an array.** The ArgumentList split on commas could cut an argument that contains a
   comma. Such a cut can only add or lose a match inside that one call, which the diff shows.

## 8. Pre-registration (committed BEFORE the after-fix replay is run)

The after-fix replay is `research/R-CL768-replay.py`, run with the fix, over the same folders. The two
outputs are compared by call key.

- **G1, nothing is lost:** no call that matched a rule on HEAD matches FEWER rules after the fix. Any lost
  match is a regression, and the fix does not land.
- **G2, each added match is labelled by hand** as TRUE (the wrapped command is a ruled form on the tree it
  names) or FALSE. The tolerance is the R-F121 replay's own: at most one FALSE per hundred added matches,
  and in any case **zero FALSE among `env -u ... git` and `timeout N py ...`**, the two forms this estate
  types most.
- **G3, the forms that run nothing stay unmatched:** zero added matches on a call whose wrapped segment is
  Windows `timeout /t` or `command -v`.
- A FALSE above the tolerance means the unwrapping is narrowed (that wrapper drops out of `_ARG_WRAPPERS`,
  and the limit is stated) and the replay is run again. Every run is reported here (uncounted trials).

## 9. Results (against the pre-registration at 1e3a7b9f)

One after-fix run (no re-runs, no narrowing), 2026-11-19, with the fix uncommitted in wt-A5. The scratchpad
files are replay768_before.json, replay768_after.json and diff768.py.

- After: 73,345 calls (1,062 newer than the before-run), 2,116 wrapped. The comparison is over the 2,101
  calls in both runs. The 15 new-only calls (sessions' calls made between the two runs) match nothing.
- **G1 PASS:** 0 calls lost a match.
- **G2 PASS, and it is VACUOUS:** 0 calls gained a match, so there is nothing to label and no FALSE.
  Stated as a finding, not a strength: **no wrapped call in this estate's transcripts hid a ruled form.**
  The exposure the row names is the HABIT. A wrapper leads 2.9 % of calls, and `env -u GIT_DIR` already
  wraps git. Behind such a wrapper every rule was off. No bypass on record is shown.
- **G3 PASS:** 0 added matches on Windows `timeout /t` or `command -v`.
- **The replay is sensitive, not blind.** It was checked by resolving every segment of the wrapped calls
  under the old and the new `_program` (scratchpad engage768.py, the old module from
  `git show d1a92fb1:...`). 1,146 of 7,776 segments now resolve to the program that actually runs. The
  largest groups:
  - timeout -> py: 900
  - timeout -> $PY or python: 103
  - xargs -> grep: 33
  - Start-Process -> cmd: 14
  - `-u` -> git: 10 (the `env -u ... git` calls)

  None of the 1,146 is a ruled form, which agrees with G2's zero.

## 10. Break-test before adopting (the seven items)

- *Reused holdout:* the plants are new and taken from the manuals and the replay's typed forms. The replay
  corpus did NOT tune the table: the table was written from the manuals before the after-run, and it was
  run once.
- *Hindsight labels:* there were none to apply (G2 is vacuous). The plants' expected rules are R-LAW-2's own.
- *Small N per cell:* `sudo`, `nice`, `stdbuf`, `ionice` and `exec` have N = 0 in this estate. They are
  covered by the manual and the plants only. That is said here, not hidden.
- *Uncounted trials:* one parser version and one after-run. The one test moved during the build (an xargs
  plant that held on HEAD by accident, because `{` is a separator) is pinned as a twin, with its reason.
- *Cost differences:* no cost path is touched.
- *A settled ruling it re-opens:* none. R-LAW-2's forms and clause are unchanged. The refusal reach grows
  to forms the ruling already names (P1, section 6, surfaced).
- *An existing module it duplicates:* CL-763's `_past_timeout` WAS a second, timeout-only unwrapping. It
  is now a thin call into `unwrap`, kept for `research/R-CL763-replay.py`, so there is one unwrapping, not
  two. `agent_roles.shell_command_writes` scans tokens anywhere in the text, so it is wrapper-blind by
  construction and needs no change.

## 11. Reconciliation (code, vault, research)

- **Code:** `_program` skipped wrapper names. CL-763 added a timeout-only skip for one reader.
- **Vault:** the row names `timeout` and states the four judgements.
- **Research:** the manuals define a common shape that a parser can follow. The B practitioner (Claude
  Code) strips the same family before matching a deny rule.
- **Where they disagreed, and why:** the vault row is NARROWER than the code's defect. The row was measured
  on the wrapper live-review types, so it is scoped to what was seen, not a stale document. The code's two
  readers disagreed with each other, which was an unbuilt intent: CL-763 drafted `judge`'s blind spot to
  the door instead of fixing it outside its row. The research's "no text reader is complete" is not
  overturned. It is R-LAW-2's own carried limit.

**Agreement:** all three legs agree that the wrapped form should be judged as the command it runs. They
DISAGREE on reach. The row says `timeout`. The manuals say every option-taking wrapper. The practitioner
says five wrappers plus bare `xargs`. The build takes the manuals' reach, because the estate types
`env -u` and Start-Process, which the row and the practitioner both miss.

## 12. Simulation leg

No figure, threshold or policy constant moves. The forms, the clause and ENFORCE_FROM are unchanged, so
no `scripts/mc_` gate is owed under step 13. The behavioural evidence is:

- the replay (sections 4 and 9), the drill's step-13 analogue for a parser: before against after on the
  estate's own 72,283 calls;
- the existing gate `scripts/mc_f121_agent_law.py`, re-run with the fix: GREEN, 9 of 9 invariants;
- `tests/test_cl768_wrapped_forms.py`.

The scenarios the research covered and the plants check:

- every option-taking wrapper;
- `--` as the end of options;
- attached values;
- Windows timeout;
- `command -v`;
- `ionice -p`;
- `env -S`;
- `env -C` and `-WorkingDirectory`;
- Start-Process positional, named, aliased and abbreviated.

Not covered, and stated as limits:

- splatted Start-Process arguments;
- cmd `start "title" cmd`, where the quoted title is lost to the tokenizer;
- `watch`, `setsid`, `flock`, `chrt` and `taskset`, which this estate never types;
- any program that runs git itself (R-LAW-2's own limit).
