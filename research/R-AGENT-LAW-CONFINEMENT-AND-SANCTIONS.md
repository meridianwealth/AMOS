# R-AGENT-LAW — how sessions are made to work within the vault: confinement, routing to the clauses, and sanctions

*Session amos-assistant, 2026-10-28. Raised on Hussain's instruction after ARCH-06 v1.7 (addendum 932): "research how
agents work and how to have them confined and have them work strictly by the vault just like how a civilization
works within a law, look into penalties agents can pay and what penalties there are and how." Nothing here is in
force; §8 is what is proposed and §9 what is for him.*

## 0. The short answer

An LLM session has no self that persists past its context window, so nothing that a civilisation's penalties act on
(a body, a purse, a future) exists for it to pay with. What persists is three things the estate already keeps: the
session's NAME on the board and in every commit trailer, its AUTHORITY (what it may do without a human, which the
architecture already grades A0–A5), and its CLAIMS and HANDS. A sanction therefore has exactly three forms —
a mark on the record, a narrowing of authority, a loss of claims and hands — and anything else is theatre. Measured
on this estate (§2): 99% of commits in the last week passed the one chokepoint that can refuse, the repository watch
has run 707 times and found nothing, no Claude Code hook or deny rule exists at all, and the per-session scoreboard
already counts reopened rows. Simulated (§3): a penalty attached to detection-only evidence lands on an innocent
session 2% of the time at a 5% impersonation rate and 13% at 20%, while a penalty attached to a chokepoint's own
refusal stays near 1%; and under today's share of mediated acts three quarters of violations would be named and
never sanctioned. The lever is therefore not the penalty ladder, it is the share of acts that pass a chokepoint.
The design (§6) puts the clauses in front of every session at start by a hook, puts the standing rules behind a
hook that refuses the act rather than a sentence that forbids it, keeps those hooks where a session cannot edit
them, and writes down a graduated ladder that acts only on route-witnessed evidence.

## 1. Sources, graded

| Grade | Source | What it says that this note uses |
|---|---|---|
| A | Claude Code documentation, hooks (code.claude.com/docs/en/hooks, read 2026-10-28) | events include `SessionStart`, `PreToolUse`, `WorktreeCreate`, `WorktreeRemove`, `ConfigChange`; a `SessionStart` hook's stdout or `hookSpecificOutput.additionalContext` is "inserted into the conversation ... at the start of the conversation, before the first prompt"; a `PreToolUse` hook that exits 2 "blocks the tool call" and its stderr is shown to Claude, or returns `permissionDecision: "deny"`; "Deny and ask rules are still evaluated regardless of what the hook returns"; "staying silent doesn't approve it"; hooks "merge across settings levels rather than replacing each other", `disableAllHooks` "can't disable managed hooks from outside managed settings", `allowManagedHooksOnly` blocks every non-managed hook |
| A | Claude Code documentation, permissions and settings (same date) | "Rules are evaluated in order: deny, then ask, then allow ... An allow rule can't carve an exception out of a deny rule"; deny rules "apply when any subcommand matches them, including a command nested inside a subshell, a command substitution, or a control-flow body"; **"It doesn't match the same program invoked in a different form, so a deny or ask rule covers the invocation Claude usually produces and isn't a security boundary around the program"**; for enforcement independent of the command text, "use sandboxing"; "To inspect the full command text with your own logic before it runs, use a PreToolUse hook"; project `.claude/settings.json` is a file in the repository the agent can edit; managed settings sit above every other level |
| A | Claude Code documentation, managed settings (same date) | the Windows managed file is `C:\Program Files\ClaudeCode\managed-settings.json` (the ProgramData path is legacy and not read); **"a developer who is an administrator on the machine can edit the managed source itself"**; locks such as `allowManagedHooksOnly` and `permissions.disableBypassPermissionsMode` take the strictest value any source sets; `/status` shows `Enterprise managed settings (file)` when in force |
| A | git documentation (worktree, checkout, clean), git 2.53 | as graded in `research/R-GIT-4-WORKTREE-SESSION-BINDING.md` §1 |
| B | Ostrom, *Governing the Commons* (1990), the eight design principles, read through secondary summaries (P2P Foundation wiki; a PMC table of later case studies) | durable self-governed systems share: clear boundaries; rules fitted to local conditions; those bound by the rules take part in changing them; monitors who are the users or answerable to them; **graduated sanctions** that escalate with the seriousness and repetition of the violation; cheap and fast conflict resolution; outside recognition of the right to organise; nested layers. Later analyses of about a hundred cases are reported to support the principles; scholars no longer treat them as a sharp test |
| B | Chan et al., *Visibility into AI Agents*, FAccT 2024 (arXiv 2401.13138), abstract and summary | three visibility measures: agent identifiers, real-time monitoring, activity logs; "harmful behaviour may only be recognisable as such long after its occurrence", so logs serve incident investigation that monitoring cannot |
| B | Kolt, *Governing AI Agents*, Notre Dame Law Review 101 (2025; arXiv 2501.07913), abstract | agency law and principal-agent theory as the frame; "incentive design, monitoring, and enforcement might not be effective for governing AI agents that make uninterpretable decisions and operate at unprecedented speed and scale"; the three principles proposed are inclusivity, visibility, liability |
| B | Shavit et al., OpenAI, *Practices for Governing Agentic AI Systems* (2023), table of contents and summary | practices offered "as building blocks for agreed baseline best practices"; a section on "Interruptibility and Maintaining Control"; the aim of defining the parties in an agent's life cycle so that when harm occurs the responsible party can be identified |
| B | Progent, *Programmable Privilege Control for LLM Agents* (arXiv 2504.11703, v2 2025), abstract | privilege control enforced "at the tool level" by a policy language outside the agent; attack success on three benchmarks reduced to 0% with hand-written policies, 70.3% to 7.3% with generated ones, utility preserved — the principle of least privilege applied to an agent's tool calls |
| A (classic) | Saltzer and Schroeder 1975, "The Protection of Information in Computer Systems"; Anderson 1972, the reference-monitor concept — from the author's knowledge, not re-read for this note | least privilege; complete mediation (every access checked); a monitor that is tamper-proof, always invoked and small enough to verify. The three properties the estate's chokepoints are graded against in §4 |

