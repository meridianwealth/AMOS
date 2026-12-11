# R-CL1423 — the whole evidence snapshot never walks `data/cache/`

Session A4, worktree wt-A4, F58-TRACKED-LIVE-STORES / CL-1423, 2026-12-11.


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


## 2. Step 2: sources, graded, and our own measurement

### 2.1 Sources (research leg, 2026-12-11, read through a summarising fetch tool)

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| A | 1 | git-pack-objects, OPTIONS. https://git-scm.com/docs/git-pack-objects | "The default value for --window is 10 and --depth is 50." / "delta compression is not used on objects larger than the `core.bigFileThreshold`" | Our files (about 120 KB) are far under the threshold, so they are delta candidates. No size figures. |
| A | 2 | Pack heuristics, git technical docs. https://github.com/git/git/blob/master/Documentation/technical/pack-heuristics.adoc | "we prefer to delta against larger objects, so that we have lots of removals" | For a growing file, the newest version is the whole base and older ones are deltas. Informal and old. |
| A | 3 | Pro Git, Git Internals: Packfiles. https://git-scm.com/book/en/v2/Git-Internals-Packfiles | "although you added only a single line to the end of a 400-line file, Git stored that new content as a completely new object" | Before gc, each version is a whole zlib object. After packing, the older version was a delta of ~~about 20 bytes~~ 9 bytes (corrected 2026-12-11: the re-fetch read the page's own figure, 9 bytes). One 22 KB file, two versions. |
| A | 4 | git-gc, CONFIGURATION. https://git-scm.com/docs/git-gc | "When there are approximately more than this many loose objects … The default value is 6700." | At about 3,430 changed files a week, auto-gc packs roughly every second week. |
| B | 5 | GitHub blog, "Scaling Git's garbage collection" (GitHub sells git hosting). https://blog.github.com/engineering/scaling-gits-garbage-collection/ | "each object in a repository requires around 150 bytes of memory during repacking" | Hosting scale. Our addition is about 3,700 objects a week. |
| C | 6 | **Argues the other way.** Shcheklein (CTO at Iterative, which sells DVC). https://dev.to/shcheklein/how-to-version-large-files-with-git-2ij1 | "It's not a secret, Git doesn't handle large files well" | About large single files. Ours are small text files. Not leaned on (C). |
| A | 7 | NIST glossary from SP 800-92, log archival. https://csrc.nist.gov/glossary/term/log_archival | "Retaining logs for an extended period of time, typically on removable media" | Archival keeps the logs, not their hashes. Abstract depth (the PDF did not decode). |
| A | 8 | NIST glossary from SP 800-92, log file integrity checking. https://csrc.nist.gov/glossary/term/log_file_integrity_checking | "Comparing the current message digest for a log file to the original message digest" | A digest checks kept bytes. It does not replace them. |
| A | 9 | RFC 6962 sections 3.1 and 8. https://www.rfc-editor.org/rfc/rfc6962 | the log "MUST store the entire chain used for verification" | Only third-party auditors may hold hashes alone. Used by analogy. |

Not fetched: the SP 800-92 PDF text, the Atlassian big-repository article, RFC 3161, and any measured account of many small append-only files in git (none found).

**Decided on A, shaped by B.** Keeping the history means keeping the BYTES (7, 8, 9). A hash chain alone (the cheapest option) does not meet the ruling's "history kept". Git stores growth as whole objects until gc, then as deltas against the newest version (2, 3), so whole-file weekly blobs should pack small. Nothing measured it on files like ours, so we measured it (2.2). The other-way source (6) is about large files, which ours are not.

### 2.2 Measured on our own files (derived from data; the script is Appendix A)

300 vintage ledgers sampled from the live `data/cache/vintages/` (seed 1423, copied read-only into a scratch repository). We built 9 weekly versions of each by dropping 2 rows per week from the end, one commit per week, then ran `git gc`.

| Measure | Bytes | Ratio to current size |
|---|---|---|
| Current size of the 300 files | 35,902,692 | 1.000 |
| Raw bytes of all 9 versions | 303,743,497 | 8.46 |
| Loose objects before gc | 16,111,867 | 0.449 |
| **Packed after gc** | **4,225,403** | **0.118** |

Scaled to all 3,695 files (444.6 MB): about 52 MB packed for 9 weeks of history, and about 22 MB of loose objects a week between gcs (0.449 / 9 × 444.6 MB). The scaling assumes the sample is representative. Rows per week is our a priori figure (2), which is low for daily ledgers. More rows a week makes bigger deltas, but they are still append-only. The run needed 1 git retry inside its own scratch repository, the CL-1428 refusal again.

### 2.3 Two more owners, read in step 2

