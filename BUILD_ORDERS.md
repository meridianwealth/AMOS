# BUILD ORDERS — every cluster, ready to paste

*Generated 2026-10-06 from `tools/fold_clusters.py`, so every cluster name is
exact and every DONE marking is derived from the live register rather than
remembered.*

**24 clusters to do, 1 already
done.** Re-generate this file if it has been a while: the first version of it
was stale within the hour because a session folded a whole cluster while it was
being written.

**How to use this.** Open a fresh Claude Code window, expand the block for the
cluster you are starting, copy the whole thing, paste it as ONE message. That
is all — the window does the rest and reports back. Nothing in a block needs
editing.

**The order.** Work down this document; it is already in the order to run.
Tier 1 and tier 2 come before tier 3 (your ruling of 2026-10-06), and the two
clusters marked **RUNS ALONE** must have the tree to themselves.

**The one that is worth doing early even though it looks like tidying** is
`F19-LOOP-MAIN-REFACTOR`. It splits the single file that **17 of the clusters
must edit**; until it lands they mostly cannot run in parallel, and doing it
early takes the programme from about 18 rounds to about 5. Its station 1 is
already done in section 11 of the handover.

Anything struck at the END of this file is already finished — do not start a
window on it.

After those two, run **3 to 5 windows at a time**, picking clusters from
different areas (trading loop / health estate / governance) so a collision is
obvious. Check what is safe together with:

```
py -3.14 tools/fold_clusters.py --waves
```

**Judging "done".** Believe it when the window reports (a) tests collected and
passed, before and after, (b) the addendum it wrote, and (c) what it did NOT
finish. No numbers means not finished.

**Expect roughly 45-50 windows in total** — most clusters are too big for one
window. Running 10 at a time is about 5 rounds rather than 24.

---

## 1. F19-LOOP-MAIN-REFACTOR
**tier 2 · 1 fault rows · RUNS ALONE**

`scripts/loop_background.py` — `main()` is 1,496 lines with no separable stages, its stages sharing one frame of locals (K18)

**THIS CLUSTER RUNS ALONE.** Nothing else may be writing the tree while it does — it edits machinery every other window lands its work through.

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F19-LOOP-MAIN-REFACTOR. Read **section 11** of `HANDOVER_2026-10-06_fault_fold_L10.md` FIRST — F19's station 1 is already done there, including the corrected line counts and the stage decomposition.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F19-LOOP-MAIN-REFACTOR
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 2. F01-JUDGE-VALIDATION-SET
**tier 1 · 5 fault rows · can share a wave**

`research/judge.py` + the judge call site — four overfitting validators are BUILT, TESTED and called by nothing, and the judge's own split is a fixed 75/25 where a rolling held-out window is ruled

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F01-JUDGE-VALIDATION-SET.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F01-JUDGE-VALIDATION-SET
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 3. F02-GATES-THAT-CANNOT-FAIL
**tier 1 · 5 fault rows · can share a wave**

`research/robustness_gate.py` + `drawdown_limit.py` — doors whose own record shows they have never come out the other way, and a creation score that is recorded and never compared to anything

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F02-GATES-THAT-CANNOT-FAIL.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F02-GATES-THAT-CANNOT-FAIL
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 4. F03-DATA-GATE-GATES-NOTHING
**tier 1 · 4 fault rows · can share a wave**

`research/data_gate.py` — the gate as built admits everything (its `tradeable` input is a class constant, not eligibility), 53 instruments carry a splice-seam waiver whose own consequence voids every statistic over the seam, no per-strategy depth requirement is composed, and the four ruled shortfall…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F03-DATA-GATE-GATES-NOTHING.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F03-DATA-GATE-GATES-NOTHING
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 5. F04-SHAPE-MAP-COVERAGE
**tier 1 · 5 fault rows · can share a wave**

`research/shape_family_map.py` + the loop's `EFFECTS` — ten of sixteen families are outside the map (so their KC4 trials and frozen F19 bindings are unfiled), sixteen families trade six shapes, three of eight published effects can never spawn, and four implemented non-price families are unreachable …

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F04-SHAPE-MAP-COVERAGE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F04-SHAPE-MAP-COVERAGE
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 6. F08-HUNT-BY-SHAPE
**tier 1 · 4 fault rows · can share a wave**

`research/edge_screen.py` + L09's `screen_core` — there is no HUNT: edge is found by a fixed sweep with no budget, no prior and no cost gate per shape; the unknown-unknown tier is unbuilt and its zero deadlocks the tier re-ruling; no mechanism proposer exists so a UU lead has no path to a stated mec…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F08-HUNT-BY-SHAPE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F08-HUNT-BY-SHAPE
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 7. F10-LOOP-COST-INPUT
**tier 1 · 4 fault rows · can share a wave**

