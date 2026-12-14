# R-CL1454 — the fee ladder can price the ruled Kraken Assets-on-Platform rung

F269-KRAKEN-AOP-RUNG, rows CL-1454 and CL-1456 (both K09; CL-1454, tier 1, `needs_ruling: no`; vault row
dd442434, door lines 56c06c72). Session A8, worktree wt-A8, 2026-12-14. Handed by
amos-assistant. This is register row X17's engineering precondition ("P" in
`research/R-CL778-kraken-tier-route.md`, A15's research, whose sections 1-16 this
note builds on and does not repeat).

## 1. Route (R4), and the step that answered

**The claim, with its file and quote.** CL-1454, from the door: *"The committed
Kraken fee ladder cannot express a rung reached through Assets on Platform.
`KRAKEN_SPOT_RETAIL_LADDER` keys its rungs on 30-day volume alone, so after the act
ruled YES in addendum 379 ... the first TradeVolume read stating 38 bps at today's
volume raises `LadderContradiction`"*. The code at 81996f1c,
`adaptive_apex/execution/fee_ladder.py` `resolve_rung`: *"the committed ladder puts
a 30-day volume of {rung.volume_30d} on the {picked.taker_bps} bps rung, and the
venue measured {rung.taker_bps} bps ... R4 clause (a)"*.

