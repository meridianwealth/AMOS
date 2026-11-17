# R-CL742 — the live-disk watch through the four steps (F182-LIVE-DISK-UNWATCHED, CL-742)

Session A5, worktree wt-A5, 2026-11-17. CL-742 sends R-CL717-1 back: the watch built under
CL-717 (`adaptive_apex/health/disk_watch.py`, `research/R-F182-live-disk-watch.md`) was adopted
after its pre-registered invariants I3 and I4 were amended following RED runs, and two plants
were retired for not firing. Hussain, 2026-11-16: "send all the thin ones back so they go
through the four step method". R3 bars changing a check to fit the build, so the original
invariants are re-registered and re-run UNCHANGED (section 2), the non-firing plants are
investigated (section 2.2), and the four steps run in order: break each option alone (3),
research at each break (4), refine (5), a pre-registered simulation of the refined set (6, 7).

## 1. Route (R4) and a finding before any simulation

**The row's claim** (vault `05-build/open-items.md`, CL-742): "The watch is live as built and
stays in force". **Step 5 (the store of what happened) contradicts it.** FILE and QUOTE:
`releases/current/RELEASE.json` `"commit": "b88fad4a8ba03c6b6244def0832c34553a1d2c8b"`, the
release adopted 2026-11-11 (ledger dated note of that day, "ADOPTION OF r20261111-b88fad4
RULED"); `adaptive_apex/health/disk_watch.py` first exists in commit 0070d78b, 2026-11-13; no
release folder under `C:/dev/AdaptiveApex/releases/` carries `adaptive_apex/health/disk_watch.py`
(Glob, 2026-11-17 12:55Z); and `data/health/disk_free.jsonl`, the store `observe` writes, does
not exist in the live tree (listed 2026-11-17). The alerts loop itself is alive
(`data/alerts/heartbeat.json` `last_cycle_epoch` 2026-11-17 12:49:35Z).

So **the live disk is still unwatched today**: the watch is built and committed, not running.
This is the release model working as ruled (code reaches the standing loops only when Hussain
adopts a release; addendum 1257's carry "the watcher loop runs only once a release carrying it
is adopted"), not a new fault. What it changes: nothing about the watch has yet been measured
on a live record, and the register cell's "live" is wrong and goes to amos-assistant to correct.

Measured on this tree: `shutil.disk_usage("C:/")` 2026-11-17 12:49Z: total 3,999.97 GB, free
2,014.1 GB (50.35 %). The four readings on record: 2,994 GB (11-03), 655 GB (11-13 19:55Z),
901.9 GB (11-13 20:20Z, cleanup begun), 2,014 GB (11-17).

## 2. The original pre-registration, re-run unchanged

`R-F182-live-disk-watch.md` section 6 verbatim (I3 "no page on a STEADY world above 5 %", I4
"a CLEANUP world untiered within 2 h"), the shipped `disk_watch` at 624b1aa2, the script's own
world generator (`scripts/mc_cl717_disk_watch.py`, unchanged), seeds 20261113, 717, 182 and the
fresh 20261114, 30 worlds each. Replay harness: the script's `run` with only `check` swapped for
the original clauses (section 6's text), every original plant.

| Config | I1 | I2 | I3 (orig) | I4 (orig) | failing worlds |
|---|---|---|---|---|---|
| as built | ok | ok | **FAIL** | **FAIL** | STEADY 717/19 (level 8.7 %, under 5 % at 37 h, P1 38 h), STEADY 182/28 (9.5 %, under 5 % at 14.5 h, P1 79 h); CLEANUP 717/17, 717/23, 182/23, 20261114/2 (no P1 ever, so never freed) |
| plant mixin-horizon | FAIL | FAIL | FAIL | FAIL | lead 1.0 h |
| plant window-6h | FAIL | FAIL | FAIL | FAIL | lead 0.5 h |
| plant no-gate | ok | ok | FAIL | FAIL | the as-built set exactly |
| plant no-envelope | ok | FAIL | FAIL | FAIL | 8+ STEADY pages |

**Verdict under the original decision rule ("adopt iff I1-I4 hold on every world"): RED. The
build should not have been adopted on that rule.**

### 2.1 Why the original I3 and I4 fail, and what that says about the check

- **I3 orig** fails only on STEADY worlds whose level is above 5 % but whose own daily churn
  takes free under 5 % (and under 3 % in 717/19). Any watch that pages before writes fail must
  page these. The clause demands silence on a disk that will be full during its next burst. This
  is a defect in the CHECK. Under R3 the repair goes by §46.3's route with its own ruling, never
  in the same act as a build: it goes to Hussain as **R-CL742-2** (section 8), and the original
  clause stays scored in section 7.
- **I4 orig** fails only on CLEANUP worlds whose leak (60-81 GB/day from 62-76 % free) never
  reached a page in 30 days. The world frees space "once the first P1 is raised", so a world
  with no P1 is never freed, and nothing can resolve. No mechanism passes these worlds except
  one that pages a disk not within a week of full. The defect is in the WORLD GENERATOR (the
  trigger), not the mechanism. Repair: a CLEANUP-T kind that frees at a fixed condition. It is
  added as a NEW kind in section 6 and does not replace I4 orig, which stays scored.

### 2.2 The two plants that did not fire

- **window-6h** (`WINDOW_S` 6 h): with `MIN_SPAN_S` 12 h the window can never hold 12 h of span,
  so the watch predicts nothing and pages on the floors alone. The plant did not test the
  mixin's 6 h window. It tested "no prediction", which fails I1 (lead 0.5 h), not its target I3.
  **It was a malformed plant, not a finding about the envelope.** Section 6 re-plants it as the
  mixin's window in full (`WINDOW_S` 6 h and `MIN_SPAN_S` 3 h).
- **no-gate** (`P1_GATE_PCT` = `P0_GATE_PCT` = 100): on the original worlds it changes nothing,
  as recorded. Section 3 finds a world where the gate IS load-bearing, against the build: on a
  fast leak it costs lead.

## 3. Step 1 — each option broken on its own

Options: **O1** the node_exporter mixin as published (raw least squares over 6 h, 24 h / 4 h
horizons, gates 40 / 20 %, floors 5 / 3 %, `for: 1h` as four consecutive 15-min evaluations);
**O2** as built (624b1aa2); **O3** floors only (5 / 3 %, no prediction).

Kinds: the original FILL, STEADY and CLEANUP, plus four break kinds drawn to attack them:
- **FAST**: a leak of U(300, 600) GB/day. CL-537's measured worst day was 105 copies × 2.5 GB,
  about 262 GB. Two closes landing on one day double it (E).
- **STEPWRITE**: a 30-70 % disk takes ONE write of U(200, 800) GB over U(0.5, 4) h and keeps
  it: a backup or a cache fill that stops.
- **LONGBURST**: STEADY with bursts lasting 8-20 h, longer than the 12 h envelope. Burst
  duration is UNMEASURED on our stores (E).
- **NEARFLOOR**: STEADY at a 6-12 % level.

Run: 10 worlds per kind per seed, seeds 20261113, 717, 182. Scratchpad harness, exploratory
(counted in section 9).

| Kind / clause | O1 mixin | O2 as built | O3 floors |
|---|---|---|---|
| FILL I1 (P1 ≥ 72 h before < 3 %) | 17 FAIL / 24 | 0 / 24 | 24 FAIL / 24 |
| FILL I2 (P0 ≥ 12 h before full) | 11 FAIL / 24 | **3 FAIL** / 24 | 10 FAIL / 24 |
| FAST I1 | 30 FAIL / 30 | **12 FAIL** / 30 | 30 FAIL / 30 |
| FAST I2 | 26 FAIL / 30 | 0 / 30 | 28 FAIL / 30 |
| STEADY I3 (amended form) | 9 FAIL / 28 | 0 / 28 | 0 / 28 |
| STEPWRITE (no page; free never < 5 %) | 12 FAIL / 30 | **15 FAIL** / 30 | 0 / 30 |
| LONGBURST (same) | 2 FAIL / 29 | 2 FAIL / 29 | 0 / 29 |
| NEARFLOOR (P1 at or before < 3 %) | 0 / 30 | 0 / 30 | 0 / 30 |
| CLEANUP I4 orig | 0 / 30 | 0 / 30 | 2 FAIL / 30 |
| min P1 lead, FILL+FAST | 0.5 h | 59.8 h | 0.2 h |

O1 breaks on lead and on noise. O3 never pages falsely and never gives lead. O2 has three
breaks, each traced to a mechanism by a diagnostic run (section 9):

- **B1, the gate costs lead on a fast leak.** Of 12 FAST I1 failures, 8 pass with no gate. At
  500 GB/day the 7-day horizon would page at 87 % free, but the 40 % gate holds the page until
  1,600 GB, which is 71 h from 3 %. The gate is load-bearing, AGAINST the invariant. The other 4
  failures are the envelope's own 12 h lag on leaks that reach 3 % about 80 h after onset.
- **B2, the churn reserve forgets.** The 3 FILL I2 failures (717/2, 182/5, 182/8) are slow
  leaks reaching 5 % on a day with no burst in the trailing 24 h. The depth is measured only over
  the 24 h window, so it reads near zero, and the next burst (up to about 260 GB) fills the disk
  1-10 h after the P0.
- **B3, a step that stopped reads as a fall.** All 15 STEPWRITE pages arrive as the envelope
  takes the step (12 h after it). The 24 h line through a flat-step-flat series has a steep
  slope, so the disk "fills in days" until the step leaves the window, 24 h later. The page then
  heals itself: CL-540's defect class.

## 4. Step 2 — research at each break (graded)

| # | Source | Grade | Bears on | What it says (read from the primary page, 2026-11-17) |
|---|---|---|---|---|
| S5 | Google, *The Site Reliability Workbook*, ch. 5 "Alerting on SLOs" (sre.google/workbook/alerting-on-slos) | B (Google, which sells cloud monitoring) | B3, B1 | Multiwindow, multi-burn-rate: page only when a long AND a short window both show the burn; "make the short window 1/12 the duration of the long window"; the short window makes the alert stop "five minutes later, rather than one hour later". Trade-off stated: "By increasing the window size, you spend a higher budget amount before triggering an alert." |
| S6 | Killick, Fearnhead & Eckley (2012), "Optimal detection of changepoints with a linear computational cost", JASA 107(500):1590-1598 | A (peer-reviewed, replicated, the R `changepoint` default) | B3 | Penalised-cost exact segmentation (PELT). Taken as the principle: fit the trend AFTER the last change, not across it. |
| S7 | B. Brazil, "Reduce noise from disk space alerts", Robust Perception, 2015 | C (a consultancy selling Prometheus support; one post) | B1, B3 | `predict_linear(...[1h], 4*3600) < 0` with `for: 5m` "to avoid false positives from brief spikes". Fixed percentages fail when growth "is very gradual or very fast". |
| S8 | R. Ewaschuk, "My Philosophy on Alerting" (Google SRE, essay) | B, **argues the other way** | all | Page on symptoms, not causes. The exception: "There's (often) no symptoms to 'almost' running out of quota or memory or disk ... Use these sparingly"; "Every page should be actionable"; "Alerts that are less than 50% accurate are broken". |

**What the research changes.** S8 is the strongest case against a predictive page at all: O3
(floors only) is a symptom-adjacent alert that never false-pages. S8's own exception covers
this case, though: a full disk shows no symptom before it is full, and O3's lead is 0.2 h. S8's
accuracy bar is what B3 breaks (15 of 30 step worlds paged, all self-healing), so B3 must be
fixed, not tolerated.

S5 and S6 both fix B3 the same way: require the fall to persist, and read the trend after the
change. S5's multiwindow form is the simpler one to inspect. A full changepoint segmentation
(S6) mis-fits the ramp of a step (a two-segment line through flat-ramp-flat still slopes), and
would need a three-segment model per hour. S6 is taken as the principle and S5 as the form.

S5's stated trade-off is B1's: persistence costs detection time. That is why B1's fix removes
the P1 gate, which delays the page, rather than shortening the windows, which lets churn through.

B2 has no external source needed. A reserve sized on the trailing day is a sample of one day,
on a process whose bursts arrive with p 0.7 a day (CL-537's measured days, the sim's draw). A
week's sample misses a burst with probability 0.3^7, about 0.0002.

## 5. Step 3 — the refined option O4

O4 is O2 with four changes, one per break, plus one mechanism the breaks pointed to:

1. **Persistence (B3; S5 form, S6 principle).** The fall counts only if the envelope falls in
   EACH of `PERSIST_PARTS` = 3 consecutive equal parts of the 24 h window. Each part is 8 h,
   which is 1/3 and not S5's 1/12: the envelope already absorbs bursts up to 12 h, so an 8 h part
   is the shortest that a single step cannot fill. Each part's least-squares slope must be below
   −`MIN_FALL_PER_DAY` = 10 GB/day. A step's envelope drop lasts at most its own 0.5-4 h and
   falls in at most two parts, so one part stays flat and nothing is predicted. When persistence
   fails there is no full-in. The floors still apply, and the diagnostic says so ("fall not
   sustained: k/3 parts").
   CHOSEN A PRIORI: 3 parts; 10 GB/day is a sixth of the slowest leak the worlds draw
   (60 GB/day) and twice the ±5 GB sample noise per day.
2. **No P1 gate (B1).** `P1_GATE_PCT` = 100: a disk predicted full within 7 days pages at
   whatever level. S1's gate justified itself by S2's lingering fit; persistence (1) resolves a
   cleanup at once, because the newest part rises. The P0 gate stays at 20 % (the mixin's, S1),
   since a 24 h horizon below 20 % costs no lead at the leak rates drawn.
3. **A week's churn reserve (B2).** The reserve is the larger of the as-built 24 h depth and
   the deepest RECOVERED dip in the trailing `RESERVE_S` = 7 days. A recovered dip at a sample is
   the most free seen in the 12 h after it, less its own free: what free came back to, so a burst
   counts and a leak or a kept step does not. CHOSEN A PRIORI: 7 days (a week's rhythm; the miss
   probability is in section 4).
4. **A reserve floor.** P1 when the level less the reserve is under `P1_FLOOR_PCT` (5 %), even
   with no fall: "the disk's own measured bursts take it under 5 %". This is the NEARFLOOR case,
   paged before the burst rather than during it. It deliberately pages what I3 orig forbids:
   R-CL742-2, section 8.
5. **Unchanged:** sampling, the envelope (12 h), the 24 h window, the 7 d / 24 h horizons, the
   floors 5 / 3 %, staleness, the record, the census line.

**What O4 does that the check does not require (R3):** its diagnostic names WHICH part of the
window is not falling, so "a step, not a leak" is said in the digest. The reserve is a dated,
recovered measure the digest can print. And a cleanup resolves within one sample because the
newest part rises.

## 6. Step 4 — pre-registration 2 (written and committed BEFORE any O4 code exists)

**Script:** `scripts/mc_cl742_disk_watch_redo.py`. **Seeds:** fixed 20261113, 717, 182; fresh
20261117. **Worlds:** 10 per kind per seed, eight kinds, 320 per configuration. Every world is
a 4,000 GB disk, sampled every 15 min for 30 days and assessed each hour by the option under
test. O1's `for: 1h` is assessed every 15 min.
- **Original kinds, generator verbatim from `mc_cl717_disk_watch.py`:** FILL, STEADY, CLEANUP.
- **Break kinds, as in section 3:** FAST, STEPWRITE, LONGBURST, NEARFLOOR.
- **New kind CLEANUP-T:** FILL, but space is freed to 70 % (and the leak stops) at the first
  sample where true free falls under 25 %, page or no page.

**Options scored:** O1, O2 (624b1aa2's module constants and code path), O3, O4.

**Invariants**, each scored on every world of its kind:
- **I1** FILL: a P1 at least 72 h before free first falls under 3 %.
- **I2** FILL and FAST: a P0 at least 12 h before full.
- **I3o** STEADY with level above 5 %: never a P1 or P0. The ORIGINAL clause, verbatim.
- **I4o** every CLEANUP world is untiered within 2 h of being freed. The ORIGINAL clause,
  verbatim; a world never freed FAILS.
- **I1F** FAST: a P1 at least min(72 h, T3/2) before free falls under 3 %, where T3 is the
  time from the leak's onset to under 3 %. A PRIORI: the operator gets at least half the time
  the leak gives, and never needs more than the 72 h of I1.
- **I5** STEPWRITE whose free never falls under 5 %: never a P1 or P0.
- **I7** NEARFLOOR whose free falls under 3 %: a P1 strictly before it does.
- **I8** CLEANUP-T with a page open at the freeing: untiered within 2 h of it. Every
  CLEANUP-T world: no new P1 or P0 in the 48 h after it.

**Reported, not gating:**
- **I3r** (the CL-717 amendment): STEADY whose free never falls under 5 %, no page.
- **I4r**: CLEANUP that raised a P1, untiered within 2 h.
- **LONGBURST** false pages, per option, because burst duration is unmeasured (E).
- The minimum and median P1 lead on FILL and FAST.

**Plants**, each run against O4; each must turn its named invariant RED on the fixed seeds:
- `gate40`: `P1_GATE_PCT` 40 → I1F (B1).
- `reserve24h`: the reserve from the 24 h window only → I2 (B2).
- `no-persist`: `PERSIST_PARTS` 1 → I5 (B3).
- `mixin-horizon`: 24 h / 4 h horizons → I1 (the original plant).
- `no-envelope`: `ENVELOPE_S` 0, `MIN_SPAN_S` 3 h → I5 or I2 (the original plant).
- `window-6h-span`: `WINDOW_S` 6 h and `MIN_SPAN_S` 3 h, the mixin's window in full → I5. This
  replaces the malformed window-6h (section 2.2).
- `no-gate` is not re-planted: O4 has no P1 gate, and S2's lingering page is scored directly
  by I8 and I4r.

**Decision rule.**
- **(a)** O4 is RECOMMENDED over O2 iff, on the fixed seeds AND the fresh seed:
  - it holds I1, I2, I1F, I5, I7 and I8 on every world;
  - it fails no world on I3o or I4o that O2 passes;
  - every plant fires.
- **(b)** If any option passes I3o and I4o on every world, that is reported first: it would
  show the original clauses satisfiable, and R-CL742-2 would fall.
- **(c)** If O4 fails (a), the result goes to Hussain as it stands. O2 stays built. A further
  refinement owes pre-registration 3; it is never a tweak in this run.
- **(d)** Every run of the script is listed in section 7, in order, RED or GREEN.

## 7. Results

(Written after the runs. Nothing above this line is edited after commit except by a dated
note.)

## 8. For Hussain (via amos-assistant)

- **R-CL742-1:** adopt O4 in place of the as-built watch, per section 7's verdict.
- **R-CL742-2 (§46.3 repair of the check):** replace I3 orig ("no page on a STEADY world
  above 5 %") with "no page on a STEADY world whose free never falls under 5 %". A disk whose
  own daily bursts take it under 3 % must page. Replace I4 orig's trigger, "freed at the first
  P1", with CLEANUP-T's fixed trigger.
- **For the record:** the watch does not run until a release carrying it is adopted (section 1).

## 9. Trials counted (step 14)

1. Replay of the original pre-registration: 5 configurations × 4 seeds × 30 worlds (section 2).
2. Break table: 3 options × 3 seeds × 7 kinds × 10 worlds (section 3).
3. Diagnostic: O2 and O2 without its gates, on the same worlds, printing the failing worlds
   (section 3's B1-B3).

No other configuration was run before this pre-registration.
