# R-CL1057 — baskets on sub-day bars (F176, CL-1057): the four steps

Session A3, worktree wt-A3, 2026-12-04. Hand: F176-MULTI-INSTRUMENT-LANE, dispatched by amos-assistant. The row was
logged on Hussain's word, "yes to both" (ledger addendum 1588, item 2): *"Intraday baskets are logged through the door
as a research row, to go through the four steps (costs measured first, one class and one session per basket)."* This
is a research row. Nothing is built before the four steps are READY, and the build is provisional after that.

**Four-step: step 1 of 4**

## 1. Step 1 — the finding, and each option broken alone on our own records (2026-12-04)

### 1.1 The owners, quoted

- **The row (vault CL-1057):** *"No basket has ever been studied on sub-day bars: both basket paths (the basket lane,
  CL-697, and the bucket basket hold, CL-401) were designed and measured on 1d bars only."*
- **The basket lane** (`adaptive_apex/research/basket_lane.py`, module docstring):
  - its purpose: *"A daily rule then has about 2,250 holdout bars and fails the sample-sufficiency door, which MinTRL
    says is reached by years or by BREADTH, never by more bars of the same span."*;
  - what it is ruled to hold: *"US: a basket of 3 ... AMD, LIN, COST. fx: a basket of 2, EURUSD and CHFZAR ... No
    basket for commodity or other non-US equities; no crypto lane."* (ledger note c4fe9d04).
- **The basket lane's state** (the same module, PART 2b): *"both ruled baskets are refused at KC because no
  kill-criteria reading is admissible for a basket yet ... The lane judges no basket until a basket KC is designed"*
  (ledger note c1703b0e).
- **The bucket hold:** `bucket_verdict.MIN_BARS` is 750. R-CL401-1 is ruled for daily bars only (addendum 1588).
- **The cost door** (`scripts/loop_background.py` judge_survivor, lines 2755 and 2777-2779):
  `vol_ann = math.sqrt(v_dev) * math.sqrt(252)`, `sr_g = sharpe(gdev) * math.sqrt(bars_per_year)`,
  `cost_sr = (trips * bars_per_year * cost) / vol_ann`, `ceiling = sr_g / 3.0`.

### 1.2 What the records show

All figures come from `research/cl1057/measure_step1.py` on the live stores, 2026-12-04, with its output
`measure_step1.out.json` beside it. They are derived from data (`data/loop_state/bg_failures.jsonl`, 7,049 judged
cells; `bg_passes.jsonl`, 57 passes).

**Costs first.** The cost door, as recorded, for every judged sub-day cell:

| Class | 15m pass / read | 1h | 4h | 8h | 1d (for scale) |
|---|---|---|---|---|---|
| US equity | 0 / 173 | 0 / 177 | 32 / 155 | 15 / 34 | 1,236 / 1,673 |
| fx | 0 / 23 | 0 / 54 | 2 / 142 | 12 / 120 | 66 / 298 |
| crypto | 0 / 70 | 10 / 109 | 15 / 66 | 19 / 61 | 12 / 72 |
| non-US equity | 0 / 13 | 0 / 34 | 6 / 62 | 5 / 24 | 230 / 312 |

- **No 15m cell in any class has ever passed the cost door** (0 of 279 read). No sub-day cell is among the 57
  passes.
- At 15m the recorded median cost is 16x (crypto) to 43x (fx) its ceiling.

**A defect inside the cost door, found here and logged as CL-1061** (F10-LOOP-COST-INPUT, owner A13; vault dfc91d76,
door lines f928c5aa). The door annualises the strategy's volatility with sqrt(252) at every bar size, and the cost
and the ceiling with `BARS_PER_YEAR`. So the recorded ratio of cost to ceiling is
`3 * trips * cost * sqrt(BARS_PER_YEAR) / (mean * sqrt(252))`, where the honest ratio is `3 * trips * cost / mean`
(cost per bar against a third of the gross mean return per bar). The overstatement is sqrt(BARS_PER_YEAR / 252):
11.8x at 15m, 5.9x at 1h, 2.95x at 4h and 2.08x at 8h. Each recorded ratio divided by that factor:

| Class | 15m pass / read, corrected (median ratio) | 1h | 4h | 8h |
|---|---|---|---|---|
| US equity | 14 / 172 (3.06) | 26 / 172 (1.96) | 107 / 150 (0.59) | 25 / 34 (0.49) |
| fx | 0 / 23 (3.68) | 8 / 54 (2.20) | 35 / 141 (1.66) | 40 / 115 (1.35) |
| crypto | 18 / 70 (1.35) | 44 / 109 (1.06) | 37 / 66 (0.50) | 27 / 60 (1.25) |
| non-US equity | 0 / 13 (3.18) | 5 / 34 (2.63) | 37 / 61 (0.73) | 12 / 22 (0.89) |

- Corrected, cost still refuses most 15m and 1h cells (median ratio 1.1 to 3.7) and passes about half of 4h and 8h.
- Measured, not assumed: the corrected ratio depends on no annualisation, so `BARS_PER_YEAR`'s 24-hour count for an
  equity session does not enter it.

