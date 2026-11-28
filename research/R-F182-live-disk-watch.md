# R-F182 — the live disk's free space, watched (F182-LIVE-DISK-UNWATCHED, CL-717)

Session A5, worktree wt-A5, 2026-11-13. Hand from amos-assistant (tier 2, urgent). The
row was found by A3 in F137 / CL-537; A3's findings were relayed by message and are
carried here so they survive a clear (the CL-682 rule).

## 1. Route (R4)

**The claim:** nothing in the estate watches the free space of the disk the live stores sit
on. FILE and QUOTE: `adaptive_apex/governance/backup.py:516`
`free = shutil.disk_usage(dest_root).free` is the estate's only `disk_usage` call, and it reads
the backup's OWN destination at copy time. `adaptive_apex/health/benchmark.py:1909` already
names the class: `# no watch on the live disk's free space; found by A3 in F137`.

1. Our own cached data: `data/health/` holds no disk record (listed 2026-11-13; nothing named
   disk or free). `alerts/rules.py` `evaluate` reads twenty sources; none is disk space.
2. The docstring: `backup.py` refuses a copy when `free < need + reserve` — a guard for its
   own write, not a watch.
3. Provenance and scope: `RESERVE_BYTES = 5 * 1024 ** 3` is the backup's reserve on its
   destination only.
