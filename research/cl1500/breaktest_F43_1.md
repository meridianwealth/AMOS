# Break test F43-TRUSTED-PREFIX-UNENFORCED#1 (CL-1500), performed 2026-12-22, session A10

### Break test F43-TRUSTED-PREFIX-UNENFORCED#1

Claim: `holder_restatement.leg_drift` names each T1 leg's drift from the vendor's closes exactly (re-marked equals
final on exposed bars), and charges no bar it cannot attribute; `REMARK_BOOKED` is off.

- attack the check's own claim :: trial 1 of the gate went RED on its own path generator (`artifacts/mc_cl1500_remark.json`, commit 30550839); trial 4 held C1 on the live store (`artifacts/mc_cl1500_remark_t4.json`)
- include files I did not write :: C1 reads the live `data/tester/t1_state.jsonl` and `data/tester/consumed_bars.jsonl`, written by T1 (`scripts/mc_cl1500_remark.py`)
- vary the world size :: C3 runs 200 paths on each of 2 seeds; the activity line runs over all 46 consumed series on the live store (12 legs drift)
- try the obvious fix and show it is wrong :: charging every exposed bar read HOLD-BTC +24.5% (log) on the live store, against +23.1% from the CL-482 base; the bars booked before the record began are now left uncharged, pinned by `tests/test_cl1500_leg_drift.py` (test_a_bar_booked_before_the_consumed_record_began_is_not_charged); rewriting `t1_state.jsonl` (O4) was dropped in the note's section 1.2
- run it where I did not write the tests :: NOT PERFORMED
- reproduce on the unchanged code first :: `research/cl1500/plants_on_head_16da5fa9.txt` (9 RED on 16da5fa9)
- walk it on the AST, not on a string :: NOT PERFORMED (the claim is arithmetic on stores, not a code scan)
