# R-CL1350-1 — in what unit is an IBKR Flex fill's price, and how does the book learn it? (F79 / CL-1350, PROVISIONAL)

Session A14, worktree wt-A14, 2026-12-11. The four steps behind the reading addendum 1720 declared self-resolved:
the Flex price unit is DERIVED from the statement row's own cash fields and refused otherwise, with three numbers
chosen a priori. The build is 11d323a7; the build's own note is `research/R-CL1145-venue-fill-fields.md`. No venue
was contacted. CL-1350 stays OPEN by Hussain's "keep it open" (addendum 1654).

**Simulation leg:** scripts/mc_cl1350_flex_unit.py

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

**The options.**
- **A.** Copy the live path: give a Flex STK fill the registry factor `cost_registry.PRICE_UNITS_PER_LISTING_UNIT`
  (100 for ISUS and SGLN), as `normalise_ibkr` does.
- **B.** Derive the unit from the row: `netCash` = `proceeds` + `ibCommission` + `taxes` to the cent, then
  quantity x `tradePrice` / |`proceeds`| near 1 or 100; otherwise no unit, and the book refuses (built, 11d323a7).
- **C.** Refuse every Flex fill on a listing whose registry factor is not 1 until one real statement is read (E1).
- **D.** Keep the 1.0 default (the code before 11d323a7).

**What our stores hold (measured 2026-12-11, read-only).**
- M1. `data/forward/fill_backfills.jsonl` does not exist and `data/forward/fills_unattributed.jsonl` holds 14 rows,
  all Kraken: no Flex row has ever been read on this machine (measured). No option can be tested on a real Flex row.
- M2. The registry's factor is derived from data: the account's own IBKR what-ifs give ISUS 99.71 to 99.85 over five
  rows, SGLN 99.81, AMD.US 1.001 (`research/R-CL277-ibkr-fill-commission.md` section 3). That measures the WEB API's
  unit, not Flex's.
- M3. STRATEGY_HISTORY section 32 records the one real ISUS round trip as *"Filled @ 7681.00 GBX"* and
  *"Notional (1 share @ 7681 GBX) : £76.81"*, a commission of about GBP 3 per side (measured, the order-status path).

**Each option, broken alone.**
- **A breaks** if Flex states `tradePrice` in pounds: every ISUS fill then books at 1/100 of its value (a GBP 76.81
  buy reads as GBP 0.77). Nothing in M1-M3 rules that out, because none of them is Flex. A is right only in one of
  the two worlds, and our stores cannot say which.
- **B breaks** in one world: every field of a GBX row, cash and commission included, stated in pence. The row then
  reconciles in pence, the ratio reads 1, and the book is 100x wrong (the same size as the defect). Against the
  gate's 900 worlds of the two other shapes (pence price with pounds cash, pounds throughout) B booked 0 wrong and
  refused 0 (`research/data/R-CL1145/mc_run.txt`, run 2). It also refuses a query that omits `proceeds` or
  `netCash`, which is safe but leaves the book UNMEASURED (CL-1434 now says so before the statement is written).
- **C breaks** nothing in the book, but it leaves the IBKR capture hole uncured for every LSE line until E1 is
  done, and the hole has no other cure (R-CL280): the book stays UNMEASURED by construction.
- **D is the defect**: the gate's plant `--plant-default-unit` booked 137, 158 and 156 of 300 worlds wrong, all of
  them pence-priced.
