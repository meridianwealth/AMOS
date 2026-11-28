# R-CL841: a fold that leaves a stale carry still lands

F118 / CL-841, session A7, worktree wt-A7, 2026-11-18. The guard that falls short here is my own CL-753 build
(e0ba364c).

## Route

The defect claim. `adaptive_apex/governance/promotion.py:228-230` (`stale_carries` docstring) says "a fold's
focused set reaches that test, so a fold that leaves a stale carry fails before it lands". CL-753's commit
e0ba364c states the limit itself: "a config-only edit's focused set does not reach the test; the close and the
promotion do".

- **Step 2 (the guard's own docstring) answered it.** The guard is a TEST. `tools/safe_commit.py` runs no test,
  and folds land with "Tests: none run" (the register row cites 20fcda2e, ledger 3b50b83e).
- **Step 5 (the store of what happened) confirmed it.** Promotion seq 14 (300370030b) was refused on CL-512's
  carry.
- **Clause (a) applies.** The docstring promises "fails before it lands", while the route that lands commits
  never runs it. That contradiction is the finding.

## Differential

- **G1: the commit route lacks the check.** `safe_commit` is the one path every commit takes (W4), and it reads
  neither the carried set nor the disposition table.
- **G2: the fold route lacks the act.** A fold should retire its fault's carries in the same commit.
  - There is no fold tool: folds are hand edits of `CL_DISPOSITION`, plus `FOLDED_CL_IDS` and the ratchet.
  - A fold tool would therefore be a new route, and a hand fold could still bypass it.
- **G3: the focused-set selector should reach the CL-753 test from an `id_registry.py` change.**
  - It already does, by the docstring's own account. The defect is that landing runs no focused set at all.
  - Making safe_commit run tests is a much larger change, and the selector's reach is not the gap.

The evidence separates them. In the replay below, every one of the 8 refusals is a hand fold that passed through
safe_commit, and no tool route was involved. G1 is the only choke point all eight crossed. G2's outcome follows
from G1: a refused fold has to retire or re-point its carries in the same commit before it lands.

## Gap

What is missing: a landing-time check that a commit does not make a promotion carry cite a folded fault. Today,
in its absence, the fold lands. The stale carry is first seen when the next nightly promotion is refused, and that
refusal blocks every other node until someone retires the carry by hand. This happened 8 times in 9 days, as the
replay below shows.

## Classification

This is engineering: the commit route's own guard. It involves no money, no venue order, no universe or
compliance change, no §51 or §46.3 amendment, no append-only rewrite, no external send, and no new number in a
decision path. It is not parked.

## Pre-mortem

"This fix failed in a month: why?"

| # | Failure | Answer |
|---|---|---|
| (i) | A peer's stale carry already at HEAD blocks an unrelated `id_registry.py` edit. | Only NEW stale entries refuse. Inherited ones are printed and never refused, the same rule as `git_env.landing_regressions`. |
| (ii) | `CL_DISPOSITION` gains a computed form (a `**` spread or a later `.update`), and the AST read misses keys. | The read refuses to guess. If it finds a spread, it reports UNMEASURED and refuses nothing, and a test pins the AST read against the import. |
| (iii) | A fold lands through a route other than safe_commit. | `HC.governance.commit_route` already names every commit without the route's trailer. |
| (iv) | The check slows every commit. | It runs only when the commit changes `id_registry.py` or the carried config. Measured: 7 ms to parse `id_registry.py`. |

## Research (graded)

| Grade | Source | Claim |
|---|---|---|
| A | Shingo, *Zero Quality Control: Source Inspection and the Poka-yoke System* (1986) (primary, the canonical text, widely replicated in manufacturing practice) | Inspect at the source, at the point where a defect is made, rather than at a later judgement inspection. A check placed downstream finds defects after they have cost something. |
| B | Fowler, "Continuous Integration" (2006, revised 2024) (a ThoughtWorks practitioner; it sells consulting). It shapes the design: a cheap, targeted check at landing, and no test run there.) | Keep the build fast. Integration checks belong in the mainline build, and expensive checks belong in later stages. |
| A | Git documentation, githooks(5): "pre-commit ... can be bypassed with the --no-verify option" (primary). Here the authority stays the promotion (`carried_problems`). This check only moves detection to the source, and `HC.governance.commit_route` covers the bypass.) | **Argues the other way**: a client-side landing check is advisory, because it can be bypassed, so the server or CI stage is the authority. |

## Reconciliation

- **Code.** The guard is a test that the route never runs.
- **Vault and record.**
  - CL-753's research and commit named the limit: "the close and the promotion do".
  - W4 says every commit goes through safe_commit.
  - FIX_DRILL step 20 makes safe_commit the only route.
