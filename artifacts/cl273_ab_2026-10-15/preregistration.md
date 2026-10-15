# CL-273 — A against B against hybrids: pre-registration

Session prod-18, 2026-10-15. Written and hashed BEFORE any variant was run
(`preregistration.sha256` beside this file). Asked by Hussain through prod-35,
verbatim: *"let's design and test B and then compare it with A to see if we
need to choose 1 or use both as hybrid"* — **not a ruling; nothing here is
built into production.** Every variant is a wrapper in `variants.py` around
the shipped `split_adjust.read_record` (repo 39e9b6a), patched in-process only.

## The fault (CL-273)

CL-243's seam reading (`witness_shift_at_seam`, consulted only where the
primary witness cannot read yet) misreads a thin or drifting first session:
mostly stale prints make an ADJUSTED series read raw and get APPLIED; drift
makes a RAW split read ALREADY_ADJUSTED. Measured on planted worlds only.

## Variants (every one acts ONLY where the seam reading decided, APPLIED or
ALREADY_ADJUSTED, AND the primary witness will read later — `_primary_waits`
— so a hold ends by itself; elsewhere each variant is A)

* **A** — the shipped code (no hold).
* **B** — HOLD when the series' OWN jump at the matched bar decisively
  contradicts the seam's verdict. The jump "says raw" when it stands
  `WITNESS_PLACE_K` of the bar's robust sd and is nearer the factor than zero,
  "says adjusted" when it stands K and is nearer zero, and says nothing below
  K. Hold if seam APPLIED and own says adjusted, or seam ALREADY_ADJUSTED and
  own says raw.
* **Bs** (B strict) — HOLD unless the own jump decisively AGREES.
* **H1** (hybrid: A by default, B's hold by stale share) — HOLD when at least a
  third of the bars the seam reading pools after the bar are STALE: their
  raw price equals, to 1e-9, a raw price in the two sessions before the bar.
* **H2** (hybrid: A by default, hold on thin non-stale evidence) — HOLD when
  the non-stale bars the seam pools after the bar number fewer than
  `SEAM_MIN_BARS` (3).
* **HB** (both) — HOLD when B or H1 would.

## Data

* PLANTED, fresh seeds never run by any design: **20261871..20261880**.
  Worlds: the gate's S7 (`part_s7`: clean / stale / early, n = 1..6, lag
  0..2) and S8 (`part_s8`: thin first sessions, m of 7 bars, c stale), and
  the break test's DRIFT worlds (`seam_drift.py`'s generator, OPEN_MULT 1.0
  and 2.0, seeds **20261881..20261883**), each with SEAM_MIN_BARS 3; the
  drift worlds also at k = 1..5 for A and the winner.
* REAL: every cached 1h / 15m `.US` series with records (214 readings),
  every as-of day 1..12, witness lag 0, 1, 2, through
  `scripts/measure_cl243_split_window.measure` with the variant patched.

## Measures (per variant)

* **wrong-adjust** — an ADJUSTED world APPLIED, or its served values changed
  other than by a hold's cut (S7, S8, drift).
* **missed-split** — a RAW world the reference applies (S7, drift) or a RAW
  world with a planted split (S8) served with its raw jump: read
  ALREADY_ADJUSTED, or not applied and not held; split into read-adjusted
  and other.
* **held** — RAW rows and ADJUSTED rows held (each a record-day); the delay
  of a correct split is RAW-held rows per world.
* **the R-CL243-2 trade** — drift worlds' served-raw (`raw_jump`) and
  `adj_wrong` at k = 1..5, A against the winner.
* **real** — any full-series reading that changes; any as-of reading that
  changes and to what; corruptions (`summarise`); held record-days per lag.

**PRIMARY OUTCOME** = wrong-adjust + missed-split, summed over S7, S8 and drift.

## Refutation rule (fixed now)

A variant V is ADOPTABLE over A only if ALL hold:
1. PRIMARY(V) < PRIMARY(A) summed over the ten planted seeds, and V is not
   worse than A on at least 8 of the 10 seeds individually;
2. REAL: 0 full-series readings change; 0 corruptions; every as-of reading
   that changes goes to PENDING (a hold), never to raw, ALREADY_ADJUSTED or
   another bar;
3. REAL held record-days rise by at most 12 per lag over A (one record
   held through its whole 12-day window);
4. DRIFT at k = 3: V's raw_jump and adj_wrong each not above A's;
5. PLANTED RAW-held rows rise by at most 25% over A's.

Among adoptable variants the lowest PRIMARY wins, ties to fewer held rows.
**Use both** (HB) is recommended only if HB is adoptable and its PRIMARY is
below both B's and H1's. **If none is adoptable, the recommendation is A**,
and the measurements say what each guard would have cost.

