# R-CL1423 — the whole evidence snapshot never walks `data/cache/`

Session A4, worktree wt-A4, F58-TRACKED-LIVE-STORES / CL-1423, 2026-12-11.

**Four-step: step 1 of 4**

## 1. Step 1: what exists, measured (live tree, read-only, 2026-12-11)

### 1.1 Where each owner stands

- **The walker.** `adaptive_apex/governance/live_stores.py` `on_disk`, line 621:
  `dirnames[:] = [d for d in dirnames if d != "cache"]`. It prunes every directory named
  `cache`, at any depth. Since 5e303035 (F58 / CL-167 part 1, 2026-10-12) it is the
  default path list of a whole snapshot (`evidence_snapshot.take`). It is also the list
  behind the ignore block, the drift receipt and the lost-store record.
- **The class table.** `classify` falls through to `census_class`. That is the port of
  `scripts/mc_cl167_live_stores.py` `classify`, whose catch-all rule (line 518) is
  `("E-EVIDENCE-LEDGER", lambda p: p.endswith(".jsonl"))`. Every `.jsonl` under
  `data/cache/` is E by SUFFIX, not by a decision about the cache. The CL-167 census
  (`research/R-CL167-live-stores.md` section 1) covered TRACKED files only, and lists
  `data/cache/` among the paths `.gitignore` already removed. So the cache was out of
  the census's scope, the walker's prune is consistent with that scope, and the class
  table's E for these files is an unreviewed default. **This is two owners disagreeing
  (R4 clause a), and neither decided the question.**
- **The nightly backup.** `D:/AMOS-backup/2026-12-11/stores/data/` lists no `cache`
  folder: 0 vintage files. Nothing copies these ledgers anywhere. They exist on the
  live disk only.

### 1.2 What the files are

| Area | Files | MB | Changed in the last 7 days | MB changed |
|---|---|---|---|---|
| `data/cache/vintages/` | 3,695 | 444.6 | 3,430 | 420.6 |
| `data/cache/binance_ohlcv/` | 340 | 5.5 | 322 | 5.5 |
| 3 single files (`certified_holdings_fetch_log.jsonl`, `fundamentals`, `fx_candles`) | 3 | 0.0 | 0 | 0.0 |

The evidence/live-stores tip 90571437 manifest holds 3 of the 4,038 files, captured
2026-11-04 when an addendum cited them by path, and all 3 have grown since.

**A vintage row is evidence in substance**, read from
`data/cache/vintages/BDX_US_daily.jsonl` (210 rows). One append-only row per vendor
publication seen records: `fetched_on`, `observed_at`, `vendor`, `field`, the whole-file
`digest`, per-year `blocks` digests, `previous_digest`, `change` (e.g.
`{"kind": "BACK_ADJUSTED", "changed_years": [...]}`) and `kept` (the path of the
superseded bytes kept beside it). It is the point-in-time record of what the vendor
published and when it restated. Its readers include
`adaptive_apex/series/aux_availability.py` (`sightings_from_vintages`) and the
fingerprint and restatement route of CL-120, CL-480 and CL-972. A torn or deleted
vintage ledger cannot be re-fetched: the vendor serves only today's bytes.

### 1.3 What this settles and what it leaves

- Settled by measurement: the vintage ledgers are evidence (E in substance), their
  history is in no snapshot and no backup, and 93% of them change every week.
- Left for steps 2 and 3: whether the whole take should walk them (about 420 MB of
  changed files a week, written as whole-file blobs, which a git pack would delta
  because they are append-only), or whether a cheaper record (the backup's copy, or a
  per-file digest chain) meets the ruling's "history kept". The other consumers of
  `on_disk` (ignore block, drift, lost record) must keep their behaviour or say why
  not. `vintages/kept/*.csv` (the superseded bytes) are U-UNCLASSIFIED today and are
  in scope for the reading, not the build.

**Simulation leg:** none yet (step 4 declares the gate or the planted run).
