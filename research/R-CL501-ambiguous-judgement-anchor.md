# R-CL501 — a judgement day that held two vintages is an ambiguous anchor, and the reading says so (CL-501)

*Session prod-c5, 2026-11-03. Cluster F16-PAPER-AND-FORWARD-EVIDENCE (F16#3), fault CL-501 (logged by prod-f7 in its
CL-484 fold, K06, "Needs a ruling: no"). Module `adaptive_apex/testing/holder_restatement.py`; gate
`scripts/mc_cl501_anchor_ambiguity.py`; tests `tests/test_cl501_anchor_ambiguity.py`.*

## §0 — Pre-registration (written 2026-11-03 by prod-c5, BEFORE the gate first ran)

**The gap (R3).** `anchor_for`'s VINTAGE_AT_JUDGEMENT branch: *"before = [v for v in ok if str(v.get("fetched_on")
or "") <= judged_on]"*, then *"rec = before[-1]"* — the LAST admissible vintage on or before the judgement day.
When that day holds two distinct vintages the judge read one of them, the row carries no time to say which (no F09
record block on a pre-CL-484 hold row), and the reading anchors on the last without saying a choice was made.
**What the system does today in its absence:** every later reading of such a holder — INTACT, RESTATED_REPRODUCED,
the located years — is measured from bytes the judge may never have read, and reads as a record. prod-f7 measured
161 of 204 hold rows judged 2026-10-29 with two distinct digests that day.

**The proposal.** The anchor carries the judgement day's distinct vintages as `candidates` (ledger order) and
`ambiguous`. `history_change` locates today's file against EVERY candidate: where all agree on the kind, that is the
change (the ambiguity made no difference, and the row says so); where they disagree, the change reads
`AMBIGUOUS_ANCHOR` with each candidate's kind, and the reading never reads INTACT or RESTATED_REPRODUCED on it —
its verdict is UNMEASURED for the history question, the forward evidence carried beside it unchanged (a forward
divergence still reads DIVERGED: it does not depend on the anchor). Applied only to VINTAGE_AT_JUDGEMENT; JUDGED
names its digest and EARLIEST_RECORDED is not a judgement-day choice.

**Worlds** (seeded; a holder judged on day J; the vintage ledger holds 1-3 distinct vintages on J — a later same-day
fetch that EXTENDS the series, CORRECTS its newest bar, or re-scales its history — and the judge read one of them,
chosen at random; then 0-20 later days of fetches, with or without a later restatement). Truth: today's file located
against the vintage the judge ACTUALLY read.

**Arms.** B0 the status quo (`before[-1]`); B1 the proposal.

**Adoption rule (fixed now):** B1 is adopted only if ALL hold on both fixed seeds and the fresh one —
- **K1 never a confident wrong history** — B1's INTACT / RESTATED_REPRODUCED verdicts agree with truth in every
  world (0 wrong); B0's disagree in at least one world a seed (the gap is real).
- **K2 nothing changes where there is no choice** — on worlds whose judgement day held one vintage, B1's reading is
  identical to B0's, field for field, apart from `ambiguous: false`.
- **K3 the ambiguity costs only where it bites** — where the day held several vintages and all locate today's file
  to the same kind, B1's verdict equals B0's; the share of ambiguous worlds B1 reads UNMEASURED is reported.
- **K4 forward is untouched** — B1's forward block and flips equal B0's in every world.
- **K5 determinism**, **K6 hermetic**.
**Plants that MUST read RED:** Q1 the status quo (`before[-1]`, no candidates; K1); Q2 the FIRST of the day instead
of the last (K1: it is as much a guess); Q3 candidates computed but the disagreement collapsed to the last
candidate's kind (K1).

**Predictions (before the run):** B0 is wrong in roughly the share of worlds where the judge read a non-last vintage
AND the vintages locate today differently; B1 reads UNMEASURED in most of those, and in none of the agreeing ones.

**Live measurement, to run at the build** (`measure(write=False)` on the registry's holders, before and after): how
many holders read VINTAGE_AT_JUDGEMENT, how many of those anchors are ambiguous, and how many readings move.

## Route (R4, in order)

The defect claim, file and quote: **`adaptive_apex/testing/holder_restatement.py` `anchor_for` — *"before = [v for v in
ok if str(v.get("fetched_on") or "") <= judged_on]"*, then *"rec = before[-1]"* — names one of a day's vintages as
the anchor and says nothing of the others.**

1. **Our own data** — ANSWERED (live, below): 24 of the 34 VINTAGE_AT_JUDGEMENT anchors are ambiguous.
2. **The docstring** — `ANCHOR_BASES` says the basis is *"at DAY resolution (a same-day refetch is not told
   apart)"*: the limit was KNOWN and stated beside the constant, but the READING never carried it — clause (b),
   silence is not an explanation: a stated limit the output does not repeat is a reading that looks exact.
