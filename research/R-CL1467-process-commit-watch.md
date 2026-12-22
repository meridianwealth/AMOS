# R-CL1467 — the machine's process count and commit charge, watched (F182-LIVE-DISK-UNWATCHED, CL-1467)

Session A12, worktree wt-A12, 2026-12-22. Hand: F182-LIVE-DISK-UNWATCHED, dispatched from batch
B-2026-12-21 (Hussain, 2026-12-21: "okay approved"). The watch's numbers are new numbers in an
ALERTING path (none in a trading decision path), the same kind as R-CL717-1, so the reading is
self-resolved as **R-CL1467-1, PROVISIONAL**, through the four steps, and routed to amos-assistant.

**Four-step: step 1 of 4**

Research on record read first (per the hand): `research/R-F182-live-disk-watch.md` (A5,
2026-11-13) and `research/R-CL742-disk-watch-four-step.md` (A5, 2026-11-17). R-CL742-1 (adopt
`disk_watch.REFINED`) is still UNAPPLIED on the record (ledger addendum 1773's census and the
2026-11-17 addendum, "R-CL742-1 and R-CL742-2 wait on Hussain"): nothing here re-opens or leans
on it.

## Route (R4, with file and quote)

The claim: **nothing in the estate counts processes or reads commit charge against the commit
limit.** Vault `05-build/open-items.md` row CL-1467: *"Process count, per-image counts and commit
charge against the limit are read by nothing."*

1. Our own cached data: `research/data/R-CL1467/event2004_series.tsv` (this note, extracted
   read-only from the System log, 788 Resource-Exhaustion-Detector events 2026-12-14 22:41:59Z to
   2026-12-17 15:53:15Z). Every row reads SystemCommitCharge at 99.951 % or more of
   SystemCommitLimit. That is the only process-count series on the machine.
2. The owner's docstring: `adaptive_apex/health/disk_watch.py` — *"THE LIVE DISK'S FREE SPACE,
   WATCHED"*; it reads `shutil.disk_usage` per volume and nothing else.
3. Provenance and scope: `alerts/rules.py` `disk_space` — *"a volume the estate writes to ... is
   filling"*; its scope is disks only.
4. Who consumes: `scripts/loop_alerts.py` line 191, *"F182 / CL-717: sample the live disk's free
   space"*; no other machine-resource sample is taken before `rules.evaluate`.
5. The stores: `data/health/` holds `disk_free.jsonl` and no process or commit record; the only
   process-touching store, `data/daemon/ghost_kills.jsonl`, records kills, never a count.
