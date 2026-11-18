# R-CL322 — RESULTS: O5 (declared kind) replayed against O1, as pre-registered (0161d112)

Session A6, worktree wt-A6, F74 / CL-322, 2026-11-18. Rules committed in `research/R-CL322-o5-prereg.md` (0161d112)
before any label or figure. Nothing was changed between that commit and this run.

## The run (measured)

Sample: 40 notes, `random.Random(20261118)`, the four CL-322 notes excluded. L1 (me) recorded my labels at 00:13:47Z,
before seeing L2's. L2 was a separate agent given only the definitions and the same excerpts. Neither labeller saw
the R-24 legs.

| Metric | Value |
|---|---|
| raw agreement | 35 of 40 (0.875) |
| chance agreement | 0.720 |
| **Cohen's kappa** | **0.554** |
| L1 kinds | record 32, proposal 8 |
| L2 kinds | record 35, proposal 4, prereg 1 |

Every disagreement **changes what O5 would bind**, 5 of 5:
- `R-CL476` and `R-CL48`: proposal vs record
- `R-I45-47`: proposal vs record
- `R-SUITE-TIME`: proposal vs record
- `R-F102`: record vs prereg

Four of the five sit on the proposal-or-record line, the line that decides whether the graded and simulation legs
are owed.

| Option (on the 40) | required | failing | hollow |
|---|---|---|---|
| O1 every note (after step 1's copied grades) | 40 | 7 | 1 |
| O5 with L1's kinds | 40 | 5 | 0 |
| O5 with L2's kinds | 39 | 5 | 0 |

## The pre-registered decision

The rule was: *"kappa < 0.6: kind is not declarable consistently. The recommendation becomes O1 with the copied
grades, plus the landing report, and O5 is put to the ruler only as a rejected option, with this figure."*
**kappa = 0.554, so this rule applies.** O5 binds a little less (5 failing against 7, hollow 0 against 1 on the
sample), but two careful readers disagree on which notes it binds, every time it matters. An author declaring their
own note's kind would face the same boundary with a stake in the answer.

## Research, graded

The sources were fetched in this session's no-shell research leg and graded there (`research/R-CL322-scope-results.md`).
They are copied here, not re-graded.

| Grade | Source | Bearing on this result |
|---|---|---|
| A | Kaplow (1992), Rules versus Standards, 42 Duke L.J. 557 (abstract) | a bright-line rule is cheaper to apply than a judged category. The kappa shows "kind" is a judged category here, so O1's bright line wins |
| A | Cochrane Handbook ch. V (primary, a standard) | reused grades are carried into the citing document, not linked. That is what step 1 did for 63 notes |

The 0.6 cut is the conventional "substantial agreement" band. It was chosen a priori (Landis & Koch 1977, cited from
memory, not fetched in this run).

## Agreement

**Agreement:** the measurement (kappa 0.554 on 40 notes, both labellers blind), the simulation (the pre-registered
replay of both options on the same sample) and the graded research agree. Kind is not a bright line in this estate,
so a kind-scoped rule invites self-classification. O1, with the copied grades and the landing report, keeps the line
bright. They disagree only on cost: O5 would bind 2 fewer failing notes and 1 fewer hollow note in 40.

## Appendix: the labels, verbatim

| note | L1 | L2 |
|---|---|---|
| R-F170-shadow-promotion-applied.md | record | record |
| R-I45-47-stage-contracts.md | proposal | record |
| R-CL452-handoff-key.md | record | record |
| R-CL599-close-results-reach.md | record | record |
| R-CL242-sitting-reach.md | record | record |
| R-CL173-stale-index-evidence.md | record | record |
| R-F57-isus-research-proxy.md | record | record |
| R-CL116-double-send.md | record | record |
| R-CL476-fill-convention.md | proposal | record |
| R-CL622-hunted-coverage.md | record | record |
| R-CL566-run-write-proof.md | record | record |
| R-CL753-carried-follows-fold.md | record | record |
| R-F27-door-and-views.md | record | record |
| R-CL683-trading-constraint.md | record | record |
| R-F27-CL159-cluster-status.md | record | record |
| R-CL399-stated-gaps-shape.md | record | record |
| R-CL465-order-race-venue-fidelity.md | record | record |
| R-F199-pit-replay-proofs.md | record | record |
| R-SUITE-TIME-modular-tests-one-runner.md | proposal | record |
| R-AGENT-LAW-CONFINEMENT-AND-SANCTIONS.md | proposal | proposal |
| R-CL48-TIER-RERULE-ACTION.md | proposal | record |
| R-F03-data-gate.md | record | record |
| R-CL207-cost-block-round-trip.md | record | record |
| R-CL616-role-6-verifier.md | proposal | proposal |
| R-AGENT-SANDBOX-LANDSCAPE.md | record | record |
| R-CL459-presence-holdout-exclusion.md | record | record |
| R-CL521-per-bar-writes.md | record | record |
| R-CL616-robust-szz.md | record | record |
| R-F53-cl740-745-746-747.md | record | record |
| R-CL276-venue-fill-cost.md | record | record |
| R-F102-forward-averaged-trading.md | record | prereg |
| R-CL820-merged-line-endings.md | record | record |
| R-CL636-CL637-ignore-at-birth.md | record | record |
| R-CL382-ruling-quote-binding.md | record | record |
| R-CL463-f109-pinned-real-arm.md | record | record |
| R-F115-basket-paper-route.md | proposal | proposal |
| R-CL481-hold-selection.md | record | record |
| R-CL287-quote-sampler-session.md | record | record |
| R-CL750-sitting-root.md | record | record |
| R-CL686-vintage-ledger-residue.md | proposal | proposal |
