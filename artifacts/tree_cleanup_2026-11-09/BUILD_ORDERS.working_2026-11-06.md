# BUILD ORDERS — every cluster, ready to paste

*Generated 2026-10-06 from `tools/fold_clusters.py`, so every cluster name is
exact and every DONE marking is derived from the live register rather than
remembered.*

**46 clusters to do, 93 already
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
**tier 1 · 3 of 16 rows open · RUNS ALONE**

**Already folded, not this window's work:** CL-12, CL-93, CL-94, CL-101, CL-103, CL-111, CL-155, CL-238, CL-241, CL-275, CL-302, CL-304, CL-309. **Open:** CL-360, CL-453, CL-533.

mechanism - WRITTEN FOR CL-12, CL-93, CL-94, CL-101, CL-103, CL-111, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): `governance/done_index.py` and the fold's own tools — a BUILT claim is read out of PROSE so an OPEN row can grade as a FALSE DONE, a BUILT claim is verified against a commit whose content no longer exists in HEAD, staging a SYNTHESISED ledger drops other sessions' addenda, three in-force rulings are…

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-360 [joined later]: **[GOVERNANCE]** The DONE index compares a row's hand-written short commit hash with git's AUTOMATIC abbreviation by string equality, so when the repository grows past git's next abbreviation length every row citing a 7-character commit stops matching its own commit
- CL-453 [joined later]: **[GOVERNANCE]** The commit route's merge-forward replaces the live `MILESTONE_LEDGER.md` WITHOUT the ledger's append lock: `sync_worktree` re-reads the file, then writes a temp and renames it over the ledger, so an addendum or note another session appends through `locked_append` between that re-rea…
- CL-533 [joined later]: **[GOVERNANCE]** A tool run in the shared tree executes every session's UNCOMMITTED code, so its output can be committed onto a HEAD that cannot read it: the commit route checks the bytes it lands and never whether the landed tree still imports what they feed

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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F21-GOVERNANCE-TOOLING --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F21-GOVERNANCE-TOOLING --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 2. F10-LOOP-COST-INPUT
**tier 1 · 4 of 31 rows open · can share a wave**

**Already folded, not this window's work:** CL-06, CL-09, CL-14, CL-17, CL-152, CL-198, CL-207, CL-216, CL-217, CL-222, CL-223, CL-224, CL-229, CL-284, CL-306, CL-311, CL-329, CL-433, CL-439, CL-440, CL-442, CL-443, CL-455, CL-456, CL-491, CL-503, CL-506. **Open:** CL-529, CL-531, CL-553, CL-561.

mechanism - WRITTEN FOR CL-06, CL-09, CL-14, CL-17, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): the loop's cost input — the judge admits instruments the cost registry cannot price, the loop's cost figure is wrong in BOTH directions, the toll gate's bar is break-even rather than edge, and `r_volume_spike` charges cost on every bar of its hold rather than per trip

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-529 [joined later]: **[ALERTS]** Five creation-loop passes have been refused at T2 since September for want of a cost schedule, and nothing has told anyone: they were judged before the F10 fold so their pass rows carry no cost block and wrote no registration need (the creation-side needs store does not exist on disk); …
- CL-531 [joined later]: **[ALERTS]** The P1 alert TRADED SERIES STALE can never fire: `stale_traded_series` tests `f.symbol in traded`, where the freshness reading's symbol is the sidecar's `BTC-USD.CC` / `XRP-USD.CC` and the traded universe reads `BTC-USD` / `XRP-USD`, so no reading matches; and the reading it would match…
- CL-553 [joined later]: **[COST]** The nightly COST DRIFT line prints IBKR verdicts from measurements that are fifteen days old as if they were tonight's: `latest_measurements` keeps the newest row per (venue, instrument, kind) with no age cut, the IBKR preview and quote ledgers last wrote on 2026-10-20 (the last gateway l…
- CL-561 [joined later]: **[COST]** A check that every resolved spread width's median sits EXACTLY on an endpoint of its samples has read red since 2026-10-29 on a floating-point near-tie: two one-tick ETH-USD quotes differ by 5.6e-6 bps because the mid moved, so the median sits 3.3e-6 of the range from the endpoint instead…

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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F10-LOOP-COST-INPUT --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F10-LOOP-COST-INPUT --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 3. F100-VAULT-READERS-UNPINNED
**tier 2 · 1 of 2 rows open · can share a wave**

**Already folded, not this window's work:** CL-342. **Open:** CL-462.

mechanism - WRITTEN FOR CL-342, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): tests that read the vault WORKING COPY where their verdict should be a function of the repo commit - the CL-335 class beyond the two ratchet tests R-CL335-1 pinned; the pinned reader `id_registry.build_index_at` exists

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-462 [joined later]: **[TESTS]** The F100 vault-readers gate runs pytest on its probe files in a system-temp folder, and since the release gate runs simulation gates from a throwaway export that is also in system temp, pytest's rootdir becomes the system temp folder itself; collection then walks its ~38,700 entries, oth…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F100-VAULT-READERS-UNPINNED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F100-VAULT-READERS-UNPINNED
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F100-VAULT-READERS-UNPINNED --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F100-VAULT-READERS-UNPINNED --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 4. F106-SEALED-SUITE
**tier 2 · 1 of 4 rows open · can share a wave**

**Already folded, not this window's work:** CL-378, CL-411, CL-412. **Open:** CL-566.

mechanism - WRITTEN FOR CL-378, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): the suite and the gates run where data/ is the live store and tests read or silently skip on live store content, so a test run is not isolated and a sandbox run hides tests

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-566 [joined later]: **[TESTING / SUITE]** `tests/test_f70_data_acts.py` `test_the_presample_rejudge_runs_the_loops_judge_counted_and_writes_where_it_writes` proves it wrote nowhere live by reading the LIVE stores' mtimes before and after (`data/trials/kc4_pool.jsonl`, `data/loop_state/bg_passes.jsonl`, `bg_failures.jso…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F106-SEALED-SUITE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F106-SEALED-SUITE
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F106-SEALED-SUITE --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F106-SEALED-SUITE --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 5. F109-ADOPT-AUTHORITY
**tier 2 · 1 of 4 rows open · can share a wave**

**Already folded, not this window's work:** CL-367, CL-406, CL-407. **Open:** CL-463.

mechanism - WRITTEN FOR CL-367, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): who may adopt is agreed, not enforced: --by is free text, the gate verdict is read from a mutable stamp in the release folder, and --interim bypasses it

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-463 [joined later]: **[TESTS]** The F109 adopt-authority gate's REAL arm names seven ruling ids as NEGATIVES that must not resolve, five of which were provisionals awaiting presentation when chosen and were RATIFIED the same day, so M4 reads RED on adopt_authority correctly resolving them as rulings that bind no releas…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F109-ADOPT-AUTHORITY.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F109-ADOPT-AUTHORITY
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F109-ADOPT-AUTHORITY --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F109-ADOPT-AUTHORITY --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 6. F118-RELEASE-GATE-CLEARING
**tier 2 · 6 of 35 rows open · can share a wave**

**Already folded, not this window's work:** CL-421, CL-422, CL-423, CL-424, CL-425, CL-432, CL-436, CL-441, CL-444, CL-445, CL-449, CL-450, CL-461, CL-468, CL-470, CL-471, CL-474, CL-477, CL-478, CL-515, CL-526, CL-535, CL-542, CL-543, CL-548, CL-549, CL-563, CL-564, CL-567. **Open:** CL-469, CL-547, CL-550, CL-551, CL-562, CL-565.