After the run, the winner is ATTACKED (section appended below, never edited
above): stale prints that are NOT exact repeats (jittered 1e-6); a genuine
post-split price that happens to equal a pre-split raw price; a series whose
primary will never read (before side short, so no hold is allowed); and the
winner at k = 1..5 on the drift worlds.

---

## RESULT (appended 2026-10-15 after the run; nothing above was edited — the hash above checks)

Runs: `runs/` (60 planted, 36 drift at k = 3, 18 real), the rule applied by
`analyse.py` into `result.json`.

| variant | PRIMARY | wrong-adjust | missed (read adjusted) | RAW held | drift k=3 served-raw / adj_wrong | real changes | adoptable |
|---|---|---|---|---|---|---|---|
| A  | 64,030 | 15 | 64,015 (4,882) | 30,495 | 4 / 4 | — | (baseline) |
| B  | 60,280 | 15 | 60,265 (1,132) | 34,269 | 0 / 4 | 0 | yes |
| Bs | 59,151 | 15 | 59,136 (3)     | 35,398 | 0 / 4 | 0 | **yes — the rule's winner** |
| H1 | 59,400 | 9  | 59,391 (258)   | 38,427 | 4 / 4 | 0 | no (c5: RAW held +26%) |
| H2 | 59,436 | 9  | 59,427 (294)   | 36,303 | 4 / 4 | 0 | yes |
| HB | 59,400 | 9  | 59,391 (258)   | 38,451 | 0 / 4 | 0 | no (c5) |

Every variant was not worse than A on all ten seeds. On the REAL cache NO
variant changes any reading at any lag (0 full-series moves, 0 as-of
changes, 0 corruptions, held record-days +0): none of the guards' conditions
occurs in the 214 real records. "Use both" (HB) is not adoptable.

**A LIMIT OF THIS PRE-REGISTRATION, found reading the result:** criterion 5
capped RAW holds only. ADJUSTED-series holds - a correctly adjusted series cut
for up to WITNESS_GAP + 3 sessions - were measured and not capped: drift k=3
A 12,518 -> Bs 15,724 (+26%); S8 thin sessions (attack run) 4,715 -> 9,283
(+97%). That cost is the price of Bs and is reported, not hidden by the rule.

## ATTACKS ON THE WINNER (Bs) AND THE RUNNER-UP (H2) — `attack.py`, `attacks/`, seeds 20261891..92

* **R-CL243-2's trade, drift worlds k = 1..5** (A -> Bs, served-raw):
  9 -> 0, 5 -> 0, 4 -> 0, 3 -> 0, 3 -> 0; adj_wrong 4 -> 4 at every k; RAW
  held +57 / +41 / +28 / +15 / +15. Under Bs no k serves a drifted split raw:
  the trade R-CL243-2 made stops existing, and k then only sets the delay.
* **Jittered stale prints (1e-6, not exact repeats):** H2's benefit vanishes
  - its counts equal A's exactly (read-adjusted 902, adj_wrong 0); Bs is
  unaffected (read-adjusted 0) because it reads the series' own jump, not
  stale identity. H2's gain depends on the vendor repeating a price EXACTLY.
* **A genuine post-split price equal to a pre-split raw one:** no harm to
  either (adj_wrong 0; Bs read-adjusted 3 -> 0).
* **A guard that may not hold (primary never reads):** of 28,522 seam
  decisions in those worlds, 0 had a primary that would never read - every
  guarded decision could be held.
* **What NO variant fixes:** an ADJUSTED series wrongly adjusted again inside
  the noise (15 planted rows; 4 drift rows at every k): B and Bs leave all of
  them, H2 removes 6 of 15 only while stale prints are exact repeats. There
  the series' own jump says nothing and the seam is the only reading - the
  same indistinguishability as CL-261's (a real move the size of the split
  on the record's day).

## RECOMMENDATION (prod-18) — for Hussain; not a ruling, nothing built

**Bs, for the missed-split half; A for the corruption half, stated as a limit.** Bs is the only
variant that removes the raw-split-read-adjusted failure (planted 4,882 -> 3; drift 0 at every
k), is robust to jitter, changes nothing on the real cache, and dissolves R-CL243-2's trade.
Its price is holding CORRECTLY adjusted thin/noisy series for up to WITNESS_GAP + 3 sessions
(+26% to +97% adjusted holds in planted worlds; 0 on the real cache). No candidate fixes the
corruption half reliably (H2 only for exact repeats, which jitter defeats), so a hybrid buys
nothing durable and is not recommended. If Hussain prefers no extra holds: A, as ratified.
