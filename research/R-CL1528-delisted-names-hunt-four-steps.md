# R-CL1528 — should a name its venue stopped listing leave the hunt? (F345 / CL-1528, carrier of CL-1367's remaining work; session A13, 2026-12-23)

**Four-step: step 1 of 4**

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