6. The ledger: CL-717 (addendum 1280's family) built the disk watch; no addendum records a
   process or commit watch.
7. Inventory: `tools/capability_inventory.py --check` for "process count", "commit charge",
   "commit limit", "process leak", "resource exhaustion": no module. "psutil" matches only
   `runtime/process_identity.py` (*"Which file is a python process RUNNING"*), which enumerates
   processes to identify them, never to count them. A grep for `process_iter`,
   `GetPerformanceInfo`, `CommitLimit` over `adaptive_apex/ scripts/ tools/` finds only that file.

Step 7 answers: the defect claim SURVIVES. Absence searched positively (inventory, grep, the
stores listed).

## 1. Step 1 — the options broken alone, measured on our stores

### What the stores show (measured on this machine, 2026-12-22)

- **The leak's own series is post-exhaustion only.** Boot 2026-12-10 23:32:38Z (event 6005); the
  first event 2004 is 95.16 h later at 5,447 processes. Before that hour nothing recorded the
  count, so the leak's SHAPE before exhaustion is unmeasured; its average is at least
  (5,447 − 558) / 95.16 = 51 /h, taking today's 558 as the boot-day level (an assumption; A6's
  ~470 is the same assumption from 2026-12-18's 477).
- **After exhaustion the rate is not steady** (derived from data, the TSV): 266 /h for the first
  5.75 h (5,447 → 6,978), 79 /h to 12-15 13:19, 8.4 /h for the next 27 h, 94 /h on 12-16
  16:18–22:18, 15 /h after. A6's "one steady leak of about 4 processes per 5 minutes" is an
  average over a series whose segments differ by 30×; a watch must not assume a straight line.
- **One reading is impossible**: Processes = 1 at 2026-12-15 05:24:43Z, between 6,978 and 7,239
  five seconds apart. A watch that fits a line or an envelope through raw samples would read that
  one row as a recovery.
- **Commit per leaked process**: (549.01 − 112.56) GB / (5,447 − 558) = 89 MB (derived from data,
  assuming today's 112.56 GB commit is the boot-day level). Healthy now: 558 processes,
  commit 112.56 GB of a 549.09 GB limit (20.5 %), commit PEAK since the 12-17 boot 173.73 GB
  (31.6 %) — so healthy commit has swung at least 61 GB within five days.
- **The API is cheap**: `GetPerformanceInfo` (psapi) returns CommitTotal, CommitLimit,
  CommitPeak, ProcessCount, HandleCount and ThreadCount in one call (100 calls 0.012 s, measured);
  a per-image count through `psutil.process_iter(['name'])` took 0.051 s for 558 processes.
  Today's top images: python.exe 109, svchost.exe 96, conhost.exe 56, bash.exe 35, py.exe 27,
  claude.exe 22.
- **A healthy busy-state record is being taken now** (`research/data/R-CL1467/healthy_samples_2026-12-22.jsonl`,
  every 5 min while 15 builder sessions run); the simulation's healthy worlds are a priori until
  that record is long enough, and say so.

### The options

- **O1 — a commit floor** (P1 at 95 %, P0 at 97 % of the limit; Windows' own RADAR fires only at
  exhaustion).
- **O2 — the commit trend** (the disk watch's form on commit HEADROOM = limit − commit: a fitted
  fall over 24 h, P1 when full within 7 days under a 40 % headroom gate, P0 within 24 h under 20 %).
- **O3 — the process count's sustained rise** (a robust slope in each third of a trailing window,
  each above a floor, and a total rise above a floor relative to the machine's own level).
- **O4 — per-image ratio** (page when one image's count exceeds k × its own baseline).
- **O5 — read RADAR's event 2004** from the System log (an unelevated read works: this note's TSV).

### Each option broken alone (on the measured leak; a straight line from 558 at boot is the
### kindest shape, and the real one was not straighter)

- **O1 breaks on lead.** At 89 MB a process, commit reaches 95 % of 549 GB (521.6 GB) about 89 h
  after boot and exhaustion at 95 h: a 6 h page, at 97 % under 4 h, and it names no image. The
  12-14 crossing would have fallen near 16:40Z, a few hours before the first event at 22:41.
- **O2 breaks on a commit-light leak and on held commit.** Commit headroom crosses the 40 % gate at
  329 GB (about 47 h) and the 20 % gate at 439 GB (about 71 h): 48 h and 24 h of lead on THIS
  leak. A leak of small images (conhost.exe commits a few MB) moves commit by a hundredth of that
  and exhausts something else first (desktop heap, handles) with O2 silent. And the healthy
  commit swing measured above (61 GB) is the CL-742 B3 shape: a job that holds commit for a day
  reads as a fall on a straight fit.
- **O3 breaks on a slow leak and on a steady healthy ramp.** A leak of 5 /h rises 60 in 12 h, under
  any floor that ignores a builder wave; and a wave that launches sessions steadily for 12 h
  (unmeasured: no record of a wave's process count exists) rises in every third. Its strength:
  at the measured average (51 /h) it rises 600 in 12 h, which is 1.1× the whole healthy level.
- **O4 breaks on a new image and on churny images.** An image with no baseline has no ratio;
  bash.exe and py.exe come and go with sessions by tens. It does what nothing else does: NAME the
  leaking image, which is the fact the record now lacks (2004 names only the top commit holders,
  and on 12-14 those were asus_framework.exe, NortonSvc.exe and explorer.exe — not the leak).
- **O5 breaks on lead: zero.** The first event 2004 came with commit already at 99.986 %; it is
  a corroboration of exhaustion, never a warning of it.

No option alone both pages on the first day of the measured leak AND covers a commit-light leak
AND names the image. Step 2 asks the sources at each break.