mechanism - WRITTEN FOR CL-421, CL-422, CL-423, CL-424, CL-425, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): a release build's gate cannot reach PASS on code alone: gates go stale when a later fold changes what they reach and nothing reruns them, a gate's verdict rests on estate state no record declares, the mc gates run in an export with no repository history, nine gates outrun the per-gate budget, and th…

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-469 [joined later]: **[GOVERNANCE]** The CL-351 cache-pair gate's J5 requires the SHARED arm's timed publish count to reach 10 times the CONTEND build arm's, two 15-second throughput runs whose ratio falls with machine load, so the gate reads RED (6 of 7) under the release gate's concurrent load on code that is GREEN a…
- CL-547 [joined later]: **[HEALTH]** `creation_funnel.measure_creation_funnel` reads each judgement ledger through a 4 MB tail, and judged rows now run about 11 KB each, so any day older than the tail's reach reads no rows at all and reads IDLE where the loop was really STARVING; `shadow_proposals.state_history` replays hi…
- CL-550 [joined later]: **[HARNESS]** `scripts/mc_cl368_nightly_backup.py` and `scripts/mc_f66_artifact_records.py` crash with no verdict when their own scratch repository's git call fails under machine load, the shape CL-449 fixed for the release-model gate alone, so the close reads a harness failure as a code RED; the ca…
- CL-551 [joined later]: **[HARNESS]** `scripts/mc_loop_stage_noop.py` reads RED on I2, I3 and I5 since the creation loop gained sweep-start stages it does not isolate: both of its arms run the aux feed producers and read and write outside their world, so its old-against-new comparison no longer holds on one code
- CL-562 [joined later]: **[HARNESS]** `scripts/mc_f100_vault_readers.py` aborted at collection in a release export, because its probes and the export both sit under the system temp folder, so pytest listed that folder and a peer's vanishing folder raised; every state then held one nameless case and I3, I5 and P1 read false…
- CL-565 [joined later]: **[GOVERNANCE]** `scripts/mc_cl404_receipt_chain_anchor.py` reads RED as built on H1, 24 of 300 even worlds, on every release and promotion that selects it, and no accepted-RED entry covers it: addendum 927 kept H1's wording until a section 46.3 repair rules otherwise, and no such repair has been ru…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F118-RELEASE-GATE-CLEARING.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F118-RELEASE-GATE-CLEARING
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F118-RELEASE-GATE-CLEARING --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F118-RELEASE-GATE-CLEARING --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 7. F12-ENSEMBLE-STATION
**tier 2 · 3 of 6 rows open · can share a wave**

**Already folded, not this window's work:** CL-45, CL-51, CL-326. **Open:** CL-361, CL-362, CL-559.

mechanism - WRITTEN FOR CL-45, CL-51, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): `research/spec_ensemble.py` — the ensemble station is skipped, so the judge sees the book's single point rather than the family's average; and experiment E1 was never run, where the pooled fit wins and today's cited defaults come LAST

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-361 [joined later]: **[CREATION]** The station's ruled cost c/2 x the change in p-bar is LINEAR, and a per-order flat minimum is not: on a flat-fee venue every partial step of the averaged position pays the full minimum in the market and a fraction of it in the creation judge, so the judge undercharges the station by t…
- CL-362 [joined later]: **[CREATION]** The station's return, p-bar(t-1) x the bar's LOG return, is not the return of any executable book: an averaged position held as units (the forward scheme) or re-weighted to a constant mix earns ln(1 + p-bar x r), which exceeds p-bar x ln(1 + r) by about half p-bar(1 - p-bar) sigma squ…
- CL-559 [joined later]: **[CREATION]** On up to 25 daily instruments per family over 2009-2025, the ensemble station's averaged position scores below the family's book point, about -0.03 annual Sharpe (t -2.73 over 278 family-years, the t overstated because family-years share years), and the sign splits by family: reversio…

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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F12-ENSEMBLE-STATION --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F12-ENSEMBLE-STATION --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 8. F125-FORWARD-AUX-REPLAY
**tier 2 · 1 rows · can share a wave**

mechanism - written for CL-486 (still open: CL-486): the forward replay runs aux-fed rules without the series the creation judge registered for them

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-486 [founding]: **[FORWARD]** The forward replay cannot reproduce an aux-fed rule's positions: the creation loop registers the live VIX, the cached Bitcoin leader, the low-volatility ranking and each instrument's own volume into the rules' auxiliary store before judging (`family_scope.register_sweep_series`, `loop_…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F125-FORWARD-AUX-REPLAY.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F125-FORWARD-AUX-REPLAY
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F125-FORWARD-AUX-REPLAY --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F125-FORWARD-AUX-REPLAY --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 9. F131-INTRADAY-HORIZON
**tier 2 · 4 of 6 rows open · can share a wave**

**Already folded, not this window's work:** CL-517, CL-519. **Open:** CL-520, CL-521, CL-541, CL-568.

mechanism - WRITTEN FOR CL-517, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): the hunt runs daily rules on sub-day bars and scopes every newer family to 1d, and the judge prices a sub-day decision at the next close while the fill delay is unmeasured, so no intraday horizon has ever been tested or could pass

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-520 [joined later]: **[JUDGE]** R-CL517-2 (iv) rules that every judgement priced under the declared delay bound is RE-RUN under the measured delay once a venue's delay is bounded on both legs, before and after recorded, a pass that does not survive retired; only the detector is built
- CL-521 [joined later]: **[LIVE]** The live path runs once per tester cycle (3,600 s), so it cannot trade a sub-hour hold, and the delay bound R-CL517-2 sets from it (at least that poll) is longer than a 15m or 1h bar: those decisions fall back to the NEXT CLOSE by the ruling's NO_FINE clause, which is earlier than the liv…
- CL-541 [joined later]: **[JUDGE]** A sub-day EURUSD fill is priced from the 1-minute feed and scored against the bar feed, and the two sit a steady level apart, so one leg priced from each charges or credits that level as if it were return
- CL-568 [joined later]: **[RESEARCH]** R-CL521-2's rule is LESS accurate than the next close on a 1h bar at IBKR's 3,660 s bound, against the ruling's own stated ground of accuracy: the bound is 60 s longer than the bar, so the first close at or after it comes about 59 minutes after the bound, while the next close comes 60…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F131-INTRADAY-HORIZON.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F131-INTRADAY-HORIZON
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F131-INTRADAY-HORIZON --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F131-INTRADAY-HORIZON --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 10. F132-LOOP-SCHEDULER
**tier 2 · 1 of 3 rows open · can share a wave**

**Already folded, not this window's work:** CL-522, CL-524. **Open:** CL-557.

mechanism - WRITTEN FOR CL-522, CL-524, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): the tester loop is one batch checklist on one clock: it sleeps a fixed interval after the work, its work is store re-reading that grows with the store, and its cadence is the live path's cadence and the delay bound's basis, so no sub-day order can be timed by its bar and no step can run on its own c…

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-557 [joined later]: **[TESTER LOOP]** The tester has no refresher of its own: `get_daily` returns the cached file whenever it exists and `refresh` is False, and T1 calls it without `refresh`, so a closed bar reaches the tester only when some other loop rewrites that cache; on the tester's own legs a closed daily bar fi…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F132-LOOP-SCHEDULER.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F132-LOOP-SCHEDULER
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F132-LOOP-SCHEDULER --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F132-LOOP-SCHEDULER --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 11. F133-CATALOGUE-ADMITS-NON-SECURITIES
**tier 2 · 2 rows · can share a wave**