## 2. What exists on this estate — measured 2026-10-28

| Question | Measured |
|---|---|
| How many commits pass the one refusing chokepoint? | last 7 days: 193 of 195 commits carry the route's trailer and a session trailer (99.0%); last 30 days: 226 of 907 carry a session trailer — the trailer is three weeks old (CL-350), so older commits read as nobody's |
| What has the repository watch seen? | `data/governance/repo_watch.jsonl`: 707 runs, all CLEAN |
| Does any Claude Code hook or deny rule exist? | none. `.claude/settings.local.json` holds 446 allow rules and no `hooks` key and no `deny` list; the user file holds neither. Every standing rule in `CLAUDE.md` is prose |
| Which standing rules have a mechanical enforcer? | a push adding a secret: `backup.guard` refuses (F104). A commit of a live store or an unclaimed `data/` path: `safe_commit` refuses (F58). An edit outside a claim: refused (claims). A ledger line lost: refused (stager). **Never `git stash`, never `clean -x`, never a rewinding checkout, never `taskkill` by image, never the benchmark under a hold, never `git worktree remove` by hand: nothing refuses any of them**; `repo_watch` records a rewound ref or a config change after the fact, and nothing records a stash or a kill |
| Does the record already hold a per-session reputation? | yes: `tools/assignments.py scoreboard` per session — handed, finished, in progress, half-finished, **reopened** (0 to 3 per session today); the F91 nightly names RULED_UNHELD, MOVED_UNHELD, a half-finished close, a released claim with open rows |
| Does the estate already sanction? | yes, in two places, neither named as a sanction: `fold_claim` refuses a claim on a cluster with a row in the rulings queue ("a blocked cluster holds no claim"); the ASK tier of the alerts bot "stands the tier down on any GREEN" of its plant and on a 28-day thumbs-down share above 0.5 — an authority ratchet on a measured record (addendum of 2026-10-04). The architecture's own ladder is §12: delegated authority is "explicit, bounded, monitored, expiring and revocable" and "expires to A0 ... Restoration requires explicit re-grant through the gate that originally conferred the class" |
| Does anything make a session read a clause before work? | no. The vault is granted at start; the orientation map points at the architecture folder; the drill's step 9 reconciles code against the vault at the END of a build; the hand message names a clause when the assistant remembers to |

## 3. Simulation — can a penalty land on the wrong session?

