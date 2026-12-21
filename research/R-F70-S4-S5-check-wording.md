# R-F70-S4-S5 — two §46.3 check changes to `scripts/mc_f70_data_acts.py`: S4's intraday clause and S5's ".US DAILY never touched"

*Session A7, F70-DATA-GAP-OPEN-ITEMS, 2026-12-21. Asked by amos-assistant the same day: each check change
rides on a READY build ruling (R-CL1114-1, R-CL1442-1) but is its own §46.3 act, with its own evidence,
never taken in a build's act (R3). This note runs the four steps for both. It changes no check.*

**The two checks, verbatim from the gate's docstring (`scripts/mc_f70_data_acts.py`, at 23ba363d):**

- **S4:** *"where the noise rule alone decides (daily, or a factor too small for the witness), a raw
  split DEEP under the noise line (nominal z under a quarter of NOISE_K: two deviations, which no data
  separate from noise) is never applied at a guess; the series comes back unchanged."*
- **S5:** *"the data layer: no record file -> the raw series, a corrupt record file -> the raw series and
  no exception, a confirmed record -> adjusted; and a .US DAILY series (the vendor's adjusted close) is
  never touched."* In code (`part_s5`), the last clause is `md._split_adjusted("PLANT.US", series) ==
  series`: byte-identity.

**Why each is in question.** S4's scope names "a factor too small for the witness"
(|log ratio| < `WITNESS_MIN_LOG`) as a place the noise rule ALONE decides. Round 5d's located witness
step (built behind `LOCATED_STEP = False`, 6ffc3806, R-CL1114-1) is a witness reading of exactly those
factors, so the premise moves under the build; with the step on, S4 is RED. S5's last clause guards
seed 739539 (a ratio applied to an adjusted daily writes a false jump). The CL-1442 cut (built behind
`CUT_SERVED = False`, c02ff031, R-CL1442-1) applies no ratio but withholds history, which is not
byte-identity; with the cut served, S5 is RED (10 of 11 invariants, seed 20261013).

**Simulation leg:** scripts/mc_f70_data_acts.py (the gate whose two checks are under test; the wording gate that scores them is committed alone after this note's pre-registration)

**Basis carried in** (graded and re-fetched in research/R-CL1114-1-located-witness.md section 2, quoted
here, not re-read; this note's own sources are step 2):

| Grade | Source | URL | Read | Quote |
|---|---|---|---|---|
| B | EODHD, Intraday API documentation (EODHD sells the data) | https://eodhd.com/financial-apis/intraday-historical-data-api | full page (CL-1114 note) | *"EODHD does not retroactively adjust historical intraday prices for later stock splits or dividends"* |
| B | EODHD, EOD API documentation (EODHD sells the data) | https://eodhd.com/financial-apis/api-for-historical-data-and-volumes | full page (CL-1114 note) | *"adjusted for both splits and dividends"* |

## 1. Step 1: every option broken alone on our stores

Every figure below is measured on this tree's code (23ba363d) against the live cache, read-only, or read
from records already committed, each named.

### S4

**Options.**
- **S4-A, keep.** Small intraday factors are never applied, whoever decides.
- **S4-B, narrow to "where no witness reading decides"**, and a factor a witness reading decides must
  be applied exactly (S1's standard carried to it).
- **S4-C, drop the intraday clause.** S4 covers daily series only.

**On the live store** (`research/s4s5/measure_s4_live.py` over round 5d's live reading,
`research/cl1114/measure_o5d.out.json`: 738 intraday series, 34 records the step applies). **29 of the
34 are inside S4's scope** (|log ratio| < 0.1: ratios 1.1 x8, 1.04 x4, 1.05 x4, 1.025 x2, 1.021 x2,
1.061 x2, 0.9535 x2, 1.046 x2, 1.048 x2, 1.02 x1). On HEAD all 29 read UNDISCRIMINATED by the noise
rule and are served raw. Round 5d moved no other value on any of the 738 series (`moved` 0).
- **S4-A** bars all 29: the step is barred from nearly every record it exists to fix.
- **S4-B** lets the 29 through when each is decided by the witness step and exact. It also lets
  through anything else a witness reading decides at those factors, which is where it breaks (below).
- **S4-C** lets the 29 through and drops the bar on a small intraday factor whatever decides it,
  including a guess by the noise rule. That is the failure S4 was written to catch.

**On the planted worlds** (records already committed, not re-run here):
- `mc_f70_data_acts.py` S4 with round 5d on, seeds 20261223 and 20261224 (research/R-CL1114-1-located-witness.md
  section 29): 54 of 150 small-split rows each are APPLIED, and every one is exact
  (`research/cl1114/read_s4_exact_run78.out.txt`). S4-A reds all 54. S4-B and S4-C pass them.
- **W3** in the same gate runs: a series that is split-adjusted but NOT dividend-adjusted, carrying a
  cash dividend of about |e| on one record. **Up to 108 of 200 worlds are step-applied at ratios
  1.02-1.1** (both runs), and 0-1 at 1.2 and above. Each is a WRONG application: the step reads the
  dividend as the split. S4-A bars them. **S4-B lets them through** whenever the witness step decides
  them and the applied factor is the record's own (the "exact" test reads the record, not the truth).
  S4-C lets them through too. The vendor states intraday is never adjusted, and the live cache holds no
  such series (CL-1114 note, sections 5 and 7), so on today's store W3 is a stated limit, not an
  observed failure.

**What breaks.** S4-A is the status quo and is broken by the 29 live records it would keep raw. S4-C is
broken by its own purpose: it drops the noise-rule bar. S4-B survives the live store but, worded as
"exact against the record", cannot tell a W3 dividend from a split. A wording that keeps S4's bar
wherever the witness itself could be a dividend-only move (|e| near a dividend's size) is needed, or
S4-B carries W3 as its declared residual.

### S5

**Options.**
- **S5-A, keep.** A `.US` adjusted daily is served byte-identical.
- **S5-B, "no ratio applied".** Every served row is a row the vendor served (a subset), so no
  value is ever rescaled.
- **S5-C, S5-B plus "a withheld prefix is declared, and cut only at a split record's bar".** The
  reader's record names the break, its z, its state and its reference, and the first served bar is a
  record's bar.

**On the live store** (`research/s4s5/measure_s5_live.py`, `adjusted_source.resolve` over 826 stems with
a split file, the cut switch read both ways; output `research/s4s5/measure_s5_live.out.json`):
27 stems break and 26 are cut.
- **S5-A reds all 26** (none byte-identical).
- **S5-B passes all 26** (every served row is a vendor row).
- **S5-C passes all 26** (each is declared and cut at a record's bar).

**What each would let through.** Of the 26 cuts, **20 rest on an UNREFERENCED break**: no second
reference on our side confirms the vendor error. 3 are confirmed by the ratio, 2 by a kept vintage and
1 by the intraday series. Under S5-B or S5-C, an unreferenced cut is served. That costs withheld
history, never a false return: the CL-1442 note's arm (a) versus (b), a question for R-CL1442-1, not
for S5. Planted cases, to be scored in the gate:
- **P739539**, a ratio applied to a `.US` adjusted daily: all three wordings catch it (values rescaled).
- **A cut at a NON-record bar**: S5-A and S5-C catch it; **S5-B misses it**.
- **An undeclared cut**: S5-A and S5-C catch it; **S5-B misses it**.
- **The CL-1442 cut, healthy**: S5-A raises a false alarm; S5-B and S5-C pass it.

**What breaks.** S5-A cannot coexist with any served cut. S5-B is broken by two plants it cannot see.
S5-C survives the live store and every plant named here.

**Four-step: step 1 of 4**