- **Research.** Inspect at the source (A). Keep the check cheap (B).
- **Why they disagreed.** This is an unbuilt intent: the docstring's "fails before it lands" was meant to hold,
  but it was built on the assumption that a fold runs its focused set, and folds record "Tests: none run".
- **The opposing source.** It is correct that a client check is not the authority, so the promotion's own refusal
  is kept unchanged.

## Own measurement (derived from data: this repository's history)

`C:/t/replay841.py` replays the check over every commit that touched `adaptive_apex/governance/id_registry.py` or
`config/promotion_carried.json`, from the config's first commit to f73b57c4. That is 248 commits. For each commit
it computes the stale set (`promotion.stale_carries` over the commit's carried list and the commit's
`CL_DISPOSITION` keys, read by AST) minus its parent's stale set.

The check would have refused **8 commits**. Each one is a fold commit, and each named fault was later retired by
hand:

| Commit | Date | Fault(s) | Carries |
|---|---|---|---|
| 25ddded8 | 11-10 | CL-584 | 2 |
| 4d43b2d4 | 11-11 | CL-595 | 10 |
| 3b317039 | 11-11 | CL-630 | 1 |
| 81fd47f3 | 11-13 | CL-386 | 1, my own fold |
| 5bfca6c7 | 11-16 | CL-582 | 1 |
| 20fcda2e | 11-17 | CL-512 | 1 |
| b22b409c | 11-18 | CL-322 | 1 |
| 1c5196e8 | 11-18 | CL-509, CL-510 | 2 |

None of the other 240 commits would have been refused, so the replay found no false refusal.

The AST key read equals the imported `CL_DISPOSITION` at HEAD: 753 keys, no spreads, no later mutation of the
table.

## Simulation

Not owed as Monte Carlo, because no figure or threshold moves. The replay above is the full-population check
across all 248 commits: 8 caught out of 8 known, and 0 false refusals.

## Break-test

- **Reused holdout and hindsight labels.** The replay labels come from the check itself. Each is confirmed by a
  later hand retirement, not by my judgement.
- **Small N per cell and uncounted trials.** None: this is the whole population, with one design replayed once.
- **Cost differences.** 7 ms, and only on two paths.
- **A settled ruling it re-opens.** None. CL-753's ruling makes carries follow folds, and this enforces it.
- **An existing module it duplicates.** It duplicates nothing.
  - It reuses `promotion.stale_carries` and does not reimplement it.
  - It follows the shape of `fault_order.class_order_reasons` and `git_env.landing_regressions`: a pure function
    of the committed texts, with inherited findings never refused.

## What the mechanism does that the check does not require

CL-753's test only needs the committed set to be clean. The mechanism goes further:

- it refuses at the source, so a stale carry never reaches a promotion;
- it names the exact `tools/carried.py retire` or `--to` command in the refusal;
- it inherits a peer's existing stale entries without blocking unrelated work;
- it also refuses a config edit that adds a carry citing an already folded fault.

**Agreement:** code (the route runs no test), record (8 refused promotions' worth of hand retirements) and
research (inspect at the source) agree on G1. The one disagreement, that client checks can be bypassed (A), is
answered by keeping the promotion as the authority and `HC.governance.commit_route` as the bypass detector.

## Appendix: the replay, verbatim (added 2026-11-18 with the build, so the figure can be recomputed; `C:/t/replay841.py` was a scratch path)

```python
import ast, json, subprocess, sys
sys.path.insert(0, '.')
from adaptive_apex.governance.promotion import stale_carries
IR = 'adaptive_apex/governance/id_registry.py'; CF = 'config/promotion_carried.json'
def show(c, p):
    r = subprocess.run(['git', 'show', f'{c}:{p}'], capture_output=True)
    return r.stdout.decode('utf-8') if r.returncode == 0 else None
def keys(t):
    for n in ast.parse(t).body:
        if isinstance(n, ast.AnnAssign) and getattr(n.target, 'id', '') == 'CL_DISPOSITION':
            return {ast.literal_eval(x) for x in n.value.keys if x is not None}
    return set()
def stale(c):
    i, f = show(c, IR), show(c, CF)
    if not i or not f: return set()
    return {(e['fault'], e['node']) for e in stale_carries(json.loads(f)['carried'], keys(i))}
first = subprocess.run(['git','log','--format=%H','--reverse','--',CF],capture_output=True,text=True).stdout.split()[0]
cs = subprocess.run(['git','log','--format=%H %ad %s','--date=short','--reverse',f'{first}^..HEAD','--',IR,CF],capture_output=True,text=True).stdout.splitlines()
n = 0
for line in cs:
    c = line.split()[0]; new = stale(c) - stale(c + '^')
    n += 1
    if new: print(line[:110], '\n   NEW STALE:', sorted({f for f, _ in new}), len(new))
print('commits replayed', n)
```
