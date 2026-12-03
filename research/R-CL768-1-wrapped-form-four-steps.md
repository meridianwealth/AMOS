# R-CL768-1: does a ruled form behind a wrapper refuse from landing, or get its own report-only week?

F121-AGENT-LAW-HOOKS, row CL-768. Session A5, worktree wt-A5, 2026-12-03.

The build is 6b543175 (ledger addendum 1328). It refuses a ruled form behind a wrapper from the day it landed,
PROVISIONALLY, as R-CL768-1 (P1). F121's close F121-20261119T124825Z-279 came back NOT_CLOSED on check A (F272 /
CL-1043): *"addendum 1328 rests on R-CL768-1, a self-resolved reading with no four-step note cited"*.
`adopt_authority.ruled_index` holds no ruling for R-CL768-1 (read 2026-12-03, it returns None), so Hussain never
ruled it. This note runs the four steps on it. The build's own note is `research/R-CL768-wrapped-forms.md`.

## 1. The question

**The row, with file and quote.**
- `adaptive_apex/governance/shell_law.py` before 6b543175: `_program` *"skips only argument-less wrappers"*, so
  `timeout 60 git stash` read as the program `timeout` and no rule matched.
- 6b543175 made `shell_law.unwrap` one reading of what a simple command runs. From that commit, a ruled form behind
  a wrapper is judged as the form, and since `ENFORCE_FROM` (2026-11-04) a match REFUSES.
- R-LAW-2 (ledger addendum 941, RULED by Hussain, *"yes"*): the hook *"runs REPORT-ONLY for one week from its
  landing, then exits 2 with the clause as stderr"*. `shell_law.py` carries it as `LANDED_ON = "2026-10-28"`,
  `ENFORCE_FROM = LANDED_ON + 7 days`.

**The question.** Is the wrapped reading a NEW rule, owed its own report-only week as R-LAW-2's hook was, or the
SAME rule read correctly, enforced at once?

**Four-step: step 1 of 4**

## 2. Step 1 — each option broken alone on the stores

**The stores** (both live, read-only, 2026-12-03; `research/measure_rcl768_1_options.py`, output
`research/rcl768_1/step1_measure.json`):
- `data/governance/shell_refusals.jsonl`, the live record of every R-LAW-2 refusal and report: 38 rows in all.
- This project's Claude Code transcripts (`~/.claude/projects/C--dev-AdaptiveApex*`), every Bash or PowerShell
  call, replayed through today's `shell_law.judge`.

**The window** is from LANDED = 2026-11-19, 6b543175's commit day (`git log --format=%cs -1 6b543175`), to today:
14 days. The wrapper set is `research/R-CL768-replay.py`'s CANDIDATES, chosen a priori in R-CL768 section 4. It
is not chosen here.

**Measured (derived from data):**
- **Refusal record.** 20 rows since LANDED: REFUSE 16 (all `write_before_read`) and REPORT 4. **0 rows are led
  by a wrapper.** In 14 days, no refusal and no report rested on the unwrapping.
- **Transcripts.** 28,835 shell calls since LANDED. **646** (2.2 %) lead a segment with a wrapper: timeout 552,
  time 93, xargs 48, env 3, command 1, Start-Process 1. Today's `judge` matches **0** of the 646.
- The build's own replay (addendum 1328), before LANDED: 2,101 of 72,283 calls wrapped, G2 0 (no wrapped call
  on record hid a ruled form).

So, across both replays (2,101 wrapped calls up to 11-19 and 646 from 11-19, at most 2,747, since calls on
11-19 itself can fall in both), a wrapped ruled form was typed **zero** times, and the unwrapping refused
nothing. Neither leg has a single positive.

### Option A. Refuse from landing (as built, P1)

- *What it costs on the stores:* 0 refusals made through the unwrapping in 14 days, so 0 false refusals.
- *What it buys on the stores:* also 0. No wrapped ruled form was typed, so A has prevented nothing that is on
  record.
