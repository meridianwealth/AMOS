# R-CL1387: a failing test printed the session's credentials

F121 / CL-1387, session A5, worktree wt-A5, 2026-12-11. Built PROVISIONAL past CL-1204's open rulings (claim
at 1fbc6563, `--provisional research/R-CL1204-credential-reads-four-steps.md`). Every figure below is
"measured on this tree" or names its source; no new number enters a decision path.

## Route

The defect claim, with its file and quote. `vault 05-build/open-items.md` row CL-1387: *"pytest's long
traceback shows a `subprocess` call's `env=` argument, a full copy of the environment, so the Alpha Vantage
API key's value reached two session transcripts"*. The code that hands the environment on:
`adaptive_apex/governance/git_env.py` `scrubbed`: *"env = dict(os.environ if base is None else base)"*, and
`conftest.py` dropped only GIT_* (*"the process drops every GIT_* variable but git's harness keep-list"*).

R4's steps, in order:
1. **Our own data.** research/R-CL1204-credential-reads-four-steps.md section 6 (2026-12-10) measured the two
   transcript lines, both `tool_result` rows of failing pytest runs whose traceback read
   `kwargs = {... 'env': {... 'ALLUSERSPROFILE': ...`. That answers whether the leak happened: it did.
2. **The failing thing's own docstring.** `credential_law.py`: *"It reads the TEXT a model wrote"*. The
   credential rule cannot see output, by its own account. That is a declared gap, and by clause (c) it
   explains why no measurement covered this route, not that the route is safe.
3. **Provenance and scope.** pytest's own source (section on Research below) prints frame arguments in long
   style. Reproduced on this tree at 1fbc6563: a fake `AAA_PLANT_API_KEY` value appeared in a child pytest's
   failure output.
Step 3 answered: the defect is real, and its mechanism is the argument repr, not `--showlocals`.

## Differential

Three candidate gaps, and what separates them:
- **G1. The suite process holds credentials it never needs.** Evidence: a names-only scan of `tests/` found
  no test that reads a real credential. EODHD_API_KEY and TELEGRAM_BOT_TOKEN appear only as `delenv` or as
  fake values. Every child inherits the parent's credentials.
- **G2. The report shows text nobody filtered.** pytest's `repr_args` uses `saferepr` of every argument.
  Nothing between the frame and the transcript scrubs a value.
- **G3. Child environments are copied whole** (`git_env.scrubbed`, `env=dict(os.environ)` at many sites).
  Fixing this one helper would miss every other site that copies `os.environ`. What separates G3 from G1:
  removing credentials at the source covers every copying site at once.

G1 is the root, and G2 the backstop for a value that comes back by another road (code under test re-reading
`.env`). G3 is rejected as the fix locus, because a per-helper fix covers one site of many.

## Gap

Missing: any step that keeps credentials out of the test process and out of its reports. What the system
does today without it: the suite inherits the session's environment whole (ALPHAVANTAGE_API_KEY,
ALPHA_VANTAGE_API_KEY, CLAUDE_CODE_MESSAGING_TOKEN on 2026-12-11), every child copies it, and pytest's long
traceback prints a failing call's `env` argument into the session.

What the mechanism does that the check does not require: it withholds EVERY credential-named variable (the
credential rule's own name test, `secret_var`), not only the Alpha Vantage key. So no child process of any
test can hold one, whatever it prints and however it fails. It also scrubs captured stdout and stderr, not
only the traceback. And it scrubs values that came back from the live tree's `.env`.

## Classification

Not money, not a venue order, not the universe or compliance, not a §51 or §46.3 amendment, not an
append-only rewrite, not an external send. No new number enters a decision path:
`credential_law.SCRUB_MIN_LEN = 6` repeats `alerts/content.py` `MIN_SECRET_LEN` (same reason: a
one-character value would rewrite every report), and it applies to test reports only. The build is
PROVISIONAL because its cluster is ruling-held by CL-1204 (R-CL1204-1..3). None of those three questions is
re-opened here.

## Pre-mortem

Assume this fix failed in a month. Why?
1. **A test needs a real credential** and now skips or fails. Checked: none reads one (Differential). A
   future live-vendor test would have to set its own value.
2. **The credential has a name the rule does not read as one** (e.g. `AV_APIKEY`). It would then be neither
   withheld nor scrubbed. This is a stated limit, and the name list is the credential rule's to grow.
3. **A transformed value** (base64, URL-encoded) defeats the scrub. GitHub's own docs say masking is "not
   guaranteed" for that reason. That is why removal, not masking, is the primary mechanism.
4. **Output outside pytest.** A tool's own `print(env)`, or a non-pytest traceback (CPython prints no
   arguments), is outside this fix. Stated limit.