the loop's cost input — the judge admits instruments the cost registry cannot price, the loop's cost figure is wrong in BOTH directions, the toll gate's bar is break-even rather than edge, and `r_volume_spike` charges cost on every bar of its hold rather than per trip

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F10-LOOP-COST-INPUT.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F10-LOOP-COST-INPUT
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 8. F16-PAPER-AND-FORWARD-EVIDENCE
**tier 1 · 2 fault rows · can share a wave**

the forward path — `paper_running_score` is computed on a ~47x-oversampled series, and forward evidence cannot tell a QUIET strategy from a STUCK engine because the same "no trades" reaches both

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F16-PAPER-AND-FORWARD-EVIDENCE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F16-PAPER-AND-FORWARD-EVIDENCE
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 9. F25-GOV-CITED-RULINGS
**tier 1 · 1 fault rows · can share a wave**

`config/system.yaml` + `runtime/economics.py` — two decision-path numbers (the edge-to-cost bar 2.0 and the haircut 0.5, with a future 0.75 gated on KC4) are attributed to `R-ECON-1` and `R-ECON-2`, and `ruling_register.by_id` returns NOTHING for either: no ledger entry, no register entry, no verbat…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F25-GOV-CITED-RULINGS.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F25-GOV-CITED-RULINGS
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 10. F05-SPAWN-ROUTE-AND-EDGE-MAP
**tier 2 · 4 fault rows · can share a wave**

`research/spawn.py` — nine of ten designed creation routes cannot reach `spawn()`, a strategy carries no route id so nothing can fold performance by how it was born, `edge_map` arrives as the constant `"flat"`, and "mechanism" means two different things across the estate with the glossary defining n…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F05-SPAWN-ROUTE-AND-EDGE-MAP.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F05-SPAWN-ROUTE-AND-EDGE-MAP
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 11. F06-TRIAL-REGISTRY-BLANK-SLOTS
**tier 2 · 2 fault rows · can share a wave**

