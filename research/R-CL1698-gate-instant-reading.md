# R-CL1698: the integrity gate reads `ts` as a UTC instant, never host-local (F292-EVIDENCE-EXPIRY-TEXT-TIME: CL-1698)

Session A1, worktree wt-A1, 2026-12-25. Cluster F292-EVIDENCE-EXPIRY-TEXT-TIME (dispatched 2026-12-24 from batch
B-2026-12-24a). CL-1698 was logged by this session through the door while building CL-1245 (ledger addendum
2080, `research/R-CL1245-evidence-expiry-instants.md` sections 3 and 8). Built on 2e5b6d50a.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/runtime/data_integrity.py`, `DataIntegrityGate._epoch`,
on 2e5b6d50a: `return _dt.datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()`, then the fallback
`return float(as_of_date(text).toordinal() * 86400)` under the comment *"Date-only strings are legitimate on a
daily feed. Falling back to the date parser keeps them comparable, at day resolution"*.

1. **Our own cached data.** `research/data/R-CL1245/interpreter_checks.txt` (A1, 2026-12-25): a naive or
   date-only July value reads -3600 s from its UTC instant, a December one 0 s, on host zone GMT Standard Time.
   Re-measured over fifteen forms and three readers: `research/data/R-CL1698/forms_on_head.py` / `.txt`.
2. **The failing thing's own docstring.** *"Accepts the epoch seconds the replay path produces and the ISO
   strings the live path produces, because both reach this gate and refusing one of them as malformed would be
   this gate inventing a fault."* It names no zone rule and no date-only rule. The date comment describes a
   fallback that `fromisoformat` never lets a bare date reach (Python 3.11+ reads `'2026-07-01'` as a naive
   midnight).
3. **Provenance and its scope.** The fallback came from the first version, which routed every ISO string
   through `as_of_date` (the docstring's own history). Its scope was ISO text; it was never meant for numbers.
4. **Who consumes the value.** `evaluate` compares it with the decision clock (`FUTURE_TIMESTAMP`, against
   `RuntimePipeline._gate_now`, F345 / CL-1580) and with the stream's last `ts` (staleness, `FROZEN`). The
   pipeline's evidence expiry pass reads the same `ts` through `evidence_ledger.evidence_instant` (CL-1245),
   and `pipeline.py` raises when that reader refuses a value the gate reads.
5. **The store that records what happened.** No live store holds a gate verdict on an offsetless `ts`: the
   live broker is `kraken` (`config/system.yaml` `broker.name`), whose connector stamps epoch floats. A grep of
   `data/**.jsonl` in the live tree for `FUTURE_TIMESTAMP|FIELD_MALFORMED` found only governance stores.
6. **The ledger.** Addendum 2080 logged the row and ruled nothing about it.

**Answered at step 1, and it widened at step 4.** Besides the host-local reading the row names, the dead date
fallback is LIVE for numeric TEXT: `'1767000000.5'` reads 63,902,649,600 (ordinal days times 86,400, the year
2025 in a unit that is not an epoch), so under a clock any such bar is future-stamped. **No production feed sends
one to the gate.** IBKR's connector builds numeric text (`connectors/ibkr_adapter.py:136`, `ts =
row.get("_updated") or row.get("timestamp") or str(time.time())`), but only into `quote["ts"]`: the event's
top-level `ts` is then overwritten by `contracts/origin_time.stamp` (`ORIGIN = "ts"`), a float in seconds
(`venue_time_ms` converts `_updated`'s milliseconds). Read before claiming an exposure; a draft fault on the
IBKR path was withdrawn on that reading, before the door. Clause (b) does not apply: the steps answered.

## 2. Check what exists (S3)

Four readers of one `ts`-like value exist, each answering leniently and differently (measured in
`forms_on_head.txt`):

| reader | date-only | naive time | numeric text | aware datetime |
|---|---|---|---|---|
| `DataIntegrityGate._epoch` (HEAD) | host-local midnight | host-local | ordinal days * 86400 | refused |
| `evidence_ledger.evidence_instant` (CL-1245) | 00:00 UTC | refused | refused | its instant |
| `series/provenance._timestamp_seconds` | 00:00 UTC (and naive midnight) | refused | a number, unit from the sidecar | n/a |
| `runtime/live_bot.LiveBot._epoch` | 00:00 UTC | read as UTC | seconds, or ms when > 1e11 | n/a |

`tools/capability_inventory.py --check "parse instant"` and `--check timestamp` found no shared strict reader
(section 2 of the CL-1245 note). **Two owners already state the date-only rule, 00:00 UTC, and refuse a naive
time:** `evidence_instant` and `provenance._timestamp_seconds` (*"A NAIVE datetime is REFUSED rather than
assumed UTC"*). The breadth replay applies the same date rule (`replay/breadth_replay_adapter._date_to_epoch`).
The gate is built on `evidence_instant`, the reader the pipeline already applies to the same `ts`, rather
than on a fifth.

## 3. Differential

- **G1 (taken):** the gate has no stated instant rule; it borrows the host's zone for any value without an
  offset, and its fallback reads numeric text in a non-epoch unit. Evidence: every row of `forms_on_head.txt`
  where the gate differs from both strict owners is an offsetless or numeric-text value, and nothing else.
- **G2 (rejected):** "the producers should all send epochs or offset ISO". True of every production producer
  censused (Kraken, the replay adapters, the scenario builders), so G2 would explain why nothing has gone wrong
  live. Evidence against it as the gap: the gate is the boundary that judges a feed's time, and its reading
  changes with the machine's zone setting, which no producer can fix. The IBKR connector, which looked like a
  numeric-text producer, is not one at the gate (section 1).
- **G3 (rejected as this row's gap, recorded):** the pipeline's two readers disagree (R4 (a)). That is a
  consequence of G1: once the gate reads through `evidence_instant`, they cannot disagree on any non-numeric
  value, and for finite numbers both read epoch seconds.

## 4. Gap (R3), and the measurement on our stores

**What is missing:** a rule at the gate for which instant a `ts` with no offset names, and a refusal of a value
that names none.
**What the system does today without it:** it reads such a value in the host's zone (one hour early from late
March to late October on this host, correct in winter), and it reads numeric text as ordinal days.

Measured on this tree (derived from constructed fixtures, `research/data/R-CL1698/forms_on_head.txt`, HEAD
2e5b6d50a, Python 3.14.3, GMT Standard Time): `'2026-07-01'` reads 1,782,860,400 against a UTC instant of
1,782,864,000; `'2026-07-01T08:00:00'` and `'2026-12-02T08:00:00'` are both read (host-local); `'1767000000.5'`
reads 63,902,649,600; `'1767000000123'` is refused; an aware `datetime` is refused. No production feed was
observed sending an offsetless or numeric-text `ts` to the gate (section 1 step 5).

**What the mechanism does that the check does not require (R3):** the row asks only that the July and December
readings agree. The build makes the gate and the evidence ledger one reader, so a feed can no longer be passed
by one and refused by the other. It refuses numeric text, which no plant of the row's own named the defect for,
instead of guessing its unit. It reads an aware `datetime` instead of calling it malformed, and it gives
`evidence_instant` its typed refusal for an epoch the platform cannot represent. That last one was a raw
`OSError` that escaped `process_market_event` past the pipeline's typed catch, a defect in this session's
CL-1245 build ea26e0898, found and fixed here.

## 5. Classification

Not money, not a venue order, not the universe or compliance, not a section 51 or 46.3 amendment, not an
append-only rewrite, not an external send. **No new number enters a decision path.** The date-only rule
(00:00 UTC) is carried from two existing owners, and the refusal of a naive time from the same two. Engineering
proceeds. No self-resolved reading is declared: the build adopts a rule the code already states twice.

## 6. Pre-mortem

Assume this failed in a month. Why?

1. **A feed that sends naive times is now refused at the gate.** Census of every producer that builds a
   pipeline `market_event` (grep for `"ts":` under `adaptive_apex/` and `scripts/`): Kraken (epoch float),
   replay (`csv_replay_adapter` and `breadth_replay_adapter` give epochs, `aligned_series_replay` gives epochs),
   the scenario builders (offset ISO or 'Z'), `run_paper_bot` ('Z'). None sends a naive time. Consequence if
   one appears: FIELD_MALFORMED with its reason, visible, and not a silent shift.
2. **A connector sends numeric text.** It is then refused as FIELD_MALFORMED, with its reason. On HEAD the same
   bar was FUTURE_TIMESTAMP under a clock. None does today: IBKR's top-level `ts` is restamped as a float by
   `origin_time.stamp` (section 1). `order_race_harness` builds `str(1000 + tick)` but hands it to its own
   always-trade pipeline, which runs no gate.
3. **A daily bar's instant is its CLOSE, not its date's start.** `series/series_clock.anchor_close_utc` puts a
   `.CC` daily close at 00:00 UTC of D+1. The gate's readings are for ordering and the future check. Start of
   day keeps every date-only series monotonic, and agrees with the replay adapters that already convert date
   bars at UTC midnight before the gate sees them. It is stated as a LIMIT (section 11), not a closing time.
4. **A finite number the platform cannot represent.** Kept on the number path, unchanged: the gate returns it
   as the number it is (no `datetime` round-trip, so no microsecond rounding and no Windows OSError on negatives
   or millisecond values). The pipeline's evidence pass now refuses it by type.

## 7. Research, graded

| Grade | Source | Full text read | What it says that bears on this |
|---|---|---|---|
| A | Python 3 `datetime` documentation, "Aware and naive objects" | yes, verbatim for that section (read for CL-1245, `research/R-CL1245-evidence-expiry-instants.md` section 7) | *"A naive object does not contain enough information to unambiguously locate itself relative to other date/time objects."* Decided the refusal. |
| D (own measurement) | Python 3.14.3 on this host, `research/data/R-CL1698/forms_on_head.py` / `.txt` and `research/data/R-CL1245/interpreter_checks.txt` | n/a | `timestamp()` on a naive value reads it in the host zone (-3600 s in July, 0 s in December). `fromisoformat` reads a bare date as a naive midnight. `fromtimestamp` raises OSError for 1767000000123 and OverflowError for 1e20 on Windows. |
| NOT USED (argues the other way) | ISO 8601-1:2019, local time with no UTC designator | no (paywalled; not fetched) | The standard treats a time with no designator as LOCAL time, which licenses a local reading. It is not relied on: "local" there is the writer's zone, which the gate cannot know, and the host's zone is not the writer's. Full text asked of amos-assistant in the hand-off. |
| NOT USED | RFC 3339 section 4.3 | summary only (CL-1245 note) | "-00:00" means an unknown offset. Carried as CL-1245's LIMIT. |

No B or C source was used. Decided on A and D.

## 8. Reconciliation

- **Code** (what runs): four readers, four conventions (section 2). The gate's is the only one that depends on
  the host.
- **Vault and ruling** (what was intended): the row names the gate's own comment, a date-only feed is
  legitimate and comparable at day resolution. That intent stands. It was never built, because the branch
  that carried it is unreachable for a date. *Why code and vault disagree:* **an unbuilt intent**, hidden by
  an interpreter change (`fromisoformat` began accepting bare dates).
- **Research** (what is known): a naive value is not an instant (A). ISO 8601's "local" reading would need the
  writer's zone, which the gate does not have.
- **Contradictions carried (R4 (a)):** `live_bot.LiveBot._epoch` reads a naive ISO value as UTC and numeric text
  by a 1e11 millisecond heuristic, for journal and round-trip times, not for the gate. A fourth convention in
  one process is a finding. It is not changed here: it decides no bar, and its heuristic is a number this build
  would not add to a decision path. `cost_registry.as_of_date` returns an aware stamp's own-offset date, which
  is defined and host-independent, and it serves cost resolution. It is left unchanged. The gate's
  corporate-action attribution (`_attribute`) keeps `as_of_date`: an ex-date is an exchange-local date, and
  the UTC date would be wrong for a late US bar. `session_calendar.state_for` reads a naive moment as UTC; such
  a bar is now refused at the gate first.
- **No second defect.** A draft claim that the IBKR connector feeds the gate numeric text was withdrawn before
  the door: `origin_time.stamp` writes the top-level `ts` as a float (section 1). The numeric text stays in
  `quote["ts"]`, which `live_bot` records as `quote_ts` and the gate does not read.

## 9. Simulation leg

No figure, threshold or numeric policy moves, so no `mc_` gate is owed under step 13. The policy that moves is
which values count as instants. It is enumerated, not sampled, in the test file: date-only (summer and winter),
naive time (summer, winter, midnight), numeric text (seconds, small, basic-date), bool, aware and naive
`datetime`, offset ISO forms, finite and non-finite numbers, unreadable text, a sixteen-form agreement check
against `evidence_instant`, the gate's FIELD_MALFORMED verdict, a mixed epoch/date stream on one symbol, the
future-check boundary at the clock, and unrepresentable epochs. Every scenario the research covers is decided or
stated as a LIMIT.

**Simulation leg (planted run):** tests/test_cl1698_gate_instant_reading.py (an exhaustive case list, not
sampled; no figure moves, so no mc_ gate)

## 10. Plants, build, proof

`tests/test_cl1698_gate_instant_reading.py`, 17 collected.
- On HEAD 2e5b6d50a: 10 RED plants and 6 GREEN twins (`research/data/R-CL1698/plants_on_head_2e5b6d50.txt`,
  10 failed, 6 passed). The clock-boundary case passed on HEAD, so it is a twin, renamed before the run was
  recorded.
- The eleventh plant (`test_plant_evidence_instant_refuses_an_unrepresentable_epoch_by_its_own_type`) was written
  after the gate fix and run RED before the `evidence_instant` fix (1 failed).
- Built: 17 passed. With `tests/test_cl1245_evidence_expiry_instants.py`, `tests/test_data_integrity_gate.py`
  and `tests/test_cl1580_pipeline_threads_gate_clock.py`: 77 collected, 77 passed.
- Focused set (`py -3.14 tools/suite_time.py focused --paths` the three changed paths `--run`): 283 collected,
  283 passed, 14 test files, no live-state test in the set (`research/data/R-CL1698/focused.txt`). It started
  before two docstring-only edits (the IBKR retraction); the 77-test neighbour set was rerun after them.
- Blind read (step 16): not owed. The row is not in the fix-loop queue, so it is not in its top quarter.

## 11. Break-test (step 14)

- Reused holdout: none, nothing was fitted.
- Hindsight labels: none.
- Small N per cell: none, nothing is estimated.
- Uncounted trials: one design. Two others were considered and rejected: reading naive as UTC (live_bot's
  convention; rejected because a whole-hour error then shifts every bar equally and is invisible, which is
  provenance's stated reason), and reading numeric text as seconds (rejected because its unit is undeclared:
  IBKR's `_updated` is milliseconds and its fallback is seconds, which is why `origin_time.venue_time_ms` exists).
- Cost differences: none, no cost path. `as_of_date` is untouched.
- A settled ruling it re-opens: none. The date-only rule is CL-1245's and provenance's, carried as written.
- An existing module it duplicates: none. It reuses `evidence_instant` and adds no reader.

**LIMIT 1:** a date-only `ts` reads as the START of its UTC day, not its close
(`series/series_clock.anchor_close_utc`). For a daily bar consumed live, the future check therefore admits it
from 00:00 UTC of its date. That is the same as HEAD in winter, and one hour later than HEAD in summer.
**LIMIT 2:** "-00:00" is read as a zero offset (CL-1245's LIMIT, carried).

**Agreement:** all three legs AGREE that the gate's reading must not depend on the host: the code's two strict
owners state UTC midnight for a date and refuse a naive time, the A source says a naive value locates no
instant, and the measurement shows the host's zone moving the reading by the season. They DISAGREE in one
place. ISO 8601's local-time reading (not read in full) would license a local interpretation, and live_bot
already reads naive as UTC. The gate takes neither: the first needs a zone the gate does not have, and the
second hides a whole-hour error. That disagreement is recorded, not resolved by assumption.

### Break test F292-EVIDENCE-EXPIRY-TEXT-TIME#2
- attack the check's own claim :: `research/data/R-CL1698/breaktest_checks.py` / `.txt` item 1: the agreement test's claim (the gate and `evidence_instant` give one answer) attacked over 58,824 generated forms against a hand oracle (`calendar.timegm`): gate wrong 0, disagreement 0
- include files I did not write :: `tests/test_data_integrity_gate.py`, `tests/test_cl1580_pipeline_threads_gate_clock.py` and `tests/test_cl1245_evidence_expiry_instants.py` pass (77 of 77 with this file); `adaptive_apex/runtime/window_continuity.py:89` reads through the gate's `_epoch` and follows it by design (its docstring defers the verdict to `data_integrity`)
- vary the world size :: `research/data/R-CL1698/breaktest_checks.txt` item 1: every month of 1971-2099, days 1 and 28, offsets -12:00 to +14:00 in 105-minute steps, with fractions, date-only and naive forms
- try the obvious fix and show it is wrong :: `research/data/R-CL1698/breaktest_checks.txt` item 4: reading naive as UTC (`live_bot.LiveBot._epoch`'s convention) reads '2026-07-01T08:00:00' as 1782892800.0 while `evidence_instant` refuses it, so the pipeline's typed raise at `adaptive_apex/runtime/pipeline.py:1598` would fire on a bar the gate passes
- run it where I did not write the tests :: `research/data/R-CL1698/focused.txt` (283 collected, 283 passed, 14 files, the store-write census and the decline-staleness tripwire among them)
- reproduce on the unchanged code first :: `research/data/R-CL1698/plants_on_head_2e5b6d50.txt` (10 plants failed, 6 twins passed on 2e5b6d50a) and `research/data/R-CL1698/forms_on_head.txt`
- walk it on the AST, not on a string :: `research/data/R-CL1698/breaktest_checks.txt` item 7: 7 `._epoch(` callers outside the gate (one reads the gate's: window_continuity; live_bot's and alerts' are other modules' readers); 3 `fromisoformat(...).timestamp()` sites remain, all in `adaptive_apex/governance/` tooling (hook_liveness, red_cause_probe, stall_reader), none in a decision path, recorded and not changed
