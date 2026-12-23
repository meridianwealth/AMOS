# R-CL1535 — should the ask tier's run cap (USD 1.00) and day cap (USD 10) become true ceilings? (F360 / CL-1535, carrier of CL-728's remaining work; session A13, 2026-12-23)

**Four-step: step 2 of 4**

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
