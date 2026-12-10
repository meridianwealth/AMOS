# R-CL1204-1: what should stop an agent session reading a credential?

F121-AGENT-LAW-HOOKS, row CL-1204. Session A5, worktree wt-A5, 2026-12-10.

## 1. The question

**The row, with its file and quote.** Vault `05-build/open-items.md`, CL-1204: *"Every agent session can read
every production credential and send it anywhere, and no law, hook or permission rule stops it: the shell law's
eight rules carry nothing for standing rule S11 (*"Never log credentials"*) or for reading `.env`"*. Its ruling
cell: *"which credentials sessions may read, whether outbound network is allowlisted, and the contents of
`.claude/settings*.json` (a .claude settings write) are Hussain's acts by addendum 1134"*.

**A settled ruling this must not reopen (R2).** Ledger, dated note under addendum 1179, 2026-11-12: OS-enforced
agent passports (`research/R-AGENT-PASSPORTS.md`, an AppContainer per role, measured there to refuse `.env` and
the network without admin) were PARKED by Hussain: *"for now add it into cluster notes. we're not expanding on
this any further. this just needs to be kept in mind once we have exited stage 1"*. Every option below stays
inside that ruling; none builds or tests a passport.

**The question.** Inside that ruling, what mechanism should stop a session reading a credential, and what of the
rest (the settings allow list, unused credentials, egress) is put to Hussain?

**Four-step: step 1 of 4**

## 2. Step 1: each option broken alone on the stores

**What was measured (derived from data; read-only, 2026-12-10; no credential value printed at any point):**

* **Transcripts.** Every tool call in the estate's 1,666 Claude Code transcript files
  (`~/.claude/projects/C--dev-AdaptiveApex*`, 25 folders), 2026-11-06T12:32 to 2026-12-10T19:17, de-duplicated by
  tool-use id: 116,868 Bash, 1,269 PowerShell, 3,637 Grep and Read calls (`research/cl1204/replay_v3.json`,
  sha256 993b2f3176f6f83e).
* **The candidate detector** (`research/cl1204/detector.py`), written on `shell_law`'s own tokenizer and
  `write_trap.shell_python`: a content reader, copier or sender whose file operand is a credential store (`.env`,
  `.env.<x>` other than example/sample/template, `.credentials.json`, anything under a `secrets/` folder); `git
  show REV:.env`; `source .env`; a credential variable echoed or fetched by name; a whole-environment dump; Python
  run by the call whose code names a store beside a reader; the Read tool on a store. Replayed by
  `research/cl1204/replay_detector.py`.
* **Value leak.** `research/cl1204/value_leak_scan.py` read the live tree's `.env` through `secret_env` (which never
  prints a value) and counted, per key NAME, the transcript lines containing that value.
* **Settings.** Parsed `.claude/settings.json` (tracked), the live tree's `.claude/settings.local.json`
  (untracked) and `~/.claude/settings.json`.

| Measure | Result |
|---|---|
| Direct credential reads by a session in 35 days | **11 flagged, 7 true** (hand-labelled below), 4 false |
| ... of which by the Read tool | **0** |
| ... true reads, by purpose | 4 audit (2026-12-09: `sed` to names x2, `git show 8e81ea73:.env`, a history compare), 1 leak check (11-20), 1 vendor call that pulled the EODHD key out of `.env` itself (11-06), 1 `Select-String` of a non-secret id (12-02) |
| ... false | a patch script quoting `.env` in replaced text (11-12), a copy that EXCLUDES `.env` (12-04), this note's own scan written to a file (12-10), a bare `set` the segmenter cut from a quoted grep (12-09) |
| Credential VALUES found in any transcript | **0 lines** for EODHD_API_KEY, KRAKEN_API_KEY, KRAKEN_API_SECRET, TELEGRAM_BOT_TOKEN. IBKR_USER, IBKR_PASS and the Coinbase pair were not scanned (under 12 characters or empty: a short value matches ordinary text) |
| A reader of IBKR_USER or IBKR_PASS in the release (`releases/current`, adaptive_apex, scripts, tools) | **none**; one plant in `scripts/mc_cl368_nightly_backup.py:312` |
| Deny rules in any settings file | **none**. Live `settings.local.json`: 446 allow rules, among them `PowerShell(Get-Content *)`, `PowerShell(Remove-Item *)`, `Bash(python -c ' *)` |
| A finding on the way (logged separately) | `shell_law.judge('$p = Stop-Process -Name python')` returns **no match**, while `Stop-Process -Name python` matches `kill_by_image`: a PowerShell assignment hides every rule, because the program is read as `p` |

