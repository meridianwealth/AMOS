# R-CL1459-1 — what carries a settled row's remaining work when that work is an ask of Hussain or his act (F345 / CL-1459, session A13, 2026-12-22)

**Four-step: step 1 of 4**

The question. The CL-1514 slice read 75 settled fault-log rows and found 44 whose remaining work is an ask or an act of Hussain's that no OPEN row carries (`research/data/R-CL1459/slice_cl1514_reads.tsv`; `research/R-CL1459-settled-residual-backlog.md`, "Slice CL-1514 read"). R-CL1223-1's grammar (PROVISIONAL, addendum 1782) lets a settled row declare only `Residual: none` or `Residual: CL-n`, where every CL-n reads OPEN. So for these 44 rows, what is the carrier?

## 1. Step 1 — each option broken ALONE on our stores

Measured on our stores, 2026-12-22, derived from data: the 44 reads; `alerts/rulings.py` `provisionals` run on the live ledger and build order (`run_on` 2026-12-22: 275 provisionals, 133 unsettled); the live vault register.

- **What the 44 are.** They reduce to **42 distinct asks or acts**; only the elevated temp sweep is shared, by CL-664, CL-1041 and CL-1049.
  - **12** cite an addendum the presentation list holds UNSETTLED, so a reader already carries them (ADD-1566, 1718, 1709, 1662, 1278, 1665, 1357, 1706, 1497, 1696, 1265, 1343).
  - **24** cite only addenda the list does NOT hold. Cause read in code: `health/governance_interval.py:90` `_MADE` reads only "self-ruled", "self-resolved", "provisionally applied" and "RESOLVED-PROVISIONAL", while the ledger now writes "PROVISIONAL R-CLn-k ... for Hussain's review". 62 addenda from 500 are missed that way (`research/data/R-CL1459/provisionals_missed_2026-12-22.txt`; a door draft is parked at `research/data/R-CL1459/door_drafts/d5_provisionals_wording.json` while the door lines are claimed elsewhere).
  - **8** are Hussain's ACTS, not rulings: an `.env` key (CL-1265), the elevated `tools/scratch_sweep.py --apply` (CL-664, CL-1041, CL-1049), a key rotation (CL-1387), the launcher tick (CL-935), and two whose cited addendum the list does not hold (CL-1346, CL-895). The presentation list carries provisionals only; no list carries an act.
  - Several asks have **no recommendation yet** (CL-979's 17:00 NY benchmark, CL-881's refuse switch, CL-910's registration record, CL-767's parked viewer): engineering owes the four steps before they can be asked.

- **O1, a door row per distinct ask or act (about 42), each settled row then declaring `Residual: CL-n`.**
  - The readers already count an OPEN row. The rulings sitting (`alerts/rulings.py` `queue`) presents an OPEN row whose Needs-a-ruling cell reads YES, and the dispatcher hands an `eng` row.
  - Precedent on the register: CL-1350 carries Hussain's Flex act, kept open by his word (addendum 1654).
  - BREAKS:
    - **(a) it duplicates an existing module for 12 of the 42**: the presentation list already carries them, so each would be asked twice, once as a provisional and once as a row (the two most expensive failure modes, addendum 411: a re-asked ruling and a duplicated module);
    - **(b) about 42 new rows** land in a register already at 1,516 CL rows;
    - **(c) an act row is not a ruling**, so its Needs-a-ruling cell is NO and the sitting never shows it to him. Only the assistant's reading reaches it, which is today's state with one more row.
  - (a) is fixable by excluding the 12. (b) and (c) are not fixed by this option alone.

- **O2, extend the grammar: `Residual: ADD-n`, carried by an UNSETTLED presentation-list item.**
  - BREAKS:
    - **(a) only 12 of 42 could use it today**; the other 24 are invisible to the list (the `_MADE` defect), and the 8 acts are never provisionals;
    - **(b) the guard runs on the VAULT commit route** (`register_schema.settling_breaches` inside `safe_commit --repo`) and would have to read the repository's ledger and build order to check ADD-n is unsettled. That is a cross-repository read in a commit guard, and nothing does it today;
    - **(c) it amends R-CL1223-1**, a PROVISIONAL grammar, so it is his to ratify, not this build's.
  - (a) shrinks once the `_MADE` defect is fixed; (b) and (c) stand.

