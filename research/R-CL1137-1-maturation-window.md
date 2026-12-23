# R-CL1137-1 — the return router's maturation window: keep the ruled max(triple-penance, family MinTRL), or shorten it? (F283 / CL-1137, session A2)

**The question for Hussain.** R-CL1134-1 (RULED, addendum 1926) matures a handed-down strategy at
max(triple-penance horizon, family MinTRL forward count). Addendum 1733 recorded the window's cost in its
limits: "no strategy matures for 2.2-3 years ... Shortening it is a change to the ruled rule, and that
is Hussain's." The question was queued (amos-assistant's 2026-12-11 handover, item 5) but never
four-stepped. amos-assistant asked for it as its own note on 2026-12-23. It does not hold F283; CL-1137
was closed as studied under addendum 1948.

## 1. Step 1 — route, what exists, every option broken on our stores (session A2, 2026-12-23)

**Four-step: step 1 of 4**

**Route (R4).**
- **Step 2, the failing thing's own docstring.** `adaptive_apex/prospecting/maturation_legs.py`: "The
  design rules maturation = max(triple-penance horizon, family MinTRL forward count)
  (`amos_edge_prospecting_v4.yaml` `return_router.what`; M-R1; Q13 "yes", 2026-12-10)".
- **Step 3, the provenance and its scope.**
  - The triple-penance leg is the pass row's R-CL-16 `time_under_water_limit_bars`, which is
    `t_star * (1.0 + PENANCE_MULTIPLE)` with `PENANCE_MULTIPLE = 3.0`
    (`adaptive_apex/research/drawdown_limit.py`, after Bailey and Lopez de Prado 2014).
  - The MinTRL leg is eq. 13 at `RETRY_TARGET_SHARPE_ANNUAL = 1.0` (R-CL774-1, ratified for the retry
    block; carried here as a scope extension, and that extension was ratified with R-CL1134-1 in
    addendum 1926), at `MINTRL_Z` = 95%.
- **Step 6, the ledger.**
  - Q13 (2026-12-10) rules the max(...) form and "no credit while a leg is unrecorded".
  - R-CL1134-1 (addendum 1926) rules the legs as built.
  - So any shortening re-opens a settled ruling. That is why this is Hussain's and is not built
    provisionally.

**What exists.**
- `tools/capability_inventory.py --check maturation`: `prospecting/maturation_legs.py`,
  `prospecting/boundary_learning.py`, `scripts/mc_r_cl1134_1b_maturation.py` (gate 2).
- No other module computes a window. Nothing is built by this note.

**Measured on our stores (derived from data).** `research/data/R-CL1137-1/m1.py` was run on the live
tree's `data/loop_state/` on 2026-12-23, read-only; output in `research/data/R-CL1137-1/m1.out`.
- 725 1d judged rows carry both legs (of 1,544 performance-bearing rows).
- **0 of them are passes:** `bg_passes.jsonl` still holds 57 rows, the last on 2026-10-29, and 0 carry a
  `performance` block.
- Banded by each row's own dev Sharpe (the triple-penance leg's input), in bars = paper days:

| dev Sharpe (annual) | n | triple-penance leg q25 / median / q75 | MinTRL at 1.0 (median) | window W0 (median) | rows whose window the TP leg sets |
|---|---|---|---|---|---|
| < 0.5 | 596 | 4,108 / 6,512 / 10,608 | 712 | 6,512 | 100% |
| 0.5 to 1 | 125 | 1,392 / 1,720 / 2,116 | 710 | 1,720 | 94% |
| >= 1 | 4 | 380 / 494 / 640 | 704 | 704 | 0% |
| all | 725 | 3,132 / 5,392 / 9,364 | 712 | 5,392 | 98% |

**The finding step 1 adds (R4 clause c: a declared figure explains the absence of a measurement, never
its value).** Addendum 1733's "2.2-3 years" is the MinTRL leg ALONE (555-778 days). On our judged rows
the triple-penance leg sets the window for 98% of them: a median of 5,392 paper days (about 21 years).
MinTRL binds only above a dev Sharpe of about 1.
- No pass carries legs, so the window a PASS would get is unmeasured. The 4 rows at a dev Sharpe of 1 or
  more are the nearest evidence: there MinTRL binds at a median of 704 days (2.8 years).
