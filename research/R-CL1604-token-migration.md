# R-CL1604: a token migration read as a delisting (F314 / CL-1604)

Session A3, worktree wt-A3, 2026-12-23. Register row CL-1604 (`Needs a ruling: no`, owner eng),
logged by session A13 from R-CL1528's step 2. Cluster F314-UNIVERSE-DEPARTURE-UNWIRED.

## Route

**The claim, with its file and quote.** `adaptive_apex/prospecting/departures.py`, `derive`:
*"`absent = bool(reconcile([name], listing).not_listed)` ... `if absent and name in
witnesses.get(route, ()): fresh["status"] = DELISTED`"*. The node is matched to the venue's listing
by its own symbol and by nothing else. `write_snapshot` then records the departure with the reason
*"the venue stopped listing it; the node is retained so the prior day still reads listed"*. Nothing
in the module knows a rename.

R4 routing, in order:
1. **Our cached data:** `data/cache/kraken_asset_pairs.json` (fetched 2026-12-23, 1,441 pairs, 670
   USD spot bases) has no EOS base and has A. Of the 556 Kraken crypto nodes in
   `data/prospecting/universe_u-2026-12-23.json`, 21 are absent from it, EOS-USD among them
   (`research/data/R-CL1604/measure.txt`).
2. **The module's own docstring:** it promises *"the status is DERIVED from the venue's own
   listing"*. It says nothing of renames. Silence is not an explanation (clause b).
3. **Provenance and scope:** the listing is the venue's list of pairs today. It has no
   predecessor field, so the module cannot know a rename from it.
4. **Who consumes the value:** the snapshot's `departures` list (*"the newest file alone answers
   'what left, when, why'"*), R-CL1528's recommended intake refusal, and any departure count. Each
   reads EOS as a name that left.
5. **The store of what happened:** the live snapshots carry no `departures` yet (2026-12-22 and
   2026-12-23 read 0 delisted). `write_snapshot` (CL-1367) is not yet in the adopted release, so
   the defect is latent and lands with that release.
6. **The ledger:** addendum 1680 lists EOS among the 21 crypto nodes read delisted.

**Step that answered: 1 together with 2.** The defect claim SURVIVES. The code has no rename path,
and the store holds the case.

## Check what exists

`tools/capability_inventory.py --check rename` and `--check migration` (2026-12-23): no module
maps a ticker to its successor. The hits are docstring matches in governance tools. A grep for
`Vaulta`, `successor`, `symbol_change` and `ticker_change` under `adaptive_apex/` and `scripts/`
finds only governance/registry uses. `kraken_listing_feed.parse_usd_spot_bases` reads bases and
carries no predecessor.

## Differential

* **G1 (taken): no rename knowledge in the departure record.** Evidence: the code above, and
  Kraken's notice (B, below) that EOS's holders were credited A one-to-one.
* **G2: the status itself is wrong (EOS should read `listed`, or a new `migrated` status).**
  Rejected. The venue says *"we delisted all EOS spot markets"*. A breadth build as of a date must
  see the old ticker leave. `universe_graph.InstrumentNode` admits only `listed` and `delisted`
  (P-R19). The defect is in what the record SAYS about the exit, not in the exit.
* **G3: the listing is stale or misread (EOS is still on Kraken).** Rejected. The cache was
  fetched the day of this note, and the notice confirms the delisting.

## Gap

**Missing:** any way for the universe record to say that a departure is a migration to a named
successor. **Today, in its absence:** EOS-USD's departure would be recorded exactly like a genuine
exit, with no link to A-USD. Any count of departures, and R-CL1528's intake refusal, would treat
the rename as a name that left.

## Classification

The status vocabulary, the universe's membership and the hunt's inputs are unchanged. This adds
fields to a dated record and one reader (`exits`). There is no money, no venue order, no
compliance, no new number, and no amendment or append-only rewrite. The register row reads
`Needs a ruling: no`. It touches the universe RECORD, not the universe.

## Pre-mortem

*Assume this failed in a month: why?*
* Another rename happens and is not declared, so it reads as an exit again. That is accepted: it
  is the conservative direction, and declaring a rename is one `MIGRATIONS` line with its notice.
* A consumer counts `departures` raw and never calls `exits`. Named in the hand-off for
  R-CL1528's builder.
* A ticker is reused later by an unrelated coin. `migration_of` needs both the route and a date
  on or after the migration, so a departure before 2025-07-14 is not it (twin test). A reuse
  after the migration would be misread; no such reuse is known.

## Sources

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Kraken Support, "EOS (EOS) transition to Vaulta (A)", https://support.kraken.com/articles/eos-transition-to-vaulta (Kraken sells the exchange; last updated December 11, 2026; fetched 2026-12-23, 853,160 bytes, sha256 prefix `928d6dfe96e3`, article body read whole) | *"In May 2025, the EOS Network announced their intention to transition EOS to a new token and project called Vaulta (A), at a conversion rate of 1 EOS : 1 A."*; *"on July 14, 2025 at 2PM UTC, we delisted all EOS spot markets (EOS/USD, EOS/EUR, EOS/USDT, EOS/USDC)"*; *"Any client holding EOS on Kraken at the time of this delisting was automatically included in the migration process"*; *"A was distributed to users by July 21, 2025, at the conversion rate of 1 EOS : 1 A."* | the migration, its date and its ratio, from the venue itself. It is also the case AGAINST changing the status: the venue's own word is "delisted" |

No source argues that a migration is a new instrument unrelated to its predecessor. The notice
argues the other way on the STATUS (the old ticker was delisted), and the build keeps the status.

## Reconciliation

* **Code:** symbol matching only, no rename path.
* **Vault:** the row says the rename is read as an exit and the link is lost.
* **Research:** the venue says both things. The old ticker was delisted (status right), and
  holders were migrated one-to-one (link missing).

The two disagree only on what "delisted" implies. Code and vault read it as an exit; the venue
reads it as a delisting WITH a migration. Why: an unbuilt intent. The record had no field for the
second fact.

## Own measurement

Derived from data: `data/cache/kraken_asset_pairs.json` (fetched 2026-12-23) against
`data/prospecting/universe_u-2026-12-23.json`. 556 Kraken crypto nodes; 21 absent from the
listing; EOS-USD is one, and A-USD is present and listed. The other 20 are the row's reading
(A13: no pair, genuine delistings). Not re-checked here for further renames; any found is one
`MIGRATIONS` line. Output in `research/data/R-CL1604/measure.txt`.

## Simulation leg (planted run)

**Simulation leg (planted run):** `tests/test_cl1604_migration_not_exit.py`. No figure, threshold
or policy moves, so there is no Monte Carlo (FIX_DRILL step 13 applies where one does).
* **Plants (RED on HEAD, `research/data/R-CL1604/plants_on_head_*.txt`):** EOS leaving Kraken
  carries `migrated_to` A-USD; the snapshot links the two tickers; `exits` drops the migration; a
  successor not listed is said so; every declared migration names its source.
* **Twins (GREEN on HEAD):** a genuine Kraken delisting carries no successor; EOS's status is
  still `delisted`; a same-named US departure is not a Kraken migration; a departure dated before
  the migration is not it.

## What the mechanism does that the check does not require

* The snapshot carries `migrations` whether or not the old ticker departed that day, so the newest
  file alone names every declared link and whether the successor is in the universe and listed.
* Each declared migration carries the venue's notice verbatim, so the record says why, and who
  said so.

**Agreement:** the code (no rename path), the store (EOS absent from the 2026-12-23 AssetPairs, A
present) and the venue's notice (delisted AND migrated 1:1) agree on the gap. They disagree only
on the status, and the build takes the venue's word: delisted, with its successor recorded.
