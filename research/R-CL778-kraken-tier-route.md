# R-CL778 — Kraken's cheaper taker rung: which route, and can the system even price the ruled one?

F212-KRAKEN-TIER-ROUTE, row CL-778 (register row X17, `CP-KRAKEN-TIER`). Session A15,
worktree wt-A15, 2026-12-02. Dispatched from batch B-2026-12-02, **RESEARCH ONLY to
station 3** (ruling-blocked). This note holds no build claim. CL-778 is a
money row (parking capital or generating venue volume), so a provisional build is
not admitted (`tools/fold_claim.py`: "Sharia, live-order-or-money and F203 rows
still wait for him").

**Four-step: step 4 of 4 (gate RED; a fresh pre-registration is owed)**

## 1. Station 1 — RE-VERIFY (R4 steps 1–6 run today)

**The row's claim, with its file and quote.** Vault `05-build/open-items.md`, CL-778:
*"Kraken's 60 bps taker tier is not reached: the operator act (parking fiat or
reaching USD 2,500 of 30-day volume) and the choice between the assets-on-platform
and volume routes are undecided, so the system charges 80."* Where cell:
`adaptive_apex/execution/cost_registry.py` (the volume ladder).

**Re-measured, re-runnable:** `py -3.14 scripts/measure_f212_kraken_tier_route.py`
(new in this note's commit; read-only on the live ledger
`data/health/venue_fee_measurements.jsonl`, plants in a temp dir only).

