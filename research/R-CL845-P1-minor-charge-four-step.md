# R-CL845-P1 — how a MINOR's measured cost is charged once it is re-read daily (four steps; session A8, 2026-11-18)

**The question (the S10 provisional held off Hussain's queue by amos-assistant, 2026-11-18).**
Since CL-845 (5999066e, addendum 1308), the standing loop re-reads every targeted crypto pair
once a day. The majors are charged only once a LATER read agrees with the last (CL-439,
addendum 970). A minor is charged from its NEWEST read (`cost_coverage.py` `coverage_for`, the
965 rule). So a minor's charge now moves daily, on ONE read. The minors were never asked.

The method is Hussain's, relayed 2026-11-18. The steps run in strict order, with one commit
each:
1. break-test EACH option alone, on the stores;
2. graded sources, quoted from full text;
3. refine, with a recommendation;
4. pre-register, committed before any code, then simulate.

## Step 1 — each option, alone, on the stores

**The options**, including any that appear later; each is broken on its own:

- **O1, newest read charges** (the 965 rule as it stands; the default).
- **O2, the majors' two-read rule for minors too:** a read is evidence until a read on a later
  day agrees within the record's band (`second_read`). Until then the previous charge stands.
- **O3, the median of the last k daily reads** (k chosen a priori: 5, a trading week).
- **O4, the max of the last k reads** (conservative: never charge below a recent read).

**What breaks an option.** Each is a measurement on our data, never an argument:

- (a) **churn:** how much the charge moves between reads with no real change. Two reads
  minutes apart measure pure noise. Charge churn is what flips a cost-door verdict.
- (b) **staleness bias:** how far the charge sits from the newest true state after a real move.
  October against today measures 46 days of drift.
- (c) **coverage:** what fraction of minors get a charge at all. O2 publishes nothing until two
  reads agree, and a band of hairline width (D2) may never agree.
- (d) **cost differences:** the fee component against the spread component. A fee change is
  exact, so smoothing it is pure lag.

**Data.**
- The live store `data/health/per_instrument_cost.jsonl` holds the 2026-10-01 runs (two that
  day) and the 2026-10-03 run.
- Two fresh whole-target reads were taken 2026-11-18 into scratch files, never the live store:
  `scripts/measure_per_instrument_cost.py --on 2026-11-18 --out C:/t/a8f845/read{1,2}.jsonl`,
  run back to back from the live tree.

### Results (measured 2026-11-18, ~16:50-17:03Z)

**Inputs.**
- Two reads were taken back to back, minutes apart. Each read is 3 samples 1.2 s apart, folded
  to a median by the shipped `fold_samples`.
- They are kept whole at `research/data/R-CL845-P1/read1.jsonl` and `read2.jsonl` (109 rows
  each). 106 minors were read twice; 5 targets are not listed on Kraken; UXLINK-USD had a
  one-sided book and is refused, never zeroed.
- The October history is the live store (evidence@0ad8f004625f:data/health/per_instrument_cost.jsonl).
- The script is `research/data/R-CL845-P1/step1_breaktest.py`. It is re-runnable, and its
  output is quoted below verbatim.

```
minors read twice today: 106 | with an October read: 100
(a) O1 churn |RT read2-read1| bps: median 5.20 p90 45.75 max 246.65; >5bps 54, >10bps 40 of 106
    spread-only churn: median 5.20 p90 45.75 max 246.65
(b) drift RT today - newest October (n=100): median +5.54 p10 -67.24 p90 +192.71; |drift|>10bps 66; fee tier moved for 0
    taker tiers today: {80.0: 106}
(c) O2 would charge today's read for 37 of 100; refusals by reason: [('EVIDENCE ONLY (CL-439, ledger addendum 970)', 63)]
O3 median-of-available minus newest: median -0.06 p90|.| 236.25
O4 max-of-available minus newest:    median +0.00 p90 106.29
(d) fee share of RT today: median 0.807; RT median 198.2
```

### What breaks, option by option

- **O1, newest read charges: BROKEN on churn (a).**
  - Two reads minutes apart move a minor's charged round trip by a median 5.20 bps, a p90 of
    45.75 and a max of 246.65.
  - 40 of 106 move more than 10 bps.
  - **All of it is spread:** spread churn equals round-trip churn exactly, because every
    minor's taker fee is 80 bps/side today.
  - So a daily single read hands creation a charge that moves this much with NO real change.
    My earlier reason for keeping O1 ("the fee is about 160 of 186 bps and exact") is
    **refuted by (a)**: the exact fee does not move, and the noisy part is the part that
    decides.
  - O1 does not break on (b), staleness. It is the least stale by construction.
- **O2, the majors' two-read rule: BROKEN on coverage (c).**
  - Only 37 of 100 minors would have today's read charged against their October read. The
    other 63 stay EVIDENCE ONLY.
  - **Not tested here:** what a refused minor is charged under O2. For a major the refusal
    reads ABSENT and creation charges what it charged before. For a minor with no registry
    schedule, ABSENT may mean no charge at all, which is a coverage loss on top of the lag.
  - The band it agrees within is the tick or a hairline width (D2). So agreement measures tick
    luck, not cost stability. Same-day reads can never confirm, by construction.
- **O3, median of the last k: not broken on (a) or (d), but its LAG is not measurable yet.**
  - With only October plus today as history, its distance from the newest read (p90 236 bps)
    measures the 46-day gap, not the policy.
  - A fair test needs k daily reads, which CL-845 starts producing at the next adopted release.
  - It cannot be adopted on this evidence (break-test item: small N per cell).
- **O4, max of the last k: BROKEN on cost difference.**
  - It charges a p90 of 106 bps above the newest read on the available history, and only ever
    moves up on noise.
  - It is conservative by design, but at these churn levels it ratchets every minor to its
    noisiest read.

### Options that appeared while breaking these (carried to step 3, each to be broken alone)

- **O5, more samples per read:** the same day, spaced over minutes rather than 1.2 s. It
  attacks churn at its source, and it is also D2's width problem (`spread_width_is_lower_bound`
  on 1.2 s samples). The two scratch reads pooled are a 6-sample read over ~13 minutes, so its
  churn can be measured only with a further pair of reads.
- **O6, newest read for the FEE, smoothed spread (O3's median) for the SPREAD:** it keeps a fee
  change exact and immediate, (d) says the fee is 0.807 of the round trip, and it damps only
  the noisy component.

### Step 1 verdict

- O1 is broken on churn, O2 on coverage and O4 on cost. O3 cannot yet be judged (small N).
- O5 and O6 are new and go to step 2.
- **The provisional as first raised (keep O1) does NOT survive step 1.** The 965 rule stands
  meanwhile, as the assistant said. Nothing changes in code until step 4's pre-registration.
