# EODHD sample-pull verification — logged 2026-08-21

**Why this log exists before any fetch.** `data_vendors/verification_gate.py`
refuses a live fetch without a dated verification record, and its own words are
the reason: *"a successful fetch is not the same claim as 'a human reviewed the
returned data and logged it.'"* `scripts/eodhd_sample_pull_verification.py`
carries the same rule — *"the box gets checked because the log entry exists, not
the other way around."*

**Run.** `python scripts/eodhd_sample_pull_verification.py`, 2026-08-21, against
the live EODHD API on the **EOD Historical Data — All World** plan. Three checks,
each fetched exactly once (the script does not retry a correctness verdict).

---

## Check 1 — Lehman Brothers (LEH.US, 2007–2008)

Delisted-security coverage. Data returned in range.

**Why it matters:** a vendor that silently drops delisted names produces
survivorship bias in every universe built from it. This is the check that says
the point-in-time apparatus has something real to work with.

**Result: OK.**

## Check 2 — J.C. Penney (JCP.US, 2019–2020)

Delisted-security coverage, second instance. Data returned in range.

**Result: OK.**

## Check 3 — Apple (AAPL.US, August 2020 split)

Adjusted-close scaling. **The discriminating check of the three**, because it
fails visibly rather than silently.

| Date | close | adjusted_close |
|---|---:|---:|
| 2020-08-27 | 500.04 | 121.15 |
| 2020-08-28 | 499.23 | 120.96 |
| **2020-08-31** | **129.04** | **125.06** |
| 2020-09-01 | 134.18 | 130.04 |

Raw close falls ~4× across 2020-08-31 while `adjusted_close` stays continuous
— 120.96 → 125.06, a move consistent with the day's actual return rather than
with a 4× discontinuity. Corporate actions for the range returned 2 entries,
1 split: **2020-08-31, `split_factor=4.0`**, plus a 2020-08-07 dividend of
0.205.

**Result: OK.** The split is present in the actions feed AND correctly applied
in `adjusted_close`. Those are two separate facts and both were checked.

---

## Disposition

**Provisional verdict from the script: all three "look OK".** The script
declines to decide beyond a non-empty-in-range heuristic, deliberately.

**This log records the data. It does not tick the `STRATEGY_HISTORY.md` §18
box** — that is the operator's act, and the §18 convention is deliberately
separate from this file so that a log written by the party who wanted the fetch
is not also the party approving it.

What this log DOES authorise, and no more: registering
`VendorVerificationRegistry.register_verified("eodhd", ...)` with this file as
`log_ref`, so EOD price fetches can proceed for the S076/S096/S207/MAF04/MAF05
basket (SPY/EFA/IEF/GSG/VNQ) ruled by Hussain on 2026-07-31.

**Scope limit, stated:** this verifies EOD price and corporate-action fetches on
the All World plan. It says nothing about intraday, fundamentals, insider
transactions or order-book data — the first two are not on this plan, and the
last is not an EODHD product at any tier (checked 2026-08-21).

*Provenance (R1): derived from data — the script's own printed output on
2026-08-21. No figure here is transcribed from another document.*
