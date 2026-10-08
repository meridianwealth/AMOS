# BUILD ORDERS — every cluster, ready to paste

*Generated 2026-10-06 from `tools/fold_clusters.py`, so every cluster name is
exact and every DONE marking is derived from the live register rather than
remembered.*

**26 clusters to do, 31 already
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

## 1. F21-GOVERNANCE-TOOLING
**tier 1 · 1 of 7 rows open · RUNS ALONE**

**Already folded, not this window's work:** CL-12, CL-93, CL-94, CL-101, CL-103, CL-111. **Open:** CL-155.

`governance/done_index.py` and the fold's own tools — a BUILT claim is read out of PROSE so an OPEN row can grade as a FALSE DONE, a BUILT claim is verified against a commit whose content no longer exists in HEAD, staging a SYNTHESISED ledger drops other sessions' addenda, three in-force rulings are…

**THIS CLUSTER RUNS ALONE.** Nothing else may be writing the tree while it does — it edits machinery every other window lands its work through.

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F21-GOVERNANCE-TOOLING. Read `BRIEF_F21_GOVERNANCE_TOOLING.md` at the repo root FIRST, in full — its station 1 is already done and the brief corrects the handover on CL-111.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F21-GOVERNANCE-TOOLING
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 2. F02-GATES-THAT-CANNOT-FAIL
**tier 1 · 7 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 3. F03-DATA-GATE-GATES-NOTHING
**tier 1 · 4 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 4. F04-SHAPE-MAP-COVERAGE
**tier 1 · 5 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 5. F10-LOOP-COST-INPUT
**tier 1 · 5 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 6. F27-FAULT-INTAKE
**tier 1 · 1 of 3 rows open · can share a wave**

**Already folded, not this window's work:** CL-117, CL-159. **Open:** CL-166.

`tools/fold_pending/` + `tools/fold_clusters.py` — the fault log has no INTAKE DOOR: a new fault is appended by whatever one-off script its session writes (NINE near-duplicate appliers now), nothing checks the row conforms to `FAULT_LOG_HEADER` before it lands, and assigning it to a cluster is unaid…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F27-FAULT-INTAKE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F27-FAULT-INTAKE
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 7. F05-SPAWN-ROUTE-AND-EDGE-MAP
**tier 2 · 5 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 8. F06-TRIAL-REGISTRY-BLANK-SLOTS
**tier 2 · 2 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 9. F07-HUNT-ALLOCATOR-LEARNER
**tier 2 · 4 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 10. F09-LOOP-RECORD-UNTIMED
**tier 2 · 3 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 11. F12-ENSEMBLE-STATION
**tier 2 · 2 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 12. F13-BREADTH-AND-THEME
**tier 2 · 5 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 13. F14-VENDOR-FETCH-AND-TIME
**tier 2 · 4 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 14. F15-PREMIUM-AND-BUCKET-ROUTE
**tier 2 · 3 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 15. F17-CREATION-FEEDBACK-CIRCUIT
**tier 2 · 2 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 16. F20-HEALTH-ESTATE
**tier 2 · 1 of 7 rows open · can share a wave**

**Already folded, not this window's work:** CL-20, CL-84, CL-88, CL-90, CL-91, CL-92. **Open:** CL-163.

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 17. F22-HARNESS-HYGIENE
**tier 2 · 5 rows · can share a wave**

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
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 18. F29-RESTATED-CACHES
**tier 2 · 1 rows · can share a wave**

`research/trial_registry.py` and the `.US` caches — a judged trial carries no fingerprint of the bytes it was scored on, while `market_data.get_daily` re-fetches back-adjusted closes that restate on every dividend

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F29-RESTATED-CACHES.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F29-RESTATED-CACHES
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 19. F46-REGISTER-SHAPE-UNWATCHED
**tier 2 · 2 rows · can share a wave**

the one register's SHAPE is watched by nothing on its own account: an external writer can re-render `05-build/open-items.md` wholesale and every append-only monitor passes because no content is lost, while every register reader fails at once and the obvious repair, a git checkout of the file, destro…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F46-REGISTER-SHAPE-UNWATCHED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F46-REGISTER-SHAPE-UNWATCHED
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 20. F50-PASS-CANNOT-BE-REVOKED
**tier 2 · 2 rows · can share a wave**

the forward stage that addendum 643 hands a passed cell's later life to has no standing judge: `promotion_judge` is built and tested, its only first-party caller is a script absent from `daemon_manager.LOOPS`, and the decay monitor the tester loop does run files lessons that no consumer turns into a…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F50-PASS-CANNOT-BE-REVOKED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F50-PASS-CANNOT-BE-REVOKED
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 21. F52-EXECUTOR-ACCESS-DENIED
**tier 2 · 1 rows · can share a wave**