`research/trial_registry.py` — two declared slots that no writer has ever filled: `Trial.regime_label` (the spec's own join point, left blank) and `Trial.cluster_id`

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F06-TRIAL-REGISTRY-BLANK-SLOTS.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F06-TRIAL-REGISTRY-BLANK-SLOTS
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 12. F07-HUNT-ALLOCATOR-LEARNER
**tier 2 · 4 fault rows · can share a wave**

`research/hunt_allocation.py` — the learner's return path is unplugged and the one plugged-in learner is fed a zero, `tier_budget` allocates nothing (the ruled 50/35/15 is reported per arm and never applied), the arm key keeps a vendor suffix so some arms can never be queued, and the only instrument…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F07-HUNT-ALLOCATOR-LEARNER.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F07-HUNT-ALLOCATOR-LEARNER
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 13. F09-LOOP-RECORD-UNTIMED
**tier 2 · 3 fault rows · can share a wave**

`scripts/loop_background.py` + `data/loop_state/` — the loop's own logs are untimed prose, so the record cannot say WHEN, WHICH or WHY; the judged row persists no performance profile, so the moments and durations the gates need are recomputed or absent; and the judged-row files are not the full judg…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F09-LOOP-RECORD-UNTIMED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F09-LOOP-RECORD-UNTIMED
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 14. F12-ENSEMBLE-STATION
**tier 2 · 2 fault rows · can share a wave**

`research/spec_ensemble.py` — the ensemble station is skipped, so the judge sees the book's single point rather than the family's average; and experiment E1 was never run, where the pooled fit wins and today's cited defaults come LAST

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F12-ENSEMBLE-STATION.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F12-ENSEMBLE-STATION
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 15. F13-BREADTH-AND-THEME
**tier 2 · 5 fault rows · can share a wave**

`research/trial_clustering.py` + the mandate — nominal breadth is 3.6x effective, no theme taxonomy exists so the estate cannot say which return sources it captures, theme reachability is not derived from the mandate, breadth admission is never measured, and the ruled two-variants-per-theme bound is…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F13-BREADTH-AND-THEME.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F13-BREADTH-AND-THEME
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 16. F14-VENDOR-FETCH-AND-TIME
**tier 2 · 4 fault rows · can share a wave**

`data_vendors/market_data.py` + the fetch path — every exception is caught as one exception and re-asked next sweep with no memory, aux series are stale with three of four having no refresh path, intraday cells are produced in volume and have never reached a gate, and a timestamp the estate minted i…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F14-VENDOR-FETCH-AND-TIME.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F14-VENDOR-FETCH-AND-TIME
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 17. F15-PREMIUM-AND-BUCKET-ROUTE
**tier 2 · 3 fault rows · can share a wave**

the fabric-to-creation handover — the fabric holds presence at family x instrument and hands creation only family x bucket, no bucket VERDICT exists so creation judges bucket members individually, and creation has no hold/premium route at all (a premium its sweep finds is refused by KC1 on every tim…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F15-PREMIUM-AND-BUCKET-ROUTE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F15-PREMIUM-AND-BUCKET-ROUTE
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 18. F17-CREATION-FEEDBACK-CIRCUIT
**tier 2 · 2 fault rows · can share a wave**

`research/creation_score.py` + the checklist — deflation scope contradicts `creation_score`'s own stated contract, and there is no closed circuit from a failed strategy to the next spawn's convention (the pieces exist and nothing joins them)

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F17-CREATION-FEEDBACK-CIRCUIT.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F17-CREATION-FEEDBACK-CIRCUIT
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 19. F20-HEALTH-ESTATE
**tier 2 · 6 fault rows · can share a wave**

`adaptive_apex/health/` — the checker has no discrimination question so it raised neither CL-02 nor CL-03, three monitors grade a month-old universe snapshot, the weekly sealed-plant harness crashed on every cell and the checker would have reported a pass, the power receipt reports a class at a leng…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F20-HEALTH-ESTATE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F20-HEALTH-ESTATE
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 20. F22-HARNESS-HYGIENE
**tier 2 · 4 fault rows · can share a wave**

harnesses and daemons that contaminate what they measure — the planted judge harness writes into LIVE loop state, the creation daemon is not restarted when the rule engine changes, the broker probe rewrites `config/system.yaml` through a YAML dumper and destroys every comment, and a determinism test…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F22-HARNESS-HYGIENE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F22-HARNESS-HYGIENE
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 21. F23-TESTING-ENGINE-LOG
**tier 2 · 6 fault rows · can share a wave**

five rows whose own text says **REFERRED TO THE TESTING ENGINE'S FAULT LOG (to be created)** — the live order path treats every rejection alike, the tester re-evaluates a fixed set, the live decision journal cannot replay a restart, account and position sync has no owner, and nothing decides what ha…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F23-TESTING-ENGINE-LOG.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F23-TESTING-ENGINE-LOG
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 22. F11-REGIME-MODULES-UNREACHED
**tier 3 · 3 fault rows · can share a wave**

`runtime/regime_exit.py`, `runtime/regime_forecast.py` and `research/regime_weight_test.py` — one passed its own gate and reaches no consumer, one FAILED and the file does not say so, and R-CL-09's station between the ensemble and the judge is skipped

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F11-REGIME-MODULES-UNREACHED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F11-REGIME-MODULES-UNREACHED
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 23. F18-STATISTICAL-POLICY
**tier 3 · 2 fault rows · can share a wave**

estate-wide statistical policy with no owner — MinTRL is the binding gate and it is a bar-length problem, and no outlier or winsorization policy exists anywhere

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F18-STATISTICAL-POLICY.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F18-STATISTICAL-POLICY
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 24. F24-EVIDENCE-NOT-IN-THE-TREE
**tier 3 · 2 fault rows · can share a wave**

evidence that is not in the repository — the measurements four rows cite exist only in a session scratchpad, with no script or artifact in the tree; and three modules (hypothesis registry, family mechanism, series provenance) are reachable and unreached

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F24-EVIDENCE-NOT-IN-THE-TREE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F24-EVIDENCE-NOT-IN-THE-TREE
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (609, 610, 611 are the newest)

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Four long-standing failures
are named individually in the handover's section 1. Record tests COLLECTED
alongside tests PASSED, before and after your own changes, and compare against
those four. Never report a pass count alone — a pass count cannot detect a
deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## ~~F21-GOVERNANCE-TOOLING~~ — DONE, every row folded
**tier 1 · 6 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-12, CL-93, CL-94, CL-101, CL-103, CL-111) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## If something goes wrong

| symptom | what it is | what to do |
|---|---|---|
| A window says another session changed a file under it | two clusters touching one file; the map has been wrong twice | tell both windows to message each other, then re-run `--conflicts` |
| A window reports done with no test numbers | not finished | ask for collected and passed, before and after |
| A window stops saying its context is full | correct behaviour, by instruction | open a fresh window and give it the same block; it will pick up from the record |
| `--check` reports unclustered faults | a new fault was logged and not clustered | it names the id; give that id to the next window |
