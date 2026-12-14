# R-CL1153-1 and R-CL1274-1 — F149's two ruling-held asks, by the four steps

Session A13, worktree wt-A13, F149-AGENT-ROLE-REGISTRY (dispatched 2026-12-11, batch B-2026-12-11c, Hussain "yes").
The claim route refused F149 on 2026-12-14 as "ruling-blocked by CL-1153, CL-1274"; under Hussain's direction of
2026-11-20 (ledger 0766b79b) each ask is taken through the four steps here and its recommendation built
PROVISIONAL. Neither row is a kept kind: no Sharia screening, no live order or money, not F203.

**Four-step: step 1 of 4**

Two asks, one note:

- **R-CL1153-1** (CL-1153): the two superseded R-CL616-7 step-4 gates, `scripts/mc_rcl616_7_tracker.py` and
  `scripts/mc_rcl616_7_tracker_v2.py`, read RED on every close and promotion that selects them.
- **R-CL1274-1** (CL-1274): every agent role runs on one model vendor, and no record states that exposure or a
  fallback.

## 0. The claims, routed (R4)

**CL-1153.** The claim, with its file and quote: `adaptive_apex/governance/accepted_reds.py`, the class rule's own
comment, "blob-pinned replays and gates on OPEN rows are never eligible", and `CLASS_SETTLED = frozenset({"FIXED",
"CLOSED", "RULED", "RATIFIED"})`. Step 4 (who consumes the value) answered: `accepted_reds.judge` is read by the
hand-off close and by `release_gates.reading`, so an unaccepted RED fails both. Step 6 (the ledger) answered the
rest: R-CL616-7 itself is RULED, addendum 1630 ("mode changed to block", the switch), while CL-616 stays OPEN on
its other sub-asks. Clause (a) applies: the class keys on the ROW's state, the ruling settled the ASK's, and the
two owners disagree. That disagreement is the finding.

**CL-1274.** The claim, with its file and quote: `adaptive_apex/governance/agent_roles.py`, its docstring,
"nothing here names a vendor except the qualification rows", and `QUALIFICATIONS`, 11 rows. Step 2 (the module's
own docstring) and step 5 (the store) answered: the registry is vendor-neutral by design, and the record that
would state the exposure does not exist. Clause (b): silence is not an explanation, so the defect claim survives.

## Step 1 — every option broken ALONE on our stores

### Own measurement, on this tree (3f4f4e19) and the live store

- **M1** (derived from data, `data/governance/gate_verdicts.jsonl` in the live tree, read 2026-12-14, `side ==
  "head"`): `mc_rcl616_7_tracker.py` RED 17 of 17, `mc_rcl616_7_tracker_v2.py` RED 17 of 17,
  `mc_rcl616_7_tracker_v3.py` GREEN 14 of 14; the newest row of each is dated 2026-12-14.
- **M2** (same store): of 722 gates with a head verdict, 57 read RED as their newest verdict with no hand or
  class entry in `accepted_reds`; the two superseded trackers are 2 of the 57. How many of the other 55 are
  superseded gates of a ruled sub-ask on an open row is NOT measured here.
- **M3** (`agent_roles.QUALIFICATIONS` at 3f4f4e19): 11 rows, models claude-haiku-5-5 x5, claude-sonnet-5-5 x3,
  claude-opus-5-5 x3; 7 roles in `ROLES`; no row names any other vendor. `role_adapters.render_all` renders
  `claude`, `claude-json`, `codex` and `local` definitions, so a second vendor has a renderer and no
  qualification.
- **M4** (the ledger, addendum 1630): R-CL616-7's switch RULED by Hussain, "mode changed to block"; R-CL616-4 and
  R-CL616-6 RULED in the same addendum. CL-616 stays OPEN on R-CL616-5 and CL-989.

### R-CL1153-1, the options

- **A. A hand entry in `accepted_reds.ACCEPTED`** under R-CL616-7 (addendum 1630), exactly the recorded clauses:
  v1 `{K5}`, v2 `{K1, K4, K5}`, each with a reader of the gate's JSON. Broken alone: it is a hand entry, and the
  list's own rule is "an entry is added only under a ruling that names its clauses"; addendum 1630 ruled the
  switch, not these clauses. Built PROVISIONAL it carries a precedent (`mc_cl721_replay_gate.py`, R-L02-1, "a
  self-resolved PROVISIONAL under addendum 718"). It covers two gates and no others.
- **B. Leave them failing** until CL-616 settles and R-CL958-1's class can enter them. Broken alone: M1 shows a
  RED on every selection for at least 8 days; a check that always reads RED for a known reason teaches its
  readers to ignore it, and 57 such gates already exist (M2).
- **C. Widen R-CL958-1's class** so an entry may stand on its OWN ask's ruling (an R-id RULED in a committed
  addendum) instead of its row's state. Broken alone: R-CL958-1 is RATIFIED (addendum 1542 item 16) with
  `CLASS_SETTLED` as its text; widening it re-opens a settled ruling, which the pre-adoption checklist names.
  Its reach (M2) is unmeasured.
- **D. Retire the superseded gates from selection** (stop `release_gates` selecting a gate its own note
  superseded). Broken alone: no retire route exists (CL-1218 is that row, open, its own cluster); building one
  here duplicates CL-1218's scope.

### R-CL1274-1, the options

- **E. Declare the exposure in code**: a function over `QUALIFICATIONS` and `ROLES` that names, per role, the
  vendors it is qualified on and whether it has any fallback, and a declared FALLBACK per role for a provider
  outage (halt and name the provider, never retry on an unqualified model). Broken alone: it states the
  exposure and does not reduce it.
- **F. Qualify a second vendor now** for one role (the blind reader: its block runs by `claude -p`, and the
  `codex` adapter renders). Broken alone: it is spend, which is Hussain's, and overlaps the open ask in the R10
  report (section 3 item 42); and a second model is not thereby independent (the step-2 leg tests that).
- **G. Both**, E now and F asked. Broken alone: F's part waits on him whichever way.
