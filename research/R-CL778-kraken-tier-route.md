# R-CL778 — Kraken's cheaper taker rung: which route, and can the system even price the ruled one?

F212-KRAKEN-TIER-ROUTE, row CL-778 (register row X17, `CP-KRAKEN-TIER`). Session A15,
worktree wt-A15, 2026-12-02. Dispatched from batch B-2026-12-02, **RESEARCH ONLY to
station 3** (ruling-blocked). This note holds no build claim. CL-778 is a
money row (parking capital or generating venue volume), so a provisional build is
not admitted (`tools/fold_claim.py`: "Sharia, live-order-or-money and F203 rows
still wait for him").

**Four-step: step 1 of 4**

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

Pending: the external leg (Kraken's current schedule, what counts as AoP, the
30-day volume rule, terms on self-generated volume, and a source against holding
assets on an exchange) lands in the next commit of this note.
