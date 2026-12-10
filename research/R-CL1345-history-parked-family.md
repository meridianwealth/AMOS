# R-CL1345 — the theme map reads a family LIVE when it has only parked (F142 / CL-1345)

Session A3, worktree wt-A3, 2026-12-10. The row was handed from creation batch B-2026-12-10 (Hussain "yes", relayed by
amos-assistant). The R10 depth judge (group 4, `audit/handbacks/depth_judge/R10 judge scope 4 of 6 (part 1 of 2).txt`)
judged it STANDS NARROWED and marked it for BUILD. The judge's check is that a family with no progress or judged row
since its last MORE_HISTORY park reads LIVE_PARKED, with low_vol_rank and vrp_timing as the fixtures.

## 1. Route (R4)

**The claim, with its file and quote:** `adaptive_apex/research/theme_coverage.py`, `parked_families`:
`rows = [r for r in rows if r.get("kind") == kind and r.get("family")]` with `kind: str = "AUX_FEED"`, then
`newest = max(dated)` and `return frozenset(r["family"] for r, d in zip(rows, dated) if d == newest)`.

**The steps, in order:**

1. **Cached data.** The stores were read (section 5). low_vol_rank last progressed on 2026-11-10 and has parked
   MORE_HISTORY through 2026-12-09. vrp_timing has never progressed. The old reader returns `{aux_trend}` only.
2. **Docstring.** The module states the intent as *"LIVE_PARKED where every such family is parked on its data, so a
   parked family never reads as breadth"*. The reader keeps one kind and the store's single newest date, so it cannot
   meet that intent. **Answered here: the code contradicts its own docstring (R4 clause (a)).**
3. **Provenance and scope.** The AUX_FEED default dates from F13's first build, when the park store held AUX_FEED
   parks. MORE_HISTORY parks are now 405,931 of 418,395 rows.

**The step that answered:** step 2, the docstring. The defect claim survives.

## 2. Check what exists (S3, S4)

`py -3.14 tools/capability_inventory.py --check bg_progress` lists 30 modules. None reads per-family last activity
from the progress store. `family_fixes.last_fix` reads the fix register, not the stores. `rule_programme.hunt_holds`
is the pause (CL-662), already passed to `coverage`. Nothing to reuse: the reader is new, inside the module that owns
the reading.

## 3. Differential (step 4)

- **G1, the kind filter alone (the row's drafted remedy).** Would `kind=None` be enough? No. Measured: with every
  kind kept, the newest date is 2026-12-10, on which 20+ families park and progress. low_vol_rank's newest park is
  2026-12-09, so it is NOT listed. The judge reached the same reading, and the A14 challenger's code read prevails.
- **G2, the newest-date rule.** One global date cannot express "this family has done nothing else since". That needs
  each family's own newest park against its own newest progress.
- **G3 (alt), a missing progress source.** Is the progress store blind to these families? No. low_vol_rank has 112
  family-tagged progress rows, the newest dated 2026-11-10. The data is there; the reader does not look.

The evidence separates them: G1 alone leaves the fixture LIVE. G1 and G2 together read the fixture PARKED.

## 4. Gap (R3)

**Missing:** a per-family reading of "parked since it last progressed", over every data-park kind, point in time.
**What the system does today in its absence:** `tools/breadth.py coverage` lists low_risk as LIVE, running
[low_vol_rank], though no low_risk cell has progressed since 2026-11-10. The same reader also reads aux_trend as
PARKED, because it parked AUX_FEED on 11-06 (the newest AUX_FEED date), though it has progressed since (2026-11-21).
That is a false park in the other direction, which the row did not name.

## 5. Measured on our stores

Measured on this tree's code against the live stores, read-only:
`research/cl1345/measure_cl1345.py C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod <day> research/cl1345/measure_<day>.out.json`.
Derived from data: `data/loop_state/bg_parked.jsonl` (418,395 rows; 372,472 carry a family) and
`data/loop_state/bg_progress.jsonl` (~115 MB, family-tagged rows only).

| as of | old reader | new reader (family: last progressed) | theme states moved |
|---|---|---|---|
| 2026-12-09 | {aux_trend} | abnormal_day_momentum never; abnormal_rise_fx 12-08; intraday_momentum never; low_vol_rank 11-10; opex_week 11-20; vrp_timing never | low_risk LIVE -> LIVE_PARKED |
| 2026-12-10 (pass in flight) | {aux_trend} | the above plus abnormal_drop, abnormal_fall_fx and lead_lag, each last progressed 12-09 | low_risk LIVE -> LIVE_PARKED |

Only low_risk moves state, because every other theme keeps at least one family that progresses. vrp_timing is
parked, but regime_fragility stays LIVE through aux_extreme (last progressed 2026-12-09, as the row says).

## 6. Classification (step 6)

This is a read-side view: `tools/breadth.py coverage` is its only consumer, and it prints. The change touches no
money, no venue order, no universe and no compliance, and it is no §51 or §46.3 amendment. Nothing append-only is
rewritten, nothing is sent outside, and no NEW NUMBER enters a decision path: the rule compares two dates and has no
threshold. **eng; no ruling.**

## 7. Pre-mortem (step 7)

Assume a month from now this failed. Why?

- **(a) The store moved its date field.** Progress rows without `data_as_of` fall back to `t`, which a test pins.
  Park rows without `run_on` fall back to `date`.
- **(b) A pass in flight reads families parked.** This is measured (section 5: three extra families on 12-10, each
  one day behind). It is a LIMIT, stated in the docstring. It errs toward PARKED, the side on which breadth is never
  overstated. The summary names each family's last-progress day, so a one-day lag reads apart from a month.
- **(c) A legacy progress row with no family counts for nothing.** Old `cell|effect` rows (no family, no date) are
  skipped. A family tagged only on legacy rows would read never-progressed. Measured: every family in the park store
  carries tagged rows or none at all. low_vol_rank's 112 rows are tagged.
- **(d) Cost.** The reader scans ~115 MB. Lines naming no family are skipped before parsing, and the measured run
  took under a second per store read on this machine.

## 8. Research (step 8), graded

No external literature decides this. It is a read model over our own append-only stores, so the decision rests on
our measurement (section 5, grade D in the figure-provenance scale). The sources below bear on the design only.
They are cited, not quoted: none was re-fetched for this build note, which is not an ask.

| Grade | # | Source | Seller / standing | Bears on |
|---|---|---|---|---|
| A | S1 | Snodgrass, *Developing Time-Oriented Database Applications in SQL* (1999), valid-time "as of" queries | academic text | Read every row as of a day: rows dated after `as_of` are invisible. The view is point in time, so a past day reproduces |
| B | S2 | Kleppmann, *Designing Data-Intensive Applications* (2017), derived data and stream joins | sells the book and training | A derived view must be recomputable from its logs. Here it is recomputed from both stores on each call; no cache is kept |
| B | S3 | Fowler, "Event Sourcing" (martinfowler.com, 2005), snapshots | consultancy | ARGUES THE OTHER WAY: replaying a large log on each read is costly, and a snapshot or per-key index is preferred. Not taken now: measured cost under a second, one human-run consumer. Recorded as the route if the store grows by an order |

## 9. Reconciliation (step 9)

**Code** (what runs): one kind, one global newest date. **Vault** (what was ruled): the module's own intent (F13,
addendum 533 R1 context), and the judge's check. **Research:** an as-of read over the logs (A), recomputed rather
than cached (B), with an index as the scale route (B, against).