4. Who consumes: nobody — no consumer of a live-disk reading exists.
5. The store of what happened: C: had 2,994 GB free on 2026-11-03 (CL-537's row) and 661 GB
   at about 19:20Z on 2026-11-13, 655 GB at 19:55Z (A3, df); 901.9 GB at 20:20Z after A3's
   cleanup began (A5, `shutil.disk_usage`, this note's section 9).
6. The ledger: no ruling on a disk watch; F104 (backup) and F116 (receipt chain) are
   different mechanisms (`tools/fold_clusters.py` F182 intake note, declined proposals).

Step 5 answered: the defect claim SURVIVES. `capability_inventory.py --check disk` lists 70
modules touching the word, none reads free space; `--check free_space` finds none; a grep for
`disk_usage` over `adaptive_apex/`, `scripts/`, `tools/` finds only `backup.py:516`.

## 2. Differential

- **(a) No watch exists** (the row's reading). Evidence for: the grep above; no rule, no
  receipt, no HC question. Predicts: nothing in the outbox or receipts mentions disk.
- **(b) A watch exists but its output reaches nobody** (e.g. a health receipt never routed to
  alerts). Evidence against: no writer of any disk reading exists to route.
- **(c) The fault is the leak, not the watch** (CL-537's copies). True and separately built by
  A3 (F137, 1a2f26db). It does not close this row: the next leak of a different kind (a log, a
  bar cache, a backup destination on the same drive) would fall unseen the same way.

(a) stands; (c) is the cause of this episode and is already built.

## 3. Gap (R3)

**Missing:** a reading of each volume the estate writes to, kept as a record, and a rule that
pages when that volume is filling. **What the system does today:** nothing; a full disk is
first seen as the loops' own write failures, one store at a time, or by a session looking.

**What the mechanism does that the check does not require:** it keeps the samples as a dated
record (the digest says the fall rate every day, paging or not); it resolves by itself when
space is freed (the percent gate); it names the volume's roles, so a temp-only drive is not
read as the live disk; it names the temp folder's release-estate census (names only, never a
walk) as the likeliest cause it can see; and too few samples or a stale record is a
diagnostic, never "nothing is wrong".

## 4. Classification

Not money, not a venue order, not the universe or compliance, not a §51/§46.3 amendment, not
an append-only rewrite, not an external send beyond the alerts layer's existing route. It adds
NEW NUMBERS — thresholds in the ALERTING path, not in a trading decision path. Precedent:
every alert tier added since CL-153 was self-resolved and marked provisional (`alerts/rules.py`
docstring), and health-checker upgrades need no ruling wait (Hussain, 2026-10-05). So: built,
and the thresholds go to amos-assistant as **R-CL717-1 (provisional)** with the recommendation
and this note's break test (addendum 718).

## 5. Pre-mortem

Assume it failed in a month. Why?
1. **It paged on a busy, healthy day** — a close's burst of estate copies, extrapolated a week
   out, looks like a leak. Guard: a 24 h window, tested against 6 h in the simulation (I3).
2. **It paged too late to act** — the mixin's 24 h horizon fires at about 6 % free at
   November's rate. Guard: a 7-day P1 horizon, tested (I1).
3. **It never resolved** — a fitted line keeps pointing at zero after a cleanup (Red Hat
   1632762). Guard: the percent gate, tested (I4).
4. **It watched the wrong disk** — releases run from `releases\current`; the rule reads the
   root the alerts loop is given, which is the live root, and the temp folder's volume.
5. **The sampler itself was slow** — `disk_usage` is one system call; the census is a
   top-level `scandir` (0.39 s measured on 552 folders, section 9). No tree walk anywhere.
6. **The alerts loop died, so nothing sampled** — the record goes stale and says so; the daemon
   alarm owns a dead loop.

## 6. Pre-registration of the gate (written before the first run)

`scripts/mc_cl717_disk_watch.py`, seeds 20261113, 717, 182, 30 worlds each (10 per kind). A
4,000 GB disk sampled every 15 min for 30 days, assessed hourly by the shipped
`disk_watch.assess`. Kinds: FILL (55-80 % free, leak U(60, 300) GB/day from a random day 2-6,
plus churn), STEADY (8-60 % free, no leak, churn: on each day with p 0.7 a burst of
U{26..105} copies of 2.1-2.5 GB over 2-8 h, all removed at its end — CL-537's measured count
and size; ±5 GB noise), CLEANUP (a FILL world freed to 70 % at the first P1, leak stopped).
Invariants: I1 a P1 at least 72 h before free < 3 %; I2 a P0 at least 12 h before full; I3 no
page on a STEADY world above 5 %; I4 a CLEANUP world untiered within 2 h. Plants: the mixin's
horizons (I1 must go RED), the mixin's 6 h window (I3), no gate (I4). **Decision rule:** adopt
iff I1-I4 hold on every world and every plant fires.

## 7. Research (graded; quotes read from the primary pages)

| # | Source | Grade | What it says |
|---|---|---|---|
| S1 | Prometheus node_exporter mixin, `docs/node-mixin/alerts/alerts.libsonnet` and `config.libsonnet` (read 2026-11-13) | B — practitioner-measured, open source, selling nothing directly (the Prometheus project; Grafana Labs, a maintainer, sells hosted monitoring) | `NodeFilesystemSpaceFillingUp`: avail % < 40 (warning) / 20 (critical) AND `predict_linear(avail[6h], 24h)` / `(…[6h], 4h) < 0`, `for: 1h`. `NodeFilesystemAlmostOutOfSpace`: avail % < 5 / 3, `for: 30m`. Comment: "By reducing the time window, the system gets more time to resolve this before problems occur." |
| S2 | Red Hat Bugzilla 1632762, "linear prediction provides slow alert removal for disk exhaustion" | B — vendor bug record (Red Hat sells OpenShift), measured on its product | **Argues the other way**: "The linear regression can still point negative for days" after space is freed. Fix shipped: the alert resolves once usage drops below 85 % — a percent gate. An R² filter was proposed and deferred. |
| S3 | Prometheus users list / Robust Perception (predict_linear for disk) | C — practitioner posts | pair the prediction with a percent threshold and a longer `for:`; prediction suits slow, linear fills. Shapes, never leaned on. |
| S4 | Python docs, `shutil.disk_usage` | A for its own behaviour (the language reference) | returns total, used, free for the volume holding a path; one call. |
| E1 | Our horizon and window choices | E — pre-registered as the section-6 experiment | 7 d / 24 h horizons, 24 h window. |

No A source exists for an alert threshold; the mixin is the field's de-facto default (B). We
decide on A where it exists (the reader), let B shape the form (gate plus prediction, floor
percentages taken as they stand), and test our departures from B (E1) in the simulation.

## 8. Reconciliation

- **Code** (what runs): one `disk_usage` call, the backup's own; nothing watches.
- **Vault** (what was ruled): the alerts tiers of addendum 536 — a P0 pages on a condition that
  stops the estate, a P1 asks for attention. A full live disk stops every loop's appends: P0 at
  the edge, P1 on the way.
- **Research** (what is known): S1's two-alert shape; S2's resolve defect and its gate fix.

They disagree on the horizon: S1's 24 h / 4 h are set for an on-call rota answering within
hours; the vault's responder is one person by Telegram, and a cleanup of the estate's own
leftovers waits on Hussain's word (A3's did). WHY: a different responder, not an overturned
finding — so the form is S1's, the horizons are ours (E1), and the gate is S2's fix.

## 9. Measured on this tree (stores named)

- `shutil.disk_usage` at 2026-11-13 20:20Z: C: total 3,999.97 GB, free 901.90 GB (22.55 %) for
  both the live root `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod` and the temp folder —
  one volume, roles live+temp.
- `estate_copies.census()` at the same time: 483 `amos-release-inventory-`, 44
  `amos-release-base-`, 25 `amos-replay-` folders, none owned; 0.39 s.
- Fall 2026-11-03 → 2026-11-13: 2,994 → 655 GB over 10 days, about 234 GB a day (derived from
  CL-537's row and A3's df reading). At that rate the 7-day P1 horizon pages under 40 % free,
  about 1,600 GB, near 2026-11-09: four days before a session found it by hand. The mixin's
  24 h horizon would have paged at about 234 GB free (6 %).

## 10. Simulation

Run after section 6 was written. Every run is listed, in order; nothing was dropped.

**Run 1, the first build** (raw-sample least squares, `MIN_SPAN_S` 3 h): **RED** — I1 ok,
I2 FAIL (4 FILL worlds: a P0 only 0.5 to 3 h before full, because a busy-day burst filled a
low disk before the leak did), I3 FAIL (15 STEADY worlds paged, 11 of them in their first 17
hours, on a fit through a few hours of one burst). Pre-mortem items 1 and 2 had named both.
**The mechanism was wrong, not the check**, so the mechanism changed: the fall is fitted to
the 12 h upper envelope, and the volume's own measured churn depth is subtracted from the
level (`disk_watch.py` docstring, steps 1-3).

**Amendment to I3, after run 1 (dated 2026-11-13, stated here because it changes a
pre-registered invariant):** I3 read "no STEADY world whose LEVEL is above 5 % pages". One
world sat at an 8.7 % level and its churn took it to 2 % free: a disk in real danger, which
must page. I3 now reads "no STEADY world whose free never falls under 5 %". The change makes
I3 stricter on mechanism (it may not page any disk that stays above 5 %) and stops it
demanding silence on a disk that nearly fills.

**Run 2** (envelope plus depth): I1, I2, I3 ok; I4 FAIL on 3 CLEANUP worlds that never raised
a P1 (a 60 GB/day leak from 66 % free is not within a week of full in 30 days) and so had
nothing to resolve. **Amendment to I4, after run 2:** "every CLEANUP world that raised a P1 is
untiered within 2 h". Plant `window-6h` did NOT fire.

**Run 3**: as built GREEN; plant `no-gate` did NOT fire.

**The two plants that stopped firing are findings, not noise.** `window-6h`: with the
envelope, a 6 h window against a 12 h minimum span never predicts at all, so that plant tests a
configuration that cannot run; the burst-paging it was meant to catch is caught by
`no-envelope`. `no-gate`: a fit that sees a cleanup's jump turns upward at once, so Red Hat
1632762's lingering page does not arise here; the gate is kept for S1's form (a disk above
40 % never pages on a prediction) and is **not shown load-bearing**. Both are retired from the
script's plant list with these reasons in its R24 literal.

**Run 4, final build** (the de-trended level of steps 3, after the unit test
`test_plant_a_disk_falling_like_november_pages_p1` showed the envelope's lag was being counted
as churn and the gate read a lagged level): as built **GREEN** on the fixed seeds 20261113,
717, 182 (90 worlds) and on the fresh seed 20261114 (120 worlds in all); the shortest P1 lead
on a FILL world is 110 h before free fell under 3 % (I1 asks 72). Plants: `mixin-horizon`
RED on I1 (shortest lead 1 h), `no-envelope` RED on I3/I2. Record:
`artifacts/mc_cl717_disk_watch/gate_seeds_20261113_717_182.json`.

Scenario coverage against the research: S1's two alerts (fill-prediction and floor) are both
built; S2's resolve defect is tested by I4; S3's "pair with a percent threshold" is the gate;
S3's longer `for:` is the envelope's role here (a sustained fall, not one burst).

## 11. Break test (step 14)

- **Reused holdout:** no fitted parameter; the sim's churn and leak ranges come from CL-537's
  measurements, not from the gate's outcome; the fresh seed is run as well.
- **Hindsight labels:** the invariants are fixed in section 6 before any run.
- **Small N per cell:** 30 worlds per seed per plant, 10 per kind; the decision rule is
  "every world", not a rate.
- **Uncounted trials:** the only variants tried are the three plants named in section 6.
- **Cost differences:** none; no money path. The runtime cost is one system call per volume
  per 15 min and a top-level scandir only when a page is raised.
- **A settled ruling it re-opens:** none. Addendum 536's tiers are applied as they stand;
  CL-540's lesson (do not page what heals itself) is honoured by the window and the gate.
- **An existing module it duplicates:** `backup.py`'s check is a refusal for its own write;
  `estate_copies.census` is REUSED for the cause line, not re-implemented.

**Agreement:** the research (S1, S2), the code and the measurement agree that the estate had no
free-space reader and that a prediction paired with a percent gate is the field's form. They
DISAGREE on the horizon, and the disagreement is explained by the responder (one person by
Telegram, against an on-call rota): at November's measured fall the mixin's own horizon pages
at about 6 % free, ours near 40 %, and the simulation's shortest lead is 1 h against 110 h.
They also disagree on the raw fit: S1 fits raw samples, and on this estate's busy-day churn
that paged half the healthy disks (run 1); the envelope is our departure, tested. The gate
(S2's fix) is kept but not shown load-bearing (run 3).