mechanism - written for CL-527, CL-528 (still open: CL-527, CL-528): the catalogue discovery admits a universe member from the SPELLING of a vendor symbol (a 1-to-6-letter ticker becomes a .US equity, a six-letter currency string becomes a FOREX pair) and never reads the row it came from (name, cusip, the two legs), so cash rows and self-pairs enter the universe as s…

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-527 [founding]: **[PROSPECTING]** The catalogue discovery admits every 1-to-6-letter ticker in a certified-index holdings snapshot as a US equity, and the SPWO snapshot's thirteen CASH rows (SWISS FRANC, EURO, BRAZILIAN REAL, CANADIAN DOLLAR, CHINESE YUAN, AUSTRALIAN DOLLAR, MALAYSIAN RINGGIT, SWEDISH KRONA, THAI B…
- CL-528 [founding]: **[PROSPECTING]** The forex catalogue discovery admits a vendor pair whose base and quote are the same currency: USDUSD.FOREX, EUREUR.FOREX and GBPGBP.FOREX are members of the discovered universe, each a constant series of 1.0 (USDUSD 1h: 35,956 bars, one distinct value), and the creation loop has s…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F133-CATALOGUE-ADMITS-NON-SECURITIES.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F133-CATALOGUE-ADMITS-NON-SECURITIES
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F133-CATALOGUE-ADMITS-NON-SECURITIES --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F133-CATALOGUE-ADMITS-NON-SECURITIES --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 12. F134-QUEUED-CARRY-UNGRADED
**tier 2 · 1 rows · can share a wave**

mechanism - written for CL-534 (still open: CL-534): the carried-decision grader reads only a one-bar `pending`, so a sub-day twin's queued orders across a tester cycle reach no reader

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-534 [founding]: **[FORWARD]** The carried-decision grader reads only the paper twin's one-bar carry, so a sub-day twin's QUEUED orders carried across a tester cycle are graded by nothing: `pending_carry.carry_events` builds an event only from a state row's `pending`, which the delayed twin (CL-523) leaves None whil…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F134-QUEUED-CARRY-UNGRADED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F134-QUEUED-CARRY-UNGRADED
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F134-QUEUED-CARRY-UNGRADED --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F134-QUEUED-CARRY-UNGRADED --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 13. F135-T2-UNKNOWN-ORDER
**tier 2 · 1 rows · can share a wave**

mechanism - written for CL-536 (still open: CL-536): T2's order path records an unknown order on the journal and holds its next order, but no T2 code looks the order up at the venue, and the IBKR adapter does not send the client id a lookup would need

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-536 [founding]: **[LIVE PATH]** The T2 order path cannot resolve an order whose existence is unknown: a submit whose answer was lost, or a death between the intent and the send, leaves an unanswered SUBMIT_INTENT on the journal that nothing in T2 looks up by client id, so since CL-524 that strategy's next order is …

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F135-T2-UNKNOWN-ORDER.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F135-T2-UNKNOWN-ORDER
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F135-T2-UNKNOWN-ORDER --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F135-T2-UNKNOWN-ORDER --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 14. F138-ORDER-TAG-GRAMMAR
**tier 2 · 1 rows · can share a wave**

mechanism - written for CL-538 (still open: CL-538): the AMOS1 tag splits on the separator its strategy ids contain, so it refuses every registered id and a caller's fallback hides that

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-538 [founding]: **[LIVE PATH]** The AMOS1 order tag cannot carry any registered strategy id: every id holds the tag's own separator (S-BG-0238), so `make_client_order_id` refuses it and `parse_client_order_id` reads such a tag as not ours; the live bot catches the refusal and tags the order AMOS1-APEX, so a venue f…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F138-ORDER-TAG-GRAMMAR.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F138-ORDER-TAG-GRAMMAR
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F138-ORDER-TAG-GRAMMAR --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F138-ORDER-TAG-GRAMMAR --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 15. F139-SUITE-TIME-ONE-RUNNER
**tier 2 · 2 of 3 rows open · can share a wave**

**Already folded, not this window's work:** CL-554. **Open:** CL-560, CL-574.

mechanism - WRITTEN FOR CL-554, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): the estate's proving work is repeated and serialised where its answer is already on record: every build owes a full suite twice by hand while the nightly promotion runs it daily and attributes it; the close's test step is serial and its base-side gates re-run verdicts of commits that cannot change; …

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-560 [joined later]: **[HARNESS]** The gate selector does not see a relative import: `release_gates.gate_modules` reads `ImportFrom` at level 0 only, so a module a package imports with `from .sibling import X` is outside every gate's closure, and a change to it selects a fraction of the gates that really reach it
- CL-574 [joined later]: **[GOVERNANCE]** The test selector's harness set is the static import closure of conftest.py, which follows imports inside functions, so 80 modules read as harness where conftest really loads 15, and a change to any data module selects the whole suite.

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F139-SUITE-TIME-ONE-RUNNER.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F139-SUITE-TIME-ONE-RUNNER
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F139-SUITE-TIME-ONE-RUNNER --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F139-SUITE-TIME-ONE-RUNNER --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 16. F142-RULE-BREADTH
**tier 2 · 1 rows · can share a wave**

mechanism - written for CL-577 (still open: CL-577): `research/family_scope.py` and the admission files admit rules one by one on a person's word; no programme adds several researched rules per family and horizon

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-577 [founding]: **[CREATION]** Each bar size and market holds at most one rule designed for its horizon, and adding a rule has run through one-at-a-time questions to Hussain about its settings: nothing makes researching, testing, break-testing, simulating and adding several rules per family a standing programme of …

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F142-RULE-BREADTH.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F142-RULE-BREADTH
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F142-RULE-BREADTH --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F142-RULE-BREADTH --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 17. F20-HEALTH-ESTATE
**tier 2 · 1 of 11 rows open · can share a wave**

**Already folded, not this window's work:** CL-20, CL-84, CL-88, CL-90, CL-91, CL-92, CL-163, CL-170, CL-312, CL-349. **Open:** CL-556.

mechanism - WRITTEN FOR CL-20, CL-84, CL-88, CL-90, CL-91, CL-92, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): `adaptive_apex/health/` — the checker has no discrimination question so it raised neither CL-02 nor CL-03, three monitors grade a month-old universe snapshot, the weekly sealed-plant harness crashed on every cell and the checker would have reported a pass, the power receipt reports a class at a leng…

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-556 [joined later]: **[HEALTH]** One unparseable line in the KC4 pool stops the whole nightly: `kc4_pool_resolver` calls `json.loads` on every line unguarded, so the grounded-live step raises and the run ends there, with no receipt saying why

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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F20-HEALTH-ESTATE --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F20-HEALTH-ESTATE --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 18. F22-HARNESS-HYGIENE
**tier 2 · 1 of 29 rows open · can share a wave**

**Already folded, not this window's work:** CL-85, CL-86, CL-102, CL-112, CL-156, CL-201, CL-204, CL-215, CL-218, CL-233, CL-234, CL-236, CL-244, CL-288, CL-289, CL-290, CL-357, CL-358, CL-365, CL-366, CL-370, CL-371, CL-383, CL-391, CL-392, CL-417, CL-464, CL-507. **Open:** CL-546.