1. *Our cached data:* `data/health/venue_fee_measurements.jsonl` (live root). Re-run
   2026-12-14 with `py -3.14 scripts/measure_f212_kraken_tier_route.py`: 170 Kraken
   TradeVolume rows, BTC-USD 2026-09-26 .. 2026-12-13, n = 168, only 80.0 ever,
   30-day volume 18.34087. Arm C (a planted 38/22 row at today's volume) raises
   `LadderContradiction`. **LIVE.**
2. *The docstring:* `fee_ladder.py`: *"A measured rate that is NOT on the committed
   ladder refuses and escalates"*. The rule is right. The ladder was missing the
   ruled rung.
3. *Provenance and scope:* the ladder's rungs come from the account's TradeVolume of
   2026-09-26, which names the current rung, the next one, and the floor and
   ceiling. It says nothing about AoP.
4. *Consumer:* `cost_registry.CostRegistry.resolve` calls `resolve_rung` on every
   Kraken lookup. `cost_surface`: *"A `LadderContradiction` PROPAGATES rather than
   becoming a note."* So a refusal halts every Kraken price.
5. *The store of what happened:* no AoP has ever been held, and no rung other than
   80 has been recorded.
6. *The ledger:* addendum 379 ruling 4 (USD 20,000 of plain fiat, taker 0.80% ->
   0.38%). Addendum 1596, Hussain, *"usd"*: the deposit is his act, *"after F269 (P)
   lands"*. Addendum 369 build-order item 26 rules the registration engineering:
   *"The capital decision itself is Hussain's and is NOT a build"*.

**The step that answered:** 1 (measured, arm C) and 6 (the act is ruled, and its
precondition is this row).

## 2. Differential

| # | candidate gap | what separates it |
|---|---|---|
| D1 | The ladder lacks the AoP route: a committed AoP rung, identified by the venue's stated rate, taken where it is cheaper than the volume rung. | Arm C raises, and grep for AoP in `adaptive_apex/` found 0 before this build. This is the gap. |
| D2 | The contradiction check is too strict: any stated rate inside [floor, ceiling] should simply be accepted. | Refuted. It re-opens addendum 360's protection (a schedule that does not apply to the account). The ladder is the dated act that pre-authorises every rate (`fee_ladder.py`, "THE SYNTHESIS"). A rate nobody committed must still refuse. |
| D3 | The ledger lacks the AoP value, so the rung should be keyed on a measured balance. | A second gap, not a replacement for D1. Kraken's TradeVolume reports AoP as `inputs.domain_assets_on_platform`, but only under `fee_schedule=true` (S11). Our writer (`venue_fee_measure.kraken_trade_volume`) sent only the legacy `fee-info` and recorded no AoP, so no store holds it, and no past row ever will. Keying the rung on it alone would leave every row before 2026-12-14 unresolvable. Logged through the door as **CL-1456** (vault 1a07bc0a, into F269) and built in this hand as a CROSS-CHECK beside D1's identification (section 3). |

## 3. The gap (R3)

**Missing:** a way for the committed fee ladder to hold a rung that the venue grants
on Assets on Platform, and for `resolve_rung` to accept the venue's stated rate when
it is that rung.

**What the system does today in its absence:** it prices Kraken at 80 bps, which is
correct while no AoP is held. On the first TradeVolume read after the ruled deposit,
it would raise on every Kraken cost lookup.

**What the mechanism does that the check does not require:**
- identifies the rung on BOTH legs, taker and maker (0.38% / 0.22%), so a 38 taker
  with a foreign maker still refuses;
- gates the rung on its OWN commit date (bitemporal), not the ladder's;
- takes the AoP rung only where it is cheaper than the volume rung (best-of, never
  dearer);
- opens the HIGH side to the ladder's ceiling on any stale day, because an AoP tier
  is assessed point-in-time and lapses at once;
- names the route on the resolution (`RungResolution.route`), so a reader can tell
  an AoP price from a volume price;
- registers only the RULED rung: tier 4 and above still refuse;
- (CL-1456) asks TradeVolume for `fee_schedule` as well as `fee-info`, and records
  the venue's own AoP value as `aop_usd` (None when absent, never 0.0). The
  read-back (`account_fee_state.FeeRung.aop_usd`) carries it. In `resolve_rung`:
  - an AoP rate stated with an AoP value UNDER the rung's threshold raises (R4 (a):
    two of the venue's own fields disagree);
  - an AoP value AT OR ABOVE a committed, cheaper rung while the venue still states
    the volume rate is priced at the stated, dearer rate, and the note says
    "R-CL778 D4". That row is the measurement D4 asked for. It is not a raise,
    because halting every Kraken price on the venue's reporting is the failure
    this row fixes.

## 4. Classification (delegation interval)

There is a new number in a decision path: 38 / 22 bps at USD 20,000. Its ruling
exists, so this does not stop:
- addendum 379 ruling 4 (the rung and the act);
- addendum 1596 (the currency, USD);
- addendum 369 item 26 (the registration is engineering).

No money moves and no venue order is placed. The deposit stays Hussain's act
(`RULING CL-778`, addendum 1596 LEFTOVERS). **No ruling is asked.**

Tier 4 (USD 50K AoP, 35 bps) and the volume tiers above 2,500 are on the same public
page. They are NOT registered, because none is ruled. A stated rate there refuses,
which escalates instead of authorising.

## 5. Pre-mortem: "assume this failed in a month; why?"

1. **TradeVolume's `fee` never shows the AoP tier** (D4 of R-CL778). Then the
   registry keeps charging 80 while the venue charges 38: an over-charge (lost
   opportunity), never an under-charge. With CL-1456, the first row after the
   deposit names it in the resolution's note ("R-CL778 D4") from the venue's own
   `aop_usd`, instead of waiting for `COST DRIFT` on a fill. If `inputs` is not
   returned either, `aop_usd` is None and only the fill shows it.
2. **`fee_schedule=true` changes or breaks the response** the daily fee arm parses.
   Kraken documents the parameter (S11, S12) and keeps `fee-info` as accepted. The
   writer still sends `fee-info` and parses the same fields. If the venue refused
   the request, `kraken_trade_volume` raises `VenueFeeMisuse` (unchanged), the arm
   writes no row, and pricing falls back to the declared 80 after 30 days. That is
   visible, not silent. No live call was made from this session: the credentials stay
   with the fee daemon, and its first run after a release carries the change.
3. **The balance dips under USD 20,000** and the tier lapses. The next read states
   80, which is the volume rung, so it resolves as volume. Between reads, the stale
   branch already carries the ceiling as its high side (I3), so a worst case never
   assumes the tier held.
4. **Kraken re-prices tier 3** (for example 0.40%). The stated rate is then on
   neither route and refuses. That is the escalation the ladder exists for. A new
   rung is a new dated registry commit.
5. **A 38/22 pair stated through the VOLUME route** (10K of volume, tier 3). It is
   beyond the last known volume rung (2,500), so it resolves as the incomplete
   ladder always did, with no AoP route named. It is pinned by
   `test_an_aop_rung_is_never_dearer_than_the_volume_rung_it_replaces`.
6. **The rung is applied to past decisions.** It is gated on its own `recorded_at`
   (2026-12-14). Arm C, re-run on 2026-12-13's row, still raises, as it must (I4).

## 6. Research (graded)

The rung's own sources are R-CL778 section 7, S1-S8, all grade A, read in full
2026-12-02. They are not re-read here; the two that set the rung are carried below.
One question was new: whether TradeVolume reports an AoP-earned tier. A research leg
of this session read the venue's API documentation on 2026-12-14. Pages came
through the fetch tool's extracts, not raw text.

| # | grade | finding | quote | source |
|---|---|---|---|---|
| S1 | A | tier 3 is USD 10K volume or USD 20K AoP, at 0.22% maker / 0.38% taker | table, read whole | https://www.kraken.com/pro/fees (R-CL778 S1) |
| S2 | A | AoP is N/A at tiers 1-2, and is assessed point-in-time | "Your AoP is assessed point-in-time" | https://support.kraken.com/articles/cross-platform-fee-tier-changes (R-CL778 S2, S5) |
| S11 | A | TradeVolume's `fee` is "Current trading fee." `tiervolume` and `nextvolume` are described in SPOT-VOLUME terms. AoP is an input, `inputs.domain_assets_on_platform`, and under `fee_schedule=true` each tier carries `min_assets_on_platform` and `active`. `fee-info` is a "legacy parameter" | "Current trading fee." / "legacy parameter, accepted for backwards compatibility" | https://docs.kraken.com/api-reference/account-data/get-trade-volume.md |
| S12 | A | 2026-06-16, `fee_schedule` added to TradeVolume; 2026-09-08, "Fee rates and fee schedules should be retrieved from the `GetTradeVolume` endpoint." | as quoted | https://docs.kraken.com/exchange/changelog.md |
| S13 | A | "To determine the fee rate applied to your trades, use the Spot `GetTradeVolume` endpoint" (a Futures page, so scoped to Futures) | as quoted | https://docs.kraken.com/api-reference/fee-schedules/get-fee-schedules.md |
| — | — | **Arguing the other way:** none found on TradeVolume (ccxt issues and support searches turned up one unrelated 2022 PR). Against the ACT itself, R-CL778 S8-S10 stand: fiat is outside the proof of reserves, and exchanges have failed. | | |

**Not found:** whether `fee` reflects the best-of rule. S12 and S13 lean that it is
the charged rate, but neither says so of AoP. This is grade E, pre-registered as a
measurement after the act (section 9).

Decided on A: the rung, its rates and its threshold (S1, S2) and the point-in-time
lapse (S2). The E finding shaped the design: the stated rate is the identification,
and the high side is open on stale days.

## 7. Reconciliation — code, vault, research

| question | code | vault / ledger | research | why they disagree |
|---|---|---|---|---|
| Can the registry price the ruled act? | no (arm C raises) | 379, 1596: yes, it is ruled; 369 item 26: build it | S1: tier 3 = 20K AoP | **An unbuilt intent.** Item 26 was entered 2026-09-23 and never built. This build closes it. |
| May the public page source a rung? | `fee_ladder.py` / `cost_registry.py`: refuted for this account (add. 360) | 360: "does not apply" | S1 matches the account's own TradeVolume at tiers 1-2 exactly (R-CL778 section 8) | **An overturned assumption.** 360 compared an older schedule. The AoP rung cites S1 / S2 and the ruling. The 2026-09-26 volume ladder keeps its own source. A dated comment at the registration says so. |
| Does TradeVolume carry AoP? | the writer recorded no AoP (until CL-1456) | silent | S11: `inputs` under `fee_schedule=true` | **An unbuilt measurement.** The venue changed the endpoint on 2026-06-16, after our writer was written. Logged as CL-1456 and built here. |

## 8. Measured on our stores, and the simulation

**Own measurement leg** (measured on this tree, store named):
`data/health/venue_fee_measurements.jsonl` under the live root, read by
`scripts/measure_f212_kraken_tier_route.py` on 2026-12-14. Newest BTC-USD row
2026-12-13: 80 bps at a 30-day volume of 18.34087. Arm C raised before the build.
After the build it still raises for 2026-12-13, which is before the rung's commit
date, as I4 requires. Arm B (60 at 2,600) and arm D (80) resolve as before.

**Simulation leg:** `scripts/mc_cl1454_aop_rung.py`. It runs random worlds through
the SHIPPED `resolve_rung` on the SHIPPED ladder, against an oracle written from the
rule. The worlds vary:
- 30-day volume;
- stated rates (volume rung, AoP rung, AoP taker with a foreign maker, off-ladder);
- staleness, 0-40 days;
- the measurement date, ±60 days around the rung's commit;
- the row's `aop_usd` (absent, under 20K, over 20K).

Seven invariants:
- I1 non-regression;
- I2 refusal kept;
- I3 the AoP route prices;
- I4 bitemporal;
- I5 never dearer;
- I6 (CL-1456) an AoP rate under its own stated AoP refuses;
- I7 (CL-1456) an unsurfaced AoP tier is named, never priced.

| run | worlds | AoP point / stale / named-unsurfaced | breaches | verdict |
|---|---|---|---|---|
| fixed 1454 | 3,000 | 107 / 60 / 56 | 0 | GREEN |
| fixed 20261214 | 3,000 | 114 / 73 / 49 | 0 | GREEN |
| fresh 777 | 3,000 | 109 / 72 / 63 | 0 | GREEN |
| plant `--plant-no-aop` (HEAD's ladder), seed 1454 | 1,500 | 42 / 31 / 33 | I3 73, I7 33 | RED |
| plant `--plant-taker-only` | 1,500 | | I2 85 | RED |
| plant `--plant-ignore-recorded` | 1,500 | | I4 64 | RED |
| plant `--plant-one-sided-stale` | 1,500 | | I3 31 | RED |
| plant `--plant-ignore-aop-value` | 1,500 | | I6 32, I7 33 | RED |

Each plant turns its own invariants RED and no other. `--plant-no-aop` also turns
I7 RED, as it must: with no committed rung, there is nothing to name. The records are
`artifacts/mc_cl1454_aop_rung.json` (fixed) and
`artifacts/mc_cl1454_aop_rung_seed777.json` (fresh).

**Scenarios the research covered, checked against the gate:**
- the point-in-time lapse: I3 stale arm;
- best-of the measures: I5, and the past-2,500 test;
- an AoP rung not yet committed: I4;
- a re-priced or unruled tier: I2 off-ladder worlds, and the tier-4 test;
- the counterparty risk: not a ladder property (R-CL778 S8-S10) and not modelled
  here;
- TradeVolume silent on AoP: not simulable, because it is the E measurement.

## 9. Break-test before adopting (the seven items)

- **Reused holdout / hindsight labels:** none. No figure is fitted. The rung is read
  from the venue's page and the ruling.
- **Small N per cell:** the gate has 150-240 AoP worlds per seed, and the
  invariants are exact (0 breaches), not rates.
- **Uncounted trials:** no trial is opened. The gate plants in a temporary ledger
  and never touches the live store.
- **Cost differences:** the build moves the commission leg only where the venue
  states the AoP rung. Today no row does, so every live price is unchanged (I1;
  `test_fee_ladder.py::test_the_build_is_numerically_silent_today` stays green).
- **A settled ruling it re-opens:** none. It builds what 379 / 1596 / 369 item 26
  ruled. 360's refutation is narrowed by a dated comment, not reversed: the volume
  rungs keep the account's own response as their source.
- **An existing module it duplicates:** none. It extends `fee_ladder` (the rule) and
  `cost_registry` (the rate), which is the split `fee_ladder.py` already states.
  `per_instrument_cost.py` stamps the tier it measured under and does not resolve
  rungs.

**Owed:**
- (a) ~~logged through the door, not built here~~ *(dated 2026-12-14, same hand:
  logged as CL-1456 into F269 and BUILT, section 3).* The `active` tier and
  `schedules` are not recorded: `raw.inputs` keeps the AoP input, and the tier
  table is the registry's, not the loop's;
- (b) after Hussain's deposit, read the first TradeVolume row (its `fee`, its
  `aop_usd`, the resolution's note) and the next fill's charged fee against each
  other. This is the E measurement, R-CL778 D4, and it needs his act, so it is a
  LEFTOVER, not a build.

## 10. Triangulation

**Agreement:** the venue (S1, S2), the ruling's record (379, 1596, 369 item 26) and
the code after this build agree: the 20K AoP rung prices at 38 / 22, and only from
its commit date. They **disagree** on one point, recorded and not resolved: whether
TradeVolume's `fee` reflects the AoP tier. The venue's docs (S11-S13) say nothing,
the code prices the stated rate (as it always has), and the store cannot say,
because no AoP has ever been held. The build is safe either way: if `fee` stays at
80, the registry over-charges (80 against 38) and never under-charges, and from
CL-1456 the first such row names it in its note from the venue's own `aop_usd`.

## 11. Conformance lines (R-24 (c))

**Simulation leg:** scripts/mc_cl1454_aop_rung.py (GREEN on fixed seeds 1454 and 20261214 and fresh seed 777; five plants RED, section 8)

The graded sources of section 6, grade first:

| grade | source | what it settles |
|---|---|---|
| A | Kraken Pro fee page (S1) | tier 3: USD 20K AoP, 0.22% maker / 0.38% taker |
| A | Kraken cross-platform tier article (S2) | AoP N/A at tiers 1-2; AoP assessed point-in-time |
| A | Kraken REST reference, Get Trade Volume (S11) | `inputs.domain_assets_on_platform` under `fee_schedule`; `fee-info` legacy; silent on whether `fee` reflects AoP |
| A | Kraken exchange changelog (S12) | `fee_schedule` added 2026-06-16; fees read from TradeVolume |
| A | Kraken Futures fee-schedules reference (S13) | TradeVolume is the endpoint for the applied rate (Futures scope) |
