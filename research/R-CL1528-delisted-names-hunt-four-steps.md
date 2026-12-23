# R-CL1528 — should a name its venue stopped listing leave the hunt? (F345 / CL-1528, carrier of CL-1367's remaining work; session A13, 2026-12-23)

**Four-step: step 4 of 4**

The question. CL-1367's build (d69aa54f, addendum 1680) derives each universe node's listing status and records departures, and changes no membership. Its RULINGS line: *"One question for Hussain, through amos-assistant, not built: should a name its venue stopped listing (today the 21 crypto nodes) leave the hunt? That is a universe act."* No answer is on the ledger (grep "stopped listing", 2026-12-23).

## 1. Step 1 — each option broken ALONE on our stores

Measured on the live stores, 2026-12-23, read-only. Derived from data: `data/cache/kraken_asset_pairs.json` (fetched 2026-12-23 00:29), `data/loop_state/bg_progress.jsonl` (554,343 rows), `bg_parked.jsonl`, `bg_passes.jsonl`, `data/tester/registry.jsonl`, the newest snapshot `data/prospecting/universe_u-2026-12-23.json`, and `releases/current`. The script is `research/data/R-CL1528/delisted_spend.py` and its output `research/data/R-CL1528/delisted_spend_2026-12-23.txt`.

- **The 21 are still gone.** None of ACX, AI3, CKB, CLV, EOS, ESX, HOUSE, IOTA, KEY, KIN, KOBAN, KP3R, NTRN, OMNI, SIDEKICK, SLAY, THETA, U2U, VELODROME, XION or YALA is in Kraken's AssetPairs as cached at 2026-12-23 00:29.
- **The hunt still spends on them, and refuses every one.**
  - Since 2026-12-10 there are 259 dated progress rows on the 21 (about 20 to 33 a day) and 109 parks (5 to 16 a day). Their outcomes: `gate` 205, `toll gate` 43, `infeasible window ex ante` 9, `no data` 2.
  - None of the 21 has a pass (`bg_passes.jsonl`) or a paper-registry row (`data/tester/registry.jsonl`).
  - So the loop's existing gates already stop them before any trial, and the spend is the gate evaluations and the data reads, not trial budget.
- **The live writer does not derive a status at all.**
  - `releases/current` → `r20261207-0ba5bb7`, and its `prospecting/departures.py` has no `write_snapshot`. The CL-1367 build is d69aa54f of 2026-12-10.
  - Today's snapshot holds 1,187 nodes, **0 `delisted` and no `departures` key**. The 21 delisted nodes addendum 1680 measured exist only in the scratch measurement until the next adopted release (Hussain's act, CL-244).

- **O1, keep them in the hunt (today).**
  - BREAKS: about 23 refusals a day on names no route can trade. More importantly, the only thing between a delisted name and a pass is that its data has gone stale. A vendor that keeps quoting a coin after Kraken delists it (EODHD `.CC` is the cell's series, not Kraken's) could produce a pass on an instrument the spot route cannot reach. That would spend tester and paper budget on it, and none of the gates reads the listing.
  - Not fixable within the option.

- **O2, remove delisted names from the universe the hunt reads.**
  - BREAKS:
    - **(a) a universe act**, the delegation interval's class (FIX_DRILL step 6), so it is Hussain's.
    - **(b) a relisting** (the writer records `relisted`) would need the reverse act each time.
    - **(c) history loses the name's later observations.** P-R19 retains delisted nodes for the point-in-time record, so removal must be from the hunt's reading, never from the snapshot.
  - (b) and (c) are fixable by reading status at hunt time rather than editing membership, which is O3.

