# R-CL1467 — the machine's process count and commit charge, watched (F182-LIVE-DISK-UNWATCHED, CL-1467)

Session A12, worktree wt-A12, 2026-12-22. Hand: F182-LIVE-DISK-UNWATCHED, dispatched from batch
B-2026-12-21 (Hussain, 2026-12-21: "okay approved"). The watch's numbers are new numbers in an
ALERTING path (none in a trading decision path), the same kind as R-CL717-1, so the reading is
self-resolved as **R-CL1467-1, PROVISIONAL**, through the four steps, and routed to amos-assistant.

**Four-step: step 4 of 4**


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

## 2. Step 2 — research at each break, graded

Sources fetched from full text by a research leg (this session, 2026-12-22) and read here. Grades
by addendum 411's scale; B names what the publisher sells.

| Grade | Source | Depth | Quote (verbatim) | Bears on |
|---|---|---|---|---|
| B (Microsoft sells Windows and Premier support; the page advertises its workshop) | S1, PerfGuide "Out of System Committed Memory", https://learn.microsoft.com/en-us/archive/technet-wiki/2248.perfguide-out-of-system-committed-memory | full text | "If the "\Memory\ Committed Bytes In use" performance counter is over 75%, then the system is close to running out of memory" | O1; no measurement, duration or rate behind 75 % |
| B | S2 (the seller named: Microsoft's spec of its own API; Microsoft sells Windows), PERFORMANCE_INFORMATION, https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-performance_information | full text | "If the paging file can be extended, this is a soft limit." | O2; the limit moves |
| B (Microsoft / Sysinternals) | S3, Russinovich, "Pushing the Limits of Windows: Virtual Memory", https://learn.microsoft.com/en-us/archive/blogs/markrussinovich/pushing-the-limits-of-windows-virtual-memory | full text | "When the commit limit is reached, virtual allocations that commit memory fail" | O1/O2; gives no percentage |
| B (Microsoft / Sysinternals) | S4, Russinovich, "Pushing the Limits of Windows: Processes and Threads", https://learn.microsoft.com/nl-nl/archive/blogs/markrussinovich/pushing-the-limits-of-windows-processes-and-threads | full text | "most resources in Windows have no fixed upper bound" | O3/O4; about 1.2 MB of commit a trivial process |
| B (Microsoft) | S5, Resource Exhaustion Detection and Resolution, https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-r2-and-2008/cc774731(v=ws.10) | full text | "This is a normal condition. No further action is required." | O5; RADAR fires at exhaustion (this note's own TSV: the first event came at 99.986 % of the limit) |
| B (Microsoft) | S6, Desktop heap limitation, https://learn.microsoft.com/en-us/troubleshoot/windows-server/performance/desktop-heap-limitation-out-of-memory | full text | "SharedSection=1024, 20480,768" | the commit-light scenario; gives no process count |
| C (open-source default with no rationale; sells nothing) | S7, node_exporter node-mixin config, https://raw.githubusercontent.com/prometheus/node_exporter/master/docs/node-mixin/config.libsonnet | full text | "memoryHighUtilizationThreshold: 90" | physical memory only |
| C (no seller; a doc example) | S8, windows_exporter memory collector, https://raw.githubusercontent.com/prometheus-community/windows_exporter/master/docs/collector.memory.md | full text, read raw 2026-12-22, sha256 cd2492f6a7b6 | "windows_memory_commit_limit_bytes" | exposes commit; has no commit alert |
| C (Zabbix sells support and subscriptions) | S9, Zabbix Windows agent template, https://raw.githubusercontent.com/zabbix/zabbix/master/templates/os/windows_agent/README.md | full text, read raw 2026-12-22, sha256 28a17e58dc63 (value `90` in the macro table) | "{$MEMORY.UTIL.MAX}" (value 90) | physical memory only |
| C (Datadog sells SaaS monitoring) | S10, Windows memory metrics in Datadog, https://docs.datadoghq.com/metrics/guide/windows-memory-metrics-in-datadog/ | NOT USED: the raw page (sha256 26d10de38b77) does not hold the quote's text, which renders client-side | "Commit Limit" | no threshold |
| A (peer-reviewed; abstract only) | S11, Killick, Fearnhead & Eckley 2012, PELT, https://arxiv.org/abs/1101.1438 | ABSTRACT ONLY, NOT USED | "computational cost which, under mild conditions, is linear in the number of observations" | not used for any figure |
| C (secondary; primaries Theil 1950, Sen 1968 not fetched) | S12, Theil–Sen estimator, https://en.wikipedia.org/wiki/Theil%E2%80%93Sen_estimator | NOT USED: secondary; Sen 1968 asked for through amos-assistant | "arbitrary corruption of up to 29.3%" | the median slope; the decision rests on our own outlier row |
| B (Google sells cloud) | S13, the other way: SRE book, Monitoring Distributed Systems, https://sre.google/sre-book/monitoring-distributed-systems/ | full text, read raw 2026-12-22, sha256 3117d94aca6d (the page renders the apostrophe as U+2019) | "it's better to spend much more effort on catching symptoms than causes" | the case against cause alerts |

*(Dated note, 2026-12-22, same session: this table was re-laid in place after the trial-2 results,
grade first and each source's URL in its row, because the commit route's R-24 reader and
`tools/ask_readiness.py` R1 read that form. No source, grade or quote was added, removed or
changed in meaning; the first layout is in this note's history at db6f8d7d.)*

### At each break

- **O1 (lead).** The only commit percentage any source gives is S1's 75 %, unmeasured (B). RADAR
  (S5) fires at about 99.99 % and calls it "normal": the vendor itself treats the floor as no
  warning. Every vendor default found (S7–S9, 90 % over 5–15 min) is PHYSICAL memory, not commit;
  nothing graded A or B supports a commit floor near 95 %. A floor stays only as the last line,
  and at S1's level it would page healthy days (healthy peak measured 31.6 %, far under; so 75 %
  is safe on our data — derived from data, one 5-day span).
- **O2 (soft limit, commit-light leak).** S2 and S3: the limit is SOFT and grows with the page
  file. On this machine it read 549.09 GB on 12-14 and today, and 511.4 GB on 12-18 (A6, the
  row): it MOVED. A slope projected against the limit read at each sample is the form S13
  accepts ("will fill ... in 4 hours") and our disk watch already uses. S4 shows the
  commit-light case is real: 1.2 MB a process reaches thousands of processes long before commit
  moves, so O2 alone is blind to it — the process count must carry that case.
- **O3 / O4 (no fixed cap; robust slope).** S4: there is no process limit to project to, so a
  process rule is necessarily a TREND rule with a priori numbers, said wherever they appear. S12
  (C, secondary; the primary unread) and the impossible Processes = 1 row in our own series argue
  for a median-based slope over a least-squares one; the decision rests on our own row, not on S12.
  S11 (abstract only) is NOT USED for any figure.
- **The leak's resource.** Derived from data, not a source: 549 GB over ~4,900 leaked processes
  is ~89 MB each, about 75 × S4's trivial child. Commit, not a process cap or desktop heap (S6
  gives no count), was what ran out on 12-14; S6 stays a scenario the simulation draws (a
  commit-light leak), because its count is unsourced.
- **The other way (S13).** Symptom-first alerting is the SRE position; the book's own exception is
  saturation that is imminent. On one workstation with no SLO and one responder, the symptom
  (loops failing to spawn) arrived as two and a half dark days nobody was told of. A cause alert
  is kept, under S13's own condition: it must be ACTIONABLE, so the page names the images whose
  count grew (O4's naming), which is the one fact a person can act on.

## 3. Step 3 — the recommendation, refined from steps 1 and 2

### Recommend R: O2 and O3 together, each on a median-based slope that must persist, with O4 as the NAMING (never the trigger) and O1 as the last line. PROVISIONAL (R-CL1467-1)

A new module `adaptive_apex/health/resource_watch.py`, sampled by the alerts loop beside
`disk_watch.observe`, read by a new rule `alerts/rules.py` `machine_resources` and one digest line.
Why each part, from the breaks:

- **Sample** (every 15 min, the disk watch's cadence): one `GetPerformanceInfo` call (commit,
  the commit limit READ AT EACH SAMPLE because S2/S3 say it moves, processes, threads, handles)
  and one per-image count (top 25 images). A failed read writes an error row (the disk watch's
  rule: an absent reading is on the record). Non-Windows: no sample, a diagnostic.
- **Slope**: Theil–Sen (the median of pairwise slopes) in each of 3 equal parts of a trailing 12 h
  window, because our own series carries an impossible Processes = 1 row (step 1) and a
  least-squares line or an envelope reads it as a recovery. The PERSISTENCE (each part rising) is
  CL-742's B3 fix, carried over because healthy commit swings of 61 GB were measured (step 1).
- **Commit (C)**: P1 when the sustained rise reaches the limit within 7 days, or commit ≥ 75 % of
  the limit (S1, Microsoft's only figure, B); P0 within 24 h, or ≥ 90 % (a priori: S7–S9's 90 is
  physical-memory, C, used only as a round second line; S5 shows the vendor's own detector waits
  for 99.99 %). The P1/P0 horizons are the disk watch's (7 days, 24 h; same reasons: one
  responder by Telegram). No percent gate: persistence carries what the gate was for (CL-742 B1
  showed a gate costs lead on a fast leak).
- **Processes (P)**: P1 when the count rose in each third faster than 10 /h AND the window rose by
  at least max(150, 25 % of the BASELINE), the baseline being the 10th percentile of the last
  7 days' counts (until 7 days exist, of what exists). P0 when the count is ≥ 3 × the baseline and
  still rising. All a priori: no source gives a process threshold (S4: no fixed cap). The
  process rule carries the commit-light leak O2 is blind to (S4's 1.2 MB children).
- **Naming (O4)**: every page and the digest name the images whose count grew most over the
  window (median of the first third against the last). It never triggers (O4 broke on churny and
  new images); it makes the page actionable, S13's condition for a cause alert.
- **Declined: O5** (reading RADAR's 2004): lead zero (S5), and it would add a log-reader
  subprocess to the alerts loop's cycle for a corroboration the commit floor already gives.

### Predictions, recorded before the pre-registration (hypotheses, not measurements)

- On the measured leak's average (51 /h from ~558, 89 MB each), R pages P1 within about 12–15 h of
  the start (process rule) and P0 a day or more before exhaustion (commit full-in). O1 alone pages
  ~6 h before exhaustion; O2 alone (disk form) ~47 h after the start.
- A commit-light leak (2 MB a process) is paged by P and missed by O2 alone.
- Healthy worlds page rarely; the likeliest false page is a steady session ramp over 12 h.

### Break-test of the recommendation (the seven items)

- **Reused holdout**: the only real leak series is post-exhaustion and is used for SHAPE (bursty,
  outlier) only; the gate's worlds are drawn, with fixed seeds and one fresh seed, none tuned on.
- **Hindsight labels**: the leak start and exhaustion are planted, so lead is measured against
  known truth, not inferred.
- **Small N per cell**: each world class is drawn ≥ 40 times on each seed set.
- **Uncounted trials**: this is trial 1 of R-CL1467; any re-run is counted in the results.
- **Cost differences**: the watch adds one API call and one process enumeration (0.05 s measured)
  every 15 min to the alerts loop; no money or trading path.
- **A settled ruling it re-opens**: none. R-CL742-1 (disk REFINED) stays as it is: this module
  takes no constant from `disk_watch` and changes none.
- **An existing module it duplicates**: `disk_watch` is the sibling, not the same thing (bytes per
  volume, an upper envelope); `runtime/process_identity` identifies processes and counts none.
  The 15-min cadence, the record-a-failed-read rule and the horizons are carried by reference.

## 4. Step 4 — pre-registration, trial 1 (committed BEFORE the gate `scripts/mc_cl1467_resource_watch.py` exists, and before any of the module's code)

**The gate.** `scripts/mc_cl1467_resource_watch.py` draws 7-day worlds sampled every 15 min in the
row shape `resource_watch.observe` writes, and runs the SHIPPED `resource_watch.assess` every hour
(the same path `alerts/rules.py` `machine_resources` reads). A world "pages" at the first hour
`assess` gives P1 or P0. Seeds 1..40 (fixed) and 20261222 + 0..39 (fresh), each world class 40
worlds per seed set. All world parameters are CHOSEN A PRIORI except where the step-1 figures are
named (89 MB a process, 549/511 GB limits, the Processes = 1 outlier, the bursty post-exhaustion shape).

**World classes.**
- **H, healthy**: baseline U(450, 650) processes, ±3 % noise; session waves Poisson 2/day, each
  U(100, 400) processes ramped in U(0.5, 3) h, held U(2, 10) h, removed within 1 h; commit
  U(80, 140) GB plus jobs Poisson 1/day holding U(20, 60) GB for U(1, 24) h, ramped in U(0.5, 6) h;
  an outlier row (processes = 1) with probability 0.002 per sample; the limit 549 GB, stepping to
  511 GB on day 4 in half the worlds.
- **HR, healthy ramp**: H plus one session ramp of U(150, 300) processes over 8 h, then held.
- **L, the measured kind**: H plus a leak of one image starting U(day 1, day 3), U(35, 55) /h,
  shape a third each steady / accelerating (×3 over its life) / bursty (4 h at 3×, 4 h at 0.2×),
  89 MB of commit a process; exhaustion when commit reaches the limit.
- **LL, commit-light**: as L at U(10, 50) /h and 2 MB a process; exhaustion at 9,000 processes
  (a priori stand-in for desktop heap or handles; S6 gives no count).
- **LF, fast**: as L at U(100, 300) /h.

**Bars (R passes only if ALL hold on BOTH seed sets).**
- **B1** H: worlds with any page ≤ 2 of 40.
- **B2** HR: worlds with any page ≤ 4 of 40.
- **B3** L: first page ≤ 24 h after the leak starts in ≥ 38 of 40, AND a page ≥ 24 h before
  exhaustion in ≥ 38 of 40.
- **B4** LL: a page before exhaustion in ≥ 38 of 40, AND first page ≤ 24 h after the start in ≥ 36 of 40.
- **B5** LF: a page before exhaustion in 40 of 40, AND P0 before exhaustion in ≥ 36 of 40.
- **B6** in every leak class, the leaking image is FIRST among the page's named images in ≥ 90 %
  of the paged worlds.

**Plants (each must be RED: fail at least one bar on the fixed seeds).**
- **P-a** persistence off (the rise need show in one part, not three): predicted RED on B1/B2.
- **P-b** commit rules only (no process rule): predicted RED on B4.
- **P-c** floors only (75 % / 90 % commit, no slope): predicted RED on B3.

**Decision rule.** ADOPT R as built if B1–B6 pass on both seed sets and P-a, P-b, P-c are each
RED. If any bar fails, R is NOT adopted as is; a refinement is trial 2, pre-registered again,
counted, and the near-miss is not re-read under a loosened bar. The options O1, O2 (disk form)
and O3 alone are reported beside R for the record, not barred.

## 5. Step 4 — results, trial 1, against the pre-registration at 24950789

Gate `scripts/mc_cl1467_resource_watch.py` (658581a1, committed alone after the pre-registration and
after the module under test at cdcbb5ab), run once, record
`artifacts/mc_cl1467_resource_watch/run1.json`. Disclosed: before the gate was committed one world
per class on seed 999 (in neither seed set) was run for crashes only; it showed a healthy world
paging P1 on commit, and nothing was changed after it.

| run | B1 H | B2 HR | B3 L (≤24 h, lead ≥24 h) | B4 LL | B5 LF (paged, P0) | B6 named | |
|---|---|---|---|---|---|---|---|
| R fixed | 40 ✗ | 38 ✗ | 26, 26 ✗ | 22, 22 ✗ | 17, 40 ✗ | 60/65 | RED |
| R fresh | 34 ✗ | 40 ✗ | 23, 23 ✗ | 19, 19 ✗ | 19, 38 ✗ | 61/61 | RED |
| P-a | 40 | 40 | 5, 5 | 2, 2 | 1, 40 | 0/8 | RED (as predicted) |
| P-b | 40 | 33 | 30, 30 | 19, 7 | 21, 40 | 67/70 | RED (as predicted) |
| P-c | 0 | 0 | 0, 24 | 0, 0 | 40, 39 | 80/80 | RED (as predicted) |
| O2 (disk form) | 0 | 0 | 0, 32 | 0, 0 | 36, 28 | 0/77 | RED |
| O3 alone | 24 | 27 | 33, 33 | 32, 31 | 29, 38 | 87/94 | RED |

**Verdict, by the decision rule as written: NOT ADOPTED.** R fails B1–B5 on both sets. The leak
classes fail because a false page lands BEFORE the leak starts (counted as a failure, as the gate
says). Diagnosis on seeds 1..20 (first page of each healthy world): 16 of 20 were the commit
TREND ("commit reaches the limit in 3–7 days"), from overlapping held jobs rising in every third
of 12 h; 4 were the process rule on overlapping session waves (one 1,955 processes, 3.6 × its
baseline). **The finding (R3): a slope of the total count or of commit cannot tell a 12 h run of
session waves or held jobs from a leak's first day.** The floors (P-c) never false-page but give
no first-day page; the disk form (O2) never false-pages and never pages a light leak.

Trials counted: 1 (this). The fixed seeds 1..40 are from here on DEVELOPMENT seeds: every design
look after this result used them, so no later verdict is judged on them.

## 6. Step 3 — the recommendation refined after trial 1: R2. PROVISIONAL (R-CL1467-1)

What trial 1 broke, and the refinement at each break (designed on the DEVELOPMENT seeds 1..40
only, disclosed as such; every look is counted under trial 2's design, none is a verdict):

- **The commit trend pages alone on held jobs** (16 of 20 healthy first pages). R2: the commit
  trend pages ONLY beside a process leak (then P0 within 24 h, P1 within 7 days). Alone, commit is
  watched by its floors (75 % P1, S1; 90 % P0). The cost, stated: a leak of FEW heavy processes
  (one process leaking memory) is paged at 75 % of the limit, not by trend; its time to fill is
  the share of the limit still free, which on today's machine is about 3/4 of 549 GB.
- **The total-count slope pages on session waves.** R2 reads WHICH images grew: a session wave
  grows a mix (claude, bash, conhost, python, node together), a leak grows one image. A LEAK in R2
  is: the top `CONC_TOP` (2) grown images hold at least `CONC_MIN` (0.7) of the window's growth,
  AND one of them rises ON ITS OWN in every third of the 12 h window faster than 5 /h
  (Theil–Sen), by at least `IMG_MIN_RISE` (50). P0 when the total is ≥ 3 × the baseline beside
  such a leak. All CHOSEN A PRIORI on development seeds (no source gives any process threshold,
  S4). The image found IS the name on the page.
- **Development look, seeds 1..40** (not a verdict): concentration alone (with the total-count
  rule) gave H 0, HR 0 and L 40 within 24 h, but LL 30 of 40 within 24 h (slow light leaks
  under the total-count floor); a per-image rule alone false-paged 13 of 40 healthy worlds
  (chained waves on one image); BOTH together gave all six bars green and the plants P-a..P-c RED
  plus a new P-d (concentration off) RED on B1/B2/B5.

**The assumption R2 rests on, named:** that a healthy wave on this machine grows a MIX of images.
That is a model, not a measurement: the drawn waves are mixed by construction, so the simulation
cannot test it. It is tested on the machine's own record instead: the healthy sampler
(`research/data/R-CL1467/healthy_samples_2026-12-22.jsonl`) is read for the concentration of its
real rises in the results, and the shipped watch keeps every sample, so the assumption is checked
against each future day's record. What breaks it: a leak in an image that is also the wave's
largest member, and a wave of one image (a runaway `py.exe` fan-out from a single loop), which R2
WOULD page — and that is a page worth having.

Break-test, the seven items, for R2: reused holdout — the dev seeds are retired from judgment and
trial 2 is judged on unseen seeds; hindsight labels — none (planted truth); small N — 40 per class
per set; uncounted trials — this is trial 2, the dev looks named above; cost — unchanged (one more
pass over at most two images' counts); settled ruling — none re-opened; duplicate module — none.

## 7. Step 4 — pre-registration, trial 2 (committed BEFORE the gate `scripts/mc_cl1467_round2.py` exists and before R2's code is committed)

**The gate.** `scripts/mc_cl1467_round2.py` runs trial 1's gate (`scripts/mc_cl1467_resource_watch.py`,
blob as committed at 658581a1, unchanged: its worlds, its classes, its scoring and its bars B1–B6,
word for word) on the SHIPPED R2 `resource_watch.assess`, on UNSEEN seeds only: **41..80** and
**20261223 + 0..39**, 40 worlds per class per set. No world parameter changes.

**Plants (each must be RED on seeds 41..80):** P-a persistence off (parts = 1); P-b commit rules
only (use_processes = False, which lets the commit trend page alone, trial 1's form); P-c floors
only (use_slopes = False); **P-d** concentration off (use_concentration = False), predicted RED on
B1/B2.

**Decision rule.** ADOPT R2 if B1–B6 pass on BOTH unseen sets and P-a..P-d are each RED. Otherwise
R2 is NOT adopted as is, the near-miss is recorded and not re-read under a loosened bar, and a
trial 3 would be pre-registered again. The bars are trial 1's, unchanged.

**The measured leg (no bar; reported whichever way it reads).** The healthy sampler's record is
read through R2 `assess` hour by hour, and the concentration of each real rise of 50 or more
processes over the record is reported, so the mixed-wave assumption meets the machine's own
data.

## 8. Step 4 — results, trial 2, against the pre-registration at 92187a89

Gate `scripts/mc_cl1467_round2.py` (645b970c, committed alone after the pre-registration and after
R2's module at d35e81d5), run once, record `artifacts/mc_cl1467_resource_watch/round2_run1.json`.

| run | B1 H | B2 HR | B3 L | B4 LL (paged, ≤24 h) | B5 LF | B6 | |
|---|---|---|---|---|---|---|---|
| R2 seeds 41..80 | 0 | 0 | 40, 40 | 40, **35** ✗ (bar ≥ 36) | 40, 39 | 120/120 | RED |
| R2 seeds 20261223+ | 0 | 0 | 39, 40 | 40, 39 | 40, 38 | 120/120 | GREEN |
| P-a | 0 | 0 | 0, 17 | 0, 0 | 40, 36 | 0/80 | RED (as predicted) |
| P-b | 31 | 36 | 28, 30 | 21, 9 | 21, 39 | 68/72 | RED (as predicted) |
| P-c | 0 | 0 | 0, 17 | 0, 0 | 40, 36 | 80/80 | RED (as predicted) |
| P-d | 7 | 20 | 39, 39 | 37, 37 | 38, 39 | 114/114 | RED (as predicted) |

**Verdict, by the decision rule as written: NOT ADOPTED.** R2 misses B4's first-day count for slow
commit-light leaks by one world on seeds 41..80 (35 of 40 against 36); every other bar on both
unseen sets is green, no healthy world paged, and every leak was paged before exhaustion with its
image named first. The near-miss is recorded and NOT re-read under a loosened bar.

**The measured leg reads AGAINST R2's named assumption.** The healthy sampler held 5 rows over
0.33 h at the run (it is still recording). Its two real rises of 50 or more were CONCENTRATED, not
mixed: python.exe +38..39 with msedge.exe +17, top-two share 0.757 and 0.965. A real healthy rise
on this machine is dominated by python.exe (the loops, the suites, the gates), so the concentration
test that P-d shows load-bearing in the simulation would not hold the real waves back; only the
12 h persistence would. Two rises over 20 minutes decide nothing, but they are the only real
data, and they point the wrong way.

**Agreement:** the simulation and the measured leg DISAGREE on the one point R2 rests on — the
simulation's waves are mixed by construction, the machine's first measured rises are not — and
that disagreement is the finding. Both legs agree on the floors: commit at 75 % / 90 % never paged
a healthy world in either trial (P-c: B1 0, B2 0 on every seed set) and paged every fast leak
before exhaustion, but gives no first-day page.

**Simulation leg:** scripts/mc_cl1467_round2.py (record artifacts/mc_cl1467_resource_watch/round2_run1.json; verdict NOT ADOPTED); trial 1 scripts/mc_cl1467_resource_watch.py (run1.json; NOT ADOPTED)

Trials counted: 2. The finding under R3: neither a slope of the total nor a concentration test
separates, on this machine's own data, a leak's first day from a python-heavy work wave; the
missing input is a real record of healthy days, which nothing kept until this module.

*(Dated note, 2026-12-22, session A12, under Hussain's standing rule of addendum 1833 (a0c0dc31), relayed by amos-assistant: a source counts only on its FULL text.)* The re-fetch record (`R-CL1467-process-commit-watch.refetch.json`, fcb79675) read five rows SUMMARY-ONLY: S8 windows_exporter, S9 Zabbix, S10 Datadog, S12 Theil–Sen (Wikipedia), S13 the SRE book. **They are NOT USED from here on**, and they were listed to amos-assistant for Hussain with their URLs. S11 (PELT) was already NOT USED, as abstract-only. What changes:
- `COMMIT_P0_PCT` 90 is CHOSEN A PRIORI alone. The vendor 90s (S7 is still VERIFIED; S8 and S9 are not) are no longer cited beside it.
- The median slope rests only on this note's own impossible Processes = 1 row.
- Step 2's "the other way" source (S13) is NOT USED, so the note no longer holds a full-text source that argues the other way. That requirement is OPEN until the SRE book's full text is read.

*(Dated note, 2026-12-22, session A12: the healthy sampler finished.)* `research/data/R-CL1467/healthy_samples_2026-12-22.jsonl` holds 48 rows over 3.92 h, measured while about 15 builder sessions ran:
- Processes ranged 519 to 709.
- Commit ranged 88.5 to 146.4 GB, a 58 GB swing within four hours.
- Ten real rises of 50 or more processes appeared. Their top-two share was 0.57, 0.59, 0.70, 0.71, 0.76, 0.80, 0.87, 0.91, 0.96 and 0.96, so **8 of 10 meet R2's `CONC_MIN` 0.7**.

On this machine's own data the concentration test does not separate a work burst from a leak. Only the 12 h persistence would, and four hours of record cannot test that. This supports section 8's finding. It does not move either verdict: both trials stand NOT ADOPTED.

*(Dated note, 2026-12-22, same session, under addendum 1833. This supersedes the NOT USED list two notes above for S8, S9 and S13.)* S8, S9 and S13 were read in FULL from the raw pages. Each is cited by URL and sha256 prefix; no copy is committed.
- S8 holds `windows_memory_commit_limit_bytes`.
- S9's macro table reads `{$MEMORY.UTIL.MAX}` ... `90`.
- S13 holds "it’s better to spend much more effort on catching symptoms than causes".
- So the "other way" requirement is met again on full text.
- S10 (the raw page lacks the text) and S12 (secondary) stay NOT USED, and their rows say so.
- S5's row no longer carries the 99.99 % sample from a second page: it cites this note's own 99.986 %.
- `COMMIT_P0_PCT` stays CHOSEN A PRIORI. S7 to S9 are physical-memory figures, so they are context, not provenance.

*(Dated correction, 2026-12-22, same session.)* "S7 is still VERIFIED" in the first addendum-1833 note was true of the first re-fetch record and is NOT true of the second: the second checker run read S7 SUMMARY-ONLY (and S3 UNFETCHABLE, a cut-off read). Nothing rests on S7. Until this commit, the module's docstring still cited the vendor 90s beside `COMMIT_P0_PCT`. It now says CHOSEN A PRIORI alone, matching this note.