mechanism - WRITTEN FOR CL-85, CL-86, CL-102, CL-112, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): harnesses and daemons that contaminate what they measure — the planted judge harness writes into LIVE loop state, the creation daemon is not restarted when the rule engine changes, the broker probe rewrites `config/system.yaml` through a YAML dumper and destroys every comment, and a determinism test…

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-546 [joined later]: **[REPORTING]** The run room's tier line reads a missing paper registry as admitted 0, a silent zero where the record is absent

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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F22-HARNESS-HYGIENE --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F22-HARNESS-HYGIENE --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 19. F72-FILL-CAPTURE-UNSCHEDULED
**tier 2 · 1 of 2 rows open · can share a wave**

**Already folded, not this window's work:** CL-227. **Open:** CL-530.

mechanism - WRITTEN FOR CL-227, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): the venue fill capture (`scripts/capture_venue_telemetry.py`) has no scheduled runner, so every reader of the captured fills (the book ladder in `adaptive_apex/testing/venue_book.py`) reads UNMEASURED

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-530 [joined later]: **[CONNECTORS]** The IBKR state provider turns every HTTP error into an empty answer: `fills_recent`, `_positions`, `_orders` and `_account_summary` each `return []` or None on `status_code >= 400`, so an UNAUTHENTICATED gateway (401 on every endpoint, which is the gateway's state right now) reads a…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F72-FILL-CAPTURE-UNSCHEDULED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F72-FILL-CAPTURE-UNSCHEDULED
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F72-FILL-CAPTURE-UNSCHEDULED --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F72-FILL-CAPTURE-UNSCHEDULED --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 20. F98-IN-PLACE-STORE-WRITES
**tier 2 · 1 of 4 rows open · can share a wave**

**Already folded, not this window's work:** CL-336, CL-351, CL-438. **Open:** CL-544.

mechanism - WRITTEN FOR CL-336, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): standing loops rewrite stores in place (truncate then write) while the daemon manager restarts them with a forced tree kill, so a restart, crash or power loss mid-write leaves a torn store

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-544 [joined later]: **[LOOPS]** A hard machine stop leaves a run of NUL bytes at the end of an append-only store, and every reader that parses each line dies on it: the creation loop stopped at startup from 16:45 on 2026-11-04 until a person looked

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F98-IN-PLACE-STORE-WRITES.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F98-IN-PLACE-STORE-WRITES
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F98-IN-PLACE-STORE-WRITES --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F98-IN-PLACE-STORE-WRITES --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 21. F110-LEARNED-GATE-CR007
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-381 (still open: CL-381): `adaptive_apex/reporting/l_emitter.py` `learned_gate` tests that five keys are non-empty where signed CR-007 requires five conditions (a parameter or label changed, citable window and n, a receipt, reproducible from the ledger)

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-381 [founding]: **[REPORTING]** The learned ledger's gate checks five KEYS where signed CR-007 requires five CONDITIONS, so a monitor's repeated observation that changed nothing is published as learning

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F110-LEARNED-GATE-CR007.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F110-LEARNED-GATE-CR007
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F110-LEARNED-GATE-CR007 --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F110-LEARNED-GATE-CR007 --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 22. F112-RELEASE-INTERPRETER-ISOLATION
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-385 (still open: CL-385): a release shares the one system interpreter with every session, so an install changes live behaviour; a per-release virtual environment would make the release's packages its own

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-385 [founding]: **[RELEASE]** A release runs on the one shared system interpreter, so any session's pip install still changes what the live loops compute; F108 detects it, nothing prevents it

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F112-RELEASE-INTERPRETER-ISOLATION.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F112-RELEASE-INTERPRETER-ISOLATION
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F112-RELEASE-INTERPRETER-ISOLATION --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F112-RELEASE-INTERPRETER-ISOLATION --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 23. F114-STATED-GAPS-SHAPE
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-399 (still open: CL-399): a schedule's stated gaps declared as one string are split into characters by the estimate's tuple()

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-399 [founding]: **[COST]** ISUS's measured schedule declares its stated gaps as ONE parenthesised string, not a tuple, so every ISUS v3 and 2c lookup reports 1,025 one-character exclusions

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F114-STATED-GAPS-SHAPE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F114-STATED-GAPS-SHAPE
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F114-STATED-GAPS-SHAPE --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F114-STATED-GAPS-SHAPE --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 24. F115-BASKET-PAPER-ROUTE
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-401 (still open: CL-401): a multi-instrument hold the bucket verdict passes has no paper route: the tester's intake and engine take single-instrument strategies, and R-CL-27's pooled conventions are unruled for a basket hold

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-401 [founding]: A basket hold the bucket verdict nominates and the hold doors PASS has no paper route: its judged row is written to the bucket-verdict record and nothing reads it into the tester

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F115-BASKET-PAPER-ROUTE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F115-BASKET-PAPER-ROUTE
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F115-BASKET-PAPER-ROUTE --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F115-BASKET-PAPER-ROUTE --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 25. F117-STAGE-CENSUS-RECEIPTS
**tier 3 · 2 of 3 rows open · can share a wave**

**Already folded, not this window's work:** CL-418. **Open:** CL-414, CL-419.

mechanism - written for CL-414 (still open: CL-414): the loop-learning stage census's excluded folders contradict the live-store classification, so a store a loop fills is outside the census

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-414 [founding]: **[HEALTH]** The loop-learning stage census excludes the receipts folder as not a ledger any loop fills, although the tester and the executor fill the receipt chain there
- CL-419 [joined later]: **[HEALTH]** The loop-learning stage census counts a module that only NAMES a loop's stores (a classification table) as a module that READS them, so importing such a module makes a loop read as learning from another loop's ledger

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F117-STAGE-CENSUS-RECEIPTS.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F117-STAGE-CENSUS-RECEIPTS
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F117-STAGE-CENSUS-RECEIPTS --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F117-STAGE-CENSUS-RECEIPTS --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 26. F122-SIZE-BY-EVIDENCE-RULING
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-466 (still open: CL-466): the size-by-evidence shrink was built and wired PROVISIONAL with its pre-registered gate RED on a measured growth trade, and the ruling that decides it was raised in addendum 322's prose and routed to no row, ticket or sitting item

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-466 [founding]: **[TESTING, A RULING]** The size-by-evidence gate has been RED on its own pre-registration since it was built, waiting on Hussain's ruling on the growth trade, and that ruling is carried by no register row, ticket or sitting item, so nothing puts it to him and every release build reads the RED as a …

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F122-SIZE-BY-EVIDENCE-RULING.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F122-SIZE-BY-EVIDENCE-RULING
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F122-SIZE-BY-EVIDENCE-RULING --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F122-SIZE-BY-EVIDENCE-RULING --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 27. F123-SIZE-VERDICT-PREREG
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-467 (still open: CL-467): the size-aware-verdict break-test's pre-registration asks an exact zero of a Monte Carlo rate and a 95% bar its tested bound misses on the safe side, so the gate is RED by construction and its section 46.3 repair was never raised

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-467 [founding]: **[A CHECK, A RULING]** The size-aware-verdict break-test has been RED on two of its own pre-registered arms since it was built, and the section 46.3 repair its own output names was never raised: arm 2 asks a Monte Carlo disagreement rate to be EXACTLY 0.0, which no finite run can deliver, and arm 3…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F123-SIZE-VERDICT-PREREG.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F123-SIZE-VERDICT-PREREG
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F123-SIZE-VERDICT-PREREG --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F123-SIZE-VERDICT-PREREG --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 28. F126-J1-ORDER-WHILE-SHUT
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-489 (still open: CL-489): scenario J1-1's oracle and the live order session disagree on whether an order sent while the venue is shut (queued for the opening auction) is a breach

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-489 [founding]: **[SCENARIOS]** Scenario J1-1's oracle reads ANY order SENT while the venue session is shut as the failure, while the live order path now deliberately sends a market-on-open order while shut (R-CL479-1), which executes only at the next opening auction: two owners disagree on whether sending while sh…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F126-J1-ORDER-WHILE-SHUT.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F126-J1-ORDER-WHILE-SHUT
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F126-J1-ORDER-WHILE-SHUT --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F126-J1-ORDER-WHILE-SHUT --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 29. F127-HOLD-ROUTE-IN-PASS-READERS
**tier 3 · 2 rows · can share a wave**