They disagree because the code carries a **stale assumption**: it was written when the park store held AUX_FEED parks
alone, so "the newest AUX_FEED day" was a fair proxy for "parked now". MORE_HISTORY parks, written beside progress on
most days for most families, broke the proxy. The reconciled picture: a per-family comparison, every kind, as of a
passed-in day.

## 10. Simulation leg (step 13)

No figure, threshold or policy of a decision moves. The rule compares two dates per family, and its consumer prints.
No `mc_` script is owed. The replay of old against new on the live stores, two days, is section 5.

**Simulation leg (planted run):** tests/test_cl1345_history_parked_family.py, with the live-store replay
`research/cl1345/measure_cl1345.py` (`research/cl1345/measure_2026-12-09.out.json`,
`research/cl1345/measure_2026-12-10.out.json`).

## 11. Contract (step 11)

- **Goes quiet:** CL-1345. `tools/breadth.py coverage` no longer lists low_risk LIVE while low_vol_rank has only
  parked since it last progressed.
- **Must NOT move:** HC.breadth.record (the yearly breadth record, `adaptive_apex/health/breadth_schedule.py`), which
  does not read this reader. Every other theme state as of 2026-12-09 (measured: only low_risk moves).
  `tests/test_f13_breadth_and_theme.py` (incl. `test_parked_families_reads_the_newest_park_date`, the old reader
  kept unchanged), `tests/test_cl662_breadth_pause.py` and `tests/test_cl247_vocabulary_decision.py`.
- **By:** this build's commit.

## 12. Build (step 17)

`adaptive_apex/research/theme_coverage.py`:
- `history_parked(root, *, as_of)` returns family -> the last progress day ("" for never), over every park kind, per
  family, point in time.
- `_family_rows` skips lines naming no family before parsing.
- `coverage` accepts that mapping and carries `families_parked_since` (in `as_dict` too).
- `summary_lines` prints "(<family> last progressed <day|never>)".
- `parked_families` is kept unchanged with a dated note (its pinned test stands).

`tools/breadth.py`: `_parked(as_of)` feeds `cmd_coverage`, on the day the tool is asked.

**What the mechanism does that the check does not require (R3):**
- It reads every data-park kind, not only MORE_HISTORY.
- It cures the opposite false park too (aux_trend).
- It names the day each parked family last progressed, so a pass in flight reads apart from a stale family.
- It is point in time, so a past day's map reproduces.

**Plant and twin:** `tests/test_cl1345_history_parked_family.py`, 9 tests. The plants are
`test_plant_a_family_that_only_parks_reads_parked_with_its_last_progress` and
`test_plant_low_risk_reads_live_parked_not_live`. The twin is
`test_twin_a_family_that_parks_and_progresses_on_the_same_day_stays_live`. On HEAD 372be4a3's code, 9 of 9 are RED
(no reader). On the fix: 9 passed, and with the neighbouring theme tests 61 passed of 61 collected.

## 13. Break-test (step 14)

- **Reused holdout and hindsight labels:** none. No fit, no label, only dates read as of a passed-in day.
- **Small N per cell:** n = 29 families in the park store, all read. The fixture is two families; the replay covers
  all.
- **Uncounted trials:** none; no trial is run or judged.
- **Cost differences:** none; no cost is read.
- **A settled ruling it re-opens:** none. CL-662's pause path is unchanged (its tests pass). The vocabulary
  decisions (CL-247) are untouched.
- **An existing module it duplicates:** none (section 2). The old reader is kept for its pinned test, not as a
  second path for the map.

**Agreement:** code (the docstring's intent), vault (the judge's check, low_vol_rank and vrp_timing) and the store
measurement agree that both fixture families are parked and that low_risk is not breadth. **They disagree in one
place:** the judge's check names MORE_HISTORY. The build reads every data kind, because the store measurement shows
AUX_FEED, FIELD_VOLUME and CLEAN_SERIES parks carry families too, and that the old reader's AUX_FEED-only view
falsely parked aux_trend. The disagreement is in scope (wider), not in direction.