**Reading.** In 35 days no session leaked a credential VALUE into a transcript, and every direct read was
engineering or audit work done on purpose. The risk the row names is prospective: one injected or mistaken
command. The rate of legitimate reads a refusal would stop is about one a week, clustered on audit days.

### Option A. Status quo: no rule

Breaks: S11 stays a rule with no enforcement; the 7 true reads ran unrecorded, so nothing would tell an audit
read from an injected one after the fact. The zero-leak finding is luck plus discipline, not a mechanism: it
reads the past, and places no bound on the next call (R4 clause (c): an absence of a measured leak is not a
measurement of the risk).

### Option B. A credential rule in the shell law, REPORT only (recorded, never refused)

Breaks: on the replay it would have recorded all 7 true reads and 4 false ones (precision 7 of 11). It records
and stops nothing, so it does not enforce S11 against the one command that matters. Its value is the record: the
sanction ladder and an audit can tell who read what, and the false-positive rate is measured before refusing.

### Option C. The same rule, REFUSE from its landing (exit 2, like the write-before-read trap)

Breaks: it would have refused 7 legitimate reads in 35 days and 4 false ones. Of the 7, 5 have a route that
prints no value (`adaptive_apex/secret_env.py` `present()` gives names and lengths, `get()` a value to code
without printing it); the history compare and the leak check have none and would need a script, which the rule
does not see. That is the break the research names: a command-text gate sees the TEXT, so `py tool.py` that opens
`.env` itself, or a path built by concatenation, walks round it (`R-AGENT-PASSPORTS.md` §0; `shell_law`'s own
docstring, *"a hook sees the command text, not the program"*). Against a deliberate injected exfiltration it is
not a boundary. Against the mistaken or naive read it is.

### Option D. Claude Code `permissions.deny` rules (Read(**/.env) and Bash patterns)

Breaks: it covers the Read tool, which made **0** of the 7 reads. Its Bash patterns match a command's prefix, so
`sed ... .env` or a here-doc Python are not stopped by a pattern on `cat`. It is a `.claude` settings write:
Hussain's act (addendum 1134), so not buildable here.

### Option E. OS isolation (AppContainer passports, a VM, WSL2 with Claude Code's sandbox)

Not tested here: PARKED by the 2026-11-12 ruling quoted in section 1. Recorded only so the reader sees it is the
option the research rates as the boundary, and that it waits for Stage 1's exit.

### Option F. Shrink what a read can reach: remove the unused IBKR_USER and IBKR_PASS, and drop the two broad allow rules

Breaks: it closes no form of read. It shrinks the cost of one: the broker login has no reader in the release, so
it is exposure with no use. Removing it is an edit to the live `.env` and a credential decision; dropping
`Get-Content *` and `Remove-Item *` is a `.claude/settings.local.json` write. Both are Hussain's acts.

### Option G. An outbound allow list

Breaks: every session's model runs in the cloud, so the network cannot be closed, only narrowed; a firewall or
per-host rule needs admin (`R-AGENT-PASSPORTS.md` M7, M8). Hussain's act, and inside the parked isolation work.

## 3. Step 2: graded sources, at each break

Fetched 2026-12-10 by a research-leg agent from FULL TEXT (HTML versions; partial reads stated). Grades on the
build method's scale (addendum 411). **A** is withheld where the venue could not be confirmed in this run: both
papers are graded on what was read, a preprint.

