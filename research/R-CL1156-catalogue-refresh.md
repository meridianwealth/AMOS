# CL-1156: the discovery catalogues are never refreshed — route and classification (PARKED for the sitting)

**Four-step: step 1 of 4**

Cluster F14-VENDOR-FETCH-AND-TIME, hand #16. Session A10, worktree wt-A10, 2026-12-14. This note stops at
FIX_DRILL step 6. The row is a kept kind, so nothing is built PROVISIONAL (ledger 0766b79b: never for
Sharia rows).

## Route (R4, with file and quote)

The claim (vault `05-build/open-items.md`, CL-1156): *"The fabric's instrument universe has not gained an
instrument since 2026-09-22, because the discovery catalogues it is built from are never refreshed."*

- **Step 1, our own data.** Measured 2026-12-14 on the live `data/cache/` (read-only), by file mtime:
  - `catalogue_spus.json` and `catalogue_certified_spwo.json`: 2026-09-18;
  - `catalogue_forex.json`, `catalogue_certified_hlal.json` and `catalogue_certified_umma.json`: 2026-09-09.

  `certified_holdings_fetch_log.jsonl` holds 4 rows, all from 2026-09-18:
  - SPUS OK, 219 securities;
  - SPWO OK, 379 securities;
  - ISUS DECLARED_GAP (HTTP 500);
  - HLAL DECLARED_GAP (HTTP 403).

  No fetch has run since.
- **Step 2, the docstrings.** `adaptive_apex/prospecting/catalogue_discovery.py` (lines 22-24): equities come
  *"from the certified-index holdings SNAPSHOT (data/cache/catalogue_spus.json, verification-dated):
  membership in a board-screened index IS the screen (the certified-index route)."* Each equity it admits
  carries `"screening": "PASS-business+index"`. Forex is admitted from `catalogue_forex.json` only within
  the ruled currency set, as `"PASS-ratified-spot-conditions"`. The refresh tools are
  `scripts/fetch_certified_holdings.py` (the SPUS and SPWO CSVs) and `scripts/fetch_catalogues.py` (the
  forex list). Neither is scheduled.
- **Step 4, who consumes.** `catalogue_discovery.discover`, which feeds the fabric's universe snapshots
  (`data/prospecting/universe_u-<date>.json`).

## Classification (FIX_DRILL step 6): STOP, park for the sitting

**The equity half is compliance.** The certified-holdings snapshot is not just a list of candidates. For
the certified-index route, it IS the Sharia screen basis. Scheduling its refresh means that each refresh:
- changes which equities carry a `PASS-business+index` screen, adding new constituents;
- withdraws, or should withdraw, names the certified fund no longer holds.

That is the first of the kinds Hussain kept (compliance and Sharia, ledger 0766b79b), and a change to the
universe (step 6). AMOS is Sharia-SCREENED, never compliant (S13). This note asserts nothing about any
instrument's status.

**The forex half is a universe change.** The currency set is ruled, so a refresh admits only new
listings of pairs inside it. It is still a change to what the universe holds, which step 6 parks.

**A finding the row does not name, carried to the sitting.** The certified-index snapshot that screens
the equity universe is 87 days old (2026-09-18). A constituent the fund has since sold still reads
`PASS-business+index` on a 2026-09-18 membership. That is staleness in a screen basis, not only a frozen
universe. It is stated here as an observation for Hussain. This note makes no claim about any named
instrument, and nothing about the screen is changed here.

## What is owed, and by whom

- **Hussain:** whether the catalogues are refreshed on a schedule, and how a refreshed holdings snapshot
  may add or withdraw a screen basis (compliance). Whether the universe may grow by refresh at all
  (step 6).
- **Then engineering, after his word:** steps 2 to 4, research and the planted run, on the ruled shape.
- **Recommended route:** move CL-1156 to F343-VENDOR-KEPT-KINDS beside CL-979, CL-1383 and CL-1450, by
  his word, as the 2026-12-14 split was.