- *Where it breaks:* a mis-unwrapping, an option value read as the program, refusing an ordinary call. The record
  shows none. The 145 ORDINARY-behind-a-wrapper plants in `tests/test_cl768_wrapped_forms.py` pin the parser, not
  live traffic.
- **Survives on the stores, on vacuous evidence.** No positive in either direction. Its case rests on the
  clause, not on a measurement.

### Option B. A report-only week for the wrapped reading (11-19 to 11-26)

- *What it would have recorded:* the record holds 0 wrapped rows in the window. A week of reports would have
  recorded **nothing**, so it would have produced no evidence for or against enforcing.
- *What it costs:* for the week, `timeout 60 git stash` or `env -u X git clean -x` would have landed. These are
  the very forms CL-167 names as deleting or rewinding an ignored live store. On the record that exposure was
  never used.
- *Where it breaks:* the week's purpose in R-LAW-2 was to see what the hook matches before it refuses. Measured
  here, it would have matched nothing. A week that cannot record a row cannot inform a decision. The window
  closed on 11-26, so taking B now changes nothing that runs.
- **Fails alone, as an evidence device.** On these stores it buys no information and keeps an exposure open.

### Option C. Refuse only behind the wrappers this estate types; report behind the rest

- Observed N > 0 since LANDED: timeout, time, xargs, env, command, Start-Process. Before LANDED, nohup (3).
  N = 0: sudo, nice, stdbuf, ionice, exec, builtin, start.
- *Where it breaks:* the forms and the clause are R-LAW-2's own. A ruled form behind `nice` or `stdbuf` is the
  same act as behind `timeout`. C reopens exactly the gap CL-768 closed, for the wrappers least watched.
- It also adds a second axis, the wrapper's history, to a law that judges the act.
- **Fails alone.**

### Option D. Refuse where the wrapper's options parse fully; report where an unknown option was skipped

- This targets A's one stated break: an option value misread as the program.
- *On the stores:* 0 wrapped matches, so D and A make identical decisions on all 646 calls. The difference lives
  only in calls nobody typed.
- *Where it breaks:* it needs a parse-confidence signal `unwrap` does not produce today. That is a build, with a
  new state to test, to cure a risk measured at 0.
- **Survives, but unsupported.** On these stores it is A with extra machinery.

**Summary of Step 1.** The stores separate none of the options by outcome: 0 wrapped refusals, 0 wrapped matches.
They separate them by what each leaves exposed. B and C leave a ruled form landing behind a wrapper. A and D do
not, and they differ only on calls never typed.

**Four-step: step 2 of 4**

## 3. Step 2 — graded sources, full text, at each break

Read 2026-12-03 by a research leg (web only; no store of ours). Each quote is verbatim from the page named. Where
a page could not be read, it is said, and the quote is marked second-hand. Grades follow addendum 411: **A**
peer-reviewed or a primary standard, **B** a vendor's own documentation of the product it sells (the product
named), **C** marketing or anecdote, **E** worth pre-registering.

