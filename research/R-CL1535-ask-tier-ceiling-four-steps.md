# R-CL1535 — should the ask tier's run cap (USD 1.00) and day cap (USD 10) become true ceilings? (F360 / CL-1535, carrier of CL-728's remaining work; session A13, 2026-12-23)

**Four-step: step 4 of 4**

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

## 2. Step 2 — sources, quoted from full text

Read in full in this session by a read-only research leg (2026-12-23; rule 1833). Every vendor page is graded B, because each vendor sells the metered service it documents. The R1/V1 refetch runs before this note is presented.

| Grade | Source | Verbatim, scope | Bears on |
|---|---|---|---|
| B | Anthropic, Claude Code CLI reference (`--max-budget-usd`), https://code.claude.com/docs/en/cli-reference, and Agent SDK "How the agent loop works", https://code.claude.com/docs/en/agent-sdk/agent-loop | "Spend can pass the cap, so leave headroom." and "Spend can therefore pass the cap by up to the cost of that one response, plus anything that subagents still running at that moment spend before they stop." | Confirms CL-728's reading: the flag is a trigger by design, and the vendor offers no pre-response stop. O2 cannot be built on the flag |
| B | Anthropic, Agent SDK "Track cost and usage", https://code.claude.com/docs/en/agent-sdk/cost-tracking | "The `total_cost_usd` and `costUSD` fields are client-side estimates, not authoritative billing data ... Don't bill end users or trigger financial decisions from these fields." | Every option compares against an estimate. Any cap, the day trigger included, is approximate whatever its design |
| B | Anthropic, Managed Agents "Session budgets" (beta), https://platform.claude.com/docs/managed-agents/budgets | "Model spend past the cap is at most the cost of one model request for each thread." and "Treat the budget as a bound on new work rather than an exact stopping point, and size the cap with that margin in mind." | Against O2: the vendor's own platform-enforced cap still overshoots by one request. A zero-overshoot ceiling is not industry practice |
| B | Anthropic, Messages API reference, `max_tokens`, https://platform.claude.com/docs/en/api/messages (read to character 100,000) | "The maximum number of tokens to generate before stopping." with "`usage.output_tokens` can exceed `max_tokens`" when server tools are used | A pre-response bound exists for OUTPUT only. Input cost grows each agent turn, so O2's estimate would be partial |
| B | AWS, "Managing your costs with AWS Budgets", https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html | "You might incur additional costs or usage that exceed your budget notification threshold before AWS Budgets can notify you" | Soft, lagged limits are the industry default (O1's form) |
| B | Google Cloud, "Disable billing usage with notifications", https://docs.cloud.google.com/billing/docs/how-to/disable-billing-with-notifications. **ARGUES THE OTHER WAY** | "Resources might be irretrievably deleted." and "Following the steps in this example doesn't guarantee that you won't spend more than your budget." | Against hard stops: a hard stop causes harm and still does not guarantee the cap. Against O2's mid-response kill |
| C | LinuxJedi, "When the docs fall short: investigating Claude Code's budget cap", https://linuxjedi.co.uk/when-the-docs-fall-short-investigating-claude-codes-budget-cap/ (a blog; nothing sold) | A USD 0.01 cap ended at total_cost_usd "0.08440724999999999". n = 1, a cap below one response's cost | Overshoot grows relative to the cap when the cap is small. Not leaned on (C); grade E as a measurement worth pre-registering |

NOT USED (not fetched in full): Anthropic "Task budgets"; AWS "Blocking Amazon Bedrock usage with an AI cost budget"; the HashiCorp, Forrester, Gartner and DoiT overrun surveys (company-level overruns, not mechanism overshoot); community mirrors of the SDK docs. No peer-reviewed measurement of soft-cap overshoot was found.

## 3. Step 3 — options refined, and the recommendation

**Recommendation: O1. Keep both caps as triggers, ruled as the design rather than left as a question, with the headroom stated where the caps are declared.**

Reasons:
- **O2 is not buildable honestly.** The vendor's own documentation says the flag checks after each response, and even Anthropic's platform-enforced session cap "is enforced between model requests, not mid-request" and overshoots by one request (step 2). A zero-overshoot ceiling would need a pre-response cost estimate, and `max_tokens` bounds only output, while input grows each turn. Or it would need a mid-response kill, which loses a paid-for answer; Google's own hard stop warns of harm and still "doesn't guarantee" the budget. **Dropped.**
- **O3 buys little on our store.** The simulated worst day overshoot falls from USD 1.09 to 0.53 (addendum 1259), but real spend has never come within USD 0.18 of the day cap, and no run has overshot since 2026-10-08 (step 1). Its cost is a cut answer on a heavy day. Step 4's gate measures both on the real store.
- **O4 stays dropped** (new numbers in a decision path).

Refinements:
1. **No figure moves.** The ruling asked is that USD 1.00 and USD 10 are TRIGGERS with stated headroom (one response, plus any running subagents, per the vendor), not ceilings.
2. **The cost figures are estimates** (Anthropic: "not authoritative billing data"). The asks ledger keeps `total_cost_usd`, which includes the crossing response, and never sums `usage`, which leaves it out. CL-728's build already does this; the note states it so it is not undone.
3. **Re-open trigger, stated a priori:** if any day's recorded ask spend passes USD 10, or any run passes USD 2.00 (twice the run cap, chosen a priori as a clear break of the one-response headroom), the question returns to Hussain with that day's record. The alerts watcher can read this from the asks ledger; the build is engineering's and moves no decision.

## 4. Step 4 — pre-registration (committed before any gate code)

The gate is `scripts/mc_cl1535_day_trigger.py`, committed ALONE after this section and before its results. It replays `data/alerts/asks.jsonl` (live, read-only) under O1 (today's pre-run day gate) and O3 (a run trigger of min(USD 1.00, what is left of the day)), and changes nothing.

- **K1 (O3's cost on the real store):** the number of real runs O3 would have cut short (a run whose recorded cost exceeds that day's remaining headroom under O3), and the spend those runs represent. Reported.
- **K2 (O3's benefit on the real store):** the USD by which any real day exceeded USD 10 under O1 (expected 0), and under O3.
- **K3 (the re-open trigger, refinement 3):** the number of days over USD 10 and runs over USD 2.00 on the real store. PASS for O1 when both are 0.
- **P1 (plant):** a synthetic day of 12 runs at USD 0.95 each reads over USD 10 under O1 (11 runs are admitted, since the day gate checks before each run: 10.45) and at most 10 under O3. The gate must show that difference.
- **T1 (twin):** a synthetic day of 5 runs at USD 0.50 reads the same under both.
- **Seeds:** the replay is deterministic. A bootstrap that resamples the real runs into 14-ask days (the simulation's rate) reports the worst-day overshoot under O1 and O3, with a 95% interval on fixed seeds 1535 and 15351 and one fresh `--seed`. It decides nothing.
- **Materiality:** if K3 is non-zero on the real store, the recommendation is not O1 as stated: it goes back to step 3.

## 5. Results (gate f5133281, pre-registration 0c539730)

**Simulation leg:** scripts/mc_cl1535_day_trigger.py

`py -3.14 scripts/mc_cl1535_day_trigger.py --seed 23122032` gave **VERDICT GREEN**. Record: `artifacts/mc_cl1535_day_trigger/run_2026-12-23.json`. Derived from data: `data/alerts/asks.jsonl`, 63 costed runs on 15 days.

- **P1:** 12 runs at USD 0.95 end at USD 10.45 under O1 and 10.00 under O3. **T1:** 5 runs at USD 0.50 read 2.50 under both.
- **K1, O3's cost:** O3 would have cut **4 real runs** short, the four that overshot USD 1.00 (A-4, A-9, A-10, A-17), whose answers total USD 5.44 of recorded spend. The gate credits O3 with stopping exactly at its trigger, the most generous reading.
- **K2, O3's benefit:** **no real day passed USD 10 under either design**, so the benefit on the store is USD 0.00.
- **K3 PASS:** no day over USD 10 and no run over USD 2.00, so the re-open trigger does not fire.
- **Bootstrap (real runs resampled into 14-ask days):** the 95th percentile of the day overshoot is USD 0.00 under both designs. The worst case under O1 is USD 0.21, 0.27 and 0.81 on seeds 1535, 15351 and 23122032, and under O3 it is 0.00.

**What the results add.** On the record, O3's only effect would have been to cut four answers that were paid for, and it would have saved nothing, because no day came near the cap. The simulated burst (14 asks a day) shows O1 can end a day up to about USD 0.81 over, and only in the tail. The recommendation stands: O1, the caps as triggers with stated headroom, plus the a-priori re-open trigger.

**Agreement:** the three legs agree. The code (CL-728's build) records the overshoot; the record and the store show no day over the cap and no run over USD 2.00; the research shows the vendor's own caps, the platform's included, are triggers that overshoot by one request, and hard stops cause harm without guaranteeing the cap. They DISAGREE only on the simulated tail: addendum 1259's policy leg gives a worst day of USD 1.09 at 14 asks a day, and this gate's resample of real runs gives 0.21 to 0.81. The difference is the cost distribution: the policy leg assumed a heavier one than the store shows. Neither moves the recommendation.

**Deviation, disclosed:** step 3 and the step-4 pre-registration were committed together (0c539730), not in two commits. The pre-registration still preceded the gate code (f5133281).

**READY state:** read by `tools/ask_readiness.py` on this note at its results commit.

## 6. Step 4 — re-pre-registration (committed alone, after step 3 is on record)

Section 4's pre-registration landed in the same commit as step 3 (0c539730), so it did not follow a landed step 3 (`tools/ask_readiness.py` O1). It is re-registered here, VERBATIM in substance and unchanged in every criterion: gate `scripts/mc_cl1535_day_trigger.py` as committed at f5133281; P1, T1, K1, K2 and K3 exactly as section 4; seeds 1535 and 15351 fixed, plus one fresh `--seed`; materiality as section 4. Run 2 is scored against this commit, and section 5's run 1 is kept as history.

## 7. Results, run 2 (gate f5133281, pre-registration 90182c79)

**Simulation leg:** scripts/mc_cl1535_day_trigger.py

`py -3.14 scripts/mc_cl1535_day_trigger.py --seed 23122033` gave **VERDICT GREEN**. Record: `artifacts/mc_cl1535_day_trigger/run2_2026-12-23.json`.
- Every deterministic figure equals run 1's: P1 10.45 against 10.00, T1 2.50; K1, 4 runs O3 would cut (USD 5.44); K2, no day over USD 10 under either design; K3, no day over USD 10 and no run over USD 2.00.
- The bootstrap's worst O1 day overshoot is USD 0.21 and 0.27 on the fixed seeds and 0.06 on the fresh seed; the 95th percentile is 0.00 throughout.

The recommendation stands as section 5 states it, and section 5's Agreement line applies unchanged.

**Agreement:** unchanged from section 5. The code, the record and the research agree on O1. They disagree only on the simulated tail (addendum 1259's 1.09 against this replay's 0.06 to 0.81), because of the assumed cost distribution, which does not move the recommendation.

## 8. Results, run 3 (gate 096c5049, pre-registration 90182c79)

**Simulation leg:** scripts/mc_cl1535_day_trigger.py

The gate was re-committed after the re-registration. Only its docstring changed, to name 90182c79; the logic is byte-identical to f5133281.

`py -3.14 scripts/mc_cl1535_day_trigger.py --seed 23122034` gave **VERDICT GREEN**. Record: `artifacts/mc_cl1535_day_trigger/run3_2026-12-23.json`.
- Every deterministic figure equals runs 1 and 2: K1, 4 runs cut by O3 (USD 5.44); K2, no day over USD 10; K3, no re-open.
- The bootstrap's worst O1 day overshoot is USD 0.21 and 0.27 (fixed seeds) and 0.15 (fresh seed).

The recommendation (O1) stands.

**Agreement:** unchanged from section 5. The code, the record and the research agree on O1. They disagree only on the simulated tail, which does not move the recommendation.
