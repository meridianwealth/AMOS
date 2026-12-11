# R-CL1403-1 — does the table cut order every patch by the attention index with no reserved class slots? (F322 / CL-1403, PROVISIONAL)

Session A3, worktree wt-A3, 2026-12-11. The build is bb3a9cf9 (ledger addendum 1706); the
build note is `research/R-CL1403-table-cut-by-index.md`. This note carries the four steps of the
one reading the build rests on.

**Four-step: step 1 of 4**

**The question.** Hussain's Q20 answer (`research/R-FABRIC-CONTRACT-2026-12-10.md` 4.1, "yes")
made "~10 FX pairs and ~10 commodities" a FLOOR on what the fabric WATCHES, "not on what it
hands to creation", and "entry to the list stays on merit". C-O7 grades a cut ordered by anything
but the index as a breach. The build reads those two together as: the cut orders every patch by
its attention index, with no reserved table rows for any class. Is that the reading to hold?

## 1. Step 1 — each option broken alone, on our stores

Derived from data: `research/data/R-CL1403/measure_cut.py` and
`research/data/R-CL1403/floor_displace.py` over the live `data/prospecting/` stores written
2026-12-11 00:37 (outputs `measure_2026-12-11.txt`, `floor_displace_2026-12-11.txt`). The
table is 120 rows; 8 focused equity patches fill 47.

### Option A — the index order, no reserved slots (built)

The 73 slots past the focus go to 15 equity patches (index 0.30 to 1.12),
crypto/global/commodity-gold (0.7362) and crypto/global/lookthrough-admitted (0.3627, 37 rows).
Forex (0.2192) starts at row 136 and spot metals (0.1142) at row 253. **Where it breaks:** the
table is only as good as the index, and the index under-rates forex for a reason unrelated to its
merit. Forex was never seeded at cold start (F324 / CL-1404, `"fx"` against `"forex"`, landed
2026-12-11), and the index terms are provisional (R-CL729-1). So A puts zero FX on the table
today partly because of a known index defect.

### Option B — the index order with a reserved floor of 10 FX and 10 commodity rows

Admits 10 forex/global/majors (0.2192), 4 spot-metals (0.1142) and 6 physical-etf (0.0590)
rows. Displaces the 20 lowest-ranked unfocused rows: 15 crypto/lookthrough-admitted (0.3627),
2 equity/IN/tech (0.3364), 1 equity/UK/staples (0.3133) and 2 equity/JP/discretionary (0.3006).
**Where it breaks:** every admitted row carries a lower index than every row it displaces (0.059
to 0.219 against 0.30 to 0.36). That contradicts "entry stays on merit". It also reads the
WATCH floor as a hand-off floor, which his Q20 answer rules out in words. It is also a new number
in a decision path (10 and 10 as table slots), which drill step 6 parks.

### Option C — class quotas proportional to the screened candidates

Candidate shares give equity 71.8, crypto 34.0, forex 11.0, commodity 3.2 of 120. **Where it
breaks:** class membership, not the index, then decides about 11 forex and 3 commodity slots. The
quota is a new number (the share rule) and is not merit. The universe's class mix is an
accident of what the catalogues list (crypto 556 nodes, commodity 21), not a measure of where
edge is.

### Option D — the shipped volatility order (the defect)

Equity 47, crypto 73, forex 0, commodity 0 (first forex row 711, first commodity row 487).
**Where it breaks:** it ignores the index entirely past the focus (C-O7 breach), writes the
volatility as `index_value`, and claims "allocator focus order" for a volatility order (R1).

### What step 1 finds across the options

Only A orders by merit. B and C admit FX and commodity by class, at a lower index than what they
displace, and each adds a number. D is the defect. A's own break is real: it inherits the index's
known under-rating of forex. That break is owned by the index (F324, R-CL729-1), not by the cut.