| | old (row's evidence) | today, 2026-12-02 |
|---|---|---|
| BTC-USD taker rung | 80 bps | **80 bps** (155 TradeVolume rows, 2026-09-26 .. 2026-12-02; only 80.0 ever seen) |
| 30-day volume | USD 54.16 (2026-09-23, addendum 360/479) | **USD 18.34** |
| next rung | 60 at 2,500 | **60 at 2,500**, distance **2,481.66** |
| max 30-day volume ever recorded | — | 54.16 |
| AoP in the code | grep `AoP` / `assets-on-platform` in `adaptive_apex/`: 0 | still 0 (Grep, this session) |

**Outcome: LIVE**, and **RESTATED** in one respect (section 2): the row's framing of
"two routes to the 60 bps tier" contradicts its own parent record.

## 2. Route (R4), and the step that answered

1. *Our cached data:* the live fee ledger above. 80 bps, unchanged since 2026-09-26.
2. *The failing thing's docstring:* `fee_ladder.py` — *"A measured rate that is NOT
   on the committed ladder refuses and escalates"*, and the ladder is keyed on
   30-day volume alone (`rung_for_volume`).
3. *Provenance and its scope:* the ladder is built from the account's own
   TradeVolume response, which names only the current rung, the next one, the floor
   and the ceiling (`complete=False`). It says nothing about AoP.
4. *Who consumes it:* `cost_registry.CostRegistry` lookup (`cost_registry.py`
   ~1034–1066) calls `fee_ladder.resolve_rung` on every Kraken lookup;
   `cost_surface.py`: *"A `LadderContradiction` PROPAGATES rather than becoming a
   note."*
5. *The store of what happened:* no fill, no AoP balance and no rung other than 80
   is recorded.
6. *The ledger — and here is where R4 clause (a) fires.* **Two owners contradict:**
   - **Addendum 369** (2026-09-23), the record the R3 ruling was made on, gives the
     ladder from Kraken's fee page as *"tier 2 USD 2.5k [volume], AoP —, 0.60% ...
     tier 3 USD 10k volume, USD 20k AoP, 0.38%"*, and says parking USD 20,000
     *"buys Tier 3"*: taker **80 → 38**.
   - **Addendum 379** ruling 4 (R3 closed, YES): *"USD 20,000 OF PLAIN FIAT IS
     PARKED ON KRAKEN. Taker 0.80% -> 0.38% a side ... PLAIN CASH ONLY: not
     staked, not in rewards, not dual investment."*
   - **Addendum 479** (2026-10-01): *"`X17` is ruled YES and waits on parking USD
     20,000 as plain fiat to drop Kraken taker 80 to 60 bps ... Two routes to the
     same tier ... 2,500 of volume against 20,000 of parked capital is an 8x
     difference."*
   - CL-778's text and F212's cluster mechanism inherit 479's framing ("the 60 bps
     taker tier").

   **Clause (a): the contradiction is the finding.** On addendum 369's own table the
   two routes do NOT reach the same tier: 2,500 of volume reaches tier 2 (60 bps);
   USD 20,000 of AoP reaches tier 3 (38 bps), whose volume equivalent is USD 10,000.
   The "8x" compares two different rungs. Whether 369's table is still Kraken's
   current schedule is step 7's question (external research, section 7) and is not
   assumed here.

**The step that answered:** 6 (the ledger), for the restatement; 2 and 4, by running
them, for the gap in section 4.

## 3. Differential (at least two candidate gaps, and what separates them)

| # | candidate gap | evidence that separates it |
|---|---|---|
| D1 | **Only an operator act is missing.** The registry is ready; once Hussain parks fiat or volume rises, the price follows. | Refuted for the AoP route by measurement: arm C of the script raises `LadderContradiction`. Holds for the volume route: arm B resolves to 60. |
| D2 | **The registry cannot express a tier reached by anything but 30-day volume.** The ruled act (R3, AoP) would make every Kraken lookup refuse instead of getting cheaper. | Arm C, run today: *"the committed ladder puts a 30-day volume of 18.34087 on the 80.0 bps rung, and the venue measured 38.0 bps on 2026-12-02 ... R4 clause (a)"*. Build order item 26 (addendum 369: *"Register Kraken's tier as a function of the account's own measured position"*) was entered and never built (grep AoP: 0). |
| D3 | **The record mis-states the route choice** (479's "same tier, 8x"), so a ruling asked on CL-778's words would be asked on a false comparison. | Section 2, owners quoted. |
| D4 | **The venue may not report an AoP-earned tier in TradeVolume at all** (it might still say 80 while charging 38, or say 38 with `tiervolume` meaning something else). | Unknown: no AoP has ever been held, so the store cannot separate it. Grade E, worth pre-registering as a measurement after the act, and checked against Kraken's API documentation in section 7. |

D2 and D3 both hold and are independent. D4 decides **how** D2 is built, not whether.

## 4. The gap (R3)

**Missing:** a cost-registry representation of a Kraken rung reached through Assets
on Platform: a ladder whose rung is the BEST of the volume route and an AoP route,
with the AoP balance as a measured, dated input (or the venue's own stated rung
accepted when it is on a committed AoP rung).

**What the system does today in its absence:** prices every Kraken leg at 80 bps
(correct today). On the first TradeVolume read after the ruled act, it would raise
`LadderContradiction` on every Kraken cost lookup (measured, arm C), so the act
Hussain ruled YES on 2026-09-24 would halt Kraken pricing instead of lowering it.
If the venue does not surface the AoP rung in TradeVolume (D4), the registry would
instead keep charging 80 while the venue charges 38: a silent over-charge, seen only
by the `COST DRIFT` line once real fills exist.

**What the mechanism must do that a check would not require:** take the AoP rungs
from a dated primary source with their thresholds (never inferred), keep the volume
rungs, resolve the best of the two from dated inputs only, and keep refusing a
stated rate that is on neither. It must stay bit-identical for every lookup dated
before its own `recorded_at` (the ladder's existing gate).

## 5. Classification (delegation interval)

- **The route choice and the act:** money and a venue act. **Hussain's.** STOP.
- **The registry build (item 26):** a new number in a decision path (38 and the
  AoP thresholds). Its *ruling* already exists (addendum 379, R3, and addendum 369's
  build-order item 26: *"The capital decision itself is Hussain's and is NOT a
  build"*), so the build is engineering under that ruling. It is still parked with
  the row because the cluster is ruling-blocked on CL-778 as a whole; this note
  recommends splitting that point out in step 3.

## 6. Pre-mortem: "assume this failed in a month; why?"

1. Hussain parks USD 20,000, the next nightly fee read raises `LadderContradiction`,
   and paper and creation pricing for Kraken stop (D2, measured).
2. The AoP thresholds were taken from a page that does not apply to this account,
   which is addendum 360's failure exactly (*"That public schedule does not apply to
   this account"*).
3. AoP counted a staked or rewards balance, so the tier was bought with a §8 screen
   violation (379 forbids it; nothing in code would notice).
4. The volume route was "chosen" and met by churn: round trips at 80 bps a side
   cost about USD 20 for each USD 2,500 traded, and a venue's terms may treat
   self-generated volume as manipulation.
5. The ruling was asked on 479's false "8x, same tier" comparison and decided on it.

## 7. Research (graded)

Read 2026-12-02 by a research leg of this session; every quote is from page text
read in full; pages rendered GB/EN. Grades: A = the venue's own primary document
(or peer-reviewed), B = practitioner selling something, C = press or anecdote,
E = worth pre-registering. **Depth** says whether the full text was read.

| # | finding | quote | source | grade, depth |
|---|---|---|---|---|
| S1 | Kraken Pro spot ladder, tiers 1-4: T1 USD 0 → 0.40/0.80; T2 USD 2.5K spot (or 5M futures), **no AoP** → 0.30/0.60; T3 USD 10K **or USD 20K AoP** → 0.22/0.38; T4 USD 25K or USD 50K AoP → 0.20/0.35; to T17 at 0.05 taker | table, read whole; "across all 17 Kraken Pro volume tiers" | https://www.kraken.com/pro/fees | A, full |
| S2 | **AoP is "N/A" at tiers 1 and 2.** The only routes to 0.60 are USD 2.5K of 30-day spot volume or USD 5M of futures volume | AoP column: "Tier 2 … N/A" | https://support.kraken.com/articles/cross-platform-fee-tier-changes (last updated 2026-10-30) | A, full |
| S3 | The tier is the best of three measures, introduced 2026-07-09; in the US, CA and NZ only spot volume and AoP count | "Kraken Pro fee tiers are based on the best of three measures." / "On July 9, 2026, we changed how your fee tier is determined" | https://blog.kraken.com/product/pro/new-kraken-pro-fee-tiers (2026-07-09); S2 | A, full |
| S4 | **What counts as AoP:** current USD value of eligible holdings, including fiat; **staking, Opt-In Rewards and Dual Investment balances count**; loans and equities do not | "The current USD value of eligible holdings in your Kraken wallet, including crypto, tokenized assets, and fiat." / "Loans, Embed parent client balances, and equities are not included in AOP." | S3 | A, full |
| S5 | **AoP is point-in-time, in USD, and the tier moves at once** | "Your AoP is assessed point-in-time — it reflects your current balance, not a 30-day rolling average." / "If the market drops, your AoP value drops and your tier adjusts immediately." | S2, S3 | A, full |
| S6 | 30-day volume: rolling 30 days, USD, Kraken Pro markets only; FX, stablecoin/fiat pairs, Instant Buy and conversions excluded | "Spot trading volume encompasses trades executed in a 30-day rolling period on Kraken Pro markets." | S2 | A, full |
| S7 | **Generating volume:** wash trading prohibited; self-trade prevention on every order; Kraken may stop a client trading | "Clients are prohibited from engaging in any activity that amounts to market abuse and or manipulation on the exchange" … "examples include wash trading, layering and spoofing" / "STP is applied to all orders." | https://kraken.com/legal/exchangetradingrules; definition at https://www.kraken.com/compliance/market-integrity | A, full |
| S8 | **Against parking (the venue's own limits):** proof of reserves covers BTC, ETH, SOL, USDC, USDT, XRP; **fiat is not in scope**; it does not address liabilities | "The procedure cannot identify any hidden encumbrances" / "keys may have been lost or funds stolen since the latest review." | https://www.kraken.com/en-gb/proof-of-reserves (snapshot 2026-09-30) | A as the venue's statement of its limits, full |
| S9 | **Against parking (failure base rate):** of 40 Bitcoin exchanges studied, 18 closed; of the 11 closures with a known outcome, 5 did not reimburse | "Of those 40, 18 have gone out of business." | SMU press release on Moore & Christin, FC 2013 (https://www.eurekalert.org/news-releases/693775) | **C as read**: the paper's PDF did not parse, so the figures are second-hand. Scope is 2010-2013 exchanges and says nothing of Kraken today |
| S10 | **Against parking (a single failure):** FTX first-day declaration | "such a complete failure of corporate controls" / "the use of software to conceal the misuse of customer funds." | court filing as quoted by CNBC, 2022-11-17 | C as read (press) |
| — | NOT USED: Moore & Christin full text (unreadable); an undated older page said to show 0.25/0.40 at tier 1 (not fetched); localised help pages said to show other mid-tier figures (not fetched) | | | |

**Not found:** an AoP minimum holding period; an AoP snapshot schedule; how often
volume updates; whether "Earn" balances count; any Kraken fee change after
2026-07-31 (an absence after limited search, not proof).

## 8. Reconciliation — code, vault, research; where two disagree, why

| question | code (what runs) | vault / ledger (what was ruled) | research | why they disagree |
|---|---|---|---|---|
| Which tier does USD 20K of AoP buy? | not representable (no AoP anywhere in `adaptive_apex/`) | 369/379: tier 3, 38 bps. 479, CL-778, F212: "the 60 bps tier" | S1, S2: tier 3, 0.38; AoP N/A at tier 2 | **A stale or careless document**: 479 read the TradeVolume `nextfee 0.60 at 2,500` and attached the AoP route to it. 369/379 and the venue agree. **CL-778's and F212's mechanism text is RESTATED**: the two routes reach different rungs, and the "8x" compares 2,500 of volume (tier 2) with 20,000 of AoP (tier 3); the like-for-like is 10,000 of volume against 20,000 of AoP |
| Does Kraken's public page apply to this account? | `fee_ladder.py` / `cost_registry.py`: *"Kraken's PUBLIC retail schedule is refuted for this account by addendum 360 and is deliberately not a source."* | 360: *"That public schedule does not apply to this account."* | S1 publishes 0.40/0.80 at T1 and 0.60 at 2.5K, **matching the account's TradeVolume response exactly** | **An assumption that has since been overturned**: 360 (2026-09-23) compared against an older 0.25/0.40 schedule; the venue moved Pro to 0.40/0.80 and the best-of-three tiers (S3 dates the tier change 2026-07-09). Today the public page is a usable A source for the rungs the response does not name, and that is how item 26's AoP rungs can be registered without inventing them |
| Must the parked balance be plain fiat? | nothing checks it | 379: *"PLAIN CASH ONLY: not staked, not in rewards, not dual investment"* (§8 screening) | S4: staked, Opt-In Rewards and Dual Investment **do count** toward AoP | **No conflict with the ruling; it raises the stakes of it.** The venue would let a yield-bearing balance buy the tier, so nothing at the venue enforces 379's restriction; only the operator does |
| When the taker fee became 80 | `cost_registry`: BTC-USD v2 effective 2026-07-31 | STRATEGY_HISTORY §29/§30, measured on fills | S3: the tier-determination change is dated 2026-07-09 | **Not resolved here, and outside CL-778's scope**: the record dates the 40 → 80 change by the venue's own fills, which is the right owner for "what we were charged"; whether 0.40 → 0.80 was announced on 07-09 is unread (NOT USED source). Flagged, not acted on |

**Own measurement leg** (measured on this tree, store named): `data/health/venue_fee_measurements.jsonl`
under the live root, via `scripts/measure_f212_kraken_tier_route.py` (sections 1 and 3).

## 9. Step 1 — break each option alone, on our stores

The options for the ruling, restated from the reconciled picture:

- **O0** — status quo: taker 80 (tier 1).
- **O1** — the ruled act (R3, addendum 379): park USD 20,000 of plain fiat, tier 3, **38**.
- **O2** — reach USD 2,500 of 30-day Kraken Pro spot volume, tier 2, **60**.
- **O3** — reach USD 10,000 of 30-day volume, tier 3, **38** without parking.
- **P** — a precondition of O1, not an option: item 26 built (the registry can express an AoP rung).

| option | break | measured on the stores / read | holds? |
|---|---|---|---|
| O0 | prices correctly today, at a cost | 155 TradeVolume reads, only 80 ever (section 1). Addendum 360/369 cell counts at 160 RT: 0 cells clear | holds; the cost of standing still is the cell count, which is **owed a re-measure** (below) |
| O1 | **the registry refuses after the act** | arm C: `LadderContradiction` at 38 bps / vol 18.34 | **BREAKS without P.** With P built, holds |
| O1 | **the tier drops the moment the USD value dips below 20,000** (S5, point-in-time) | the account's base currency and the currency parked are not in any store; a non-USD fiat balance moves with its USD cross every day | **BREAKS at exactly 20,000.** It needs a buffer sized from the parked currency's USD drawdown, or USD itself. The figure is owed in step 2, from the cached FX series |
| O1 | counterparty exposure is unverified for fiat | S8: fiat is outside the proof of reserves | holds as a stated, accepted price (379: *"USD 20,000 of exchange counterparty exposure, stated rather than buried"*); S8 sharpens it: fiat is the part the venue does not attest |
| O1 | a yield-bearing balance could buy the tier | S4: the venue counts staked/rewards/dual-investment | holds only by operator discipline; nothing in code or at the venue enforces 379. A registry build can at least RECORD the AoP composition, if TradeVolume or Balance reports it (D4, E) |
| O2 | the system's own trading cannot reach 2,500 | max 30-day volume ever recorded: **USD 54.16**; today 18.34, **136x short** | **BREAKS as an organic route**: today's paper and live cadence will not reach it |
| O2 | reaching it by churn | S7: wash trading is prohibited and STP is on every order. Even an arm's-length round trip costs 80 bps a side: about USD 20 of fee per USD 2,500 of volume each 30 days, before spread (median BTC-USD quoted spread 0.017 bps, today's row) | **BREAKS as stated**: volume made to buy a tier is the "artificial market activity" S7's definition names. It is a legal and venue-relationship question, not an arithmetic one, and is Hussain's |
| O2 | the registry follows it | arm B: resolves to 60 with no new act | holds |
| O3 | same as O2 at 4x the volume | 10,000 / 54.16 max = 185x short; churn about USD 60-80 of fee per 30 days | **BREAKS** as O2 does |
| P | could duplicate an existing module | `fee_ladder.py` and `account_fee_state.py` own the rung; item 26 extends the ladder, never a second source | holds if built inside `fee_ladder` (R-002) |

**Owed before step 2 closes (stated, not done here):** (i) re-measure the cell counts
at 160 / 120 / 76 RT on today's creation-loop refusals (addendum 369's 2,512 and 996
are from 73,178 refusals on 2026-09-23, before the library was retired on 2026-11-06,
addendum 1089), naming the store; (ii) the buffer above 20,000 from the parked
currency's cached USD series. These are research, not a build, and they stay inside
station 3.

## 10. Stations 2 and 3

**Station 2 — cluster.** The Where module is `cost_registry.py`, but the gap
found here (D2) is in `fee_ladder.py` (`resolve_rung` / `FeeLadder`), the ladder's
owner. **The cluster attaches to register row X17**, as station 2 requires; nothing
new is created. D2 is a separate defect from the route choice: it fails on the ruled
act whichever way Hussain decides the route. It wants its own row through the door
(`tools/log_fault.py`), so that the build of P is not ruling-blocked behind a money
decision. Addendum 369 already ruled P as engineering (item 26). It is drafted, not
written, in this note: the door is the next act.

**Station 3 — rank.** **Tier 1** for P: it is on the money path (the ruled act would
halt Kraken pricing), and the health estate cannot see it before the act (no
question reads an AoP rung; `HC` COST DRIFT needs fills). CL-778 itself stays at
**tier 2** (frees X17). Size: P is one module (`fee_ladder.py`) plus the registry's
ladder constant and its tests.

**Stop here (ruling-blocked).** Steps 2-4 of the four steps (research at each break,
the refined recommendation, the pre-registered simulation of the cell counts) are
the next session's or this one's after the clear. **No recommendation is stated in
step 1, deliberately.**

**What goes to Hussain via amos-assistant (CL-167 shape), already clear from step 1:**
1. **Do not park the fiat before P is built.** Measured: the registry would refuse
   every Kraken price on the next fee read.
2. CL-778's "8x, same tier" framing is wrong: USD 20K of AoP buys 38 bps (tier 3),
   while USD 2,500 of volume buys 60 (tier 2). The like-for-like is 10K of volume.
3. The volume routes are not organic (54.16 max ever against 2,500) and, made by
   churn, run into Kraken's wash-trading rule (S7).

~~**Simulation leg:** owed at step 4 (`scripts/mc_cl778_kraken_tier_route.py`, a cell
re-judgement across the 160 / 120 / 76 RT routes with an R24 literal). Not written
in step 1.~~ *(struck 2026-12-02, step 4: the gate is named in section 16.)*

**Agreement:** the venue (S1, S2), the ruling's record (369, 379) and the account's
own TradeVolume agree on the rungs. They **disagree** with 479 / CL-778 / F212 (the
AoP route and the tier) and with 360 / the code's docstrings (whether the public page
applies). The code and the ruling disagree on whether the ruled act can be priced at
all: it cannot (arm C).

## 11. The door row for P, drafted and REFUSED OWNER_BUSY (2026-12-02)

`tools/log_fault.py --draft ... --write` refused: *"ONE HAND PER SESSION (CL-692 / R-CL667-1, CL-730): A15 still holds F212-KRAKEN-TIER-ROUTE#1 ... hand F269-KRAKEN-AOP-RUNG to a free session"*. Nothing was written. The owner is the assistant's to choose; the draft is kept here whole so it survives a clear, and it is run as-is with `assign_to` set to the session the assistant names:

```json
{
 "fault": "**[COST]** The committed Kraken fee ladder cannot express a rung reached through Assets on Platform. `KRAKEN_SPOT_RETAIL_LADDER` keys its rungs on 30-day volume alone, so after the act ruled YES in addendum 379 (USD 20,000 of plain fiat parked, Kraken Pro tier 3, 0.38% taker), the first TradeVolume read stating 38 bps at today's volume raises `LadderContradiction`, and every Kraken cost lookup refuses instead of getting cheaper. Addendum 369's build-order item 26 (the AoP-conditional tier schedule, ruled engineering: 'The capital decision itself is Hussain's and is NOT a build') was never built.",
 "where": "`adaptive_apex/execution/fee_ladder.py` (`FeeLadder`, `resolve_rung`'s R4 (a) check); `adaptive_apex/execution/cost_registry.py` (`KRAKEN_SPOT_RETAIL_LADDER`, the lookup at ~1034)",
 "today": "Prices Kraken at 80 bps, correctly while no AoP is held. The day the ruled act is taken, it refuses every Kraken price (measured). If the venue does not surface the AoP rung in TradeVolume, it silently over-charges 80 against 38.",
 "evidence": "measured 2026-12-02 by A15, scripts/measure_f212_kraken_tier_route.py at 7395c7ae: arm C (planted same-day row, 38 bps at vol30 18.34087) raises 'the committed ladder puts a 30-day volume of 18.34087 on the 80.0 bps rung, and the venue measured 38.0 bps on 2026-12-02 ... R4 clause (a)'; arm B (60 at 2,600) and arm D (80 at 18.34) resolve. Grep AoP / assets-on-platform in adaptive_apex: 0. Venue: AoP is N/A at tiers 1-2 and USD 20K at tier 3 (https://support.kraken.com/articles/cross-platform-fee-tier-changes, read 2026-12-02); research/R-CL778-kraken-tier-route.md sections 3, 7, 9 (96dfca03).",
 "why": "F212 / CL-778 step 1 (session A15): the precondition of the ruled act, separate from the route choice. It fails whichever route Hussain picks, if AoP is ever held, and it is ruled engineering (addendum 369 item 26), so it should not wait behind a money ruling.",
 "owner": "eng",
 "needs_ruling": "no",
 "fault_class": "K09",
 "class_comment": "AoP-conditional Kraken rung ruled (add. 369 item 26) and never built; the ruled act would make the ladder refuse",
 "owner_module": "adaptive_apex/execution/fee_ladder.py",
 "new_cluster": {
  "key": "F269-KRAKEN-AOP-RUNG",
  "mechanism": "the fee ladder resolves a venue rung from 30-day volume alone, so a rung the venue grants through Assets on Platform (ruled act, addendum 379) is off-ladder and refuses every Kraken price",
  "files": [
   "adaptive_apex/execution/fee_ladder.py",
   "adaptive_apex/execution/cost_registry.py"
  ],
  "tier": 1,
  "note": "logged by A15 from F212 / CL-778 step 1 (research/R-CL778-kraken-tier-route.md 96dfca03); attaches to register row X17 as its engineering precondition; ruled engineering by addendum 369 item 26, so not ruling-blocked; do not take the act (park fiat) before this lands"
 },
 "not_joined": {
  "F212-KRAKEN-TIER-ROUTE": "its mechanism is the operator's route choice and act (money, ruling-blocked); this is the registry's inability to price the ruled act, which is engineering and would be wrongly parked behind the ruling",
  "F10-LOOP-COST-INPUT": "its mechanism is the loops' cost input; this is the ladder's rung resolution",
  "F114-STATED-GAPS-SHAPE": "its mechanism is the shape of stated gaps; this is a missing rung route",
  "F128-UNPRICED-T2-REGISTRATIONS": "its mechanism is unpriced T2 registrations; this is a registered venue whose ruled tier route cannot be priced"
 },
 "assign_to": {
  "session": "A15",
  "handed_by": "A15"
 }
}
```

## 12. Step 2 — research at each break, measured on the stores

Step 2 of the four steps: research at each break of section 9, measured on the stores.

### 12.1 The cell counts were rows, not cells (break on O0/O1/O2's stated value)

`py -3.14 scripts/measure_f212_tier_cells.py` (read-only; the estate's own toll leg,
`research/cost_sensitivity.py` `fold_toll_rows` / `toll_curve` / `TOLL`, over the live
`data/loop_state/bg_progress.jsonl`, 106,046 toll rows, read 2026-12-02):

| measure | tier 1 today (160 RT) | tier 2, volume (120) | tier 3, AoP or 10K volume (76) | of |
|---|---|---|---|---|
| **addendum 369's unit reproduced**: crypto toll ROWS priced 160 whose capture clears | 1 | **1,007** (369: 996) | **2,542** (369: 2,512) | 73,291 rows |
| distinct crypto CELLS, fee leg moved on each cell's own priced cost, all rows | 2 | **301** | **771** | 16,015 cells |
| the same, before 2026-11-06 (the library era) | 1 | 285 | 709 | 14,988 |
| the same, **since 2026-11-06 (the creation loop, per-instrument costs 180-13,394 RT)** | 2 | **70** | **172** | 2,356 |

**Finding:** addendum 369's "2,512 cells" and "996 cells" are refusal **rows**; the
same cell refused on many cycles counts many times (73,291 rows over about 15,000
cells). Counted as cells, the AoP route clears **771**, not 2,512 (3.3x fewer), and in
the creation loop's own window **172 of 2,356 (7.3%)** against 70 (3.0%) for the
volume tier. The ranking 369 drew (tier 3 > tier 2 > tier 1) holds; the size does
not. **And clearing the toll is not passing:** the judged leg's recorded rate was 1
pass in 1,240 judged cells at 33 RT (`cost_sensitivity.py` docstring, rt33_full). So
the expected number of PASSES the tier buys is small and unmeasured; the toll count
bounds how many cells may be tried, not how many survive. Sampling the judged leg
at 76 and 120 is step 4's simulation, not a figure claimed here.

A small discrepancy, stated: the cell key here is the row's first three `|` fields,
and `fold_toll_rows` parses the interval, so the cell totals differ (16,015 against
15,125). Neither count is used to decide; both are printed.

### 12.2 The FX buffer (break on O1 "the tier drops below 20,000")

`py -3.14 scripts/measure_f212_fx_buffer.py` (read-only; `data/cache/GBPUSD_FOREX_daily.csv`,
9,628 rows, 1990-01-02 .. 2026-12-02, last 1.302). The buffer a GBP balance needs, over
20,000 USD, to stay at or above 20,000 USD through every day of the window, as a share of
start days (daily closes, so a LOWER bound on point-in-time assessment):

| span | 21 days q95 / q99 | 63 days q95 / q99 | 252 days q95 / q99 |
|---|---|---|---|
| 1990 onward | 5.2% / 10.0% | 9.9% / 19.1% | 24.8% / 42.8% |
| 2016 onward | 4.8% / 10.6% | 11.2% / 13.8% | 22.3% / 27.3% |

**Finding:** held as GBP, a year at tier 3 with 95% confidence needs roughly USD
25,000 of value parked, not 20,000. Held as **USD** fiat (what addendum 379's words
say: "USD 20,000 OF PLAIN FIAT"), the FX buffer is zero, but converting GBP to USD is
its own cost (not measured here: Kraken's conversion pricing is outside this note,
and an FX pair is excluded from 30-day volume, S6). Whether the account's fiat is GBP
or USD is not in any store; the IBKR account is GBP (`config/system.yaml`), and the
Kraken account's is unknown. **The currency is part of the act, so it is Hussain's.**

### 12.3 What each other break needed, and what it found

| break | research | result |
|---|---|---|
| O1 without P (registry refuses) | own code, arm C | stands. P is engineering under addendum 369 item 26; door row drafted, held by amos-assistant (section 11) |
| O1: TradeVolume may not report an AoP tier (D4) | Kraken's documentation names AoP in the tier rule (S2, S3) but no source read says what TradeVolume's `fee` returns under an AoP tier | **open, grade E**: measurable only after the act; P must therefore accept EITHER the venue's stated AoP rung OR a measured balance, and refuse a rate on neither |
| O1: counterparty | S8 (fiat outside proof of reserves), S9/S10 (C) | stands as a stated price. The only primary source (S8) is the venue on its own limits; the base-rate source is C as read, so **nothing here sizes the risk**; it is named, not measured |
| O1: yield-bearing balance | S4 | stands; P can record the composition only if a balance read reports it, which is unread |
| O2/O3: organic volume | the fee store: max 30-day volume ever 54.16 | stands: 46x short of 2,500 at the best month on record, 136x today |
| O2/O3: churn | S7 | stands; a legal and venue question. Even at arm's length the cost, about USD 20 a month for tier 2 and about USD 60-80 for tier 3, is small. The terms, not the price, break it |

## 13. Step 3 — refine, and the recommendation

Step 3 of the four steps, from sections 9 and 12, stated BEFORE any pre-registration.

### 13.1 The refined options

No new route appears. Refining splits O1 by the one parameter step 2 found to matter,
and **both halves were broken on the stores in step 2 (section 12.2, its own
commit 1983e18d)**:

- **O1-USD**: USD fiat, held at or above USD 20,000 plus a small operational margin. FX buffer 0.
  Conversion cost is unmeasured.
- **O1-GBP**: GBP fiat worth USD 20,000 x (1 + b), with b from section 12.2 for the
  intended holding period (about 22-25% for a year at q95).
- O2 and O3 are dropped. They are not reachable organically (section 9: 54.16 max
  ever), and made by churn they meet Kraken's wash-trading rule (S7). **Dropped
  because they cannot be made honest, as the build method requires, not because they
  lost a comparison.**

### 13.2 The recommendation

1. **R2 first: the route is already ruled.** Addendum 379 ruling 4 closed R3 YES on
   the AoP route: "USD 20,000 OF PLAIN FIAT IS PARKED ON KRAKEN. Taker 0.80% ->
   0.38%". CL-778's "choice between the assets-on-platform and volume routes" came
   from addendum 479's comparison, which section 8 shows was of two different tiers.
   Restated, the volume route reaches only tier 2 and is not available. **Recommend:
   no new route ruling is asked. CL-778's open question shrinks to the ACT itself:
   when, and in which currency.**
2. **The act waits on P, and that is engineering, not his.** P (door row draft,
   section 11, F269-KRAKEN-AOP-RUNG) is ruled by addendum 369 item 26. Taking the
   act before P lands halts Kraken pricing (arm C).
3. **The currency is his, with the measured trade-off:** USD carries no FX buffer
   and an unmeasured conversion cost; GBP needs about 22-25% headroom for a year.
   **Recommendation: USD**, because a tier that lapses silently on an FX move
   re-prices every Kraken decision without a dated act. P would record the lapse, but
   it would still be a lapse nobody chose.
4. **A fact he should see, and it is not a re-ask (R2):** the grounds of the 379
   ruling were 3.3x smaller than stated. 2,512 were refusal rows; the distinct cells
   are 771, and 172 of 2,356 in the creation loop's current window. **The ruling
   stands unless he reopens it.** The expected number of PASSES it buys is
   unmeasured, and step 4 measures it.

### 13.3 What step 4 will pre-register (fixed here, before any code or run)

- **Question:** at 76 RT (tier 3) against 160 RT (tier 1), how many crypto cells from
  the creation loop's window since 2026-11-06 PASS the judge, not just the toll?
- **Pooling, fixed now:** pooled across families and intervals, one count per route.
  No per-family cells, because 172 toll-clearing cells cannot support them (the
  small-N-per-cell break).
- **Decision rule, fixed now:** this informs and never reverses 379. If the tier-3
  pass count's score-interval upper bound is below 1, step 4 reports "no measurable
  pass gain" and the recommendation in 13.2 is restated with that fact beside it. Any
  other result is reported as measured.
- **Cost of the trial:** the re-judge writes counted trials. The pool witness
  (`research/pool_witness.py`) must prove the live `kc4_pool.jsonl` untouched, or
  the run is RED (the uncounted-trials and reused-holdout breaks).

## 14. Step 4 — pre-registration (committed alone, before any gate code or run)

**Disclosure, before anything else.** Before writing this, I read the standing weekly
measurement `artifacts/counterfactual/2026-12-01/` (`scripts/cost_sensitivity_weekly.py`,
seed 20260916, 20 sampled cells per point). At 80 RT it judged 11 and passed 0,
status **CENSORED**: *"a sample of 11 judged cell(s) with no pass cannot resolve a pass
at this cost: at the reference rate 8.06e-03 the rule of three needs 373 judged to
expect to see one"*. Every point from 20 to 100 RT is censored the same way. Seeing
it is why this pre-registration exists: the standing leg cannot answer section
13.3's question, and **the section 13.3 window restriction (since 2026-11-06) is
withdrawn here**, because the estate's runner (`scripts/counterfactual_cost_rejudge.py`)
has no window filter and the gate must run on the shipped path, not a new one.

- **Run:** `py -3.14 scripts/counterfactual_cost_rejudge.py --cost-rt-bps 76 --tag f212/rt76 --limit 680 --sample-seed 20261202 --workers 8`.
  It uses the loop's own gates and judge, cached bars only, and scratch pools under the
  write fence.
  680 sampled is chosen a priori: 373 judged by the rule of three (the standing
  leg's own figure) divided by the judged share observed at 80 RT (11 of 20 = 0.55),
  rounded up.
- **Read through the estate's own reader:** `cost_sensitivity.judged_point`, with the
  candidate population the runner reports and the standing `reference_pass_rate`
  (8.06e-03, derived from data by the standing measurement).
- **Comparator, not re-run:** tier 1 (160 RT) is the creation loop's own record. A
  cell that cleared 160 was judged by the loop, and its passes are in
  `bg_passes.jsonl`. No counterfactual run at 160 is made.
- **Decision rule (informs, never reverses addendum 379):**
  - (a) if 76 RT reads **CENSORED** even at 680 sampled, report the tier's pass gain as
    UNMEASURED and resolvable only by the act itself;
  - (b) if 76 RT resolves with 0 passes (not censored), report "no pass gain detectable
    at n judged", with the score interval scaled to the candidate population;
  - (c) if it resolves with k >= 1 passes, report k, the interval and the scaled
    expected passes.
  13.2's recommendation is restated beside whichever it is; it is not changed by it.
- **Gate (next commit, alone):** `scripts/mc_cl778_tier_pass_power.py`. It draws
  binomial worlds through the same `judged_point`, and checks that the design
  resolves the reference rate:
  - RED: n judged = 11 at the reference rate must read CENSORED in at least 95% of draws;
  - GREEN: n judged = 374 at the reference rate must resolve (status not CENSORED) in
    at least 80% of draws;
  - a p = 0 world must never report k >= 1.
  Seeds: fixed [778, 1778, 20261202]; fresh via `--seed N`.
- **Break-test, carried:**
  - reused holdout: the runner judges on the loop's own dev/holdout split, and nothing
    here is tuned on it;
  - uncounted trials: scratch pools only, the isolation proof must read `proven: true`,
    else RED;
  - small N per cell: pooled, one count;
  - cost differences: an absolute 76 RT ignores each cell's own spread (section 12.1),
    which is stated in the results as the run's known bias toward MORE passes.

## 15. Step 4 results — the gate is RED, and the scored run is NOT made

`py -3.14 scripts/mc_cl778_tier_pass_power.py` (gate 05c3b690, after the pre-registration
fcc0b77c), 20,000 worlds per seed:

| seed | RED: n=11 censored (need >= 0.95) | p=0 false k | GREEN: n=374 resolved (need >= 0.80) | P(judged >= 373), 680 sampled | P(sees a pass), reference rate |
|---|---|---|---|---|---|
| 778 | 0.9152 | 0 | 1.0 | 0.496 | 0.935 |
| 1778 | 0.9152 | 0 | 1.0 | 0.494 | 0.943 |
| 20261202 | 0.9154 | 0 | 1.0 | 0.498 | 0.939 |
| 4242 (fresh) | 0.9171 | 0 | 1.0 | 0.496 | 0.942 |

**GATE RED, on its own RED arm, and the fault is the pre-registration's.** At n = 11 and
the reference rate, a draw sees at least one pass with probability 1 - (1 - 0.00806)^11
= 0.085, and `judged_point` reads any k >= 1 as RESOLVED. So CENSORED cannot exceed
0.915, and the 95% bar I set a priori was unreachable by arithmetic. **R3: the
threshold is not changed in the same act.** The scored run at 76 RT is not made on
this pre-registration.

**What the gate did establish, and it bears on the redesign:**
1. GREEN is true by construction (`judged_point` resolves any zero once judged >= 373),
   as the gate's docstring predicted. It is a vacuity, not evidence.
2. **The design is under-powered in the way that matters:** 680 sampled reaches 373
   judged only about 50% of the time, because the judged share (11 of 20) is itself
   uncertain. A redesign needs about 900+ sampled. That figure is not adopted here; it
   goes into a fresh pre-registration.
3. In the worlds where the reference rate holds, the run would see a pass about 94%
   of the time. So the run would probably have answered, but this pre-registration
   cannot claim that.

**Correction of my own, naming the step (drill step 23 / four-step memory):** step 4's
RED threshold was chosen a priori without computing the arm's analytic ceiling.
Breaking the gate's own claimed invariant before committing it would have caught
this. The fix is a fresh pre-registration, its own commit: RED at the analytic
(1 - p)^n - 0.01, and SAMPLED sized so P(judged >= 373) >= 0.9.

**The recommendation in 13.2 stands unchanged.** By the decision rule this step only
ever informed it. The tier's judged-pass gain stays **UNMEASURED**, which is rule (a)'s
wording, reached here by a RED gate rather than a censored run.

**Agreement (updated):** the venue, the ruling's record and the account agree on the
rungs. 479 / CL-778 disagree, and are restated. 369's cell counts are rows (step 2).
The pass gain is unmeasured: neither the standing leg nor this gate resolves it.

## 16. Conformance lines (R-24 (c)), added 2026-12-02 with the step 4 results

**Simulation leg:** scripts/mc_cl778_tier_pass_power.py (gate 05c3b690, after pre-registration fcc0b77c; RED, section 15)

The graded sources of section 7, grade first:

| grade | source | what it settles |
|---|---|---|
| A | Kraken Pro fee page (S1) | the tier ladder, AoP 20K at tier 3 |
| A | Kraken cross-platform tier article (S2, S5, S6) | AoP N/A at tier 2; point-in-time AoP; 30-day volume rule |
| A | Kraken Pro tier blog 2026-07-09 (S3, S4) | best-of-three; what counts as AoP |
| A | Kraken exchange trading rules (S7) | wash trading prohibited; STP |
| A | Kraken proof of reserves (S8) | fiat outside the attestation |
| C | SMU release on Moore & Christin (S9); FTX filing via CNBC (S10) | exchange failure, named not sized |

## 17. LEFTOVERS (2026-12-02, session A15; the hand stops here on amos-assistant's word, research to station 3 done)

- DRAFT F269-KRAKEN-AOP-RUNG: the door row for P (the fee ladder cannot express an AoP rung; K09; tier 1), REFUSED OWNER_BUSY and held by amos-assistant. The draft is whole in section 11.
- LIMIT — a fresh step-4 pre-registration is owed and NOT made. The RED-at-ceiling finding: the first pre-registration's RED arm (n=11 CENSORED >= 0.95) is unreachable, because (1 - 0.00806)^11 = 0.915 caps it. The fresh one should set RED at the analytic ceiling minus 0.01 and size SAMPLED at about 900 so that P(judged >= 373) >= 0.9 (680 gave about 0.50). It informs only: the 13.2 recommendation does not move on it.
- RULING CL-778: the act (when, and in which currency) is Hussain's, after P lands; no route ruling is asked (379 stands).