- **O3, one aggregate row per kind** ("Hussain's outstanding acts", "provisionals unconfirmed"), each settled row declaring it.
  - BREAKS: one first word for 42 asks. Settling it when one ask is answered settles the rest under it, which is the CL-1223 defect itself. Settling it only when all are answered keeps the answered ones looking owed. **Not fixable; dropped.**

- **O4, leave the 44 undeclared, the census as their record.**
  - BREAKS: `undeclared_settled` is read by no dispatcher, sitting or nightly, so the 44 stay invisible to every reader that acts. That is the Gap (`research/R-CL1459-settled-residual-backlog.md`, Gap), restated. **Dropped.**

- **O5, split by kind (built from O1's and O2's breaks).**
  - **(i) Provisionals** (most of the 36 non-act asks; the unrecommended ones go to (iii)): the carrier is the presentation list, which is the one enumeration CL-105 built for exactly this, once the `_MADE` defect is fixed so it sees them. The settled row declares the OPEN fix row (CL-n of the door draft d5) until the fix lands, then each row is re-read. No grammar change.
  - **(ii) Acts** (6 distinct): one door row each, needs-ruling NO, owner amos-assistant, as CL-1350.
  - **(iii) Unrecommended asks**: one door row each, owner eng, for the four steps.
  - BREAKS:
    - **(a) a residual declared to the `_MADE` fix row is carried by a row about a READER, not about the ask**. When that row settles, 36 asks must each be re-read, or they are carried by nothing again. Mitigation: the fix row's own settling is a transition, and the guard forces its residual, which must then name the presentation list's reading. That is checkable only by reading, not by the guard.
    - **(b) the split rests on a classification** (provisional, act, unrecommended) **made by readers**, which can be wrong. Mitigation: each row's class is in the reads file, with its basis.

