# R-CL1535 — should the ask tier's run cap (USD 1.00) and day cap (USD 10) become true ceilings? (F360 / CL-1535, carrier of CL-728's remaining work; session A13, 2026-12-23)

**Four-step: step 1 of 4**

The question. CL-728's build (addendum 1259) made each real ask record its own overshoot and left this for Hussain: *"Should either cap become a true ceiling? Today a run can end past USD 1.00 by one response, and a day past USD 10 by one run's spend."* Its simulation's policy leg (2,000 days, 14 asks a day) gives the size: today's pre-run day gate ends a day over by at most USD 1.09 (p95 0.86), and a day trigger of the smaller of USD 1.00 and what is left of the day would end it over by at most 0.53 (p95 0.41). *"That is money in a decision path, so it is not built here."* No later ruling is in the ledger (grep "true ceiling", 2026-12-23).

## 1. Step 1 — each option broken ALONE on our stores

Measured on the live store, 2026-12-23, read-only. Derived from data: `data/alerts/asks.jsonl` (83 rows; 63 with a cost). The script is `research/data/R-CL1535/ask_spend.py` and its output `research/data/R-CL1535/ask_spend_2026-12-23.txt`.

- **What the store shows.**
  - Total spend is USD 25.84 over 63 costed runs, on 15 days.
  - **4 runs over USD 1.00**: A-4 1.6103, A-9 1.3307 and A-10 1.4984 (all 2026-10-05), and A-17 1.0037 (2026-10-08). **None since 2026-10-08.**
  - The highest day is USD 9.82, and **no day has exceeded USD 10**. Addendum 1259's LEFTOVERS says 2026-10-05's resumed rows over-count that day's spend, so the true peak is lower.
  - Since 2026-10-12, spend falls once a week, on Mondays, through 2026-12-21. What runs on those days is not read here.
- **The money at stake.** The worst overshoot on record is USD 0.61. The simulated worst day overshoot is USD 1.09 under today's gate.

- **O1, keep both caps as triggers (today).**
  - BREAKS: the docstring's figure ("USD RUN_BUDGET_USD a run") reads as a ceiling and is not one, so a reader bounding spend by it is wrong by up to one response. But that is now stated in the module itself (CL-728's build), and the store shows no overshoot in 11 weeks.
  - Residual risk: a burst of asks on one day could end up to about USD 1.09 over the day cap (simulated).

- **O2, a true run ceiling: stop before a response that would cross USD 1.00.**
  - BREAKS: the CLI's `--max-budget-usd` is checked only after a response (addendum 1259), and a response's cost is not known before it is produced. A true ceiling needs a pre-response estimate, which is a new number in a decision path. Or the run must be killed mid-response, which loses the answer that was paid for. Not fixable within the estate's control of the CLI.

- **O3, a tighter day trigger: the smaller of USD 1.00 and what is left of the day (the simulation's candidate).**
  - BREAKS: it changes when an ask is refused, which is money in a decision path, so it is Hussain's. It also cuts the last ask of a heavy day short, perhaps mid-answer. Simulated benefit: the worst day overshoot falls from 1.09 to 0.53, about USD 0.56.

- **O4, lower the caps so the triggers' overshoot keeps spend under the stated figures** (for example a run trigger of 0.40 and a day trigger of 8.90).
  - BREAKS: new numbers in a decision path, and the real asks already completed under the current caps would be cut. **Dropped.**

Steps 2 to 4 follow in their own commits.
