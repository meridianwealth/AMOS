# R-CL872 — a worktree landing refused on any move of the line: already built by CL-874's landing turn

Session A10, worktree wt-A10, 2026-11-20. F119-S28-RELEASE-FLOW, row CL-872 (K00:design), logged by
A13 (door lines 34f01ffe, 2026-11-19 13:08Z; vault 9229dc0e). **Research only: nothing is built,
because the mechanism the row lacks was built for CL-874 after the row was measured. The close is
RECOMMENDED to amos-assistant, not taken (the duplicate precedent, CL-152, was closed by a sitting).**

## 1. Route (R4)

The claim, with its file and quote: `adaptive_apex/governance/safe_commit.py` `land` refuses on any
move, *"{p.branch} MOVED since {p.expected[:9]} — nothing landed (commit ... is unreferenced); re-run
on the new HEAD"*; and `tools/safe_commit.py` `main` *"plans once and lands once"* (the row).

- Step 1 (our cached data): the working line's own log. Measured in section 4.
- Step 2 (the failing thing's own docstring), read on today's HEAD 4edd3ee3, `tools/safe_commit.py`
  `main`: *"F232 / CL-874: one landing at a time. The turn is taken BEFORE the plan and held through
  every check and the CAS, so no route landing can move the line under this one
  (`adaptive_apex/governance/landing_turn.py`)"*. **This step answers.** The row's text was true of
  the code it measured (11:57Z-12:26Z, 2026-11-19); the turn landed at 953d53cf, 2026-11-19
  15:46:41Z, three and a half hours later.
- Step 6 (the ledger): addendum 1350 (A12) records CL-874 BUILT, folded at a638de3c. No disposition
  for CL-872 exists.

The defect claim does NOT survive on today's code, by a build that post-dates the row.

## 2. Check what exists (S3, S4)

- `adaptive_apex/governance/landing_turn.py` (CL-874): a cross-session OS lock under the git common
  dir, one for the main tree and every worktree (`test_a_worktree_and_its_main_tree_share_one_turn`).
- `tools/safe_commit.py` `main` takes it for every real landing, never for a dry run.
- Inside the turn, a CAS that still fails is named as a mover from OUTSIDE the route
  (`test_a_cas_failure_inside_the_turn_names_an_outside_mover`).

## 3. Differential (step 4)

- **G-a. No ordering among landers** (CL-874's G1). A landing's plan and CAS are not exclusive, so any
  peer landing in the window refuses it. Prediction: inside a turn, two disjoint landers both land.
  `tests/test_cl874_landing_turn.py` `test_plant_two_landers_without_the_turn_one_is_refused_moved`
  is THIS row's scenario (two landers, DISJOINT files, a move during the check, refused "MOVED"), and
  its twin `test_twin_two_landers_inside_the_turn_both_land` lands both. Run 2026-11-20 on 4edd3ee3:
  12 collected, 12 passed.
- **G-b. No re-plan onto a disjoint move** (the row's own proposal). Needed only if the line can still
  move inside a turn, which only a mover outside the route can do. Section 4: none did, in 321
  landings.
- **G-c. The plan is slow** (85 s). CL-874 shrank it: re-measured `.py` commit ~10.3 s, ledger
  addendum ~5.6 s (`research/R-CL874-commit-starvation.md`, results I6).

G-a was the gap, and it is built.

## 4. Measured on our stores

- The row's window: 15 refusals 11:57Z-12:26Z, 2026-11-19, before the turn existed.
- Since the turn (`git log --since=2026-11-19T15:46:41Z m14/kc4-spa-and-library-backtesting`, read
  2026-11-20 ~14:10Z): **321 commits, 321 carrying `Commit-Route: safe_commit`.** Every one held the
  turn; no commit came from outside the route, so nothing could move the line inside a turn.
- Not measured, and said: a landing's own console output (a refusal prints and is not stored), so
  "no MOVED refusal since" is inferred from the mechanism plus the 321/321 trailer count, not counted.

## 5. Gap (R3)

**What the row names as missing:** a way for a landing not to be refused by a move that does not touch
it. **What exists today:** no route landing can move the line inside another's turn, so the move the
row measured cannot happen between plan and CAS. A lander now WAITS (bounded, the holder named,
`test_a_wait_past_the_bound_refuses_naming_the_holder`) instead of being refused.

**What the row's own proposal (re-plan onto a disjoint move) would add, and why it is not built:**

- It acts only against a mover from outside the route: 0 of 321 since the turn, and
  `HC.governance.commit_route` already names any such commit.
- It is not safe as a TEXT check: a disjoint move can still break the landed tree's imports
  (CL-533's check reads the tree at `expected`; a re-plan onto a moved head would need that check
  re-run, about 9 s, on the new tree). A rebase that skips it trades a visible refusal for an
  invisible semantic conflict.
- Break-test item 7 (an existing module it duplicates): the turn already orders landers.

## 6. Classification (step 6)

No money, venue order, universe, compliance, amendment, append-only rewrite, external send or new
number. Closing a row as built elsewhere is a disposition the record's precedent gave to a sitting
(CL-152, closed as a duplicate by the sitting under addendum 665), so it is RECOMMENDED here and sent
to amos-assistant, not taken.

## 7. Pre-mortem (step 7)

"A month from now CL-872's close was wrong. Why?"

- **(i)** A non-route mover appears (a promotion that commits, a hand `update-ref`). Then a turn-holder
  is refused MOVED again. Answer: the refusal names it as outside the route, and
  `HC.governance.commit_route` names the commit; the fault is the mover, which is a new row.
- **(ii)** Waits replace refusals and the queue grows with sessions. That is CL-874's measured scope
  (MC turn wait p99 36-57 s at 3x load, budget 120 s) and its own row to reopen, not CL-872's.

## 8. Research (step 8)

CL-874's graded table carries the sources for this mechanism and is not re-fetched
(`research/R-CL874-commit-starvation.md`, Research). Its rows bearing on this row, carried with
CL-874's own caveat that every A quote there was read SECOND-HAND (the primary PDFs are image scans):

| Grade | Source | Claim | Bearing on CL-872 |
|---|---|---|---|
| A | (2nd-hand) Kung & Robinson 1981, ACM TODS 6(2) | optimistic validation starves long transactions; the remedy is a lock | the row's 15 refusals are this starvation; the turn is the lock |
| A | (2nd-hand) Blasgen, Gray, Mitoma & Price 1979, SIGOPS OSR 13(2) | **against:** a hot lock forms a convoy behind its slowest holder | why CL-874 also shrank the check to ~5-10 s |
| A | (2nd-hand) Agrawal, Carey & Livny 1987, ACM TODS 12(4) | **against:** at low utilisation restart beats blocking | quiet hours; a free turn costs about 0 s, so nothing is lost there |
| B | (GitHub sells the merge queue in paid plans) GitHub docs, "Managing a merge queue" | validate on base plus the changes ahead | the row's re-plan proposal is this, and it re-validates the merged tree, which a text-only disjointness check would not (section 5) |

## 9. Reconciliation (step 9)

- **Code:** the turn orders every route landing (953d53cf).
- **Vault:** CL-872 is OPEN, written against the pre-turn code; CL-874 is FIXED.
- **Research:** a lock ends optimistic-validation starvation, at a convoy cost the check shrink pays.

Why the vault and the code disagree: a stale document. CL-872 was logged 13:08Z and the build that
closes it landed 15:46Z the same day, under another row and another cluster (F232), so nothing linked
the two.

## 10. Simulation leg (step 13)

No figure moves and nothing is built. CL-874's gate (`scripts/mc_cl874_landing_turn.py`, seeds 874
and 20261119) covers the landing-rate question, P3 landing every commit with 0 refusals.

## 11. Recommendation

Close CL-872 as FIXED by CL-874's build 953d53cf (addendum 1350), with this note as evidence. Nothing
to build. If the sitting prefers the row kept for a non-route mover, the residual is narrower than the
row: "a CAS refused inside the turn" (pre-mortem i), which today is named, not silent.

**Agreement:** code, vault and research agree once the vault is read at its date: the row was true of
the code it measured, and the turn the research recommends was built after. The one disagreement is
the row's OPEN status, which is the stale document.
