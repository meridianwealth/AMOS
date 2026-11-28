# R-F30 — a census read by its absences: the protocol lens and the reach record

*2026-10-07, session `-29`, cluster F30-LENS-REACH-STALE (fault CL-129). The
ledger addendum is the record; this note is the reasoning.*

## 1. The fault, re-verified (station 1)

`adaptive_apex/health/protocol_lens.py` `reach_of` read, in its own
docstring: *"a module on disk and in the census's unreached list is
unreached; otherwise it is in a running closure."* The census
(`adaptive_apex/health/reach.py` `survey`) wrote only the UNREACHED list and
two counts, so no reader COULD say "reached" except by absence.

MEASURED on the live tree, 2026-10-07 (census `data/health/reach.json`,
run_on 2026-10-07, written 02:30; closure recomputed by
`reach.reached_files` at ~16:00):

| Claim | Measured | Verdict |
|---|---|---|
| the row: a module born after the census is graded reached | 18 modules on disk that the census never saw (550 vs 532); **13 of them** are in no running closure and the old rule graded every one reached | HOLDS, ×13 |
| the row: P3.4 and P3.5 read UNEXERCISED via `outlier_policy.py` | reproduced exactly: *"reached by adaptive_apex/research/outlier_policy.py"* | HOLDS |
| (unstated) the other direction: unreached at census, wired since | **4 modules** (`runtime/cross_asset_regime.py`, `runtime/order_rejection.py`, `runtime/regime_exit.py`, `runtime/regime_forecast.py`; which commit wired them was not traced) read unreached and are reached | real; false-ALARM side |
| (unstated) cut off since the census | not measurable from the record — the census kept no positive list — so neither the row nor the old rule could ever see it | real by construction; simulated in §4 |
| "bounded: the nightly recomputes the census first" | HOLDS for the nightly. Every OTHER reader — the ad-hoc grade, the benchmark planter, `component_vetting` — reads whatever census is on disk | bound narrower than stated |

Two more readers make the same inference, found by reading every consumer of
`reach.json` (grep over `adaptive_apex/`, `scripts/`, `tools/`):
`component_vetting.vet_one` (*"strong_reached = [m for m in strong if m not
in unreached]"*, and its carriers include `scripts/`, which the census never
surveys at all), and `benchmark.plant_k17`'s choice of a "reached" healthy
twin. Vetting: **0 of 17** component verdicts move today. `runtime_reach`
and `field_reach` do not infer presence from the record.

## 2. The sources (station 5)