**What a basket does to the cost door.** The honest ratio is cost per bar over a third of the gross mean per bar,
and volatility cancels out of it. An equal-weight basket's gross mean is its members' mean, and its cost per bar is
its members' mean of `trips * cost`, each at N/B (`basket_lane.member_cost`). So **a basket's cost ratio is its
members' average ratio, made worse by any member whose fee is flat** (a smaller notional pays a larger rate:
CL-765's mechanism). Diversification lowers the basket's volatility and raises its Sharpe, but it moves the cost
door not at all. A basket buys breadth for sample sufficiency. It does not buy cost.

**Sample sufficiency at sub-day.** It passes 19 of 173 US 15m cells and 20 of 177 US 1h cells, against 111 of
1,673 at 1d: about one in ten at every bar size. So the sub-day cells do not fail sufficiency more often than the
daily ones. Their failing door is cost.

**The basket lane's own record.** `data/loop_state/bg_basket_refusals.jsonl` does not exist in the live tree.
CL-697 part 2b's refusal writer is on HEAD, but no refusal row has reached the live store. Not checked: whether the
running release carries part 2b.

### 1.3 The options, each broken alone

| Option | What it studies | Cost door (corrected medians) | Reachable today |
|---|---|---|---|
| (A) No sub-day basket; record why | nothing | — | yes |
| (B) 15m or 1h baskets, one class and one session each | the ruled US 3 and fx 2 on 15m and 1h | 1.96 to 3.68: fails | no: refused at KC like every basket |
| (C) 4h and 8h baskets only, one class and one session each | the ruled US 3 and fx 2 on 4h and 8h | 0.49 to 1.66 | no: refused at KC |
| (D) The study waits for CL-1061's fix and a basket KC | — | — | — |
| (E) A sub-day crypto or non-US basket | a new lane | 0.50 to 3.18 | no: no crypto lane, no non-US basket (c4fe9d04) |

- **(A) No sub-day basket.**
  - Broken: it closes the question on a door that CL-1061 shows is wrong for every sub-day cell. Recorded passes
    would understate the corrected ones about 4x (116 against 435 of 1,296).
  - Not broken: even corrected, a basket cannot pass a cost door its members fail on average (1.2), and 15m/1h
    members fail it at the median in every class.
- **(B) 15m and 1h baskets.**
  - Broken on cost: the corrected median ratio is 3.06 (US 15m), 1.96 (US 1h), 3.68 (fx 15m), 2.20 (fx 1h). A basket
    keeps that ratio, or worsens it at N/B.
  - Broken on reach: the ruled baskets are refused at KC (c1703b0e), so a 15m basket would be refused at KC too.
    Studying it does not make it judgeable.
  - Not broken: data. The 15m series are held (bg_data_gate.json, 634 of 657 on eodhd).
- **(C) 4h and 8h baskets.**
  - Not broken on cost for US: corrected medians 0.59 (4h) and 0.49 (8h), below 1. For fx it is still broken: 1.66
    and 1.35.
  - Broken on reach: as (B), refused at KC.
  - Broken on session: a US equity 4h bar on a 6.5-hour session is not a 4-hour bar. How the vendor cuts it is not
    measured here; step 1 again owes it.
  - **Broken on its premise:** at 4h and 8h, sufficiency already passes 10 of 155 and 2 of 64 US cells. Whether
    breadth is what those cells lack is not shown. The row's premise, that sub-day bars of one span cannot buy
    sufficiency, holds for daily cells by the lane's own basis. It is untested at 4h.
- **(D) Wait.**
  - Broken: R2 and the 2026-12-01 standing rule, "a ruling never parks a build". The study can run now on corrected
    figures; only a judged basket waits on a basket KC.
  - Not broken: a basket judge cannot exist before a basket KC. That is c1703b0e's own route.
- **(E) A sub-day crypto or non-US basket.**
  - Broken: it re-opens c4fe9d04 (no crypto lane, no non-US basket), a settled ruling.
  - Not broken: crypto 4h corrected is 0.50, the lowest of any class at 4h.

**Where step 1 leaves it.**
- What decides whether a sub-day basket is worth studying is cost, and a basket does not change cost.
- The cost door itself is wrong at sub-day (CL-1061). Until it is fixed, every recorded sub-day verdict on cost is
  overstated 2x to 12x.
- Even corrected, 15m and 1h fail cost at the median in every class, and a basket cannot fix that.
- 4h and 8h are the only bar sizes where a US basket could clear cost.
- Every basket, daily or not, is refused at KC until a basket KC exists.
- So the live choice is between (A), recording "no sub-day basket" with these reasons, and (C), a pre-registered
  4h/8h US study whose output is a measurement and not a judged basket. Step 2 researches intraday trading costs
  and whether breadth helps sub-day rules, with at least one source arguing the other way. Step 1 again measures:
  - the US 4h bar's session cut;
  - the ruled US members' sub-day correlation;
  - whether the 4h US cells that pass sufficiency differ from those that fail it.