5. **xdist.** Workers inherit the controller's already-withheld environment. The controller scrubs reports
   in its own `pytest_runtest_logreport` (`tryfirst`) before any reporter keeps the text.

## Research

| Grade | Source | What it says | Scope |
|---|---|---|---|
| A | pytest `src/_pytest/nodes.py` (main) (tool's own source) | `_repr_failure_py` maps `"auto"` to `"long"` for the drawn entries, and calls `getrepr(funcargs=True, ...)`. `truncate_args` holds unless verbosity > 2 | main branch, not pinned to 9.0.3; reproduced on 9.0.3 here |
| A | pytest `src/_pytest/_code/code.py` | `reprargs = self.repr_args(entry) if not short else None`; `saferepr(argvalue)` for every argument | arguments truncated by default, so only an early-sorting key leaks (the measured leak: ALPHAVANTAGE sorts right after ALLUSERSPROFILE) |
| A | docs.pytest.org how-to/output | `--tb=auto`: "long tracebacks for the first and last entry" | the docs never say that arguments print |
| A | MITRE CWE-532 (taxonomy) | "Do not write secrets into the log files." | not specific to tests |
| A | MITRE CWE-526 | "If the environment variable is not necessary ... remove it entirely, or clear it" | the basis for withholding |
| A | OWASP Logging Cheat Sheet (community standard) | keys "should be removed, masked, sanitized" | allows masking as a second line |
| A | GitHub Actions secure-use docs (vendor on its own tool) | "automatic redaction is not guaranteed"; transformed values must be registered | the reason masking is only the backstop |
| A | tox config reference | `pass_env`: variables passed to the env; isolation by default implied (not quoted verbatim) | the same model: a test process gets only what it needs |
| A | **DISSENT** OWASP Secrets Management Cheat Sheet | env vars "may be included in logs or system dumps ... not recommended", with risk via "child-process inheritance" | says the CARRIER is wrong: secrets should not live in the session environment at all |
| B | **DISSENT** Trend Micro research, 2022 (sells security products) | "avoid storing secrets in environment variables completely" | inheritance and memory, not logs |
| C | 12factor.net/config (opinion) | config, credentials included, belongs in env vars | the position the dissent argues against |

The sources were found and graded by a research-leg agent on 2026-12-11, with each primary page fetched
directly.

## Reconciliation

- **The code** (what runs) holds the credential in the suite's process and copies it into every child.
- **The vault** (what was ruled) has S11, *"Never log credentials"*, and CL-1204's rule over command TEXT.
  Which credentials SESSIONS may read is R-CL1204-1, still Hussain's.
- **The research** says remove first and mask second, and the dissent says to move the carrier.

Where they disagree: the dissent is right that the session environment should not carry the key, but moving
the carrier (a secret manager, or not exporting the key to session shells) is a settings and operations act
that belongs to Hussain under R-CL1204-1 and his rotation of the Alpha Vantage key. This build closes the
route in the suite, which is engineering's, and leaves the carrier question where it is ruled to sit.

## Measured on this tree

At 1fbc6563, with `tests/test_cl1387_suite_withholds_credentials.py` run against an archived copy of HEAD:
both plants RED (the fake value was printed), the twin GREEN, 4 failed and 1 passed. On the fix: 5 passed.
Session environment names that `secret_var` reads, 2026-12-11: ALPHAVANTAGE_API_KEY, ALPHA_VANTAGE_API_KEY,
CLAUDE_CODE_MESSAGING_TOKEN (names only; no value printed).

## Simulation

**Simulation leg (planted run):** tests/test_cl1387_suite_withholds_credentials.py

Not owed: no figure, threshold or policy in a decision path moves. The check is the deterministic replay
above (plants on HEAD and on the fix). Scenarios the research covered: transformed values (not caught,
stated limit 3), structured output (scrubbed through `str(longrepr)`), and child inheritance (caught by
withholding).

## Break-test before adopting

Reused holdout: none. Hindsight labels: none. Small N: the plant is deterministic. Uncounted trials: one
repro miss (the first sentinel sorted late and was truncated away), recorded here. Cost differences: about
5 s for the child runs. A settled ruling re-opened: none (R-CL1204-1..3 untouched). An existing module
duplicated: none. `secret_var` and `content.scrub` and `content.secret_values` are reused, not copied.

**Agreement:** all three legs agree that removing the credential from the test process is the primary
remedy and masking is a backstop (CWE-526, GitHub's "not guaranteed", and the replay). They DISAGREE on
scope: the dissent says the session environment should never carry the key at all. That part is left to
Hussain's R-CL1204-1 and his key rotation, and is not decided here.