- **The backup.** `adaptive_apex/governance/backup.py` line 138: *"data/ subtrees not copied: the vendor series cache (refetchable, 6.3 GB)"*, so `SKIP_DATA_DIRS = ("data/cache",)`. "Refetchable" is true of the series CSVs and FALSE of the vintage ledgers and their `kept/` copies. So the stated reason does not cover what the exclusion drops: R4 clause (a), the finding itself.
- **The other readers of `on_disk(SNAPSHOT)`.** `scripts/run_health_checker.py` line 222 builds the nightly append-only monitor from it, with one ARCH.append_only receipt per store. `adaptive_apex/health/aimed_plants.py` line 75 also reads it, and `live_stores` lines 484 and 543 read it for drift and the ignore block. Widening `on_disk` itself would add about 4,038 nightly receipts and 4,038 ignore-block lines (the whole of `data/cache/` is already ignored by one line). **So the snapshot's walk must widen, not `on_disk` for everyone.**

The measurement script is Appendix A, run on a copy.

## 3. Step 3: the recommendation, R-CL1423-1 (PROVISIONAL, self-resolved)

**Recommendation.** The whole evidence snapshot walks `data/cache/` too, but ONLY for
the snapshot. A new `live_stores.snapshot_paths(repo)` returns `on_disk(repo, SNAPSHOT)`
plus every snapshotted (D/E) file under `data/cache/`. `evidence_snapshot.take` uses it
as its default list and as the set that makes a take WHOLE (CL-1203). `on_disk` keeps its
prune, so the nightly append-only monitor, the ignore block, drift and the lost-store
record are unchanged. A cache store already in the manifest that is no longer on disk
is recorded by the existing CL-1071 route (absent, carried).

**Why this option.**
- Keeping history means keeping bytes (2.1 rows 7-9, A). A hash-chain-only record is out.
- The measured cost is small: 0.118 of current size packed for 9 weeks (2.2, D). That is
  about 52 MB for every vintage ledger, against a branch that already holds 1.4 GB.