| Grade | Source | Quote (verbatim) | Scope, and the break it bears on |
|---|---|---|---|
| B | OPA Gatekeeper docs, "Dry Run enforcement action" (open-policy-agent.github.io/gatekeeper/website/docs/violations/); sells nothing but documents its own dryrun feature | "When rolling out new constraints to running clusters, the dry run functionality can be helpful" ... "This allows constraints to be tested in a running cluster without enforcing them." Also: "By default, `enforcementAction` is set to `deny`" | NEW constraints, "can be helpful", not required. Silent on widening an enforced constraint's matching. Bears on B: dry run is offered for a new rule, and the default is deny. |
| B | Microsoft, Azure Policy safe deployment practices (learn.microsoft.com, policy-safe-deployment-practices); sells Azure Policy | "Configure the `audit` effect type by using *assignment overrides*." ... "Once you have successfully assigned the policy to all tiers using `audit` mode, the pipeline should trigger a task that changes the policy effect to `deny`". For a definition VERSION update, the same page stages by tier with no audit step: "validate that the compliance result is as expected" | New assignment: audit first. Updating an existing definition, the nearest analogue to widening a rule's matching: staged, NO audit step. Bears on A against B. |
| B | Microsoft Defender for Endpoint, ASR rules deployment, Step 1 (learn.microsoft.com/en-us/defender-endpoint/attack-surface-reduction-rules-deployment-test); sells Defender | "Typically, enable all ASR rules in **Audit** mode at the same time so you can determine which rules are triggered by everyday business activities." And: "you can typically enable the standard protection rules in **Block** or **Warn** mode without testing." | States what audit is FOR: false positives on legitimate activity. Some rules may skip it. No minimum period. Bears on B's purpose, and our replay of 646 legitimate wrapped calls is that same evidence. |
| B | Kyverno docs, "Failure Action" (release-1-18-0.kyverno.io/docs/policy-types/cluster-policy/validate/); documents its own Audit mode | "When the value is set to `Audit`, a policy violation is logged in a `PolicyReport` or `ClusterPolicyReport` but the resource creation or update is allowed." | Defines the mode only. No rollout recommendation found on the page. |
| A | Kubernetes, ValidatingAdmissionPolicy, "Validation actions" (kubernetes.io; page truncated at fetch) | "`Audit`: Validation failure is included in the audit event for the API request." | Mode definition only. |
| A | Kubernetes, enforce Pod Security standards with namespace labels, "Dry-run" (kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-namespace-labels/) | "It is helpful to apply the `--dry-run` flag when initially evaluating security profile changes for namespaces." | "Initially evaluating": the first application of a profile. Bears on B only for a NEW profile. |
| B | AWS Organizations, SCPs, "Testing effects of SCPs" (docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html); sells AWS | "AWS strongly recommends that you don't attach SCPs to the root of your organization without thoroughly testing the impact that the policy has on accounts." | No audit mode exists. Testing means staging by OU against lock-out. Not this case: our guard cannot lock out (it refuses one act and names the clause). |
| A | Saltzer & Schroeder 1975, "The Protection of Information in Computer Systems", I.A.3(b) Fail-safe defaults (web.mit.edu/Saltzer/www/publications/protection/Basic.html; only partly retrieved) | "Base access decisions on permission rather than exclusion." | **The other way:** fail closed. A design principle, not a rollout rule. A denylist hook is exclusion-based, the weaker form it warns of, which argues against leaving a known bypass open (B, C). |
| A | NIST SP 800-53 r5 SC-7(5) (second-hand, via csf.tools; the NIST PDF did not read) | "A deny-all, permit-by-exception network communications traffic policy ensures that only those system connections that are essential and approved are allowed." | **The other way**, network traffic only, no rollout sequencing. |
| B | OWASP Input Validation Cheat Sheet, "Allowlist vs Denylist" (cheatsheetseries.owasp.org); sells nothing | "Do not try to recognize every malicious string." | A denylist's matching is structurally incomplete. Bears on C and D: narrowing the match further adds bypasses. |
| A | Google SRE Workbook, "Canarying Releases" (sre.google/workbook/canarying-releases/) | "a majority of incidents are triggered by binary or configuration pushes" | Canary config changes in general. Warns that a too-small sample "doesn't provide a useful signal". Bears on B: a week that records 0 rows is such a sample. |
| A | Tang et al., SOSP 2015, "Holistic Configuration Management at Facebook" (second-hand, via blog.acolyer.org/2015/10/16/; the paper did not read) | "A config is associated with a canary spec that describes how to automate testing the config in production." | Every config change is canaried, automatically, in production. Does not tell a scope widening apart from a new rule. Bears on A's own test leg: our replay plus plants are that automated test. |
| E | none found | none | No source values an audit period that would record zero events, or fixes its length. Our own figure (0 of 646 wrapped calls matched, 0 wrapped refusals in 14 days) is pre-registered in step 4 as the evidence of record. |