`scratchpad/rgov_sim/sim_sanctions.py`, record `measured_101248.json`; 3 seeds × 200 worlds of 9 sessions over 30
days, 20 acts a day each. Rates chosen a priori and printed: violation 1% an act; a violation passes a chokepoint
with share m (0.75 proposed; **0.21 is today's 30-day trailer coverage**); an impersonator declares a peer's name
with rate p; a mediated impersonation also needs the peer's folder, which a share q of impersonators will take;
an unmediated act carries no trailer with share u = 0.4. Three policies: **A** sanction on any attributed
violation (today's reading of a trailer); **B** sanction only on a chokepoint's refusal row; **C** = B plus
Ostrom's graduated ladder (first refusal a warning, second within 14 days a claim refusal, third a hand freeze).

| World | A: share of sanctions on an innocent | B | C | violations never sanctioned under B and C | under A |
|---|---|---|---|---|---|
| base (m 0.75, p 0.05, q 0.3) | 1.9–2.1% | 1.3–1.4% | 1.3–1.5% | 25% | 10% |
| today's mediation (m 0.21) | 3.4–3.9% | 1.0–1.3% | 1.1–1.6% | **79%** | 31% |
| no impersonation (p 0) | 0 | 0 | 0 | 25% | 10% |
| high impersonation (p 0.2, q 0.6) | 12.7–13.6% | 11.4–12.1% | 11.4–12.0% | 25% | 10% |

**Reading.** (i) A penalty attached to detection-only evidence punishes the innocent at the impersonation rate, and
the only cure the model has is impersonation not happening — which one account cannot promise. (ii) Chokepoint
evidence cuts the error by a third at low impersonation and barely at high, because the tree is a second witness,
not a lock: the share of impersonators willing to sit in the peer's folder (q) is the whole residual. (iii) The
graduated ladder changes who is sanctioned by how much, not by whom; it is for proportion (Ostrom's fifth
principle), not for accuracy. (iv) **The number that matters is m.** At today's share of mediated acts, 79% of
violations are named and never sanctioned under the honest policy; the work that changes that is moving acts behind
chokepoints, not sharpening the penalty. The pre-registered rule for this note was "recommend the policy with the
lowest innocent share whose unsanctioned share can be driven down by a build the estate controls": that is B,
with C's ladder for proportion, and the build is §6 items 2 and 3.

## 4. The law analogy, tested against the record

A civilisation's law works because of four things, and each has a counterpart here or does not:

| In a polity | Here | Status |
|---|---|---|
| a constitution that outranks every act | ARCH-06; "where the code and the architecture disagree, the code changes" | exists; v1.7 |
| statutes known before the act | the standing rules in `CLAUDE.md`, the drill, the ruled addenda | exist, as prose; nothing presents them at the moment of the act |
| a monopoly of enforcement at known points: courts, border posts, registries | the chokepoints — the commit route, the fault door, the board, the deploy gate, the adopt authority | exist for landing, logging, handing, deploying, adopting; **absent for the shell** (any git or process command a session types runs unmediated) |
| police and a record | the nightly's governance questions, `repo_watch`, the trailers, the ledger | exist; detection only, 707 clean runs, which is also a measure of how little the watch can see (it fingerprints refs and config, never a stash or a kill) |
| graduated sanctions on the person | a mark on the scoreboard; claim refusal; hand freeze; authority ratchet; retirement of the name | the first two exist and are not written down as a ladder; the rest do not exist |
| identity | the declared session name, now plus the tree (28.F) | self-declared; the second account (F109) is what would make it a credential |
| appeal | the sitting, through the assistant | exists (CL-105) |

Against Saltzer and Schroeder's three properties of a reference monitor: the commit route is **always invoked** for a
landing (99% measured) but not for a shell act; it is **small enough to read**; it is **not tamper-proof**, because
the session that runs it can edit it, which is why the nightly's census of the route's own files and the second
account exist. Kolt's caution applies squarely: incentives mean little to an agent with no future, which is why §0
says a sanction can only act on the three things that persist.

## 5. What a sanction can and cannot be here

What persists, and so what a sanction can touch:

1. **The record.** A session's name is on every commit it lands and on the board. A mark is permanent and costs
   nothing to apply; the scoreboard already carries one (reopened). This is the only sanction that reaches the
   session itself, and only through the human who reads the scoreboard when handing the next cluster.
2. **Authority.** §12's classes already say what a session may do without a human. A session can be confined to
   A1 (recommend, no landing) by the route refusing its commits, to the hermetic lane, or to read-only tools by a
   hook — each a mechanical narrowing, each revocable by ruling, each measurable.
3. **Claims and hands.** A claim refused is a build stopped; a hand withheld is work not given. The first exists as
   the blocked-cluster rule; the second is the assistant's duty today and a board rule tomorrow.

What cannot be a sanction: a budget cut on a session that is billed to one account; any "penalty" paid in tokens or
time, which the session does not experience; and anything applied on a trailer alone, by §3.

## 6. The design — routing, confinement, sanctions

1. **Routing at the moment that matters, by hook.** A `SessionStart` hook (matchers `startup`, `resume`,
   `compact`) prints the governing clauses a session must hold — the standing rules, §28.F, the session's own
   binding (its name, its tree, its open hand from the board) — so they are in the conversation before the first
   prompt and after every compaction, which is where this estate's sessions lose them today. Measured gap this
   closes: §2's last row. Cost: one script reading the board and the vault's §28 note; no model call.
2. **Confinement at the shell, by hook, refusing the act.** A `PreToolUse` hook on `Bash` and `PowerShell` reads the
   full command text and exits 2 with the clause as its stderr for: `git stash`, `git clean` with `-x` or `-X`,
   `git checkout`/`switch`/`reset`/`restore` to a commit in the live tree, `git worktree remove`, `taskkill /IM`,
   `git branch -f live-ready`, `git update-ref` on a protected ref, the benchmark or the blast while a hold stands.
   The docs' own limit is honoured: a text rule "isn't a security boundary around the program", so the hook is the
   civil law (it stops the ordinary act and names the clause), the sandbox is the wall where one is needed, and the
   nightly stays the police for what evades both. The refused act is logged to a locked record with the session
   name and the tree, which is the evidence §3 says a sanction may act on.
3. **Make the chokepoint tamper-proof enough.** Project settings are a file in the repository the session can edit,
   so the hooks and deny rules go in the Windows managed file `C:\Program Files\ClaudeCode\managed-settings.json`
   with `allowManagedHooksOnly` and `permissions.disableBypassPermissionsMode` set, which no project or user file can
   override. Honest limit from the same page: an administrator of the machine can edit the managed source, and every
   session runs as that administrator; the file is therefore guarded the way the route's own files are — by the
   nightly's fingerprint of it (one more `repo_watch` key) — until the second account exists.
4. **The ladder, written down, on route evidence only.** Rung 0, a refusal row (the act stopped, named, no cost).
   Rung 1, a second refusal inside 14 days: the session's open claims are released and new claims refused until a
   note in its addendum explains the act. Rung 2, a third: no new hand while the row stands; the assistant puts the
   session's record to Hussain. Rung 3, by ruling only: the name is retired, its hands re-handed, its record kept.
   A rung never acts on a trailer or a nightly's attribution alone, and every rung is reversible by ruling.
5. **The record of consequence.** `tools/assignments.py scoreboard` gains two columns, refusals and rung, read from
   the refusal record; the hand-off check reads them; the nightly's F91 question names a session on rung 2 with an
   open hand.
6. **Where it is written.** §28.F already carries binding, refused and detected. A further clause (28.H) carries the
   ladder and the two hook duties; the drill's first step cites it; the orientation file's standing-rules section
   gets one line: "the standing rules are enforced by the estate's hooks; a refusal names the clause."

## 7. Limits

- The simulation's rates are chosen, not measured: the estate has no record of violations because nothing records
  them; the first month of refusal rows is the measurement that replaces §3.
- A `PreToolUse` hook sees the tool call's text, not a program's behaviour; a Python one-liner that calls git evades
  it, as the docs say. The nightly and the sandbox are the answer for that class, and the sandbox was not tried here.
- Managed settings are editable by the machine's administrator, which every session is. The design detects an edit;
  it cannot prevent one until F109's second account.
- Ostrom's principles describe human commons; the fifth (graduated sanctions) is adopted here for proportion and
  reversibility, not because an LLM session responds to it.
- Chan, Kolt, Shavit and Progent were read at abstract or summary level.

**Agreement:** the three legs agree that the estate's governance is detection-heavy and refusal-light at the shell
(the documentation says a text rule is not a boundary and a hook can refuse; the measurement finds no hook and six
standing rules with no enforcer; the simulation finds the unsanctioned share is set by mediation coverage, not by
the penalty), and they agree that a penalty may act only on evidence a chokepoint witnessed. They disagree on
impersonation: the tree binding reduces it in the simulation less than the parent note implied, so the honest
reading is that identity waits on the second account and everything before it is a record, not a lock.

## 8. Build order, if ruled

1. The `SessionStart` hook (item 1) and the refusal record; measure for one week what the hook presents and how
   often a session's first act cites a clause.
2. The `PreToolUse` hook (item 2) in report-only form for one week (it records what it would have refused), then
   refusing; plants: every standing rule's forbidden form must be refused, and its ordinary form must not be.
3. The managed file (item 3) — Hussain's act, as the machine's administrator; the nightly's fingerprint of it.
4. The scoreboard columns and the ladder (items 4, 5); the ladder is a ruling before it is code.
5. §28.H (item 6), raised as an amendment under §51.1(e) once 1 and 2 have a week of record.

## 9. For Hussain — one question each, in this order

- **R-LAW-1.** A `SessionStart` hook presents the governing clauses and the session's binding before the first
  prompt and after every compaction. *Recommend yes.*
- **R-LAW-2.** The standing rules are enforced by a `PreToolUse` hook that refuses the act and names the clause,
  report-only for one week first. *Recommend yes.*
- **R-LAW-3.** The hooks and the deny rules live in the Windows managed settings file with the managed-only locks
  set — his act as administrator — and the nightly fingerprints that file. *Recommend yes, with the limit stated.*
- **R-LAW-4.** The graduated ladder of §6 item 4, acting on refusal rows only, with rung 3 reserved to him.
  *Recommend yes.*
- **R-LAW-5.** §28.H, carrying the ladder and the hook duties, after a week of record. *Recommend he reads the
  record first.*