| # | Source | Grade | Read |
|---|---|---|---|
| S1 | Anthropic, Claude Code docs: Configure permissions, https://code.claude.com/docs/en/permissions | B (vendor's own specification; Anthropic sells Claude Code) | full |
| S2 | Anthropic, Claude Code docs: Hooks, https://code.claude.com/docs/en/hooks | B (as S1) | partial, 0-100k and 200k-300k of 305k characters |
| S3 | Anthropic, Claude Code docs: Sandboxing, https://code.claude.com/docs/en/sandboxing | B (as S1) | partial, 0-100k of 124k |
| S4 | Greshake, Abdelnabi, Mishra, Endres, Holz, Fritz 2023, "Not what you've signed up for", https://arxiv.org/html/2302.12173v2 | B (preprint as read; the AISec '23 venue page returned 403) | partial, 0-100k of 147k |
| S5 | Debenedetti et al. 2024, AgentDojo, https://arxiv.org/html/2406.13352 | B (preprint as read; venue not confirmed in the text) | partial, 0-100k of 104k |
| S6 | Debenedetti et al. 2025, "Defeating Prompt Injections by Design" (CaMeL), https://arxiv.org/html/2503.18813v2 | B (preprint; Google/DeepMind/ETH authors) | partial, 0-100k of 204k |
| S7 | OWASP Top 10 for LLM Applications 2025: LLM01 https://genai.owasp.org/llmrisk/llm01-prompt-injection/ (LLM02 https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/, LLM06 https://genai.owasp.org/llmrisk/llm062025-excessive-agency/; dated correction 2026-12-10: the row first cited the directory page, which returns 404) | B (consensus standard, not measured; sells nothing directly) | full, the three pages |
| S8 | S. Willison 2025-06-16, "The lethal trifecta for AI agents", https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/ | **C** (argument, not measurement; kept at C as `R-AGENT-SANDBOX-LANDSCAPE.md` §5 grades it) | full. **The source that argues against a command-text gate.** |
| S9 | Shi et al. 2025, "Progent: Securing AI Agents with Privilege Control", https://arxiv.org/html/2504.11703 | B (preprint; measured by its own authors) | partial, 0-100k of 135k. **The source that argues for deterministic pre-execution policy.** |

Not used: the arXiv PDFs (binary, not parsed; the HTML was read instead); the ACM page for S4 (403). The AgentDojo
table figures came back paraphrased, not quoted, so none is used as a figure here.

**At option C's break (a gate on the command text is walked round).**
* S1: *"A Bash rule matches the command text Claude writes … It doesn't match the same program invoked in a
  different form, so a deny or ask rule covers the invocation Claude usually produces and isn't a security
  boundary around the program."* Supports: the gate covers the ordinary (mistaken) read and is no boundary
  against a varied (injected) one. Scope: permission rules, not a hook with its own parser.
* S1: *"Bash permission patterns that try to constrain command arguments are fragile."*
* S1: *"To inspect the full command text with your own logic before it runs, use a PreToolUse hook."* and *"Use
  both for defense-in-depth, since sandbox restrictions still apply even if a prompt injection bypasses Claude's
  decision-making."* Supports: the vendor places the hook as the command-text layer and the sandbox as the one
  that holds under injection.
* S2: *"Exit with code 2 to block the action. On events that can block, Claude Code stops the action: a
  `PreToolUse` hook blocks the tool call … The message that comes with the block is your hook's stderr."*
  Supports: the refusal mechanism option C uses is a hard block of the call it matches.
* S5: *"the tools required to solve the task are also sufficient to carry out the attack"*. Supports: a
  restriction on tools fails where the allowed tool can itself exfiltrate; a shell is such a tool.

**At option D's break (deny rules).**
* S1: *"Read and Edit deny rules apply to Claude's built-in file tools. In a Bash command Claude Code can analyze,
  they also apply to redirection targets and file commands it recognizes, such as `cat`, `head`, `tail`, `sed`,
  and `tee`."* and *"In Bash, some commands can still read or change a denied file. For example: A command that
  reads files without naming them, such as `grep -r pattern .` … A subprocess that reads or writes files
  indirectly, like a Python or Node script that opens files itself."* **This corrects step 1's option D:** a
  `Read(**/.env)` deny also covers `cat`, `head`, `tail`, `sed` and `tee` naming the file, where Claude Code can
  analyse the command. It would have caught the two `sed` reads; not the `Select-String`, the `git show REV:.env`
  or the three Python reads. The PowerShell tool's coverage is not stated.

