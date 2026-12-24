# R-CL1288 — the host clock's offset was never measured or recorded

F298-HOST-CLOCK-UNRECORDED, row CL-1288; session A10, worktree wt-A10, 2026-12-24. Dispatched from
batch B-2026-12-24a (Hussain, 2026-12-24: "so lets tell the dispatcher group B is done and have a batch
of 33 approved?"). Built on 87c19ee23.

**Fix-loop verbs.** `scripts/fix_loop.py take CL-1288` refused: *"CL-1288 is not a live row in the queue
(state absent); only the checker opens rows"*. It is a door row (as CL-1234 was), so this note carries
every section the `diagnose`, `contract` and `prove` verbs would read; the plants and the twin were run
directly.

## 1. Route (R4, the defect claim with its file and its quote)

**The claim.** The estate never records the host clock's offset. FILE
`adaptive_apex/runtime/venue_guard.py`, `ClockCheck.observe`, QUOTE: `self.last_skew_s =
float(local_time_s) - float(venue_time_s)`: the reading is held on the object and returned to its
caller.

1. Our own cached data: `data/health` holds no clock or time store (register row, measured 2026-12-09;
   re-checked here, section 2). Nothing to read.
2. The failing thing's own docstring: `venue_guard.py`: *"`ClockCheck` — our clock against the venue's
   `Time`. Beyond tolerance the deadline proof (`submit_resolution`) is switched off, never trusted."* A
   live-path guard, scoped to the order path. It claims no recording.
3. Provenance and its scope: `SKEW_TOLERANCE_S = 1.0`, *"chosen a priori: half of Kraken's 2-second
   minimum deadline"*: scoped to the order deadline. No standing-loop scope.
4. Who consumes the value: `live_bot.py` (the constructor, and line 574 `clock_skew_s=self.clock_check.
   last_skew_s` on each order intent: the A12 correction in the row) and `t2_live_run.py:344`. No standing
   loop, no rule, no health receipt consumes it.
5. The store that records what happened: the order intents carry the skew on the live path only; no
   order path runs today (the bar loop is in shadow, live adapters refused by CL-1117).
6. The ledger: no disposition for CL-1288 (grep of `MILESTONE_LEDGER.md` for CL-1288: none before this
   build). OPEN.
7. External research: section 7.

**Answered at:** step 4. The claim SURVIVES (clause (b): the steps return no recorder for the standing
loops). It is a defect: the row's own correction narrows "written nowhere" to "written only on the live
order path".

## 2. Check what exists (drill step 3)

`tools/capability_inventory.py --check` for `clock offset` (kappa_estimate, measure_kraken_kappa: an
unrelated "offset"), `skew` (31 modules, none a host-clock recorder; contracts/origin_time is the
origin-vs-observed convention), `w32tm` (none), `host clock` (none), `ntp` (observability.py: a class
name match; venue_guard.py; mc_connectivity.py). The patterns this build follows exist:
`health/disk_watch.py` (CL-717) and `health/resource_watch.py` (CL-1467): the alerts loop samples, a rule
reads the record, the digest carries a line. `venue_guard.tcp_neutral_probe`: the two-operator rule.

## 3. Differential (drill step 4)

- **(a) Unrecorded measurement (the row's reading).** No mechanism measures the offset outside the order
  path. Evidence for: section 2 finds no sampler; section 9 finds the host 0.47 s behind with nothing on
  record.
- **(b) A Windows Time fault.** W32Time "Stopped" read as broken (the dossier's T08). Evidence against:
  KB 2385818 (S5): on workgroup machines *"The startup value for the Windows Time service is Manual"* /
  *"The service status is Stopped"*: its normal state. Syncs do occur (events 35/37 at 08:52 and 13:25).
- **(c) The live-path ClockCheck is enough.** Evidence against: no order path runs; and the venue's
  `Time` is one source, so even running it cannot outvote a wrong one.

**Separating evidence:** (b) is refuted by the vendor's own default; (c) by the consumer census. (a)
stands.

## 4. Gap (R3, named before the build)

**Missing:** an independent measurement of the host clock's offset, recorded on a store, with a rule
that tells someone when it is beyond the tolerance the live path already uses. **Today, in its
absence:** every known-at, bar-availability and deadline decision assumes the host clock; between
Windows Time's irregular syncs the clock drifts (~60 ms/h measured) and nothing records or notices it,
so an audit could not bound the clock at any past decision.

## 5. Classification (drill step 6)

Not money, not a venue order, not the universe or compliance, not a §51/§46.3 amendment, no append-only
rewrite. An external SEND: SNTP client-mode requests to four public time servers, hourly; it carries no
estate data (48 bytes, our transmit timestamp only). No NEW NUMBER in a decision path: the page's
threshold is `venue_guard.SKEW_TOLERANCE_S`, reused; the other constants are the health monitor's own
(the CL-717 precedent; health-checker upgrades need no ruling, Hussain 2026-10-05), and no decision reads
the offset. Not parked.

## 6. Pre-mortem (drill step 7)

"It failed in a month: why?" (1) The network blocks UDP 123: every sample UNMEASURED, a diag daily,
never a page; mitigated by the row carrying the error and the digest line saying "no measured offset".
(2) One public server goes wrong: outvoted by the median of four (gate I2). (3) It pages every day
because Windows Time rarely syncs: then the page is true, the clock IS beyond tolerance, and the
operator's act is `w32tm /resync` or a scheduled sync; that is the information. (4) A test hits the
network: refused under pytest and `AMOS_NO_LIVE_NTP` (CL-593's pattern), pinned. (5) The pool rate-limits
us: hourly is half the terms' 30-minute floor.

## 7. Research, graded (drill step 8)

Read in full text by a research leg this session (fetched 2026-12-24); quotes are the leg's, from the
fetched pages. NOT READ: NIST's "lucky packets" PDFs (binary, not extractable here), so the half-delay
asymmetry bound is DERIVED from RFC 5905 §8's formulas below, not cited.

| Grade | Source | Passage | What it says |
|---|---|---|---|
| A | S1 RFC 5905 (NTPv4), rfc-editor.org/rfc/rfc5905.txt | §8; §11.2.1; App. A.1.1; §14 | theta = 1/2[(T2-T1)+(T3-T4)], delta = (T4-T1)-(T3-T2); selection succeeds while "the number of falsetickers is less than the number of truechimers"; NMIN = 3 "minimum cluster survivors"; SNTP clients "do not need to implement the mitigation algorithms" |
| A | S9 RFC 8633 (NTP BCP), §3.2 | §3.2, §3.7 | "SHOULD use at least four independent, diverse sources of time"; two sources that disagree cannot say which is right |
| A (obsolete) | S2 RFC 4330 (SNTPv4), §5, §8, §10 | §5 items 3-4 | "under no conditions should requests be sent at less than one minute intervals"; the reply's Originate must match our Transmit; discard on mode not 4; stop on stratum 0 (KoD) |
| B (Microsoft: sells Windows, not time sources) | S3 Support boundary for high-accuracy time | 1 s tier | "1 second (s), 50 milliseconds (ms), or 1 ms accuracy" under conditions incl. one-way latency "must not exceed 100 ms" |
| B (Microsoft) | S4 Windows Time tools and settings | SpecialPollInterval, MaxAllowedPhaseOffset | stand-alone default poll 604,800 s; "we recommend that you prepare three or more time servers"; stand-alone MaxAllowedPhaseOffset 1 s |
| B (Microsoft) | S5 KB 2385818 | workgroup default | Manual / Stopped is the default; started by a task "at 01:00 a.m. every Sunday" |
| B (volunteer pool, sells nothing seen) | S7 NTP Pool terms, 4(b), 4(d) | rate | SNTP no more than "once every thirty (30) minutes"; no "top of the hour" alignment |
| B (open source, sells nothing) | S10 node_exporter mixin | NodeClockSkewDetected | warns at |offset| > 0.05 s for 10 m, on the kernel's own offset (Linux) |
| B (Meinberg: sells NTP servers and software) | O2 Meinberg KB, NTP accuracy | WAN example | "possible time offset errors due to network asymmetries"; below 1 ms at 146 ms delay in their setup |
| E | O3 Mani et al., iHorology, arXiv 2011.06713 (preprint, review unverified) | §1, §4.5 | asymmetry "cannot be tackled by any algorithm working alone"; multiple servers tighten bounds only modestly; ms scale |

### 7a. The opposing sources and what they changed

- **RFC 4330 §7, "It is not normally useful to use more than one server at a time"** (server load from
  millions of devices). Not followed: RFC 8633 (later, BCP) asks for four; we ask four, once an hour.
- **node_exporter's design (O4): read the OS daemon's own status, do not query.** Windows' equivalent,
  `w32tm /query /status`, refuses while the service is stopped (measured 2026-12-09, the row), so it
  cannot be the only reading here. Kept as a LIMIT: W32Time's own view is not recorded beside ours.
- **Meinberg / iHorology: agreeing servers do not rule out a shared path bias.** True at the ms scale; the
  tolerance is 1 s. Stated as a LIMIT in the module.
- **Changed the build:** the reply checks (mode 4, origin echo: RFC 4330 §5) were added after the leg
  reported them; the MIN_SERVERS and MAX_DELAY provenance lines were corrected (RFC 5905 states no
  "2m+1", and §8 states no half-delay bound; both are now cited for what they say, and the bound is
  marked derived).

## 8. Reconciliation (drill step 9) — code, vault, research

- **Code** runs one skew check, on the order path, against one source (the venue), in memory.
- **Vault** (the register row, its 2026-12-10 note): asks that the offset be measured "against an
  independent time; never infer it" (W03.05), and corrects "written nowhere" to the live order path.
- **Research** says several diverse sources (RFC 8633: four), majority selection (RFC 5905), SNTP rate
  limits (RFC 4330, the pool).
- **Disagreements, and why.** The dossier's "service stopped is a fault" vs Microsoft's default (a stale
  reading of Windows behaviour, corrected in the row itself). The code's single-source venue check vs
  the research's several sources: the code's is a live-path guard against its OWN counterparty's clock
  (what a deadline is measured against), which is right for that use; the standing-loop question is the
  host against UTC, which needs independent sources. Both stand.

## 9. Own measurement (drill step 10) — measured on this host, 2026-12-24

`research/data/R-CL1288/own_measurement_2026-12-24.txt` (derived from data: five SNTP exchanges, then
two through the shipped module into a scratch root; the live store was not written). At 20:58Z the host
was **+0.47 s behind** five servers of four operators agreeing within 7.2 ms; W32Time Stopped/Manual,
last sync events 13:25Z, i.e. 7.5 h before. Two readings through the shipped path 21:03-21:07Z rose
+9.5 ms in ~9.7 min, **~59 ms/h**: at that rate 1.0 s is crossed ~16 h after a sync. Derived: ~17 ppm,
above RFC 5905's assumed PHI of 15 ppm.

## 10. Contract (drill step 11)

Quiet: this row's defect — the plants of `tests/test_cl1288_host_clock.py`. Unmoved: every other alert
rule's candidates (the new rule is appended to `evaluate`'s list and keyed `host_clock:P1`); the alerts
loop's cycle (a failed sample is a diag, as disk_watch's); `venue_guard` untouched. By: this commit.

## 11. Plants and twins (drill step 12)

`tests/test_cl1288_host_clock.py`: RED plant `test_red_plant_host_clock_beyond_tolerance_pages_p1`, GREEN
twin `test_green_twin_inside_tolerance_pages_nothing` (same path, 0.47 s, the measured value), and 17
more (falseticker outvoted, thin never pages, no answer is a row, unsynchronised/slow/non-echoing replies
do not vote, hourly sampling, no real server under pytest, drift rate and hours to tolerance in the digest
line, a sync starts a new segment, stale is a diag, `bound_at`, tolerance reused, the wire, the gate's
finding, the phone wording). On HEAD 87c19ee23 the file fails at collection (the module is absent:
`research/data/R-CL1288/plants_on_head.txt`); built: 20/20.

## 12. Simulation (drill step 13)

**Simulation leg:** scripts/mc_cl1288_host_clock.py

R24 literal; fixed seeds 1288 and 20261224, fresh 734221; 24 worlds of 30 days hourly each, through the
shipped observe/assess/bound_at (`research/data/R-CL1288/mc_gate_run2.txt`):

| arm | seed | I1 detect (>= 0.99) | I2 false page (<= 0.01) | I3 bound sound (>= 0.99) | gate |
|---|---|---|---|---|---|
| shipped | 1288 | 1.0 | 0.00236 | 1.0 | GREEN |
| shipped | 20261224 | 1.0 | 0.00173 | 1.0 | GREEN |
| shipped (fresh) | 734221 | 1.0 | 0.00251 | 1.0 | GREEN |
| --plant-mean | both | 0.991 | 0.127-0.129 | 1.0 | RED (I2) |
| --plant-one-server | both | 0.999 | 0.141-0.152 | 1.0 | RED (I2) |
| --plant-no-drift-term | both | 1.0 | 0.002 | 0.899-0.905 | RED (I3) |

**Trial 1 found a defect, and it is recorded.** Trial 1 (scratch seed 1, 4 worlds, its output in the
session only, not saved): shipped arm I1 1.0, I2 0.02207 (13 of 589) RED, I3 1.0. `mc_gate_run1.txt` is
the full gate after the fix below and before the reply checks of section 7a (same figures as run 2). A stale MEASURED reading kept paging an hour after a sync,
when the newer sample was THIN. Fixed in `assess` (a newer reading inside tolerance withholds the page),
pinned by `test_a_newer_thin_reading_inside_tolerance_withholds_a_stale_page`; no invariant or threshold
of the gate changed. The residual false pages (~0.2 %) are hours whose newest sample answered nothing:
one sample late, stated.

**Scenario coverage vs the research:** falsetickers (RFC 5905 selection: covered, plants 1-2), several
sources (RFC 8633: covered), asymmetric paths up to half the delay (covered: every reply carries one),
servers down (covered, p 0.05), KoD/unsynchronised and non-echoing replies (covered by tests, not drawn
in the sim). Not covered: a shared path bias across all servers (ms scale, LIMIT), a leap second.

## 13. Break-test before adopting (drill step 14)

- Reused holdout / hindsight labels / small N per cell / uncounted trials: no estimate is fitted to
  outcomes. The drift figure is n = 3 readings over 10 minutes plus one sync-time inference, stated as
  such; it sets only `STEP_S`'s a-priori margin and the sim's drawn range (10-150 ms/h, wider).
  Trials counted: gate run 1 (RED, defect found) and run 2 (GREEN), both on record.
- Cost differences: none; no cost moves.
- A settled ruling it re-opens: none. `SKEW_TOLERANCE_S` is reused unchanged; the live path untouched.
- An existing module it duplicates: no. `ClockCheck` is the live path's venue-clock guard, one source,
  in memory; `machine_probe`/`resource_watch`/`disk_watch` measure other resources.
- **Break found and fixed:** the stale-page defect (section 12). **Break found and fixed:** a reply not
  echoing our transmit timestamp would have voted (a stale or spoofed packet); now refused.

## 14. Triangulation (drill step 15)

**Agreement:** code (the live path already trusts nothing beyond 1.0 s), vault (measure against
independent time, never infer) and research (several diverse sources, majority selection, rate limits)
agree on an independent, multi-source, recorded measurement paged at the live path's own tolerance.
**Disagreement:** node_exporter would read the OS daemon instead (impossible here while W32Time is
stopped) and alarm at 0.05 s (on a daemon-disciplined Linux clock; this host's free drift would page
it daily, and no decision here needs 50 ms). Reconciled by reusing the decision-bearing 1.0 s and
reporting the drift and hours-to-tolerance every day, so a tighter need can be seen coming.

## 15. Build (drill step 17)

- `adaptive_apex/health/host_clock.py` (new): `sntp_query` (injectable transport and clock), `usable`,
  `combine` (median, MEASURED on >= 3), `observe` (hourly, one row per sample, errors on the row, refused
  under pytest), `assess` (newest reading, drift rate since the last sync, hours to tolerance, P1),
  `bound_at` (the audit's bound at an instant), `describe` (the digest line).
- `adaptive_apex/alerts/rules.py`: `host_clock` rule, appended to `evaluate`; the digest line; the
  docstring's rule list.
- `scripts/loop_alerts.py`: `cycle` samples the host clock beside the disk and resources samples.
- `adaptive_apex/alerts/wording.py`: `_host_clock`, the page's phone wording (what happened, what it
  means, `w32tm /resync` as his act if he wants it now); the focused run's own red
  (`test_cl539_alert_wording`, every rule must have a wording) found it missing.
- **What it does that the check does not require (R3):** keeps each server's reply (a falseticker is
  visible), refuses to call a reading measured on fewer than three, reports the drift rate and hours to
  tolerance daily, and `bound_at` answers "how wrong could the clock have been at that decision?".
- **LIMIT:** no decision path reads the offset yet (`contracts/origin_time` still assumes the host
  clock); W32Time's own status is not recorded beside it; one sample an hour.

## 16. Prove (drill step 18)

See the addendum for the focused set's collected and passed before and after.