`scripts/loop_executor.py` + `runtime/command_executor.py` — the executor cycle raises an access error it records and nobody escalates

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F52-EXECUTOR-ACCESS-DENIED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F52-EXECUTOR-ACCESS-DENIED
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 22. F53-MILESTONE-UNSCORED
**tier 2 · 1 rows · can share a wave**

`data/health/goal_contract.json` + `health/checkers/double_loop.py` — the milestone's done-measures are validated as a template and never scored

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F53-MILESTONE-UNSCORED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F53-MILESTONE-UNSCORED
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 23. F56-DONE-CREDITED-TO-ANY-COMMIT
**tier 2 · 1 rows · can share a wave**

`done_index` verifies a BUILT claim by asking whether a commit touched a file the claim names on or after the claim's date, never whether that commit contains the claimed work - so a shared file committed by other sessions verifies claims that are still entirely uncommitted

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F56-DONE-CREDITED-TO-ANY-COMMIT.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F56-DONE-CREDITED-TO-ANY-COMMIT
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 24. F57-ISUS-RESEARCH-PROXY
**tier 2 · 1 rows · can share a wave**

t0_parity.SERIES_SPEC substitutes SPY.US (USD, S&P 500) for ISUS (GBX, MSCI USA Islamic) with no stated basis or measured fit, and every tester stage scores the holding on the substitute

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F57-ISUS-RESEARCH-PROXY.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F57-ISUS-RESEARCH-PROXY
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 25. F38-REJUDGE-DIAL-RACE
**tier 3 · 1 rows · can share a wave**

`scripts/counterfactual_cost_rejudge.py`: the parallel workers share one learned dial store, so a class's dial is measured on the first instrument to arrive; the harness-side repair is to measure each class's dial in the parent, in sorted order, before the pool starts (the loop is not edited)

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F38-REJUDGE-DIAL-RACE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F38-REJUDGE-DIAL-RACE
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## 26. F48-CITED-EVIDENCE-UNSTAGED
**tier 3 · 1 rows · can share a wave**

the citation test must accept an UNTRACKED evidence file before the commit, and the ledger stager never checks the newest addendum's cited files are in the commit

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F48-CITED-EVIDENCE-UNSTAGED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F48-CITED-EVIDENCE-UNSTAGED
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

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

## ~~F19-LOOP-MAIN-REFACTOR~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-19) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F01-JUDGE-VALIDATION-SET~~ — DONE, every row folded
**tier 1 · 7 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-25, CL-26, CL-27, CL-28, CL-29, CL-140, CL-141) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F08-HUNT-BY-SHAPE~~ — DONE, every row folded
**tier 1 · 4 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-21, CL-34, CL-77, CL-113) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F16-PAPER-AND-FORWARD-EVIDENCE~~ — DONE, every row folded
**tier 1 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-08, CL-63) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F25-GOV-CITED-RULINGS~~ — DONE, every row folded
**tier 1 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-115) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F23-TESTING-ENGINE-LOG~~ — DONE, every row folded
**tier 2 · 6 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-64, CL-67, CL-68, CL-70, CL-71, CL-73) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F26-ORDER-RACE-CLASSIFIER~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-116) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F28-LIVE-PATH-RESIDUE~~ — DONE, every row folded
**tier 2 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-121, CL-122) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F33-CROSS-ASSET-PANEL-OWNERS~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-130) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F34-LIVENESS-SCOPE~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-131) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F35-SITTING-RULING-ROUTE~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-132) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F43-TRUSTED-PREFIX-UNENFORCED~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-142) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F44-LEDGER-CORRECTION-MERGED~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-144) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F47-HELD-BOOK-SERIES-KEY~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-147) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F54-OPPORTUNITY-STAGE-MOVED~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-157) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F55-WORK-ORDER-DUPLICATES-REGROW~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-158) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F11-REGIME-MODULES-UNREACHED~~ — DONE, every row folded
**tier 3 · 3 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-04, CL-05, CL-52) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F18-STATISTICAL-POLICY~~ — DONE, every row folded
**tier 3 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-15, CL-97) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F24-EVIDENCE-NOT-IN-THE-TREE~~ — DONE, every row folded
**tier 3 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-60, CL-99) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F30-LENS-REACH-STALE~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-129) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F31-REJUDGE-SPAWN-IDS~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-118) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F32-REGIME-LOOPS-NOT-RUNNING~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-123) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F36-STAGE-REPORT-NOTES~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-133) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F37-SALTED-HASH-SEEDS~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-134) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F39-SHUFFLE-PLANT-BAR~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-136) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F40-CROSS-ASSET-SCALES~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-137) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F41-STRUCK-HEADING-PARSE~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-138) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F42-SIM-CALIBRATION-UNCHECKED~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-139) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F45-CITATION-ARTIFACTS-PATH~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-145) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F49-SAME-DAY-RHO-PROXY~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-149) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F51-REGISTER-ORDER-EOL~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-151) all carry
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