3. **Provenance and its scope** — R-CL480-2 (ruled, addendum 1023) anchors to *"the oldest admissible vintage"*
   and names the basis on every row; it does not say which of a day's vintages, so the choice was engineering's.
4. **Who consumes it** — `scripts/loop_tester.py` records the reading; nothing decides on it (R-CL480-1).
5. **The store** — the vintage ledgers under `data/cache/vintages/` (two distinct digests on 2026-10-29 for most
   hold holders, prod-f7's station 1).
6. **The ledger** — no disposition of CL-501; its row reads "Needs a ruling: no".

## Research, graded

| Grade | Source | What it says | What it does here |
|---|---|---|---|
| A | Manski, *Partial Identification of Probability Distributions* (Springer Series in Statistics, 2003) — cited from knowledge, not re-read this session | where the data cannot identify a quantity, report the set of values it is consistent with rather than a point chosen by assumption | the anchor reports every candidate the record is consistent with, and the history question gets a verdict only where they agree |
| B | this estate's rule, `feedback` memory and addendum 732 (F70): *"where the data can't tell two states apart, cut/hold, never decide"* | — | the same principle, already ruled practice here |
| C — ARGUES THE OTHER WAY | the common convention of taking the last observation of a day (end-of-day snapshots) | a deterministic tie-break is simple and usually right | it IS right where the candidates agree — and K3 keeps the status-quo verdict exactly there; it is a guess where they disagree, which is where K1 measured the status quo wrong in 78-95 of 400 worlds |

**Reconciliation.** Code: the anchor picked the day's last vintage silently. Vault: R-CL480-2 names the basis but not
the tie. Research: an unidentified choice is reported as a set. **Where they disagree, and why**: a stated limit
(`ANCHOR_BASES`) that the output never carried — **unbuilt intent**, which is this build.

**Agreement:** the three legs
agree the reading must say when its anchor is one of several, and give a history verdict only where the choice makes
no difference; the simulation and the live reading are the legs that measured it.

## Simulation — `scripts/mc_cl501_anchor_ambiguity.py`

400 worlds a seed. Record `artifacts/mc_cl501_anchor_ambiguity_2026-11-03.json`. **GREEN — 3 seeds, 3 plants.**

| seed | single-vintage / multi | B1 wrong | B0 (status quo) wrong | K2 / K3 / K4 fails | B1 UNMEASURED share of multi |
|---|---|---|---|---|---|
| 11 | 160 / 240 | 0 | 78 | 0 / 0 / 0 | 0.65 |
| 501 | 147 / 253 | 0 | 82 | 0 / 0 / 0 | 0.63 |
| fresh 20261103 | 146 / 254 | 0 | 95 | 0 / 0 / 0 | 0.63 |

Plants Q1 (status quo) 78 wrong, Q2 (first of day) 70, Q3 (collapsed) 78: all RED. K5 deterministic; K6 hermetic.
**Predictions, against the run:** B0 wrong where the judge read a non-last vintage AND the vintages locate today
differently — HELD (78-95); B1 UNMEASURED in most of those and in none of the agreeing ones — HELD (K3: 0 fails).

## Measurement — live (2026-11-03, `measure(write=False)`, with and without the candidates)

47 holders: 13 EARLIEST_RECORDED, 34 VINTAGE_AT_JUDGEMENT; **24 of the 34 anchors are ambiguous**; in 21 every
candidate locates today's file to the same kind and the reading is unchanged; **3 readings move INTACT ->
UNMEASURED** — HOLD-TJX.US-1d and HOLD-ASML.AS-1d (today's file reads CORRECTED against one candidate, EXTENDED against
the other) and HOLD-005930.KO-1d (BACK_ADJUSTED / EXTENDED). The status quo called all three INTACT; for each, the
record cannot say which vintage the judge read, and one candidate says the history moved.

## Break-test before adopting

| check | result |
|---|---|
| reused holdout | none: nothing judged is re-read (R-CL480-1) |
| hindsight labels | none: the candidates are the ledger's own rows for the judgement day |
| small N per cell | 400 worlds a seed; live, 3 readings move, each named |
| uncounted trials | none: nothing is selected |
| cost differences | none |
| a settled ruling it re-opens | none: R-CL480-2's anchor rule is unchanged (the oldest admissible vintage at judgement, basis named); this adds the tie it left unstated |
| an existing module it duplicates | none: `fingerprint.locate` is reused for every candidate |

## Limits, stated

- the record cannot say which vintage the judge read, so an ambiguous history stays UNMEASURED for that holder for good — LIMIT — rows after CL-484's fold anchor JUDGED and are unaffected
- the reading decides nothing — LIMIT — by ruling (R-CL480-1)