mechanism - written for CL-494, CL-495 (still open: CL-494, CL-495): readers of the creation pass ledger built for timing passes count `route: hold-premium` rows (CL-74, addendum 892) as if they were timing passes: the creation funnel reads a hold pass as the loop FLOWING, and the milestone's paper trail counts a hold row, which carries no g3 prediction, as due a g3 …

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-494 [founding]: **[HEALTH]** The creation funnel reads every row of the pass ledger as a creation pass, with no route filter, so the 34 `route: hold-premium` passes judged on 2026-10-29 make it read FLOWING while no timing strategy has passed since 2026-10-02 (the last, S-BG-18767). With the hold rows set aside the…
- CL-495 [founding]: **[HEALTH]** The milestone's paper-trail reader counts a strategy as DUE a g3 resolution once it has 63 distinct paper periods, choosing candidates from every pass row; the 34 hold-premium pass rows carry g3 None, so the g3 ledger never registers them and no resolution can ever exist. The measure wi…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F127-HOLD-ROUTE-IN-PASS-READERS.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F127-HOLD-ROUTE-IN-PASS-READERS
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F127-HOLD-ROUTE-IN-PASS-READERS --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F127-HOLD-ROUTE-IN-PASS-READERS --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 30. F130-F59-GATE-REGISTRATION
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-516 (still open: CL-516): `scripts/mc_f59_regime_proposals.py`'s worlds, size floor and power record were registered on the unbounded labeller; the live code runs the bounded one, so the gate's proof and the code disagree and its RED is accepted by ruling rather than measured

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-516 [founding]: **[GATE]** F59's regime-proposal gate was registered on the unbounded labeller (FILTERED-1) and never re-registered when F60 bounded it (FILTERED-2, 1,008 bars): its size band floor, its power record (65 / 99 / 100%) and its committed GREEN record describe a labeller the live code no longer runs, so…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F130-F59-GATE-REGISTRATION.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F130-F59-GATE-REGISTRATION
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F130-F59-GATE-REGISTRATION --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F130-F59-GATE-REGISTRATION --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 31. F137-RELEASE-TEMP-ESTATES
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-537 (still open: CL-537): the release tool's temporary estate copies are never removed and nothing watches them

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-537 [founding]: **[HARNESS]** `tools/release.py` makes its inventory and gate estate under a `tempfile.mkdtemp` base (`amos-release-inventory-*`) and nothing removes it: each close or build leaves a whole estate copy in the system temp folder, 147 of them on 2026-11-04, so reading their total size alone ran past 30…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F137-RELEASE-TEMP-ESTATES.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F137-RELEASE-TEMP-ESTATES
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F137-RELEASE-TEMP-ESTATES --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F137-RELEASE-TEMP-ESTATES --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 32. F141-LIBRARY-RETIRED
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-575 (still open: CL-575): `research/family_scope.py` `prior_library_looks` and `research/strategy_library.py` bind to the retired 244-strategy library files

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-575 [founding]: **[CREATION]** The 244-strategy library, the August scorecard workbook and its specification file, still stands in the tree as a live input although its strategies are old and vague and no standing loop takes a strategy from it: the creation loop reads the specification file at run time to count ear…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F141-LIBRARY-RETIRED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F141-LIBRARY-RETIRED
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F141-LIBRARY-RETIRED --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F141-LIBRARY-RETIRED --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 33. F38-REJUDGE-DIAL-RACE
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-135 (still open: CL-135): `scripts/counterfactual_cost_rejudge.py`: the parallel workers share one learned dial store, so a class's dial is measured on the first instrument to arrive; the harness-side repair is to measure each class's dial in the parent, in sorted order, before the pool starts (the loop is not edited)

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-135 [founding]: **[COST RESEARCH]** The counterfactual re-judge's sandbox fixes each class's regime-lag dial on whichever instrument reaches the judge FIRST, so the dial is a race between workers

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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F38-REJUDGE-DIAL-RACE --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F38-REJUDGE-DIAL-RACE --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 34. F45-CITATION-ARTIFACTS-PATH
**tier 3 · 1 of 2 rows open · can share a wave**

**Already folded, not this window's work:** CL-145. **Open:** CL-397.

mechanism - WRITTEN FOR CL-145, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): `citation_check.unresolvable_paths` reports a span as naming no file whenever `resolve_code_path` (code roots only) returns None, so a tracked `.py` under `artifacts/` reads as missing

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-397 [joined later]: **[CITATIONS]** A tracked file at the repository ROOT cited by its bare name reads MISSING to the newest-addendum path test: a slash-less token can resolve only through the code-root basename map, so conftest.py, the throwaway scripts and any root-level source a clone carries are reported as citatio…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F45-CITATION-ARTIFACTS-PATH.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F45-CITATION-ARTIFACTS-PATH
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F45-CITATION-ARTIFACTS-PATH --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F45-CITATION-ARTIFACTS-PATH --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 35. F48-CITED-EVIDENCE-UNSTAGED
**tier 3 · 1 of 2 rows open · can share a wave**

**Already folded, not this window's work:** CL-148. **Open:** CL-173.

mechanism - WRITTEN FOR CL-148, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): the citation test must accept an UNTRACKED evidence file before the commit, and the ledger stager never checks the newest addendum's cited files are in the commit

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-173 [joined later]: **[GOVERNANCE]** The ledger stager's cited-evidence check asks the SHARED INDEX whether a cited file is held by a commit, never HEAD, so a file ALREADY COMMITTED refuses the whole ledger commit whenever the index lacks its entry — and the remedy it prints would record an addendum as travelling witho…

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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F48-CITED-EVIDENCE-UNSTAGED --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F48-CITED-EVIDENCE-UNSTAGED --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 36. F71-PERMISSION-OWNERS-DISAGREE
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-221 (still open: CL-221): the compliance permission records (ruling, pre-trade gate, class sign-off, external standard) disagree about what is permitted

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-221 [founding]: **[COMPLIANCE]** The futures permission has three owners that disagree: R-CL-21 rules futures eligible and the Sharia gate instrument-agnostic, the pre-trade gate refuses the future type outright, and AAOIFI Shari'ah Standard No. 20 forbids futures

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F71-PERMISSION-OWNERS-DISAGREE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F71-PERMISSION-OWNERS-DISAGREE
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F71-PERMISSION-OWNERS-DISAGREE --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F71-PERMISSION-OWNERS-DISAGREE --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 37. F74-STANDING-REDS-UNOWNED
**tier 3 · 9 of 16 rows open · can share a wave**

**Already folded, not this window's work:** CL-239, CL-316, CL-317, CL-318, CL-319, CL-320, CL-321. **Open:** CL-322, CL-341, CL-364, CL-508, CL-509, CL-510, CL-511, CL-512, CL-513.