- So the stated 2.2-3 years is a floor that holds only for strong strategies. It is not the window
  typical of what creation produces.

**Every option, broken alone on these stores.** Each is measured on the same 725 rows (m1). W1, W2 and
W3 change the window only where MinTRL binds: the 4 rows at a dev Sharpe of 1 or more.

- **W0 — keep the ruled rule** (max of the two legs, at 1.0 annual and 95%).
  - Window: median 704 days where MinTRL binds; the TP leg otherwise (1,720 to 6,512 days median).
  - Break: today's 10 handed-down strategies on paper have pass rows written before F09, so both legs
    are UNRECORDED and they never mature (addendum 1733's stated limit).
  - So nothing matures until a pass written after F09 reaches paper and runs its window. No pass has
    been written since 2026-10-29. At the estate's rate, the first matured outcome is 2029 or later.
- **W1 — MinTRL at a higher target, 2.0 annual.**
  - Window: 704 falls to 494 days on the dev Sharpe 1+ rows (TP then binds); no change on the other 721.
  - Break: a new number in a decision path, and it re-opens R-CL1134-1's ratified target (step 6).
    It buys about 30% on the strongest rows and nothing elsewhere.
- **W2 — MinTRL at 80% confidence in place of 95%.**
  - Same measured effect as W1 (494 on the 1+ rows, 0 elsewhere).
  - Break: `MINTRL_Z` is cited as the paper's 95%, not chosen, and changing it re-opens a cited
    constant.
- **W3 — triple-penance leg only** (drop MinTRL).
  - Same as W1 on these rows; it never shortens a TP-bound window.
  - Break: re-opens Q13's max(...) directly.
  - For a high-Sharpe, low-drawdown strategy it would allow maturation before the sample can separate
    its Sharpe from zero, which is MinTRL's whole purpose.
- **W4 — interim credit: credit an immature strategy's partial window, weighted by the share of the
  window seen.**
  - Shortens time to first credit to the first boundary after paper starts.
  - Break: re-opens Q13 ("no credit while immature"; `MaturedOutcome`'s guard).
  - Gate 2 measured the closest proxy: O1, the 63/30 proxy, credited early and read +1.8 to +3.1
    bp/day above the truth (`artifacts/R-CL1134-1/gate2_healthy.json`, note R-CL1134 section 5).
    Early credit is the chasing the maturation rule exists to prevent.
- **W5 — not a window change: recompute the legs of the 10 legacy handed-down strategies** from their
  pass-time records, so they can mature at all.
  - Break: the pass rows hold no `performance` block (0 of 57), so the inputs are not on record and
    would have to be re-derived by re-running the judge on pass-time data. That is a new computation
    over old data, and its fidelity to the pass is unproven.
  - Even done, it gives 10 strategies over 5 patches, at most 4 in one: below the 13 the CL-1137
    tripwire uses, and below the counts at which T1 (R-CL1134 note section 7) says ranks separate.
  - Engineering's, not the window's. Recorded here because it is the only lever that moves the date of
    the first matured outcome without re-opening Q13.

**Differential.**
- (A) The window is too long, so the router cannot learn.
- (B) The binding constraint is the rate of passes reaching paper with recorded legs, which is zero
  since 2026-10-29. The window only sets when, after that, an outcome matures.
- What separates them: W1 to W3 shorten nothing for 721 of 725 judged rows, and 30% for the 4 strongest.
  W4 alone moves the date materially, and it carries gate 2's measured bias.
- **(B) is the reading.** A shorter window cannot produce an outcome from a pass that does not exist.

**Gap (R3), for the record.** No mechanism is missing. The rule is built and ruled. This note answers a
cost question about a ruled rule: what shortening would buy, and what it would cost.

**Classification.** Re-opening Q13 and R-CL1134-1 is a ruling Hussain holds. Nothing here is built
provisionally.

**Pre-mortem of keeping W0.** Assume keeping it failed in a year: why? Passes resumed, the strategies
matured after 2.8 years, and the edge they credited had decayed in the meantime: the staleness
argument, to be read in full text at step 2. That is the one way keeping W0 is wrong, and step 4
measures it.
