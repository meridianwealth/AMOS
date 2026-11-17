# R-CL616 role 7 entry — the release operator entered, and the registry taught to express a writing role's narrowed shell (F149, CL-616)

Session A1, worktree wt-A1, base 1a74ed6a, 2026-11-17.

All four decisions are ruled by Hussain:
- **Definition**, 63ecf464 ("yes"). It was held until CL-763, which landed in be6cfd10.
- **Tier** coordinate, with section 10.3's registry change, a7cd2855.
- **Rollback** only on his word, e25c4f58.
- **RP-REL-1**, as refined in 10.3, with its rollback case amended and a 5-case pilot first, 1a74ed6a.

The research, its graded sources, the per-option break tests and the four-step run are
`research/R-CL616-role-7-release-operator.md`. They are cited here and not repeated. This note carries only what
the ENTRY needed.

## 1. Route (R4)

**The claim:** the registry cannot enter the role as ruled.

Its file and quote: `adaptive_apex/governance/agent_roles.py` `validate`, at 1a74ed6a:
`writing = [c for c in role.shell_commands if shell_command_writes(c)]` followed by
`bad.append(f"a listed shell command writes: ...")`. Role 7's ruled shell lists `tools/release.py build`, and
`release.py` is in `SHELL_WRITE_ROUTES`. The ruled entry therefore fails `validate`.

- **Step 2 (the docstring):** `AgentRole.shell_ruling` says a role may hold a narrowed shell only with "no listed
  command [that] may name a write route". It was written for a READ-ONLY role (role 3, e7e94174). It is silent on
  a writing role.
- **Step 6 (the ledger):** a7cd2855 rules the change: "a WRITING role may list a shell command naming a write route
  only if that route is one of its own declared `routes`; a read-only role stays refused".
- **Answered at step 6.** The defect is an unbuilt ruled intent, not a misreading.

## 2. Differential

- **E1:** `validate` cannot admit a writing role's own route. This is measured: a plant built on the coordinator
  (a writing role on HEAD) listing its own `tools/safe_commit.py` fails `validate` on 1a74ed6a.
- **E2:** the role cannot be entered because coordinate's (a) to (e) refuse it. This is refuted: two writes and
  two routes, no authoring tool, HALT on all eight, separate_session, and RP-REL-1 carries two speed measures.
  Each holds on the entry.
- **E3, found on reading the adapter:** `role_adapters._shell_line` prints every narrowed shell as "shell
  read-only". For role 7 that is a false line in its rendered file. It is a second gap, of the same cause: the
  narrowed shell was built for read-only roles only.

## 3. Gap (R3)

**What is missing:** a rule in `validate` that admits a writing role's listed command when it writes ONLY through
a route the role declares, and an adapter line that says what such a shell is.

**What happens today:** the ruled role cannot be entered. An entry forced past the check would render as
read-only.

**What the mechanism does that the check does not require:**
- **It removes the declared route's own tokens and re-tests the rest.** So a listed command that chains a second,
  undeclared route, or a git write verb, is still refused.
- **It is judged on any writing role, not on role 7.** The coordinator's own routes become listable, and the
  plant shows it.

## 4. Classification

None of the eight classes applies. This entry records the role. It runs no release act and gives no model the
role: RP-REL-1 has no bar, so `assign` refuses every model. It is not parked.

## 5. Pre-mortem

Assume this build failed. Why?

1. **The rule admits too much.** A listed `tools/release.py build && tools/safe_commit.py ...` passes because it
   names its own route. Guard: the route's tokens come out and the remainder is re-tested. The twins cover a
   second route and git write verbs.
2. **A read-only role slips through.** Guard: `_own_route_only` returns False when `writes` is empty, and the twin
   lists `tools/release.py adopt` on live-review.
3. **The placed agent files go stale unseen.** The registry digest moves with this build.
   `tools/agent_roles.py check --vendor claude --out .claude/agents` already reads `STALE research-leg.md` before
   this build. Re-rendering into `.claude/agents` is Hussain's act, so it is reported, not done.

## 6. Reconciliation

- The code admitted a narrowed shell for a read-only role only.
- The vault and the ledger rule a writing role's narrowed shell (a7cd2855).
- The research recommends exactly this: section 10.3, Decision 2, refined.

The disagreement was an unbuilt intent, and the rule is now built as worded.

## 7. Measured on this tree

**Plants:** `tests/test_cl616_role7_entry.py`, 13 tests.

| | Plants (6) | Twins (7) |
|---|---|---|
| **On 1a74ed6a** | all FAIL (the role, its shell, RP-REL-1, the brief, the render, and the coordinator's own-route plant) | all PASS (5 undeclared routes or git write verbs, a read-only role listing write routes, live-review still rendering read-only) |
| **On the fix** | pass | pass |

The ruled set of RULED roles in `tests/test_cl616_role_registry.py::test_every_registered_role_is_sound_and_read_only`
gains `release_operator`. The test was edited by function identity, and the file still holds 48 tests before
and after (S2).

## 8. Simulation

No figure, threshold or policy moves, so no simulation was run. RP-REL-1's bar is Hussain's, from the pilot.

## 9. Break test

- **Reused holdout, hindsight labels, small N, uncounted trials:** no estimate is made.
- **Cost:** none until the pilot runs, and the pilot waits on the sealed sandbox.
- **A settled ruling re-opened:** none. The read-only rule of 3a92b327 stands, as a twin shows.
- **An existing module duplicated:** none. The rule extends `validate`, and the line extends `_shell_line`.

**Agreement:** the code now agrees with all four rulings and with section 10.3.

**One limit, stated:** role 7 has no fixed session name. It is "started per trigger", so `SESSION_ROLES` has no
entry for it, and CL-763's role lane does not judge its sessions until a ruling names how they are named.