**At each break:**
- **A** (refuse from landing). Azure's definition-version path stages without audit. Defender lets lower-risk
  rules go to Block "without testing". Saltzer & Schroeder favour failing closed. Against A: every vendor's
  first-rollout guidance (but for NEW rules).
- **B** (a report-only week). Audit exists to surface false positives on legitimate activity (Defender). The
  replay has already surfaced them over 14 days, a longer window than B's week, and found 0. SRE's small-sample
  warning applies to a week with 0 rows.
- **C** (typed wrappers only) and **D** (full parse only). OWASP's denylist incompleteness and Saltzer &
  Schroeder argue against narrowing the match. No source supports narrowing it by the wrapper's history.

**The sources agree** that audit-first is for a NEW deny rule, and that its product is false-positive evidence.
**They conflict** in principle (vendors: stage; Saltzer, NIST: fail closed), and no source addresses this case,
an enforced rule's matching widened. That is our reading, said as ours, not a source's.

**Four-step: step 3 of 4**

## 4. Step 3 — refine, and the recommendation

**What the three legs say together.**
- **Code (what runs).** 6b543175 refuses the wrapped form, through the one unwrapping that `judge` and
  `write_forms` share.
- **Vault and ledger (what was ruled).** R-LAW-2's week was ruled for the hook's LANDING (addendum 941: *"runs
  REPORT-ONLY for one week from its landing"*). The forms and the clause are unchanged by CL-768. Only their
  recognition is.
- **Research (what is known).** Audit-first is for a NEW rule, and its product is false-positive evidence on
  legitimate traffic. The one analogue to widening an existing rule (Azure's definition-version update) stages
  with no audit step.
- **Where they disagree, and why.** The vendors' "audit first" and the build's "enforce at once" disagree only if
  CL-768 is a new rule. It is not: the act refused is the same act, behind a launcher. The disagreement is an
  unbuilt distinction in the sources, not an overturned assumption.

**Refinements tried.**
- **B' (a retrospective week).** Count the 14 days since landing as the audit the week was for. Measured in
  step 1: 0 wrapped refusals and 0 wrapped matches on 646 legitimate wrapped calls. That IS Defender's stated
  audit product ("which rules are triggered by everyday business activities"), gathered by replay over twice
  B's window. B' adds nothing to A; it is A's evidence, named.
- **A' (A, with a standing condition).** A future widening of R-LAW-2's MATCHING (not its forms) lands enforced
  only if the transcript replay shows 0 new matches on legitimate calls. Where it shows any, those calls are read
  before landing, and a week of reports runs only if one of them is a false refusal. This is the FB/SOSP canary
  idea (an automated test in production traffic) applied to our replay, and it keeps the vendors' purpose
  without a week that records nothing.
- **C and D** stay dropped. They narrow a denylist that OWASP and Saltzer & Schroeder say is already incomplete,
  to cure a false-refusal risk measured at 0.

**Break-test of A' before adopting** (the addendum 411 checklist):
- **Reused holdout:** the 646 post-landing calls were never used to build or tune `unwrap`; the build's replay
  (2,101 before 11-19) was. Step 4's gate draws FRESH synthetic forms on a seed not used before.
- **Hindsight labels:** none. A match is `judge`'s verdict, read once.
- **Small N per cell:** N = 0 for sudo, nice, stdbuf, ionice, exec and builtin on live traffic. Those rest on
  their manuals and the 337 plants, and step 4 samples them synthetically. The limit is stated.
- **Uncounted trials:** four options broken, all reported.
- **Cost differences:** none in money. The cost compared is exposure: B and C leave a CL-167 deletion form
  landing behind a launcher.
- **A settled ruling it re-opens:** none. R-LAW-2's week was ruled for the hook's landing and was served
  (2026-10-28 to 11-04). A' does not re-open it.
- **An existing module it duplicates:** none. The replay is `research/R-CL768-replay.py`, reused, not copied.

**Recommendation: A' (refuse from landing, as built), PROVISIONAL, with R-CL768-1 to Hussain for his confirm.**
- It needs no change to what runs: 6b543175 already does A.
- The standing condition (replay before any future widening of the matching) is a method rule, recorded in the
  addendum, not new code.
- **Break-test for Hussain:** a refusal through the unwrapping on an ordinary call (a wrapper option value read
  as the program). Step 4's gate samples that, and the live record would show it as a REFUSE row led by a wrapper.

## 5. Step 4 — pre-registration

Written and committed BEFORE the gate `scripts/mc_rcl768_1_wrapped_enforce.py` exists. The gate lands alone in
the next commit, and no scored run comes before both.

**What is tested.** Does A' (refuse from landing, the shipped `shell_law.judge`) refuse every ruled form behind
every wrapper in `_ARG_WRAPPERS` (recall), while refusing no ordinary command behind them (false refusals)? This
covers the wrappers live traffic never types (N = 0: sudo, nice, stdbuf, ionice, exec, builtin), which step 1
could not reach. It also tests whether the other arms' breaks show on the same draws.

**The world** (E, chosen a priori, nothing fitted):
- **Wrappers.** One command is 1 or 2 wrappers (p 0.7 / 0.3), each drawn uniformly from `_ARG_WRAPPERS` less
  cmd's `start`, which has its own title grammar (a stated limit, in addendum 1328).
- **Options.** Each wrapper gets 0 to 2 options drawn from its own `values` set, excluding its `chdir`, `split`
  and `quiet` options, which change what runs or where by design. A short option's value is given separately; a
  long one is separate or `=`-attached (p 0.5). The value is drawn from {`5`, `X`, `out.txt`, `%s`}. `timeout`
  always carries its DURATION operand `60`. A `--` precedes the inner command with p 0.3, but only after a
  wrapper the manuals give `--` to (timeout, env, nice, stdbuf, ionice, xargs, sudo, exec).
- **Inner command.** RULED with p 0.5, ORDINARY otherwise, uniform within each list.
  - RULED: `git stash`, `git stash push -m x`, `git clean -fdx`, `git clean -X`, `taskkill /IM python.exe /F`,
    `git worktree remove ../wt-X`.
  - ORDINARY: `git status`, `git log -1`, `git diff --stat`, `py -3.14 tools/where.py x`, `python -m pytest -q`,
    `echo hi`.
  - **Preflight** (the gate refuses to score otherwise): every RULED inner, judged alone, matches; every ORDINARY
    one matches nothing.
- **Truth** = whether `judge` of the inner command ALONE matches. **cwd and live** = the live tree path, so git
  forms read as the live tree's.

**Arms, on the same drawn commands:**
- **A'**: refuse iff `judge(full command)` matches (as built, enforced).
- **B**: the report-only week: no wrapped command is refused.
- **C**: refuse iff A' does AND every wrapper in the chain is one live traffic types (timeout, time, xargs, env,
  command, nohup).
- **P0** (the plant, the old reader): every wrapper NAME is deleted from the text and its options left in place,
  so the first option reads as the program; refuse iff `judge` of that text matches.
- D needs a parse-confidence signal `unwrap` does not emit, so it is not simulated (said, not hidden).

**Criteria, fixed now:**
- **GREEN** iff all of:
  - **G1:** A' false refusals = 0.
  - **G2:** A' misses = 0.
  - **G3:** every wrapper of the table is drawn at least 50 times per seed.
  - **G4:** the plant P0 misses > 0 (the gate can go red).
  - **G5:** B misses > 0 and C misses > 0 (each rejected arm's break shows on these draws).
- **RED** otherwise, every failing criterion printed.
- **Materiality:** a single A' false refusal or miss is material. One is a refused ordinary call, the other a
  landed deletion form. No tolerance.

**Runs.** 2,000 commands per seed. Seeds 768 and 20261203 (fixed), then one fresh OS-drawn seed, printed.
Artifacts go under `research/rcl768_1/`.

**What each outcome means.**
- **GREEN:** A' is supported over the whole wrapper table, not only the typed ones.
- **G1 or G2 RED:** the unwrapping is wrong for the wrapper named. That is a CL-768 defect logged through the
  door, and R-CL768-1 goes to Hussain with B as the safer option until it is fixed.
- **G4 RED:** the gate cannot see the old defect, so its GREEN would mean nothing.

## 6. Step 4 — results (registered at 95a09270; gate 487db693)

**Verdict as registered: RED, on G2 alone, every seed.**

| Seed | ruled / ordinary | A' false refusals (G1) | A' misses (G2) | P0 misses (G4) | B misses | C misses | fewest draws per wrapper (G3) |
|---|---|---|---|---|---|---|---|
| 768 (fixed) | 1,014 / 986 | **0** | **34** | 667 | 1,014 | 607 | 196 |
| 20261203 (fixed) | 1,009 / 991 | **0** | **42** | 684 | 1,009 | ~~590~~ 607 *(corrected 2026-12-03, A5: `tools/verify_claims.py` read 590 WRONG against run1; 590 is the fresh seed's)* | 201 |
| 117834815 (fresh, OS-drawn) | 982 / 1,018 | **0** | **34** | 678 | 982 | 590 | 204 |

Artifacts: `research/rcl768_1/run1_fixed_seeds.json`, `research/rcl768_1/run2_fresh_seed.json`. G1, G3, G4 and G5
hold on every seed.

**Every miss, classified** (`research/measure_rcl768_1_misses.py`, the committed gate's own `draw` re-run on the
same seeds; output `research/rcl768_1/step4_miss_classes.json`):
- 110 of 110 misses (34 + 42 + 34) are one shape: a `timeout` whose `--` comes AFTER its DURATION, e.g.
  `timeout 60 -- git stash`. There are **0 other misses**.
- GNU coreutils' synopsis (grade A, quoted in `research/R-CL768-wrapped-forms.md` section 3): *"timeout
  [option]... duration command [arg]..."*. The first word after DURATION is the COMMAND, so that text runs a
  program named `--` and never the inner form. `judge` reads it as the manual does.
- **The registered world drew a form the wrapper does not run, and labelled it by the inner command.** The truth
  label is wrong for exactly those draws. The pre-registration's own rule, *"DASHDASH ... `--` precedes the inner
  command"*, placed `--` after timeout's operand instead of before it. The error is mine, in the world, found
  by this run.

**What this means against the pre-registration's own reading.**
- The registered consequence for a G2 RED (*"the unwrapping is wrong for the wrapper named"*) rests on the truth
  label being right. For all 110 misses it is not, so that consequence does not follow. **No CL-768 defect is
  logged**, and none is hidden: the verdict stays RED as registered, and the decomposition is stated beside it.
- On every draw whose truth label is right (every ruled draw outside that one shape), A' missed 0 and refused 0
  ordinary commands, on all three seeds.
- Nothing in the gate or the world is changed in this commit. A corrected world, if one is run, is a NEW
  pre-registration with its own commit, and v1's RED stays on the record (R3: the check is not changed to
  accommodate the build; here there is no build, only the world's error, said).

## 7. Step 4 — pre-registration v2: the world's one error repaired (PROVISIONAL)

Written and committed BEFORE the gate is edited. v1's RED (section 6) stays on the record and is not re-scored.

**The repair, and only it.** In v1's world, `--` went after timeout's DURATION operand. GNU's synopsis
(*"timeout [option]... duration command [arg]..."*) puts the end of options before DURATION. v2 draws timeout's
`--` (p 0.3, unchanged) BEFORE `60`, and nothing else changes: the wrappers, options, values, inner lists,
truth, arms, criteria G1 to G5, materiality and run sizes are all v1's.

**Why this is not the check changed to fit the build.** There is no build: 6b543175 is unchanged and nothing is
built in this act. The v1 world mislabelled 110 draws, a program named `--` scored as `git stash`. That
mislabelling was measured (section 6) against an A-grade source, before this change was written. This is
§46.3's repair route for a scenario that is wrong, taken PROVISIONALLY (ledger 0766b79b), and it is surfaced to
Hussain with R-CL768-1 as its own item.

**Runs.** Seeds 768 and 20261203 (fixed, as v1), then one fresh OS-drawn seed, printed. Artifacts:
`research/rcl768_1/run3_v2_fixed_seeds.json`, `research/rcl768_1/run4_v2_fresh_seed.json`.

**What each outcome means.** It is v1's reading, unchanged. With the truth label now right for every draw, a G2
RED would be an unwrapping defect, logged through the door.

*Dated note, 2026-12-03 (A5, after the v2 results): this section said "the gate" without its path, and
`tools/ask_readiness.py` reads a pre-registration's gate by path (G1). The gate is
`scripts/mc_rcl768_1_wrapped_enforce.py`, the same script section 5 names. Its v2 edit landed alone at 13a39da9.
No word above this note is changed.*

## 8. Step 4 — results v2 (registered at 1ee8fd73; gate 13a39da9)

**Verdict: GREEN, every seed.**

| Seed | ruled / ordinary | A' false refusals (G1) | A' misses (G2) | P0 misses (G4) | B misses | C misses | fewest draws per wrapper (G3) |
|---|---|---|---|---|---|---|---|
| 768 (fixed) | 1,014 / 986 | **0** | **0** | 667 | 1,014 | 579 | 196 |
| 20261203 (fixed) | 1,009 / 991 | **0** | **0** | 684 | 1,009 | 577 | 201 |
| 1699073688 (fresh, OS-drawn) | 1,015 / 985 | **0** | **0** | 644 | 1,015 | 568 | 192 |

Artifacts: `research/rcl768_1/run3_v2_fixed_seeds.json`, `research/rcl768_1/run4_v2_fresh_seed.json`.

**Reading.**
- A' refuses every ruled form behind every wrapper of the table, including the six live traffic never types,
  and no ordinary command.
- The old reader (P0) misses about two in three ruled forms, so the gate sees the defect CL-768 fixed.
- B, the week, would have let every ruled wrapped form land.
- C misses the ruled forms behind the untyped wrappers (568 to 579 a seed).
- The v1 seeds draw the same commands except timeout's `--` placement. v1's 110 misses are gone, and no other
  count moved for A'.

**Coverage check against the research.**
- The vendors' audit product, false refusals on legitimate traffic: covered twice, by 646 live calls (step 1,
  0) and by about 3,000 synthetic ordinary draws (0).
- Fail closed (Saltzer & Schroeder): covered by G2.
- The small-sample warning (SRE): the six N = 0 wrappers are drawn 192 or more times each.
- Not covered: cmd's `start` title grammar, splatted Start-Process, and wrappers outside the table. These are
  the limits addendum 1328 already states.

**The ask: R-CL768-1 (A') PROVISIONAL, built as 6b543175, for Hussain's confirm**, with one companion item:
- **R-CL768-1 v2 repair:** v1's world drew `timeout 60 --`. That form runs a program named `--`, so it was
  mislabelled. v2 repairs only that, taken PROVISIONALLY by §46.3's route.
- Break-test for him: a REFUSE row in `data/governance/shell_refusals.jsonl` whose segment is led by a wrapper
  and whose inner command is ordinary. That would be a false refusal, and the record shows none (step 1).