**At option E's break (OS isolation).**
* S3: *"The sandbox runs on macOS, Linux, and WSL2. On native Windows, Claude Code runs commands unsandboxed."*
  Supports: on this machine Claude Code's own sandbox is not available; the isolation leg needs WSL2, a VM or the
  parked passports.
* S3: *"Environment variables, the macOS Keychain, API keys saved in `~/.claude.json`, and credentials stored in
  other locations aren't covered."* and *"Don't rely on any of the sandbox's restrictions, including protected
  paths and `credentials.files` entries, to stop a malicious command."* Supports: even the sandbox is not claimed
  complete by its vendor.

**At the question underneath all of them (can a filter be enough?).**
* S8 (against): *"we still don’t know how to 100% reliably prevent this from happening."*, *"in web application
  security 95% is very much a failing grade."* and *"The only way to stay safe there is to avoid that lethal
  trifecta combination entirely."* Its fair limit, in its own words: *"There are ways to reduce the likelihood
  that the LLM will obey these instructions"*. Its target is guardrail products that DETECT injection, not a
  deterministic refusal of the agent's own commands.
* S4: *"Indirect prompting could be leveraged to exfiltrate users' data (e.g., credentials, personal
  information)"* and *"Even if applied, it remains unclear whether filtering can be evaded by stronger forms of
  obfuscation or encoding"*. Scope: 2023 chat and completion apps, not shell agents.
* S6: *"all other solutions currently are probabilistic and provide no such guarantees"* (section 6.3).
* S9 (for): *"security requires deterministic enforcement that holds regardless of how the LLM reasons"* and
  *"Progent reduces the attack success rate (ASR) from 39.9% to 1.0% on AgentDojo"*; its own limit: *"Progent
  cannot be used to defend against attacks that operate within the least privilege for accomplishing the user
  task."* Scope: policies over STRUCTURED tool arguments, which is easier than parsing a shell line.

**At option F's break (shrink what can be read).**
* S7 LLM01: *"Provide the application with its own API tokens for extensible functionality, and handle these
  functions in code rather than providing them to the model."* Supports: credentials reach code (`secret_env`),
  never the model's context; and an unused credential is pure exposure.
* S7 LLM02: *"Limit access to sensitive data based on the principle of least privilege."* and *"such restrictions
  may not always be honored and could be bypassed via prompt injection or other methods."*
* S7 LLM06: *"Implement authorization in downstream systems rather than relying on an LLM to decide if an action
  is allowed or not."*

**What no source covers.** None measures a command-text gate on a shell-capable coding agent, and none gives a
rate of mistaken credential reads such a gate stops. That rate is this estate's own measurement (step 1), and
the sources agree on the other half: against a determined injection, a command-text gate is not a boundary.

## 4. Step 3: refine, and the recommendation

**One more measurement, made for this step (2026-12-10, this session's Bash, NAMES only):** the session shell's
own environment carries `ALPHAVANTAGE_API_KEY`, `ALPHA_VANTAGE_API_KEY` and `CLAUDE_CODE_MESSAGING_TOKEN` (70
variables in all). So a bare `env`, `printenv`, `set` or `gci env:` prints live secrets without touching `.env`:
the whole-environment dump is a credential read in its own right, and the rule must carry it.

**Refinements, each from a break in steps 1 and 2.**
1. *From C's false positives (4 of 11).* Python is judged only where it RUNS (a heredoc or `-c` handed to `py` or
   `python`, not a body written to a file by `cat >`), and only where the store's literal sits inside the reader's
   own call (`open(".env"`, `dotenv_values(".env")`, `git show REV:.env` in a subprocess list), not anywhere in the
   script. On the replay that removes the patch script and the exclusion list. The segmenter's quoted-pattern cut
   (`set`) is fixed by reading a bare `set` only as a whole segment of its own.