Steps 2 to 4 (sources from full text, the refined recommendation, a pre-registration and a gate on the split's reach) follow in their own commits.

## 2. Step 2 — sources, quoted from full text

Read in full in this session by a read-only research leg (2026-12-22; rule 1833: no abstracts). Each is graded under addendum 411, and the full table is in `research/R-CL1459-settled-residual-backlog.md`, Research (full text).

| Grade | Source | Verbatim, scope | Bears on |
|---|---|---|---|
| C | Google, *SRE Workbook*, "Postmortem Culture: Learning from Failure", https://sre.google/workbook/postmortem-culture/ (whole chapter; Google sells Google Cloud) | "Without a formal tracking process, action items from postmortems are often forgotten, resulting in outages." Each item has "both an owner and a tracking number." Unmeasured; Google's postmortems | O1, O5 (ii)/(iii): an owed item is carried by a TRACKED item with an owner, the form a door row is. Not leaned on (C) |
| A | Tagra, Zhang, Rajbahadur, Hassan, "Revisiting reopened bugs in open source software systems", arXiv 2202.08701 (ar5iv HTML, sections 2, 3.2, 6) | "24% of the bugs are reopened to update the fields of the bug report"; 14% "due to an incorrect initial assessment". 47 JIRA projects | O5 (b): a reader's classification of a closed item is wrong often enough that each class needs its basis kept and re-read |
| C | Singer, *Shape Up*, ch. 7 "Bets, Not Backlogs", https://basecamp.com/shapeup/2.1-chapter-07 (Basecamp sells project software). **ARGUES THE OTHER WAY** | "Really important ideas will come back to you." | Against O1's 42 rows: let unasked items lapse. Answered on our record: CL-1086's and CL-994's remaining work did not come back on its own (`research/R-CL1459-settled-residual-backlog.md`, Gap), and a provisional the list cannot see is never presented (step 1) |

NOT USED: Herzig, Just & Zeller 2013, Aranda & Venolia 2009 and Bird et al. 2009, because their PDFs were fetched as binary with no text rendered. No source was found that measures a carrier for owed approvals in a tracker (grade E: worth pre-registering).

## 3. Step 3 — options refined, and the recommendation

**Recommendation: O5, the split by kind**, refined against its two breaks. Reason: it is the only option that gives every one of the 42 a carrier some reader ACTS on, without duplicating the presentation list (O1's break (a)), without a cross-repository read in a commit guard or a grammar change to a PROVISIONAL ruling (O2's breaks (b) and (c)), and without one first word over many asks (O3).

Refinements:
1. **(i) Provisionals.** The first step is the reader fix, not the declarations: the `_MADE` defect is logged through the door as its own row (draft d5), in F35-SITTING-RULING-ROUTE, which owns `alerts/rulings.py`. **No settled row is declared to that fix row**, which drops O5's break (a): a residual carried by a row about a reader is not carried. Until the fix lands, these rows stay UNDECLARED in the census, which is the honest state. After the fix, each row is re-read: an ask the list now holds unsettled is declared `none`, with the list item named in its basis and the basis saying it is carried by the presentation list, because the grammar has no other form. **That use of `none` is itself a reading Hussain may overturn**: `none` would then mean "no fault-log carrier", not "no work". It stays PROVISIONAL here. The alternative, O1 for these rows, duplicates the list.
2. **(ii) Acts (6 distinct).** One door row each, needs-ruling NO, owner amos-assistant, as CL-1350 is. The settled rows then declare `Residual: CL-n`.
3. **(iii) Unrecommended asks** (CL-979, CL-881, CL-910, CL-767 and any the re-read finds). One door row each, owner eng, for the four steps. The settled rows declare it.
4. **Re-reading keeps its basis** (Tagra, step 2). Each declaration names its class and the reads file's line, and a class found wrong is corrected by a struck, dated note (S6).

What this does NOT decide: whether `none` may mean "carried by the presentation list". That is the provisional reading in refinement 1, routed to amos-assistant with this note.

## 4. Step 4 — pre-registration (committed before any gate code)

The gate is `scripts/mc_cl1459_ask_carrier.py`, committed ALONE after this section and before its results. It reads the live ledger, the live vault register and `research/data/R-CL1459/slice_cl1514_reads.tsv`, and changes nothing.

It tests the recommendation's load-bearing claim: that O5 (i) becomes a carrier once the provisionals reader sees the ledger's current wording. The candidate reader is `made_provisional` OR a PROVISIONAL within 80 characters of an R-id in the RULINGS paragraph. It lives in the gate only and is not the build (that is the door row's).

- **P1 (plant, the defect):** the RULINGS line `none yet. PROVISIONAL R-CL9-1, option (a), built for Hussain's review.` reads NOT made by today's `made_provisional` (RED) and made by the candidate.
- **P2 (plant):** `R-CL9-1 PROVISIONAL (above), for Hussain's confirm.` Same expectation.
- **T1 (twin):** `CL-9 RATIFIED by Hussain, "yes" (R-CL9-1 accepted as built).` reads NOT made by both readers.
- **T2 (twin):** `none yet. R-CL1223-1's grammar (PROVISIONAL, addendum 1782) is used as it stands.` The candidate reads it made. This is a KNOWN over-count, reported and not failed: the gate's job is the reach, and over-count costs a presentation, not a miss.
- **K1 (reach):** of the 44 NEEDS-CARRIER rows, every row whose basis names an addendum whose RULINGS paragraph the candidate reads as made appears unsettled in the presentation list rebuilt with the candidate (`governance_interval.assess` with `_MADE` patched in the gate only). Count reported, rows named. PASS when every such row is listed.
- **K2 (residue):** the rows not carried by the candidate list are counted and named. Each must be one of: an act (O5 (ii)), an unrecommended ask (O5 (iii)), or a ruling whose RULINGS line carries no R-id PROVISIONAL. Any other is a miss and FAILS the gate.
- **Seeds:** the census is deterministic. A bootstrap over the 44 rows reports K1's share with a 95% interval on the fixed seeds 1459 and 14591 and one fresh `--seed`. It decides nothing.
- **Materiality:** K1 or K2 failing on any one row sends the recommendation back to step 3.

## 5. Results (gate e790e6dc, pre-registration c37e8b2d)

`py -3.14 scripts/mc_cl1459_ask_carrier.py --seed 22122026` gave **VERDICT GREEN**. Output: `research/data/R-CL1459/gate_ask_carrier_e790e6dc.txt`. Derived from data: the live ledger, the vault build order and the CL-1514 reads.

- **P1 and P2 RED on today's reader, made by the candidate. T1 not made by either. T2 over-counted, as pre-registered.** This confirms the defect: today's `made_provisional` cannot read the ledger's current wording.
- **Presentation list:** today 275 items (133 unsettled); with the candidate, 337 (193 unsettled), so **62 more provisionals are visible**. That matches step 1's 62, over-count included.
- **K1 PASS:** 20 of the 44 rows cite an addendum the candidate reads as made, and all 20 are listed unsettled. Today's list carries 12. Bootstrap share carried: 0.455, 95% interval 0.318 to 0.591 on every seed; it decides nothing.
- **K2 PASS:** the 24 residue rows are all in named classes:
  - **15** cite a RULINGS line with no PROVISIONAL R-id (CL-878, CL-970, CL-679, CL-1004, CL-361, CL-728, CL-762, CL-856, CL-911, CL-722, CL-880, CL-1339, CL-1080, CL-801, CL-1367);
  - **5** are acts (CL-1049, CL-935, CL-664, CL-1265, CL-1041);
  - **4** are unrecommended asks (CL-767, CL-910, CL-979, CL-881).

**What the results add that step 3 did not state.** Fixing the reader carries 20 of 44, not most of them. **15 are asks raised outside any provisional**, in LEFTOVERS, proposals or questions put to him: no reader would present them even with the fix. Under the recommendation's own refinement 3 ("any the re-read finds"), each takes a door row whose Needs-a-ruling cell reads YES, owned by amos-assistant, so the rulings sitting presents it. That follows step 3; it is not a new option, and the recommendation stands.

**READY state:** to be read by `tools/ask_readiness.py` on this note at its results commit. The recommendation and the provisional reading in refinement 1 go to amos-assistant.

## 6. The gate re-read after CL-1523 (2026-12-23, session A13; relayed from A12 by amos-assistant)

**The report.** `scripts/mc_cl1459_ask_carrier.py` reads GREEN with the shipped module and RED with A12's CL-1523 build (c3ad2bd0). Eight K1 rows (CL-1262, 1403, 1198, 1263 and 1142, ratified in addendum 1923; CL-1346 and 1184 in 1926; CL-558 through R-CL733-1 at 1294) are no longer listed unsettled.

**Routed (R4).** Step 6, the ledger, answers it: those provisionals were ratified on 2026-12-23, after this gate measured on 2026-12-22. K1's expectation, "listed unsettled", described the world of 2026-12-22. P1 and P2's "today's reader misses the wording" likewise describes the reader before CL-1523. **Neither A12's build nor the ratifications is a defect: the gate's expectation is stale.** It is a dated research gate, not a regression guard, and nothing about the check was changed to accommodate A12's build (R3).

**The repair (ARCH-06 §46.3's route, a separate act from any build).** The gate now replays the world it was scored on by default: the ledger and `governance_interval` as at its results commit 5ebca047 (`--rev`, default 5ebca047). `--rev live` gives today's reading, which is expected to differ.
- Measured on this tree: pinned, `--seed 23122030` reads **VERDICT GREEN** (K1 20 of 20 listed unsettled; P1 and P2 as pre-registered), reproducing the recorded results.
- `--rev live` reads RED on K1 (12 of 20 listed): those eight were ruled.

**What it means for R-CL1459-1's recommendation.** Nothing is weakened. The eight are no longer asks at all, because they were answered, so the settled rows that cite them can now be read `none` with the ratifying addendum as basis.