mechanism - WRITTEN FOR CL-239, ALL FOLDED: whether it describes the open rows below is UNKNOWN - read each row (CL-505): tripwire tests that fire on a real change are recorded in each suite note as baseline reds and routed to no owner, so the trip is never acted on

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-322 [joined later]: **[TESTS]** Twelve research notes lack an R-24 leg or an Agreement line against a ratchet literal of 2 set when research/ held three notes; no note regressed, the count grew with new notes; the red is `tests/test_r24_proposal_legs.py::test_the_nonconforming_note_count_only_falls_and_no_note_regresse…
- CL-341 [joined later]: **[TESTS]** Eight sibling cost-block tests carry the same 'loader is failing' literal floor (more than 50 blocks) that R-F74-4 struck in the span test, so they fire on a WORKING loader that publishes 48 of 48 blocks; the reds are `tests/test_creation_reads_cost_block.py::test_the_loader_actually_loa…
- CL-364 [joined later]: **[TEST]** `test_a_measured_instrument_resolves_DEARER_than_the_flat_constant` asserts STRICTLY dearer than the crypto class constant, and a registry-priced Kraken row TIES it: the Kraken schedules price exchange commission only (spread a stated gap), so BTC-USD and XRP-USD resolve to 0.016 = `CLASS…
- CL-508 [joined later]: **[HARNESS]** `scripts/mc_cl199_forward_stopout.py` cannot pass in a hand-off close: run with no arguments it prints its usage and exits 2, because its `main` requires one of `--part WORLD SEED`, `--determinism` or `--summarise` and falls through to `ap.print_help(); return 2`; the close's gate runn…
- CL-509 [joined later]: **[HARNESS]** `scripts/mc_register_row_shape.py` reads GREEN on its clean run and then exits 1 with *"NO PLANT RAN (6 declared) — this run does not show the invariants can fail"*, because its plants run only under a flag the close never passes; so every hand-off close records it RED while the regist…
- CL-510 [joined later]: **[HARNESS]** `scripts/mc_cl307_ruling_record.py` crashes in its own world W5: it assigns one ruled row twice (a second session over the first) expecting `ruling_record.RulingRefused`, but the refusal now comes from the assignments layer as `assignments.AssignmentRefused` (*"CL-284's ruling in adden…
- CL-511 [joined later]: **[HEALTH]** `scripts/mc_f86_build_retirement.py` and `scripts/mc_f86_order_retirement.py` pass every planted fault and every mutant and still read RED, because their pre-registered LIVE predictions assume declared condition keys and `adaptive_apex/governance/id_registry.py` `CONDITION_FAULTS` is EM…
- CL-512 [joined later]: **[CREATION]** `scripts/mc_spawn_provenance.py` reads FAILED on breach I7 on every close: the family `volatility_risk_premium` maps shape `threshold` to `threshold_macro`, which `shape_family_map.NO_CONVENTION_FAMILIES` declares carries NO convention, so `spawn` raises `SpecSilent` (*"SPEC SILENT: s…
- CL-513 [joined later]: **[HARNESS]** `scripts/mc_joint_signal_replay.py` and `scripts/mc_joint_signal_replay_v2.py` read RED at base and head in the hand-off closes while both read GREEN (rc 0, *"break tests done; cost grid max abs err 0.466"*, sha1 a2b9b43b and 7a8be032) when run alone in the live tree on 2026-11-03: the…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F74-STANDING-REDS-UNOWNED.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F74-STANDING-REDS-UNOWNED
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F74-STANDING-REDS-UNOWNED --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F74-STANDING-REDS-UNOWNED --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 38. F76-BREADTH-RULING-WORDS
**tier 3 · 2 of 3 rows open · can share a wave**

**Already folded, not this window's work:** CL-266. **Open:** CL-246, CL-247.

mechanism - written for CL-246, CL-247 (still open: CL-246, CL-247): a ruled breadth or theme rule (addendum 533) whose words, built as written, cannot do what the rule is for

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-246 [founding]: **[RESEARCH]** R2's screen conjunct cannot refuse a null family once it has been screened on many cells: 'passed on at least one cell' at 5% per cell admits a family with no edge 65% of the time at 20 cells and 95% at 60, so the admission bar reduces to its breadth conjunct
- CL-247 [founding]: **[RESEARCH]** R1's theme vocabulary excludes the accounting themes on a premise the cache contradicts: the estate holds point-in-time quarterly fundamentals with filing dates back to 1985 for about 60 names

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F76-BREADTH-RULING-WORDS.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F76-BREADTH-RULING-WORDS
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F76-BREADTH-RULING-WORDS --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F76-BREADTH-RULING-WORDS --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 39. F79-VENUE-FILL-FIELDS
**tier 3 · 1 of 2 rows open · can share a wave**

**Already folded, not this window's work:** CL-278. **Open:** CL-277.

mechanism - written for CL-277 (still open: CL-277): a live venue adapter returns a fill without a field the forward stage's realised-cost reading needs, so that venue's fills are counted and never costed (IBKR: the commission)

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-277 [founding]: **[EXECUTION]** The IBKR live adapter never reads a fill's commission: `submit_order` polls to `filled` and `avg_fill_price` only, so every IBKR venue fill reaches T2 without its explicit cost and is counted as a fill without a cost, never priced

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F79-VENUE-FILL-FIELDS.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F79-VENUE-FILL-FIELDS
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F79-VENUE-FILL-FIELDS --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F79-VENUE-FILL-FIELDS --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 40. F80-CAPTURE-HOLE-BACKFILL
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-280 (still open: CL-280): a coverage hole on a bounded-lookback venue (IBKR, 7 days) has no backfill act, so the venue book reads UNMEASURED for every later day

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-280 [founding]: **[TESTING]** A coverage HOLE on a bounded-lookback venue is permanent: once the fill capture's OK runs for IBKR are further apart than its 7-day lookback (or its first OK run comes more than 7 days after the grant), the book reads UNMEASURED naming the hole on every later day, and no act in the est…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F80-CAPTURE-HOLE-BACKFILL.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F80-CAPTURE-HOLE-BACKFILL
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F80-CAPTURE-HOLE-BACKFILL --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F80-CAPTURE-HOLE-BACKFILL --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 41. F84-QUOTE-SAMPLER-SESSION
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-287 (still open: CL-287): the quote sampler counts a sample by the venue's GRADE (realtime only) while the defect it guards against is the SESSION, so regular-hours delayed quotes are dropped and a realtime pre-open indicative would be counted

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-287 [founding]: **[COST]** The quote sampler's counting rule keys on the venue's GRADE (realtime only) when the defect it guards against is the SESSION (a closed-market indicative quote): a two-sided DELAYED quote inside regular hours is the NBBO of fifteen minutes earlier and is excluded with the closed-market one…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F84-QUOTE-SAMPLER-SESSION.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F84-QUOTE-SAMPLER-SESSION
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F84-QUOTE-SAMPLER-SESSION --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F84-QUOTE-SAMPLER-SESSION --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 42. F85-US-REALTIME-ENTITLEMENT
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-286 (still open: CL-286): the IBKR account carries no US realtime market-data entitlement, so no US quote can ever be COUNTED by the sampler and every quote-measured US figure stands on delayed data

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-286 [founding]: **[COST]** The pre-registered closer for the US spread point - the IBKR quote sampler on a stratified US subset - cannot produce a COUNTED sample on this account even when the gateway is logged in: every US snapshot of 2026-09-30 came back graded DELAYED (field 6509 'D') because the account carries …

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F85-US-REALTIME-ENTITLEMENT.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F85-US-REALTIME-ENTITLEMENT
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F85-US-REALTIME-ENTITLEMENT --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F85-US-REALTIME-ENTITLEMENT --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 43. F87-OCCASION-STALE-EVIDENCE
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-295 (still open: CL-295): `adaptive_apex/research/regime_proposals.py`'s occasion and restoring value are computed over the whole labelled history, while the labeller they judge has a bounded memory; evidence older than the labeller's depth describes a labeller state that no longer exists

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-295 [founding]: **[REGIME]** F59's occasion reads the WHOLE labelled history, so after the bounded labeller (F60) has absorbed a past volatility decline the occasion keeps firing on that stale evidence and raises a proposal whose forward right value is the current one

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F87-OCCASION-STALE-EVIDENCE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F87-OCCASION-STALE-EVIDENCE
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F87-OCCASION-STALE-EVIDENCE --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F87-OCCASION-STALE-EVIDENCE --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 44. F89-SEASONALITY-WINDOW
**tier 3 · 3 rows · can share a wave**

mechanism - written for CL-299 (still open: CL-299): `run_specifications.r_seasonality` — the turn-of-month rule holds days 2-4, not the convention's last day plus first three

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-299 [founding]: **[CREATION]** The `seasonality` rule tests trading days 2-4 of each month while its form cites the E15a turn-of-month convention (the last trading day plus the first three): the return of the first trading day, the core of the effect the convention cites, is never held
- CL-569 [joined later]: **[CREATION]** On a sub-day series the `seasonality` rule counts BARS as trading days: it is long for the first d bars of each month (45 minutes at 15m, 3 hours at 1h for d=3), which is no calendar effect any source names, and the creation loop judges it on those bars
- CL-576 [joined later]: **[CREATION]** The `seasonality` family is hunted on spot FX and crypto cells while every source its form cites measures an equity effect, and on an FX cross its window can sit a day off because the rule reads the vendor's date stamp

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F89-SEASONALITY-WINDOW.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F89-SEASONALITY-WINDOW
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F89-SEASONALITY-WINDOW --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F89-SEASONALITY-WINDOW --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 45. F94-ROLL-READS-PRINT-BOUNCE
**tier 3 · 1 rows · can share a wave**

mechanism - written for CL-331 (still open: CL-331): Roll's identification test cannot tell a quoted spread's bounce from bad or auction prints in the vendor's bars

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-331 [founding]: **[COST]** Roll on the vendor's 15-minute closes IDENTIFIES print bounce as spread on a large cap: GMAB.CO reads 87.6 bps (z -28.6, rho1 -0.35) from 268 reversal pairs above 1% in one year, so creation charges Genmab about 101.7 bps a round trip

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F94-ROLL-READS-PRINT-BOUNCE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F94-ROLL-READS-PRINT-BOUNCE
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F94-ROLL-READS-PRINT-BOUNCE --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F94-ROLL-READS-PRINT-BOUNCE --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends
```