- It is the evidence branch the ruling names ("dated, hashed snapshots on a separate
  evidence branch"), so no new store or route is built.
- The backup's own gap is a different mechanism, drafted for F104 and not built here.

**Options considered and not taken.**

| Option | Why not |
|---|---|
| O1. Widen `on_disk` for every caller | 4,038 nightly ARCH.append_only receipts and 4,038 ignore-block lines (2.3) for files already ignored by one line. |
| O2. Reclass `data/cache/*.jsonl` out of E | Contradicts their substance (1.2): they are unrecoverable publication records. The E was a default, but a right one. |
| O3. A hash chain only (length and sha256 a week) | Not "history kept" under the A sources (2.1 rows 7-9). It detects loss and cannot restore. |
| O4. Snapshot `vintages/kept/*.csv` too | Those are U-UNCLASSIFIED today, and classing them is its own reading (their size and churn are unmeasured). Named, not built. |

**Break-test (the seven items).**
1. **Reused holdout, hindsight labels, small N per cell, uncounted trials:** not a
   statistical build. N/A, said. The pack measurement is one sample of 300 at seed
   1423, said in 2.2.
2. **Cost differences:** the first whole take after the build writes about 4,038 new
   blobs (about 445 MB raw, about 200 MB loose at the measured 0.449). That crosses
   gc.auto (6,700 loose objects) within two weeks, then packs. Weekly after that: about
   22 MB loose. It is the evidence export's (CL-1072) concern too: a new `cache` data
   area in its zips. Measured at step 4, not assumed.
3. **A settled ruling it re-opens:** none. Addendum 665 rules that E stores' history is
   kept. This makes the walk meet it for E stores the census never saw.
4. **An existing module it duplicates:** none. `backup.copy_estate` skips the cache.
   The export reads the branch.
5. **Load on the nightly:** a whole take now reads about 445 MB more. The nightly
   already reads the stores it monitors. A take is weekly.
6. **CL-1428 (live object writes refused):** a take writing about 4,038 objects meets a
   transient refusal more often than a one-store take. CL-1428's retry should land
   first, or with this.
7. **A file under `data/cache/` that is E by suffix but is not a ledger:** the census
   rule is `.jsonl` means E. The three single files (`certified_holdings_fetch_log.jsonl`,
   `fundamentals`, `fx_candles`) and the 340 Binance OHLCV logs (5.5 MB) come along.
   All three single files are logs of what was fetched, so they are evidence too.

**What the mechanism does that the check does not require (R3).** The snapshot now
holds the point-in-time vendor record the PIT replay stands on, so a restatement can be
proven from the branch and not only from the live disk. "Whole" now means every E store
the class table names, not every one the walker happened to visit.

## 3a. Step 4 pre-registration

**Pre-registration for step 4:** the build's plants (RED on HEAD) are written before
the code:
(a) a whole take captures a D/E file under `data/cache/`;
(b) a take that names every `on_disk` store but not the cache store is NOT whole;
(c) `on_disk(SNAPSHOT)` is unchanged, so the monitor and the ignore block do not grow
(twin);
(d) a `cache` U-class file is never captured (twin).
Pass means all four hold.

## 4. Step 4 results against the pre-registration at 45646c55 (committed in e4822f50, before any code)

**Simulation leg (planted run):** tests/test_cl1423_cache_evidence_walk.py

**Built.**
- `live_stores.snapshot_paths(repo)` returns `on_disk(repo, SNAPSHOT)` plus every D/E
  file under `data/cache/`, skipping `.tmp`, `.lock` and `.rwlock` as `on_disk` does.
- `evidence_snapshot.take` uses it as its default list and as the whole set (CL-1203).
- `on_disk` is unchanged.

**Pre-registration (section 3), scored.** Plants (a) "a whole take captures a cache
ledger" and (b) "a take skipping it is not whole" were RED on e4822f50 and pass after
the build. Twins (c) "`on_disk(SNAPSHOT)` unchanged" and (d) "a U-class cache file is
never captured" passed before and after. All four hold: **PASS**. The CL-1203 plants
pass alongside them: 11/11 together.

**Measured on the live tree (read-only, 2026-12-11):** `on_disk(SNAPSHOT)` lists 227
paths in 0.1 s. `snapshot_paths` lists 4,265 paths in 0.3 s. The difference is exactly
the 4,038 cache E files of section 1.2. The first whole take after the release adopts
this writes about 4,038 new blobs. Section 3, item 2 bounds them at about 200 MB loose
until gc, then 0.118 of current size packed.

**Proof.** Focused set, `tools/suite_time.py focused --paths <3> --scanners --run`: 1,242 collected, 1,242 passed. Live lane: 4 collected, 4 passed. Raw output in `research/cl1423/focused_raw.txt`.

**Agreement:** all three legs agree that the cache's vintage ledgers are evidence whose
history must be kept as bytes. The code's class table says so (E). The research says it
(A: history kept means bytes kept). The measurement says the cost is small: 0.118
packed over 9 weeks, and 0.3 s to walk.
**They DISAGREE in two places.** The walker's prune (5e303035) and the backup's
"refetchable" (`backup.py` line 138) both treat the whole of `data/cache/` as
re-fetchable vendor cache. That was true of the series CSVs the CL-167 census had in
mind and false of the ledgers beside them. The walk is corrected here. The backup is
CL-1429 (F104), not built here.

## 5. Step 4 pre-registration, second (gate scripts/mc_cl1423_cache_walk.py)

**This is a second pre-registration, said plainly.** The first (45646c55, its text
committed in e4822f50, before any code) named four plants and no gate script. The
results under section 4 scored them PASS at 7ae0ee21. `tools/ask_readiness.py` then read
the note NOT READY on G1 alone: *"the pre-registration (45646c55) names no gate script"*.
amos-assistant chose this route on 2026-12-11. A gate is written after this
pre-registration, committed alone, run, and scored in a new results section.

**The criteria are NOT changed.** They are the four fixed at 45646c55, restated word for
word. The gate tests the BUILT mechanism (7ae0ee21) end to end on throwaway repositories,
so nothing here is tuned to what section 4 saw. The gate adds a planted control and
seeded worlds the unit plants do not have.

**The gate:** `scripts/mc_cl1423_cache_walk.py`. Each world is a throwaway repository with
1 to 6 D/E stores outside the cache, 1 to 30 vintage ledgers under
`data/cache/vintages/`, 0 to 2 Binance OHLCV logs, and 1 to 5 U-class cache files
(`.csv`), all drawn by the seed. Fixed seeds 1423 and 7, plus one fresh seed (the run day
as YYYYMMDD). 200 worlds per seed.

**The four criteria, as fixed at 45646c55:**
- (a) a whole take captures a D/E file under `data/cache/`;
- (b) a take that names every `on_disk` store but not the cache store is NOT whole;
- (c) `on_disk(SNAPSHOT)` is unchanged, so the monitor and the ignore block do not grow;
- (d) a `cache` U-class file is never captured.

**Pass means all four hold in every world of every seed** (the healthy arm, GREEN).

**The planted control (RED):** `--plant-prune-cache` makes the snapshot's list
`on_disk(SNAPSHOT)` alone, the mechanism as it stood before 7ae0ee21. It MUST fail (a) or
(b) in every world that holds a cache ledger. A plant that does not alarm makes the gate
INCONCLUSIVE, never PASS.

**The record:** `artifacts/mc_cl1423_cache_walk/run_<run day>.json`, written through
`gate_report.write_record`.

## 6. Step 4 results against the pre-registration at 9382a2b8 (gate scripts/mc_cl1423_cache_walk.py, committed alone at 976394e1)

**Run:** `py -3.14 -I scripts/mc_cl1423_cache_walk.py --worlds 200 --fresh 20261211`.
Record: `artifacts/mc_cl1423_cache_walk/run_20261211.json`. Log:
`research/cl1423/gate_run_20261211.txt`.

| Arm | Seed | Worlds | (a) fails | (b) fails | (c) fails | (d) fails | Alarmed on (a) or (b) |
|---|---|---|---|---|---|---|---|
| healthy | 1423 | 200 | 0 | 0 | 0 | 0 | 0 |
| healthy | 7 | 200 | 0 | 0 | 0 | 0 | 0 |
| healthy | 20261211 | 200 | 0 | 0 | 0 | 0 | 0 |
| plant `--plant-prune-cache` | 1423 | 200 | 200 | 200 | 0 | 0 | 200 |
| plant | 7 | 200 | 200 | 200 | 0 | 0 | 200 |
| plant | 20261211 | 200 | 200 | 200 | 0 | 0 | 200 |

**Scored against the pre-registration:** all four criteria hold in every one of the 600
healthy worlds (GREEN), and the planted control alarmed in all 600 of its worlds (RED).
**Outcome: PASS.** The plant does not touch (c) or (d), as expected: it changes only the
snapshot's list.

**One run before this one crashed with no verdict, said.** The first run of the
unchanged gate stopped in the healthy arm on a scratch `git init`: *"error: could not lock
config file C:/... fatal: could not set 'core.repositoryformatversion' to '0'"*.
`git_env.run_scratch` read it as not transient and raised `ScratchGitError`. No record was
written. That log is kept at `research/cl1423/gate_run_20261211_crash1.txt`. The gate was
re-run unchanged (blob as committed at 976394e1), and the result above is the
re-run's. A harness crash is not a result, so no result was discarded. The "could not lock
config file" text is not in `git_env.TRANSIENT_MARKS`, which is CL-550's, and it is
reported to amos-assistant for routing.

**CL-1428 seen live:** the snapshot's new object-write retry fired 48 times in the
re-run (16 in the crashed run). Every retried write landed.

## Appendix A: the measurement script, verbatim (run as `py -3.14 pack_measure.py <scratch dir> 300 8`)

```python
"""CL-1423 step 2 measurement: pack cost of weekly whole-file blobs of append-only vintage ledgers.
Copies N files from the live tree (read-only), builds W weekly versions per file by truncating the
newest rows (each week = the rows observed in that week by observed_at), commits each week into a
scratch repo, and reports raw bytes, loose bytes, and packed bytes after gc --aggressive=no."""
import os, sys, json, subprocess, shutil, random
LIVE = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/cache/vintages"
out, n, weeks = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
random.seed(1423)
files = sorted(f for f in os.listdir(LIVE) if f.endswith(".jsonl"))
pick = random.sample(files, min(n, len(files)))
if os.path.exists(out): shutil.rmtree(out)
os.makedirs(out); import time
RETRIES = [0]
def g(*a):
    for i in range(6):
        r = subprocess.run(["git", "-C", out, *a], capture_output=True)
        if r.returncode == 0: return r
        RETRIES[0] += 1; time.sleep(0.5 * 2 ** i)
    raise RuntimeError(r.stderr.decode(errors="replace"))
g("init", "-q"); g("config", "user.email", "t@t"); g("config", "user.name", "t"); g("config", "gc.auto", "0"); g("config", "core.autocrlf", "false")
data = {f: open(os.path.join(LIVE, f), "rb").read().splitlines(keepends=True) for f in pick}
raw = 0
for w in range(weeks, -1, -1):          # week `weeks` ago ... now
    for f, rows in data.items():
        keep = rows[:max(1, len(rows) - 2 * w)]   # ~2 rows a week (210 rows over ~8 weeks of daily fetches is more; conservative-low growth)
        b = b"".join(keep); raw += len(b)
        open(os.path.join(out, f), "wb").write(b)
    g("add", "-A"); g("commit", "-qm", f"week -{w}")
def du(p):
    return sum(os.path.getsize(os.path.join(d, x)) for d, _, fs in os.walk(p) for x in fs)
loose = du(os.path.join(out, ".git", "objects"))
g("gc", "-q")
packed = du(os.path.join(out, ".git", "objects"))
cur = sum(len(b"".join(r)) for r in data.values())
print(json.dumps({"files": len(pick), "weeks": weeks + 1, "current_bytes": cur, "raw_all_versions": raw,
                  "loose_objects_bytes": loose, "packed_bytes": packed,
                  "packed_over_current": round(packed / cur, 3), "loose_over_current": round(loose / cur, 3), "git_retries": RETRIES[0]}))
```
