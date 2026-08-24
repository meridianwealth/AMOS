# Traded-universe expansion — predictions recorded BEFORE the change

Date: 2026-08-20
Ratified by: **Hussain, 2026-08-20** — traded-universe expansion authorised.
Recorded by: engineering, before any file was edited.

**Why this file exists.** ARCH-06 §46.3 requires a verdict to be PREDICTED
before a change and compared after it. This change moves scenarios from
declined to scored, which is precisely the case where a prediction written
afterwards is worthless. Written and committed before `config/system.yaml` was
touched.

---

## The change

`config/system.yaml`'s `traded_universe`: **BTC-USD** → **BTC-USD, XRP-USD**.

**Why XRP, derived rather than chosen.** Measured 2026-08-20 across the ten §8
Group A assets against BTC on EODHD daily closes:

| | XRP | next best (XLM) |
|---|---|---|
| rho vs BTC | **0.466** (lowest of ten) | 0.485 |
| history | **4,233 bars** (equal-longest, from 2015) | 4,233 |
| §46 stress episode | 95.9% max drawdown — qualifies | 96.3% |

Lowest correlation is the breadth-maximising selection and is the criterion
§43 makes load-bearing. The full ten-row measurement is in the session record;
nothing was excluded from the comparison.

**Screening status:** XRP-USD/kraken is registered `CONDITIONAL / S4 /
SCREENED`, `ruling_authority=None`, sourced to Approval Pack v1.0 §8, expiring
2027-02-20. It cannot reach APPROVED or CERTIFIED, and this expansion does not
change that.

---

## Predictions

### P1 — the tripwire fires, and that is correct
`tests/test_universe_applicability.py`'s `assert len(universe) == 1` **WILL
FAIL**. That is the designed behaviour, not a regression: the assertion's own
message reads *"The condition unblocking all ten register-gated scenarios has
been MET. They are no longer blocked and must be re-examined."*

**This is the one case where a failing test is the instruction rather than the
problem.** It is resolved by performing the re-examination it demands and
re-pinning the assertion to the new universe size — never by editing the
number alone, which would take the signal without doing the work.

### P2 — eight of the ten become scorable, two do not
Measured by reading each oracle's source for `order_size_gbp`:

* **Scorable on a multi-instrument universe alone (8):**
  `B2-1 B2-3 B2-4 C2-1 C2-2 C2-3 C2-4 G4-4`
* **Still blocked, on open item #54 (2):** `B2-2` and `G4-3` both gate on
  `order_size_gbp > 0`, and Apex places no order. The universe change does
  not reach them.

### P3 — the count, IF all eight score and pass
* scored **116 → 124**
* effective N **52.73 → 56.36** (124 / 2.2, planning basis)
* shortfall **27.27 → 23.64**
* register unchanged at **180 / 46**

### P4 — the eight may FAIL, and that is a real result
**Predicted honestly and in advance: I do not know that these pass.** Each
assumes behaviour Apex has never been exercised on — universe subsets,
cross-name correlation, concentration, breadth collapse. A failure is a
finding about Apex, not a defect in the expansion, and under §46.3 a scenario
that fails stays registered and stays failing until the failure is fixed.

The prediction that would be dishonest is "eight more passes". The prediction
recorded is **eight more SCORED**, verdict unknown.

### P5 — no already-scored verdict moves
The 116 currently scored do not read `traded_universe`. Predicted MOVED: **0**.
Any movement is unexpected and is a finding in its own right.

---

## What this change does NOT do

* Does not place an order. #54 is untouched and `B2-2`/`G4-3` stay blocked.
* Does not promote any screening record. Everything stays `S4 / SCREENED`
  with no ruling authority; nothing reaches `APPROVED` or `CERTIFIED`.
* Does not enable staking, lending, Earn, wrapping or derivatives — §8's
  spot-only conditions ride on the XRP record as they do on BTC-USD's.
* Does not resolve the two §46 tensions found this session (the stress filter
  selecting against breadth; the regime-window minimum being unsatisfiable
  above roughly a 14-day holding period). Both remain owed to §51.