</details>

---

## 46. F96-SUITE-WRITES-REPO-CACHE
**tier 3 · 5 rows · can share a wave**

mechanism - written for CL-333 (still open: CL-333): suite tests write into the repo's own cache folder, and a test that keys its skip on that folder's existence turns red by order

**OPEN ROWS, EACH IN ITS OWN WORDS - the work:**

- CL-333 [founding]: **[TEST]** `test_the_resolver_names_the_file_get_bars_actually_reads` skips on the ABSENCE of the cache DIRECTORY, while other suite tests write vintage ledgers into the repo's own cache folder; once that folder exists with no series in it the test FAILS ('no cached series was available'), so its ve…
- CL-386 [joined later]: **[TESTS]** 41 scenario and paper-runner tests append their planted paper trades to the LIVE tree's `artifacts/paper_test/` decision log on every suite run, because the M11 harness constructs its recorder with a cwd-relative default output folder; the file is append-only by standing rule and is now …
- CL-387 [joined later]: **[TESTS]** Four creation-loop tests overwrite the LIVE creation loop's data-gate state store on every suite run, because the loop writes it to its module-level state folder, which those tests do not redirect
- CL-389 [joined later]: **[TESTS]** A creation-loop test appends a planted parked cell to the LIVE park store when an earlier test in the same worker has left creation-loop state behind, because the data-gap module binds the park store as a cwd-relative module path; whether it writes depends on test ORDER
- CL-483 [joined later]: **[DATA]** The vintage ledger of a cache file is always written under the LIVE cache's vintages folder, whatever folder the file was published to, so every test and gate that publishes into a temporary cache appends planted rows to the live ledgers, and a planted row then becomes the previous vintag…

<details><summary>paste this whole block into a fresh window</summary>

