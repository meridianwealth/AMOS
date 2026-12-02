# R-CL97-1: may the neighbour rule ALTER a series a decision reads, and which flags

*Cluster `F18-STATISTICAL-POLICY`, row **CL-97**. Session A2, worktree wt-A2,
2026-12-02, dispatched from batch B-2026-12-02. Builds on
`research/R-F18-statistical-policy.md` (2026-10-07), whose graded sources are
read again here, not re-searched. Measuring script:
`research/measure_cl97_shadow_flags.py`.*

## 1. The question

What CL-97 still owes, read from the record (R2: check for a disposition
before raising a ruling):

- **The policy's FORM is ruled.** Addendum 614 self-resolved it as R-F18-2
  (`config/outlier_policy.yaml`); addendum 1095 RATIFIED *"CL-97's built
  provisionals"* on Hussain's *"accepting all the provisionals as built."*
  This note does not re-open it.
- **The rule runs WATCH-ONLY.** Ledger, the 2026-10-09 sitting, CL-39
  sub-ruling 6, Hussain *"accepted"*: the rule *"runs in watch-only mode,
  flagging every price it judges bad and changing nothing, until evidence
  shows what it catches and whether it ever mistakes a real crash-and-recovery
  for an error; it then returns to him before it may fix data."* The same note:
  *"the HALT class 7 act of letting it alter data a decision reads remains
  owed."*
- **That return is the open ruling, and nobody has made it.** The data gate
  writes `bad_print` as a count (`research/data_gate.py`, *"(watch-only,
  sub-ruling 6)"*) and `seam_repair.watch_prints` says *"WATCH-ONLY ... Nothing
  is altered."*

**The question (R-CL97-1):** on the evidence the sitting asked for, may the
neighbour rule's flags alter the series the creation loop judges, and if so
which flags, and how?

Who consumes the answer: the creation loop's series preparation
(`scripts/loop_background.py` `prepare_instrument`, where CL-941/CL-948's
first-block neutraliser already alters bar 0 under its own provisional), and
through it every daily judgement. Not live orders, not money, not Sharia, not
an ARCH-06 ratification: under the standing rule (ledger 0766b79b) it is built
PROVISIONAL and the live act waits.

**Four-step: step 1 of 4**

## 2. Step 1 — each option broken alone on the stores

**Measured on the live tree, 2026-12-02** (derived from data:
`data/loop_state/bg_data_gate.json`, 4,535 records, run_on that day, and the
`data/cache` files each record names; `research/measure_cl97_shadow_flags.py`).

The shadow record, by interval:

| Interval | Series | Series flagged | Bars flagged |
|---|---|---|---|
| 1d | 1,002 | 67 | 170 |
| 1h | 883 | 75 | 149 |
| 4h | 883 | 28 | 38 |
| 8h | 884 | 10 | 12 |
| 15m | 883 | 287 | 1,258 |

Re-deriving the 1d flags bar by bar at the policy file's values gives the same
170 in 67 series, so the record and the rule agree.

**What the rule catches at 1d** (shape = how much of the jump the next bar
undoes; second reading = the instrument's own 1h file on that day):

| Shape | Bars | 1h agrees | 1h refutes | no 1h |
|---|---|---|---|---|
| one-bar spike, ≥80% undone | 125 | 3 | 25 | 97 |
| partial, 30-80% undone | 9 | | | |
| persists, <30% undone | 28 | | | |
| at the series' edge | 8 | | | |

**Real events it flags as errors — the sitting's own question, answered YES:**

- **NOK.US 2021-01-27**: 4.17 → 5.78 → 4.14 (+0.326, −0.334 in logs), stat
  11.1. The 1h file reads +0.338 that day: the move is in the intraday
  record. This is the January 2021 retail squeeze, a real crash-and-recovery
  in reverse.
- **USDC-USD 2023-03-11**: 0.9995 → 0.9715 → 0.9921, stat 69.6. A stablecoin
  sits so still that any real depeg is many MADs; no 1h reading exists. The
  date is the USDC depeg weekend; it is graded C until a source is read (step
  2), and no option below leans on it.
- **Stablecoins generally** (USDT, USDS, USDQ, USDC, PYUSD, RLUSD, USD1): 24
  of the 170 bars. Their neighbourhood MAD is near zero, so the rule's band is
  near the granularity allowance and real small depegs read as errors.

**What it catches that is not a one-bar error:** multi-bar junk blocks (JUP-USD
2025-06-03..06 at ~650x, APE-USD 2025-04-10..13, SPACE-USD 2022-05-05..06,
ARB-USD 2024-01-05..07, PLAY-USD 2023-12-09..10). The rule flags each bar of
the block; neutralising one bar inside a block leaves the block. And
**NOVO-B.CO** carries an exact doubling (log 0.693) on 2003-04-17,
2004-04-08, 2005-03-24 and 2006-04-13 that persists: an adjustment defect, not
a print, which no one-bar repair touches (routed in step 3).

### The options, each broken alone

| Option | What it alters at 1d | Breaks on |
|---|---|---|
| **O0 WATCH** (today) | nothing | 97+ junk spikes stay in judged series; the record says so and nothing acts |
| **O1 ALTER-ALL** | 170 bars, 67 series | NOK.US 2021-01-27 (1h agrees) and the stablecoin depegs erased: AHM 3(d) broken; block bars neutralised one at a time leave the block |
| **O2 ALTER-SPIKE** (≥80% undone) | 125 bars | still erases NOK.US 2021-01-27 (undone 102%, 1h agrees) and 2 crypto spikes the 1h file confirms |
| **O3 ALTER-REFUTED** (O2 and the 1h file refutes the daily print) | 25 bars (20 crypto, 5 fx) | erases no bar the 1h record confirms, by construction; 97 junk spikes with no 1h reading stay watch-only (recall about 1 in 5); and the 1h file is the same vendor's other product, so it is a second reading, not an independent one |
| **O4 REFUSE** (the gate refuses a flagged series) | 67 series leave the hunt | refuses NOVO-B.CO and every stablecoin for one bar each: a series-level answer to a bar-level defect |

No option survives whole. O3 is the only one that alters nothing the store
itself confirms as real.