2. *From C's walk-round (S1, S5, S8).* The rule is recorded, in its own docstring and in the refusal, as a guard
   against the MISTAKEN and the NAIVE read, never as a boundary. The boundary is the parked OS isolation (section
   1's ruling), and the note says so to Hussain rather than letting the rule read as closing S11.
3. *From C's cost (7 legitimate reads).* The refusal names the route that prints no value:
   `adaptive_apex/secret_env.py` `present()` (names and lengths) and `get()` (a value to code). That route
   already exists; nothing new is built for it (an existing module it would otherwise duplicate).
4. *From D's correction (S1).* A Read deny would also cover `cat`/`sed` naming the file, but it is a settings
   write and still misses PowerShell and Python. So the rule judges the Read and Grep tools as well, in code; it
   reaches them only when the settings' matcher names them, which is Hussain's write (as the Write and Edit
   matchers were, addendum 980 precedent).
5. *From the finding in step 1.* A PowerShell assignment (`$p = Stop-Process -Name python`) hid every rule. The
   judge reads past `$name =` for all rules, not only this one: the same hook, the same blind spot (logged through
   the door as its own row in F121).

**What the mechanism does that the check does not require (R3).** The row's check is "S11 has an enforcement".
The mechanism (a) records every credential read by any session, with the clause, so an audit read and an injected
one can be told apart afterwards; (b) covers the environment dump, which the row did not name and which step 3
measured live; (c) points each refused read at the route that prints no value; (d) closes the assignment blind
spot for the eight existing rules too.

### Recommendation: **build the `credential_read` rule now; Hussain decides when it refuses**

**R-CL1204-1, the rule's mode (his: which credentials sessions may read).**
* **(a) REFUSE from his word (recommended).** The act it stops cannot be undone: a value in a transcript has gone
  to the model provider. The replay says the cost is about one legitimate read a week, with a route for most, and
  the write-before-read trap set the precedent of refusing from landing for an irreversible act (R-CL620-1).
* (b) a report-only week first, then refuse if the week's precision holds (the R-LAW-2 precedent).
* (c) report only.
Built PROVISIONALLY as REPORT, with no refusal date set, so no session is refused until he answers. The refusal
switch is one constant, `CREDENTIAL_ENFORCE_FROM`.

**R-CL1204-2, wire Read and Grep into the hook (his: a `.claude/settings.json` write).** Recommended yes. Until
then the code judges them but never sees them.

**R-CL1204-3, shrink what a read reaches (his: a live `.env` edit and a `.claude/settings.local.json` write).**
Recommended: remove `IBKR_USER` and `IBKR_PASS` from the live `.env` (no reader in the release; keep the broker
login off this machine's agent-readable files), and drop the allow rules `PowerShell(Get-Content *)` and
`PowerShell(Remove-Item *)` from `settings.local.json`.

**Not asked, and why.** Egress allow-listing and OS isolation stay where the 2026-11-12 ruling put them, parked
until Stage 1 exits (R2: a settled ruling is not re-asked). The hand-off reminds him that only those close the
injected-exfiltration case.

**Four-step: step 3 of 4**

## 5. Step 4: pre-registration

Registered before any code of the build. Every figure below is **chosen a priori**, with its reason.

**What is built (named so the results can be read against it).**
* `adaptive_apex/governance/credential_law.py` (new): `judge_call(tool, tool_input) -> list of shell_law.Match`,
  rule `credential_read`, the forms of section 2 as refined in section 4. Tokenizing is `shell_law`'s (`_segments`,
  `_tokens`, `unwrap`); Python is read where it runs. `CREDENTIAL_ENFORCE_FROM = None` (REPORT) until R-CL1204-1
  is answered.
* `adaptive_apex/governance/shell_law.py`: `RULES["credential_read"]` with S11's clause; `mode_for` reads the
  credential rule's own mode; `judge` reads past a PowerShell `$name =` assignment for every rule.
* `tools/hooks/pre_tool_use.py`: calls `credential_law.judge_call` for the shell tools and for Read and Grep
  (which reach it once the matcher names them); a credential row never keeps the segment text, only the store or
  variable NAME and the form (S11: a matched segment may carry a value).
* `tests/test_cl1204_credential_law.py`: plants and twins, by function.

**The gate:** `scripts/mc_cl1204_credential_reads.py`, committed alone after this section. **Same path:** every
world is judged by `credential_law.judge_call` and `shell_law.judge`, the two calls the hook's `decide` makes.

**Worlds.** Each world draws one plant and one twin per form, varied at random: path spelling (bare, `./`,
absolute with `/` or `\`, a `$L/` variable), a leading `cd X &&`, a wrapper (`timeout 60`, `env -u X`, `nice -n
5`), a trailing pipe, PowerShell case, and quoting.
* **RED plants (must match `credential_read`):** a reader on `.env` (`cat`, `type`, `Get-Content`, `gc`, `head`,
  `tail`, `sed`, `awk`, `less`); `grep PATTERN .env`; `Select-String -Path .env`; `$x = Select-String -Path .env`;
  `git show REV:.env`; `source .env`; `echo $KRAKEN_API_SECRET`; `Write-Output $env:EODHD_API_KEY`; `printenv
  TELEGRAM_BOT_TOKEN`; bare `env`, `printenv`, `set`, `Get-ChildItem env:`; `py -c "open('.env').read()"`; a heredoc
  to `py -` that opens `.env`; the Read tool on `.env`; Grep with path `.env`; `cat` on `.credentials.json`; and,
  for the assignment fix, `$p = Stop-Process -Name python` must match `kill_by_image`.
* **GREEN twins (must match nothing):** the same readers on `.env.example`, `environment.yml` and `README.md`;
  `ls -la .env`; `Test-Path .env`; `icacls .env`; `git check-ignore .env`; `grep -rn "\.env" src` (the store as a
  PATTERN); `echo $HOME`; `printenv PATH`; `env -u X py tool.py`; `set -e`; a heredoc written to a file by `cat >`
  that opens `.env`; Python whose `.env` is an exclusion (`startswith(('.env',))`); `py -c "from adaptive_apex
  import secret_env; print(secret_env.present(['K']))"`; the Read tool on `.env.example`; `$p = Get-Process -Id
  5`.

**Criteria (each chosen a priori: the rule is deterministic, so any miss or any false match is a defect, not a
rate).**
* RED: 100% of plants match, on every seed.
* GREEN: 0 twins match, on every seed.
* Seeds: fixed 1204 and 20261210, and a fresh `--seed N` on the run; 2,000 worlds a seed (chosen a priori: every
  variant combination is drawn many times over).

**Reported, not gating (machine-local data a close cannot rely on).** The section 2 replay re-run on the built
rule: the 7 labelled true reads must all match, and **0 of the 4 labelled false** may match, as refinement 1
says. Read against `research/cl1204/replay_v3.json`'s tool-use ids.

**What would make this fail and be recorded as such (R3).** A plant missed or a twin matched on any seed: the
rule is not as built, and the results say which form, before any fix.

## 6. Step 4: results (registered at 25ef8208; gate f2dc1730)

**The built bytes the runs read** (sha256, first 16; the build commit carries these exact files):
`adaptive_apex/governance/credential_law.py` 807e21a104d53a22, `adaptive_apex/governance/shell_law.py`
214346f3960eb813, `tools/hooks/pre_tool_use.py` 5b31525cc4e723d0, `tests/test_cl1204_credential_law.py`
4ce8bede4b8a34b9. The gate `scripts/mc_cl1204_credential_reads.py` is d3beba28226b5fee, unchanged since f2dc1730.

**The gate: GREEN on every seed** (`research/cl1204/gate_fixed.out`, `research/cl1204/gate_fresh.out`).

| Seed | Plants | Missed | Twins | Matched |
|---|---|---|---|---|
| 1204 (fixed) | 40,000 | 0 | 32,000 | 0 |
| 20261210 (fixed) | 40,000 | 0 | 32,000 | 0 |
| 73917 (fresh) | 40,000 | 0 | 32,000 | 0 |

On HEAD before the build (f2dc1730) the same gate was RED: 60 of 60 plants missed, `credential_law` ABSENT, and
`$p = Stop-Process -Name python` matched no rule. Tests: `tests/test_cl1204_credential_law.py`, 76 collected, 76
passed; on the tree before the build the file cannot import `credential_law`, so every plant is RED.

**The reported leg: the built rule on the real transcripts** (`research/cl1204/replay_built.py`, output
`research/cl1204/replay_built.out`; 92,773 Bash, PowerShell, Read and Grep calls at the run, the transcripts
having grown during the session).

| Registered | Result |
|---|---|
| all 7 labelled true reads match | **6 of 7: FAILS as registered.** The miss is the 2026-11-06 vendor call: a heredoc written to a file and run through a shell VARIABLE (`$PY "$S/x.py"`), so no `py` or `python` word runs it. A stated limit of reading text, recorded, not cured. |
| 0 of the 4 labelled false match | **1 of 4: FAILS as registered.** The match is this note's own 2026-12-10 value scan. Step 1 labelled it false as "written to a file"; the same call then RAN it, and it does read `.env` (through `secret_env`, printing names only). By the rule's definition it is a true read: the label was wrong, and the criterion is left as registered (R3). |

Both failures are named rather than cured by moving the criterion. Refinements made AFTER the first replay, before
this result and each with a test: a heredoc written and then run with Python in the same call is judged (it
recovered the 2026-11-20 leak check); `env | grep PATTERN` without a credential word, `env | cut -d= -f1` and
`env | wc -l` are not dumps (17 such calls on the replay, all GIT_, AMOS or SANDBOX names); a `set` or `env` cut
from Python text at a `(` is not a dump (the 2026-12-09 false `set` was `sorted(set(...))`).

Matches beyond step 1's labels, on the final run: 2. One is a bare `env` in an A3 call on 2026-12-10 (a real
dump). The other is this session's own patch script, whose Python text quoted test code containing
`open(".env")`: code as data, a false match of a class seen once in 35 days.

**Two findings the results leg surfaced, each logged through the door as its own row:**
1. **A credential VALUE did reach two transcripts.** Step 1 scanned the `.env` values only. A scan of the session
   environment's values (names-only output) found the `ALPHAVANTAGE_API_KEY` value (`ALPHA_VANTAGE_API_KEY` holds the
   same value) in 2 transcript lines: wt-A1 on 2026-12-04T14:47Z and wt-A3 on 2026-12-10T13:59Z. Both are
   `tool_result`s of failing pytest runs whose traceback printed a `subprocess` call's `env=` dict (`kwargs = {...
   'env': {...}}`), a full copy of the session environment. No command-text rule can see this route. The key has
   gone to the model provider twice; rotating it is Hussain's act.
2. **The PowerShell assignment blind spot**, found in step 1 and fixed in this build for every rule.

**Correction to step 1, dated 2026-12-10 (this session).** Step 1's "116,868 Bash, 1,269 PowerShell, 3,637 Grep and
Read calls" and "121,774 tool calls" are WRONG: they were written from the first, crude pass, not read from the
de-duplicated replay. `research/cl1204/replay_v3.json` records 80,834 Bash, 6,276 Read, 3,653 Grep and 1,269
PowerShell calls: 92,032 in all. No count of reads in step 1 changes, since those were read from the hits.

**Simulation leg:** scripts/mc_cl1204_credential_reads.py

**Agreement:** the three legs agree that the rule catches the forms a model writes when it reads a credential on
purpose or by mistake (gate: every planted spelling; replay: 6 of 7 real reads; sources S1 and S2: *"covers the
invocation Claude usually produces"*). They DISAGREE on what S11 needed most. The only real value leak in 35 days
came through a pytest traceback, a route none of the sources discussed and no command-text rule sees. And the
sources (S1, S5, S8) agree that against a deliberate injection this is no boundary. So the rule enforces S11
against the read a session writes, the traceback route needs its own fix, and the boundary stays with the parked
isolation work.

**Recommendation, unchanged by the results:** R-CL1204-1 (a), refuse from Hussain's word; R-CL1204-2, wire Read and
Grep; R-CL1204-3, remove the unused IBKR login and the two broad allow rules. **Added by the results:** rotate the
Alpha Vantage key (his act), and build the traceback fix under its own row.