- **O3, keep membership, and refuse a delisted name at creation intake the way a FAIL-screened name is refused.**
  - This mirrors CL-39 sub-ruling 2 (addendum 665: FAIL refused at creation, read-only over the register). The universe is unchanged, a relisting reverses it with no act, and the refusal carries its reason.
  - BREAKS:
    - **(a) it is still a decision about which instruments are hunted**, so it is arguably the same universe act as O2. Its classification is his.
    - **(b) it rests on a status the live release does not write yet.** Until a release carrying d69aa54f is adopted, every node reads `listed` and O3 refuses nothing. Stated, not hidden.
    - **(c) listing freshness.** The US list is of 2026-11-06 and FOREX of 2026-09-09 (addendum 1680's LIMIT), so O3 acts only on routes whose listing is current. For crypto, Kraken's AssetPairs is refreshed daily (mtime today).
  - (b) and (c) are LIMITs. (a) is the ask.

- **O4, a timed hold: refuse spend after N consecutive daily listings without the name.**
  - BREAKS: N is a new number in a decision path (step 6). Nothing on our stores measures how often a Kraken delisting reverses: `relisted` has no rows, because the writer is not live. Any N would be chosen a priori with no data to check it. **Dropped** until the writer has produced relisting data.

Steps 2 to 4 follow in their own commits.

## 2. Step 2 — sources, quoted from full text

Read in this session by a read-only research leg (2026-12-23; rule 1833: no abstracts). Quotes came through a fetch tool that returns short excerpts, so a "(fragment)" is the start of a longer sentence. The R1/V1 refetch runs before this note is presented.

**What the venue's own record says about the 21 (Kraken support notices, read 2026-12-23):**
- **15 of our 21 are on one notice** (the notice itself lists 21 assets, not all of them ours; clarified 2026-12-23 after the R1 refetch), "Notice of scheduled asset delistings - July 2026" (https://support.kraken.com/articles/asset-delistings-july-2026): SIDEKICK, AI3, SLAY, HOUSE, ACX, OMNI, KP3R, KIN, NTRN, KOBAN, CLV, KEY, YALA, ESX and U2U. It reads "Deposits and trading were disabled on August 10, 2026 at 14:00 UTC." and "Any remaining balances will be liquidated between November 9 and 13, 2026."
- **EOS was a token migration, not an exit** (https://support.kraken.com/articles/eos-transition-to-vaulta): "July 14, 2025 at 2PM UTC, we delisted all EOS spot markets." Holders received Vaulta (A) one to one. **Our `delisted` status cannot tell a ticker change from an exit.**
- **CKB, IOTA, THETA, VELODROME and XION are on no notice the leg found** (the June, August, November and December 2026 and November 2025 notices were read). That is a search on record, not proof of absence. But it means that for 5 of the 21, and arguably 6 with EOS, **our derivation's "absent from AssetPairs" may be a symbol-matching artefact rather than a delisting**. That is a defect claim to route before any option acts on the status (R4, step 5: the store that records what happened is the venue's notice, and it disagrees with our derived status on at least EOS).

| Grade | Source | Verbatim, scope | Bears on |
|---|---|---|---|
| A | Schwarz, Walter, Weiss, "Rewriting CRSP's History", JFQA 61(7) 2026, https://www.cambridge.org/core/product/FBA15C0054A0B4A27D983E307A64149F/core-reader | "CRSP does not set missing delisting returns to −30% to adjust for a delisting bias." US common stocks 1926 to 2023 | Standard practice keeps delisted names in history with a delisting return: against O2 for the record (P-R19 already does this) |
| A | Feder, Gandal, Hamrick, Moore, Vasek, "The Rise and Fall of Cryptocurrencies", WEIS 2018 (read via a mirror, https://www.readkong.com/page/the-rise-and-fall-of-cryptocurrencies-3894550). **ARGUES THE OTHER WAY** | "71% of abandoned coins are later resurrected, leaving 18% of coins to fail permanently". 1,082 coins on CoinMarketCap 2013 to 2018; abandonment is by volume, not a venue delisting | Against permanent removal (O2): abandonment often reverses. Only the authors' own later version replicates it |
| B | Aldhahi and Alsamaani, J. Risk Financial Manag. 19(8) 599, 2026, https://www.mdpi.com/1911-8074/19/8/599 (peer-reviewed, not replicated; selling nothing) | "a coin that becomes inactive on Kraken (or Binance) may continue trading elsewhere". 609 Kraken coins | A venue delisting is not a death. O3's refusal is per ROUTE (our spot route is Kraken), never global |
| B | Borri, Liu, Tsyvinski, Wu, "Cryptocurrency as an Investable Asset Class", arXiv 2510.14435v4, https://arxiv.org/html/2510.14435v4 (working paper; selling nothing). **ARGUES THE OTHER WAY** | "Including inactive coins allows us to avoid survivorship bias." CoinGecko, 29,230 inactive coins | Against dropping dead coins from a RESEARCH sample. Silent on whether to spend new trials on them |
| B | QuantConnect LEAN docs, "Corporate Actions: Delistings", https://www.quantconnect.com/docs/v2/writing-algorithms/securities/asset-classes/us-equity/corporate-actions (sells a backtesting platform) | "The `on_securities_changed` event notifies the algorithm when delisted assets are removed from the universe." US equities | The practitioner pattern closest to O3: history kept, live universe drops the name at delisting |
| B | Kraken support notices, https://support.kraken.com/articles/asset-delistings-july-2026 and https://support.kraken.com/articles/eos-transition-to-vaulta (Kraken sells exchange services) | quoted above | Untradeable on our route (15 names), and a ticker change read as a delisting (EOS) |

NOT USED (full text not readable this session): Shumway 1997 (403), Brown, Goetzmann, Ibbotson and Ross 1992 (paywalled), Elton, Gruber and Blake 1996 (503), Carhart et al. 2002 (unreadable PDF), Ammann, Liebi, Burdorf and Stöckl 2022, "Survivorship and Delisting Bias in Cryptocurrency Markets" (unreadable PDF; the most relevant source missed, and a human read is owed: ask amos-assistant), Gandal et al. 2021 DEF (403), Renwick and Gleasure, ECIS 2026 (abstract only), and the Nasdaq and CoinDesk index methodologies (403 and unreadable). Second-hand figures, not used as numbers: Lansky's 35%, Ammann et al.'s rates, Elton et al.'s 1.4%, and the CoinSight delisting-day medians.

No source measures how often a Kraken delisting reverses, so O4's N has no basis.

**The defect claim above, routed the same day (R4 step 5, the venue's store).** Read on `data/cache/kraken_asset_pairs.json` (1,441 pairs, fetched 2026-12-23 00:29) by base and altname:
- CKB, IOTA (and MIOTA), THETA, XION and VELODROME have **no pair** (`VELOEUR` and `VELOUSD` are Velo, a different coin). Their delisted status is right on the venue's own listing. The leg simply did not find their notices.
- EOS has no pair, but its successor A trades (`AEUR`, `AUSD`).
- So the claim **narrows to one name**: the status derivation reads a token migration (EOS to A) as a delisting, because it matches by symbol and knows no rename. That is a real gap, but it does not move the step-1 counts (20 genuine delistings, 1 migration). It is carried into step 3 as a refinement, not a separate build.

## 3. Step 3 — options refined, and the recommendation

**Recommendation: O3. Keep every node in the universe and its history. Refuse a name at creation intake while its ROUTE's venue does not list it, as a FAIL-screened name is refused, and say why on the refusal.**

Reasons:
- **O2 is dropped.** Removing a node loses history, which every source on survivorship keeps (Schwarz et al., A; Borri et al., B), and abandonment often reverses (Feder et al., A: 71% of abandoned coins resurrected). P-R19 already retains delisted nodes, and O2 would fight it.
- **O1 is dropped.** The 15 names on Kraken's July 2026 notice cannot be traded on our only crypto route: trading stopped on 2026-08-10 and balances were liquidated by 2026-11-13. Only stale data has kept them from a pass, and no gate reads the listing.
- **O4 is dropped.** No source and no store measures how often a Kraken delisting reverses, so N would be a new number with no basis.
- **O3 matches the practitioner pattern** (QuantConnect: history kept, the live universe drops the name) and is reversible with no act: a relisted name reads `listed` on the next snapshot and is admitted again.

Refinements:
1. **Per route, never global.** The refusal is "not listed on <venue> for <route>". A coin delisted on Kraken but listed elsewhere is not refused on a route that reaches the other venue (Aldhahi and Alsamaani, B). Today crypto has one spot route.
2. **A known rename is not a delisting.** EOS → A is a migration (Kraken's own notice). The refusal names it ("migrated to A"), and A is hunted as its own node. A rename map belongs in the departures module, seeded from the venue's notice; the first and only entry today is EOS → A.
3. **The refusal reads the derived status only where the listing is current** (addendum 1680's LIMIT: US 2026-11-06, FOREX 2026-09-09). Today that is Kraken only.
4. **It takes effect only at the next adopted release.** The live release writes no status at all (step 1).

What this does NOT decide: whether keeping or refusing names is a universe act. That classification is Hussain's. This note recommends O3 and treats it as his to rule, because it changes which instruments are hunted.

## 4. Step 4 — pre-registration (committed before any gate code)

The gate is `scripts/mc_cl1528_intake_refusal.py`, committed ALONE after this section and before its results. It replays O3's intake refusal over the live hunt stores and changes nothing. The candidate rule lives in the gate only: a cell `<SYM>-<QUOTE>.CC` is refused when SYM has no pair in the cached Kraken AssetPairs (by base or altname), unless SYM is in the rename map ({EOS: A}), in which case it reads "migrated to A".

- **P1 (plant):** `ACX-USD.CC` (on the July 2026 notice) is REFUSED.
- **P2 (plant, the rename):** `EOS-USD.CC` reads MIGRATED (to A), not REFUSED. Without the map it would read REFUSED, and that counterfactual is reported.
- **T1 (twin):** `BTC-USD.CC` is admitted.
- **T2 (twin, the freshness guard):** a `.US` or `.FOREX` cell is never refused by this rule (its listing is not current).
- **K1 (reach):** of the hunt rows on the 21 names since 2026-12-10 (`bg_progress.jsonl` dated rows and `bg_parked.jsonl`), the count the rule would refuse at intake. PASS when every row on the 20 genuinely delisted names is refused, and every EOS row reads MIGRATED.
- **K2 (no loss):** passes (`bg_passes.jsonl`) and paper-registry rows (`data/tester/registry.jsonl`) on any `.CC` name the rule would refuse. PASS when 0: the rule takes nothing the hunt ever passed.
- **K3 (false refusals on the live crypto set):** of every distinct `.CC` symbol in `bg_progress.jsonl` since 2026-12-10, the count refused, each named. Reported, and FAIL if any refused symbol is on Kraken's AssetPairs under another spelling (read by hand from the list).
- **Seeds:** deterministic. A bootstrap over the K1 rows reports the refused share with a 95% interval on fixed seeds 1528 and 15281 and one fresh `--seed`, and decides nothing.
- **Materiality:** K1, K2 or K3 failing on any one name sends the recommendation back to step 3.

## 5. Results, run 1 (gate cf24ef58, pre-registration b90fd45a): K3 FAILS, so back to step 3

`py -3.14 scripts/mc_cl1528_intake_refusal.py --seed 23122028`, record `artifacts/mc_cl1528_intake_refusal/run_2026-12-23.json`. The scored legs read GREEN:
- P1 refused; P2 EOS MIGRATED (and without the map it would be REFUSED); T1 and T2 admitted.
- K1: 384 rows on the 21 since 2026-12-10, 321 refused and 63 EOS rows migrated, none wrong.
- K2: no pass or paper row lost.

**But K3, read by hand as pre-registered, FAILS.** Of 366 `.CC` symbols in the hunt since 2026-12-10, the candidate rule refuses one outside the 21: **DOGE**. Kraken lists it as `XDG` (base `XXDG`, pairs `XDGEUR`, `XDGGBP` and others), so DOGE is a false refusal. By the materiality clause, the recommendation goes back to step 3.

**Why, and what it changes.** The estate already normalises Kraken's legacy names: `adaptive_apex/prospecting/kraken_listing_feed.py` `KRAKEN_ALIASES = {"XBT": "BTC", "XDG": "DOGE"}`. My candidate rule matched symbols itself and so duplicated that module badly: the pre-adoption checklist's "an existing module it duplicates", caught by the gate. Refinements to step 3, as a dated amendment:
- **O3 reads the derived status that `departures` writes** (which reads the listing through `kraken_listing_feed`'s normaliser), and **never re-matches symbols itself**.
- **The rename map sits beside `KRAKEN_ALIASES`**, in the same module, as a migration (EOS → A), not as an alias. An alias is the same coin under another name; a migration is a new coin that replaces it, and the record links the two.

Run 2 re-scores this with the gate reading `kraken_listing_feed`'s normaliser. It is pre-registered below, before the gate changes.

### Run 2 pre-registration (committed before the gate changes)
- Same P1, P2, T1, T2, K1, K2 and seeds as section 4.
- The only change: the rule's "listed" set is built through `kraken_listing_feed.KRAKEN_ALIASES` applied to each pair's base, so XBT reads BTC and XDG reads DOGE, as production does.
- **K3 read by hand again:** PASS when no refused symbol outside the 21 is on AssetPairs under any spelling.

## 6. Results, run 2 (gate 2d3c06f1, pre-registration b90fd45a, run 2's amendment pre-registered in 6c994431)

**Simulation leg:** scripts/mc_cl1528_intake_refusal.py

`py -3.14 scripts/mc_cl1528_intake_refusal.py --seed 23122029` gave **VERDICT GREEN**. Record: `artifacts/mc_cl1528_intake_refusal/run2_2026-12-23.json`. Derived from data: the live Kraken AssetPairs cache and the hunt stores.
- P1 refused; P2 EOS MIGRATED; T1 and T2 admitted.
- **K1 PASS:** 384 rows on the 21 since 2026-12-10. 321 refused (the 20 genuinely delisted names) and 63 EOS rows read MIGRATED, none wrong; bootstrap share 1.0 on every seed.
- **K2 PASS:** no pass or paper-registry row on any name the rule refuses.
- **K3 PASS, read by hand:** of 366 `.CC` symbols hunted since 2026-12-10, 12 are refused, and all 12 are among the 21. DOGE is now admitted through `KRAKEN_ALIASES`.

**What the two runs add.** Run 1 showed that a refusal built on its own symbol match would have refused DOGE, a live and listed coin. Run 2 shows that reading production's normaliser removes that. So the build must read the derived status and never re-match, which is step 3's amended refinement, found by the gate and not by reasoning. The only migration in the set (EOS → A) needs the rename map, which is logged as its own door row (draft 9f5e9ae8, F314).

**Agreement:** the three legs agree that history is kept, refusal is per route, and the 20 genuine delistings are untradeable on our only crypto route. The code: P-R19 retains nodes, and `kraken_listing_feed` normalises names. The record: Kraken's July 2026 notice and the cached AssetPairs. The research: survivorship sources keep history, and the practitioner pattern drops the name from the live universe. They DISAGREE on one point the gate settled: the research suggests delistings often reverse (Feder et al.: 71% of abandoned coins resurrected, by volume), while Kraken's notices give no relisting path. The recommendation handles that without a number: a relisted name reads `listed` on the next snapshot and is admitted again. Whether this is a universe act stays Hussain's.

**READY state:** read by `tools/ask_readiness.py` on this note at its results commit.

*Dated note, 2026-12-23 (session A13; relayed by amos-assistant):* A3's CL-1604 landed at 854acd08. `prospecting/departures.MIGRATIONS` now declares EOS-USD → A-USD (Kraken, 2025-07-14) with `migrated_to`, `migrated_on` and `migration_source`, and `exits()` leaves migrations out. That is step 3's refinement 2, now built. **For the O3 build once ruled:** the intake refusal reads `departures.exits(...)`, never the raw departures list, so EOS reads as a migration (A3's leftover).