| Grade | Source | What it says, quoted from source | How it is used |
|---|---|---|---|
| A | Mokhov, Mitchell & Peyton Jones, *Build systems à la carte: Theory and practice*, J. Functional Programming 30 (2020) e11, §3.6 | correct means *"if we recompute the value of the key (using the task description and the final store), we should get exactly the same value as we see in the final store"* | the criterion: a stored census is correct only if recomputing it now would give the same answer |
| A | same, §5.2 *Verifying traces* | *"record the values/hashes of dependencies used last time, and if something has changed, the key is dirty and must be rebuilt ... If any of the hashes is different, we rebuild"* | the design: the census records the hash of what it read; a reader rebuilds on mismatch. In production use as NINJA's and SHAKE's rebuilder (the paper's Table 2, §6) |
| A | same, §5.1 *A dirty bit*, on MAKE | MAKE's dirty bit is file modification time, and *"MAKE requires that file timestamps only go forward in time, which can be violated by backup software"* | why the digest hashes CONTENT, not mtime: the benchmark COPIES the estate, and a touch without change must not read stale (plant 5) |
| A | Wickens, Rice, Keller, Hutchins, Hughes & Clayton, *False alerts in air traffic control conflict alerting system: is there a "cry wolf" effect?*, Human Factors 51(4) 2009, 446–462 | *"The high false-alarm rate does not appear to induce cry wolf behavior in the context of en route ATC conflict alerts."* (495 alerts, 45% false) | **the source that argues the other way.** If false alarms are cheap, the simplest repair — fail closed, read every uncensused module ABSENT — would do. See §3 |
| A | Salis et al., *PyCG: Practical Call Graph Generation in Python*, ICSE 2021 | **CITED AND NOT QUOTED** (already cited by `reach.py` for static reach's recall ceiling; not re-read from source here) | shapes nothing new: the repair recomputes with the SAME walker, so it inherits that ceiling and claims nothing beyond it |

No B or C source was used.

## 3. Reconciled, and why the row's own remedy was not taken

**The code** inferred presence from absence. **The vault** (row CL-129)
states the rule — *"Absence from a census is not presence in a closure"* —
and implies the remedy: an uncensused module reads ABSENT (AMBER).
**The research** says a stored result is valid only while its inputs' hashes
match, and is otherwise rebuilt (Mokhov et al. §5.2).

The three disagree on one point, and the reason is plain: the row was written
from the instance it saw (a module born unwired), so the fail-closed remedy
looks complete. It is not, on two counts measured in §1 and simulated in §4:
a module born AND wired would be a false AMBER, and a module cut off since
the census — the false-safe direction, the one that matters — is untouched by
any rule that only reads the census more strictly. Wickens et al. say a false
alarm may be cheap; that argues the false AMBER is tolerable, and it is — but
it says nothing about the cut-off, which no strictness on a stale record can
see. Only recomputing can.

Four designs were weighed (every one counted):

| Design | Born unwired | Born wired | Wired since | Cut since | Cost |
|---|---|---|---|---|---|
| P0 old: absent from unreached ⇒ reached | false-safe | ok | false alarm | false-safe | 0 |
| P1 row's remedy: positive list only | ok | false alarm | false alarm | **false-safe** | 0 |
| refuse to grade when the census is stale (UNMEASURED) | silent | silent | silent | silent | 0 — but in a tree several sessions edit all day the ad-hoc lens would almost never grade |
| **P2 verify the digest, else recompute** | ok | ok | ok | ok | 0.09 s digest; 6.3 s recompute on mismatch (measured) |

P2 is adopted. Where nothing that runs exists under the root (a fixture, a
partial copy), recomputing is impossible and P2 falls back to P1 — the
census's positive list, a file it never listed reading UNCENSUSED, never
reached. That fallback is fail-closed, which Wickens et al. say is affordable.

## 4. Break test (station 6)

`scripts/mc_f30_lens_reach.py` over **48 worlds** (seeds 7, 11, 29 and the
fresh seed from the run day; 40 modules each), real trees on disk, census by
the shipped `reach.survey`, one day of edits at rates MEASURED on 2026-10-07
(18/532 born, 5/18 of those wired, 4/258 wired since) and a cut-off rate
chosen a priori (1/50, no store records one), each stressed ×4–8 so every
world sees some. Truth is the closure recomputed after the edits.

| Reader | false-safe | false alarm |
|---|---|---|
| P0 old rule | **242** (born unwired 172, cut since 70) | 103 (wired since) |
| P1 row's remedy | **70** (cut since) | 171 (born wired 68, wired since 103) |
| P2 shipped | **0** | **0** |

Five plants, all ran, all RED: the old rule in place of the view; a digest
blind to content; the digest taken AFTER the closure while a file changes
mid-census (the shipped survey on the same mid-census change stays exact);
a fallback that counts an uncensused file reached; a digest over mtimes (a
touch without change reads stale). In every unedited world P2 reads basis
`census` — the record is used, not recomputed. The whole run twice:
identical. Artifact `artifacts/mc_f30_lens_reach.json`.

I3 requires P1's false-safe calls on `cut_since` specifically, not just any
false alarm: P0 raises false alarms too, so a false alarm alone would not
refute the row's remedy.

## 5. Before adopting it

- **Reused holdout / hindsight labels** — none: the truth in every world is
  the closure recomputed after the edits, not a label chosen with the answer
  in view; the rates set the stress, the verdict is exactness.
- **Small N per cell** — the smallest cell is `born_wired`, 68 calls.
- **Uncounted trials** — four designs, all in §3's table.
- **Cost difference** — the nightly pays nothing extra (its census was just
  taken; the digest matches unless the tree moved during the run); an ad-hoc
  grade pays 6.3 s.
- **A settled ruling re-opened** — none. `REACH_WINDOW_DAYS` (the lens
  declines a census older than two days) is unchanged: a dead census must
  stay visible, and a recompute would hide it. H68's shadow is unchanged.
  R-12 (reach AMBER only) is unchanged.
- **An existing module duplicated** — none: the recompute IS
  `reach.reached_files` over `governance/import_closure.py`, the one walker.

## 6. Rulings

- **R-F30-1 (self-resolved, PROVISIONAL, Hussain's confirm):** a stale or
  unverifiable census is RECOMPUTED by the lens, not refused (UNMEASURED) and
  not failed closed. Grounds: §3's table and §4's measurement.
- **R-F30-2 (self-resolved, PROVISIONAL):** the same view is adopted by
  `component_vetting` and the benchmark's K17 planter in this act, because
  they carry the same defect (absence read as presence) and the view is one
  function — leaving them would be a second owner of "what reached means".
  Vetting moves 0 of 17 verdicts today, measured.

**Agreement:** the code, the row and the literature agree on the RULE (absence
from a record is not presence); they disagree on the REMEDY, because the row
saw one direction of staleness. The measurement on our own tree found both
directions, the simulation shows the row's remedy leaves the false-safe one
open, and the verifying-trace design the literature replicates closes both at
a measured cost of 0.09 s, or 6.3 s when the tree has moved.