```text
Take cluster F96-SUITE-WRITES-REPO-CACHE.

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster F96-SUITE-WRITES-REPO-CACHE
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

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim F96-SUITE-WRITES-REPO-CACHE --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release F96-SUITE-WRITES-REPO-CACHE --session <you>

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
**tier 1 · 11 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-25, CL-26, CL-27, CL-28, CL-29, CL-140, CL-141, CL-191, CL-192, CL-193, CL-476) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F02-GATES-THAT-CANNOT-FAIL~~ — DONE, every row folded
**tier 1 · 13 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-01, CL-02, CL-03, CL-13, CL-65, CL-128, CL-165, CL-172, CL-396, CL-408, CL-409, CL-430, CL-435) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F03-DATA-GATE-GATES-NOTHING~~ — DONE, every row folded
**tier 1 · 6 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-39, CL-40, CL-41, CL-54, CL-308, CL-415) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F04-SHAPE-MAP-COVERAGE~~ — DONE, every row folded
**tier 1 · 9 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-11, CL-23, CL-30, CL-31, CL-44, CL-254, CL-473, CL-570, CL-571) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F08-HUNT-BY-SHAPE~~ — DONE, every row folded
**tier 1 · 9 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-21, CL-34, CL-77, CL-113, CL-189, CL-190, CL-219, CL-249, CL-269) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F104-NO-BACKUP~~ — DONE, every row folded
**tier 1 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-368, CL-472) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F105-MONEY-PATH-ROOT-ANCHOR~~ — DONE, every row folded
**tier 1 · 4 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-369, CL-373, CL-374, CL-375) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F119-S28-RELEASE-FLOW~~ — DONE, every row folded
**tier 1 · 4 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-426, CL-427, CL-428, CL-429) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F121-AGENT-LAW-HOOKS~~ — DONE, every row folded
**tier 1 · 5 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-446, CL-447, CL-448, CL-451, CL-458) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F16-PAPER-AND-FORWARD-EVIDENCE~~ — DONE, every row folded
**tier 1 · 8 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-08, CL-63, CL-480, CL-490, CL-501, CL-523, CL-525, CL-545) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F25-GOV-CITED-RULINGS~~ — DONE, every row folded
**tier 1 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-115, CL-242) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F27-FAULT-INTAKE~~ — DONE, every row folded
**tier 1 · 7 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-117, CL-159, CL-166, CL-363, CL-380, CL-402, CL-505) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F73-KILL-SWITCH-MISSING-DEFAULT~~ — DONE, every row folded
**tier 1 · 7 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-230, CL-250, CL-251, CL-252, CL-260, CL-267, CL-268) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F91-SESSION-ACCOUNTABILITY~~ — DONE, every row folded
**tier 1 · 23 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-305, CL-314, CL-315, CL-323, CL-324, CL-325, CL-335, CL-337, CL-338, CL-339, CL-340, CL-343, CL-344, CL-347, CL-350, CL-355, CL-356, CL-388, CL-400, CL-420, CL-431, CL-437, CL-452) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F97-SCORECARD-TRUNCATED~~ — DONE, every row folded
**tier 1 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-334) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F05-SPAWN-ROUTE-AND-EDGE-MAP~~ — DONE, every row folded
**tier 2 · 6 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-42, CL-43, CL-47, CL-56, CL-143, CL-310) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F06-TRIAL-REGISTRY-BLANK-SLOTS~~ — DONE, every row folded
**tier 2 · 3 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-55, CL-78, CL-200) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F07-HUNT-ALLOCATOR-LEARNER~~ — DONE, every row folded
**tier 2 · 6 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-24, CL-48, CL-53, CL-82, CL-475, CL-488) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F09-LOOP-RECORD-UNTIMED~~ — DONE, every row folded
**tier 2 · 4 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-49, CL-69, CL-87, CL-502) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F102-FORWARD-AVERAGED-TRADING~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-348) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F107-CODE-IDENTITY~~ — DONE, every row folded
**tier 2 · 3 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-372, CL-376, CL-377) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F113-RECEIPT-CHAIN-LOCK~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-393) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F116-RECEIPT-CHAIN-WATCH~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-405) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F120-NIGHTLY-OVER-ITS-LIMIT~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-434) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F124-RSI-FORM~~ — DONE, every row folded
**tier 2 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-485, CL-496) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F128-UNPRICED-T2-REGISTRATIONS~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-504) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F129-TELEGRAM-ACTIVITY-FEED~~ — DONE, every row folded
**tier 2 · 3 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-514, CL-539, CL-540) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F13-BREADTH-AND-THEME~~ — DONE, every row folded
**tier 2 · 7 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-18, CL-32, CL-33, CL-35, CL-98, CL-220, CL-259) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F14-VENDOR-FETCH-AND-TIME~~ — DONE, every row folded
**tier 2 · 13 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-10, CL-16, CL-66, CL-72, CL-214, CL-327, CL-410, CL-416, CL-487, CL-518, CL-532, CL-552, CL-558) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F140-CLOSE-COST~~ — DONE, every row folded
**tier 2 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-572, CL-573) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F15-PREMIUM-AND-BUCKET-ROUTE~~ — DONE, every row folded
**tier 2 · 5 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-46, CL-74, CL-75, CL-459, CL-481) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F17-CREATION-FEEDBACK-CIRCUIT~~ — DONE, every row folded
**tier 2 · 3 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-07, CL-50, CL-555) all carry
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
**tier 2 · 3 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-116, CL-181, CL-465) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F28-LIVE-PATH-RESIDUE~~ — DONE, every row folded
**tier 2 · 16 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-121, CL-122, CL-174, CL-175, CL-176, CL-177, CL-178, CL-179, CL-180, CL-226, CL-256, CL-257, CL-479, CL-492, CL-493, CL-497) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F29-RESTATED-CACHES~~ — DONE, every row folded
**tier 2 · 3 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-120, CL-292, CL-484) all carry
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
**tier 2 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-131, CL-194) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F35-SITTING-RULING-ROUTE~~ — DONE, every row folded
**tier 2 · 13 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-132, CL-196, CL-231, CL-307, CL-313, CL-354, CL-382, CL-394, CL-413, CL-460, CL-498, CL-499, CL-500) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F43-TRUSTED-PREFIX-UNENFORCED~~ — DONE, every row folded
**tier 2 · 4 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-142, CL-182, CL-183, CL-482) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F44-LEDGER-CORRECTION-MERGED~~ — DONE, every row folded
**tier 2 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-144, CL-454) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F46-REGISTER-SHAPE-UNWATCHED~~ — DONE, every row folded
**tier 2 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-146, CL-161) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F47-HELD-BOOK-SERIES-KEY~~ — DONE, every row folded
**tier 2 · 3 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-147, CL-186, CL-279) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F50-PASS-CANNOT-BE-REVOKED~~ — DONE, every row folded
**tier 2 · 5 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-150, CL-162, CL-169, CL-199, CL-395) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F52-EXECUTOR-ACCESS-DENIED~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-153) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F53-MILESTONE-UNSCORED~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-154) all carry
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

## ~~F56-DONE-CREDITED-TO-ANY-COMMIT~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-160) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F57-ISUS-RESEARCH-PROXY~~ — DONE, every row folded
**tier 2 · 3 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-164, CL-187, CL-188) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F58-TRACKED-LIVE-STORES~~ — DONE, every row folded
**tier 2 · 7 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-167, CL-237, CL-240, CL-253, CL-264, CL-265, CL-404) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F59-D7-CLASS-UNPROPOSED~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-168) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F60-REGIME-WINDOW-UNBOUNDED~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-171) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F62-BOUNDARY-OWNER-CALLERS~~ — DONE, every row folded
**tier 2 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-184, CL-185) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F63-EXECUTION-LATENCY-UNMEASURED~~ — DONE, every row folded
**tier 2 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-197, CL-228) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F64-RCL16-RETURN-UNITS~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-202) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F66-ARTIFACT-RECORDS-UNGUARDED~~ — DONE, every row folded
**tier 2 · 8 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-205, CL-232, CL-235, CL-255, CL-262, CL-263, CL-303, CL-390) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F68-FORWARD-COST-BASIS~~ — DONE, every row folded
**tier 2 · 6 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-208, CL-209, CL-210, CL-225, CL-258, CL-276) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F69-GHOST-MATCH-UNANCHORED~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-211) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F70-DATA-GAP-OPEN-ITEMS~~ — DONE, every row folded
**tier 2 · 9 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-212, CL-213, CL-243, CL-261, CL-271, CL-272, CL-273, CL-274, CL-285) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F77-BREADTH-RECORD-UNSCHEDULED~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-248) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F78-ASK-TIER-RATCHET~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-270) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F81-US-EQUITY-SPREAD-POINT~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-281) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F86-WORK-ORDER-RETIREMENT~~ — DONE, every row folded
**tier 2 · 4 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-291, CL-293, CL-294, CL-296) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F88-CREATION-E-FORM~~ — DONE, every row folded
**tier 2 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-298) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F93-FX-CONVERSION-UNCHARGED~~ — DONE, every row folded
**tier 2 · 3 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-330, CL-398, CL-403) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F95-PAPER-FX-NOTIONAL-FREE~~ — DONE, every row folded
**tier 2 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-332, CL-345) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F101-SIZER-OMITS-DEPLOYED-FLAT~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-346) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F103-CACHE-PAIR-JOINT-READ~~ — DONE, every row folded
**tier 3 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-359, CL-457) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F108-ENVIRONMENT-PINS~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-379) all carry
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

## ~~F111-RULING-QUOTE-FALLBACK~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-384) all carry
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
**tier 3 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-123, CL-195) all carry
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

## ~~F65-OCCASION-SIZE-LONG-MEMORY~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-203) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F67-LIBRARY-RULE-FIDELITY~~ — DONE, every row folded
**tier 3 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-206, CL-297) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F75-WEEKLY-JOB-RERUNS-ON-RESTART~~ — DONE, every row folded
**tier 3 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-245, CL-353) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F82-NON-US-EQUITY-COST~~ — DONE, every row folded
**tier 3 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-282, CL-300) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F83-FEE-LADDER-TEST-DATE~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-283) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F90-METAL-CLASS-BY-SUFFIX~~ — DONE, every row folded
**tier 3 · 2 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-301, CL-352) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.

---

## ~~F92-CANDIDATE-BASIS-UNSTATED~~ — DONE, every row folded
**tier 3 · 1 fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-328) all carry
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
