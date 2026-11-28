# R-F03 — the screening register's readers, the ISUS record, and holds after admission

F03-DATA-GATE-GATES-NOTHING, session A2, worktree wt-A2, 2026-11-19. Rows:
CL-846, CL-850, CL-854, CL-847 (this note) and CL-814 (its own section, later).
Claimed at d1a92fb1.

## 0. Own measurement first (drill step 10), on the live stores at d1a92fb1

Script: the scratchpad `m1.py` (re-runnable from this text). Store:
`data/compliance/screening_register.jsonl` in the live tree, and
`data/tester/registry.jsonl`.

* Register: **187 rows** = 177 screen + 10 ratification. Verdicts: PASS 118,
  FAIL 43, NEEDS_LOOKTHROUGH 26. Ten instruments carry two rows, all of them fx
  pairs with ONE screen and ONE ratification (EURUSD.FOREX ... USDZAR.FOREX). **No
  instrument carries two ratifications.** No key is mixed-case.
* The two named readers (`instrument_screening._read`, `screening_stage.
  read_register`) agree on all 177 instruments today.
* The forward pool (`data/tester/registry.jsonl`): **49 admitted strategies;
  48 read PASS, 1 reads FAIL**, through `testing/forward_holds.screening_of`:
  **BH-ISUS-001 on ISUS, FAIL, source "register"**. That FAIL is the row CL-850 and
  CL-854 name. **Consequence for ordering:** CL-847 (holds after admission) cannot
  land before the ISUS record is settled, or the first thing it would do is stop
  the one instrument the account holds, on a premise about a different fund.

## CL-846 — one fold for every reader

### Route (R4)

The claim, with its file and quote: `adaptive_apex/compliance/instrument_screening.py`
`_read`: *"ratified.setdefault(row["instrument"], row)"* (keeps the FIRST
ratification); `adaptive_apex/research/screening_stage.py` `read_register`:
*"if r.get("kind") == "ratification" or key not in out: out[key] = r"* (keeps the
LATEST), with the docstring *"`instrument_screening._read`'s rule, re-implemented
read-only here"*.

1. Our cached data: step 0. They agree today; there is no second ratification.
2. The failing thing's own docstring: `_read` says *"a RATIFICATION row supersedes
   it"*, silent on two. `read_register` claims to be `_read`'s rule; it is not.
3. Provenance and scope: both date from addendum 137 (the fx ratifications), one
   ratification per instrument; neither was written for a second one.
4. Consumers: `_read` feeds `screen()`, `passed()`, `rejected()`; `read_register`
   feeds `forward_holds.screening_of` (the intake hold) and the creation loop's
   screening stage. **A third copy found by a Grep of `screening_register`:**
   `scripts/build_authority_dossiers.py` folds the register inline and keeps the
   LATEST ratification. `scripts/screen_crypto_universe.py` and
   `scripts/screen_equity_universe.py` read only "is the key present", not a verdict.
5. The store: step 0.
6. The ledger: addendum 1326 (CL-844) prepares five NEEDS_LOOKTHROUGH
   ratifications on AMGN, DE, HON, TTE, SHEL, so a second ratification is a
   prepared act, not a hypothetical.

**Step that answered: 2 with clause (a).** Two owners of one rule disagree, and the
contradiction is the finding.

### Differential

* **G1:** the rule is right in one reader and wrong in the other. Which one is
  right is decided by what a ratification IS: `ratify()`'s docstring says *"Record
  an operator ratification over an instrument's standing verdict"*, an OPERATOR
  RULING. A later ruling on the same instrument corrects the earlier one, and the
  estate's own correction convention (CLAUDE.md S6: strike and append a dated
  note; the cost registry's versioned schedules, where a later version supersedes
  the one before it) is that the later record stands. Lifting a quarantine, which
  is CL-844's prepared act, means nothing under first-wins. **So latest-wins.**
* **G2:** the defect is the COPIES, not one copy's rule. Three folds in three
  files drift independently; the docstring that claimed equality was already false.
  Evidence: the third copy existed, and the claim of equality was untrue on the
  day it was written.

Both hold. The build closes G2 (one function) and settles G1 in it (latest wins).

### Gap (R3)

**Missing:** one owner of the fold. **Today, in its absence:** three readers, two
rules; the intake and the dossiers would read a lifted quarantine as PASS while
`screen()`, `passed()` and `rejected()` keep the quarantine. A third difference,
found on the way: `read_register` SKIPPED an unparsable line silently, while
`_read` crashed on a hard stop's NUL tail. **What the mechanism does that the
check does not require:** it removes the copies, which the check never asked for,
and it reads through `jsonl_rows.rows`. That reader names and skips a NUL tail,
and RAISES on a genuinely unparsable row. A silently dropped FAIL row would let the
instrument fall through to its universe string, which fails open on a Sharia record.

### Classification

Engineering. No money, no venue order, no universe change. **Compliance: no
verdict moves.** Measured on the live register, the old and new readers give
identical verdicts on all 177 instruments (scratchpad `m2.py`, old code from a
`git archive` of d1a92fb1). The rule change binds only on a second ratification,
which does not exist. The unparsable-row change is fail-closed: a reader that
skipped now raises. No new number. **PROVISIONAL, self-resolved:** latest-wins
for a second ratification (G1 above). It is the rule two of the three readers
already applied, and the one CL-844's prepared lifting presupposes.

### Pre-mortem

Assume this failed in a month:
* **A peer wrote a fourth fold.** Mitigation: a test pins that the dossier script
  holds no loop of its own. A future copy elsewhere is not caught by name, and that
  is the known limit.
* **A ratification is appended out of date order** (a back-dated ruling written
  after a newer one). The fold keeps FILE order, not `screened_on` order, so it
  would read the back-dated one. Accepted: the register is append-only and
  `ratify()` takes the ruling's date as given. A back-dated ratification is an
  operator act whose meaning is "this is the ruling now".
* **The strict reader raises at a loop's startup on a torn row.** `jsonl_rows`
  retries a torn tail (`retry_torn`) and tolerates NUL runs. A whole unparsable
  line is a real corruption, and stopping is the intended answer.

### Research (graded)

| Source | Grade | What it supports |
|---|---|---|
| The estate's own correction convention: CLAUDE.md S6 (append-only, a dated note supersedes the text above it); `execution/cost_registry.py` (a later version supersedes, the earlier stays true of its own period) | D (our own record) | latest-wins is the estate's existing reading of "a later record about the same thing" |
| *Lex posterior derogat legi priori*: the later rule of equal rank repeals the earlier | C (doctrine, cited as a maxim, not measured) | the same reading in law; shapes, does not decide |
| **Against:** first-wins as the register's own design for SCREENS (*"the same instrument is never searched twice"*, `instrument_screening` module docstring) | D | first-wins is right for screens, which are observations; it was carried over to rulings without a reason given. Kept for screens. |

Decided on D (our own records), consistent with C; no A source governs an
internal record's fold, and none is claimed.

### Reconciliation

* **Code:** two rules (latest in two places, first in one).
* **Vault:** the CL-846 row names the split. The F03 table (addendum 665) reads the
  register's verdict as THE screening status, and assumes one.
* **Research:** a later ruling supersedes.

They disagree only in `_read`, and the reason is an **unbuilt intent**:
`read_register`'s docstring intended equality, and nobody checked it.

### Simulation

Not owed. No figure, threshold or policy moves on any stored row (measured: 177
of 177 identical).

### Break-test before adopting (step 14)

* **Reused holdout, hindsight labels, small N per cell, uncounted trials, cost
  differences:** not applicable. No model, no fit, no figure.
* **A settled ruling it re-opens:** none. Addendum 137 ratified the fx pairs, one
  ratification each, and they are unchanged. Addendum 665's table reads one status,
  and it still does.
* **An existing module it duplicates:** the opposite. It removes two duplicates,
  and the owner module (`instrument_screening`) now holds the one fold.

### Plants

`tests/test_cl846_one_screening_fold.py`, run on a `git archive` of d1a92fb1:
**5 failed, 2 passed** (the RED plants: a lifted quarantine, a quarantine after a
PASS ruling, a NUL tail, an unparsable row, the dossier's own fold; the GREEN twins:
one ratification over a screen, a screen after a ratification). On the build:
**7 passed**. With `test_instrument_screening.py`, `test_cl652_screen_basis.py`
and `test_f03_data_gate.py`: **78 collected, 78 passed**.

**Agreement:** code, vault and research agree on latest-wins once the copies are
one. They disagreed only through an unchecked docstring claim. The own measurement
agrees that nothing stored moves.

## CL-850 and CL-854 — the ISUS record (one defect, two rows)

CL-854 duplicates CL-850 and adds the source line, `instrument_screening.py:107`
(the STRUCTURAL_FAILS entry). The two rows are one disposition.

### Route (R4)

The claim, with its file and quote: `adaptive_apex/compliance/instrument_screening.py`
`STRUCTURAL_FAILS["ISUS"]`: *"conventional unscreened S&P 500 UCITS fund"*. It wrote
`data/compliance/screening_register.jsonl` line 1: verdict FAIL, equivalent SPUS,
screened_on 2026-08-28. Against it: `compliance/eligibility_registry.py`
`interim_isus_ibkr`: *"ISUS (iShares MSCI USA Islamic UCITS ETF)"*, status
CONDITIONAL, evidence S4, condition *"appointed Sharia authority (DR02)"*.

1. **Our cached data answers the identity:**
   * STRATEGY_HISTORY.md:943-974 records the IBKR contract details for conid
     59731455: ISIN IE00B296QM64, currency GBX.
   * `compliance/instrument_catalogue.py:27`: *"ISUS and ISDU are one fund
     (iShares MSCI USA Islamic) in two currencies"*.
   * `CERTIFIED["ISDU"]` in the same module already PASSes that fund.
   * `data/backtests/s023/isus_daily.csv.provenance.json` names the same fund.
3. **Provenance and scope:** the FAIL's basis describes a different fund. It was
   written 2026-08-28. MILESTONE_LEDGER.md:3544 had already moved the traded
   instrument from SPUS to ISUS because SPUS is UK-blocked (PRIIPs KID), and the
   FAIL names SPUS, the instrument ISUS replaced, as ISUS's "screened equivalent".

**Step that answered: 1, with clause (a)** (two owners of one instrument's
Sharia record contradict each other). The row is a defect, not a reading.

### The primary sources (graded)

PDFs fetched by the research leg (saved under the session's tool-results) and read
with pypdf, because the leg's own fetch could not decode them.

| Source | Grade | Verbatim | Supports |
|---|---|---|---|
| iShares MSCI USA Islamic UCITS ETF KIID, ISIN IE00B296QM64 (iShares II plc) | B, BlackRock sells the fund | *"in a manner consistent with Shari'ah principles ... as interpreted by Islamic scholars including, in this instance, by the Shari'ah Panel (a panel of Islamic scholars appointed to provide guidance relating to the Fund's compliance with Shari'ah principles)"* | The fund has an appointed Sharia panel, the screen's own CERTIFIED criterion (*"funds whose issuer maintains a Sharia supervisory board"*). |
| MSCI Islamic Index Series Methodology, Oct 2024, sections 1 and 2.2 | B, MSCI sells index licences | *"The MSCI Islamic Index Series uses Total Assets as the denominator"*; ratio table *"Total Debt 33.33%"*; *"approved as Sharia compliant by MSCI's Sharia advisors' committee of Sharia scholars"*; s3.4 *"MSCI's Sharia advisors will issue a periodic certification"* | The benchmark is screened by business activity and by financial ratios, under a named advisory committee. |
| iShares fund page (CH), product 251393 | B, BlackRock | benchmark *"MSCI US Islamic"*; *"comply with Shariah investment principles"* | the benchmark |
| **Against:** Derigs & Marzban 2008, IJIMEFM 1(4):285-303 (abstract) | A, peer-reviewed; no replication found | *"for every index there is a substantial number of assets which are specified as halal or haram ... but classified the opposite way for other indexes"* | A provider's Islamic label is a methodology CHOICE. That is why AMOS says SCREENED, never compliant (S13), and why the eligibility registry's DR02 condition stays. |
| **Against:** Khatkhatay & Nisar 2007, Islamic Economic Studies 15 (abstract) | A | *"an independent set of norms is proposed"* | The same, on a different market. |

Not established: AAOIFI SS21's wording (members-only), so no AAOIFI-vs-MSCI
claim is made here.

### Options, each broken alone on the stores (step 0's pool and register)

* **(A) Correct the record: a ratification row, ISUS → PASS.** The basis would
  read: the KIID's Shari'ah Panel, the MSCI Islamic methodology, and "the same fund
  as ISDU, ISIN IE00B296QM64". Also correct the code: ISUS moves from
  STRUCTURAL_FAILS to CERTIFIED, alongside ISDU, so a fresh register screens it
  right. Measured effect:
  * BH-ISUS-001 reads PASS, and so does the whole pool (49/49 PASS).
  * `rejected()` loses ISUS (43 → 42 FAIL instruments).
  * The dossiers list ISUS PASS.
  * No other instrument moves.
  * The eligibility registry is untouched: CONDITIONAL, DR02, still the deployment
    authority.

  Breaks: none found on the stores. Its limit: PASS here is a SCREEN verdict
  resting on a B-grade issuer and index certification. It is not a certificate
  (module docstring: *"a screening PASS is the loop's basis for nomination, not a
  certificate"*).
* **(B) A ratification, ISUS → NEEDS_LOOKTHROUGH** (wait for DR02). Breaks: under
  the F03 table that is *"held until screened"* for T1 paper, T2 and live. Once
  CL-847 holds after admission, BH-ISUS-001, the instrument the account holds, is
  held while the eligibility registry carries it CONDITIONAL and tradeable: a new
  R4(a) contradiction. It also screens ISUS differently from ISDU, the same fund.
* **(C) Status quo, FAIL.** Breaks: the basis is false (step 1). Once CL-847
  lands, BH-ISUS-001 reads *"screened FAIL — never tested"*, and the register keeps
  nominating SPUS, a UK-blocked fund, as the equivalent.

**Recommendation: (A).** It is the screen's own rule applied to the right fund. The
eligibility registry's CONDITIONAL (DR02) is unchanged and still governs
deployment.

### Classification

**Compliance: a Sharia record of a held instrument changes.** Drill step 6 says
STOP. The ratification is an operator ruling (`ratify()`), and the code change
moves which verdict a fresh screen writes. **Both are PARKED for Hussain's ruling
(R-CL850-1)**, asked through amos-assistant. Nothing is applied before he answers.

## R-CL850-1, FOUR STEPS (amos-assistant, 2026-11-19: only four-step asks reach Hussain, one commit per step)

The options section above was written before the split. It stands, and the four
steps below are the record of the ask.

### STEP 1 of four: each option broken ALONE on the live stores

Script: `scripts/measure_cl850_isus_options.py --root <live tree>`. It is
read-only: each option's ratification is appended IN MEMORY and folded by
`instrument_screening.fold`. Output: `research/data/R-CL850/step1_options.json`.
Stores read: the screening register (187 rows), the forward pool (49
strategies), the merged universe, and `eligibility_registry.build_default_registry`
(4 records: BTC-USD, SPUS, ISUS, XRP-USD).

| Option | ISUS reads | Pool (49) | FAIL instruments | Contradictions with the eligibility registry |
|---|---|---|---|---|
| A ratify PASS | PASS | 49 PASS | 42 | **0** |
| B ratify NEEDS_LOOKTHROUGH | NEEDS_LOOKTHROUGH | 48 PASS, 1 held (BH-ISUS-001) | 42 | 1: ISUS/ibkr CONDITIONAL vs NEEDS_LOOKTHROUGH |
| C status quo | FAIL (false basis) | 48 PASS, 1 FAIL (BH-ISUS-001) | 43 | 1: ISUS/ibkr CONDITIONAL vs FAIL |

**What breaks each, alone:**
* **A** breaks nothing on the stores. Its limit is not a store break: the PASS rests
  on B-grade issuer and index certification (step 2). It is a screen verdict, not a
  certificate, and the DR02 condition stays on the eligibility record.
* **B** breaks R4(a). The deployment authority carries ISUS CONDITIONAL, and the
  screen would hold it. B also screens ISUS differently from ISDU, the same fund
  (CERTIFIED PASS).
* **C** breaks on the fact: the basis describes a different fund. It keeps the same
  R4(a) contradiction as B, and it nominates SPUS, which is UK-blocked (PRIIPs).

**A trap found and fixed in the measurement itself:** the first run showed BTC-USD
and XRP-USD as NO_RECORD contradictions. That was my lookup's spelling. The
eligibility registry spells them `BTC-USD` and the universe spells them
`BTC-USD.CC`, and under the universe key both read PASS (`PASS-ratified`). The
script tries both spellings. **Not a defect in the estate;** it is noted so a
successor's own measurement does not raise it as one.

### STEP 2 of four: the sources, graded, quoted from FULL TEXT where full text could be read

How each was read: the KIID and the MSCI methodology are PDFs the research leg
fetched and could not decode. I extracted them with pypdf (`py -3.14 -I`) and quote
them from the full text. The arXiv paper was read in full as HTML. **Derigs and
Marzban 2008 is NOT available in full text:** Emerald's PDF is subscriber-only
(DOI 10.1108/17538390810919600), and no open copy was found. It is quoted from the
abstract only, labelled as such, and does not carry the "against" case alone.

| # | Source (read in full unless marked) | Grade | Verbatim | Bears on |
|---|---|---|---|---|
| 1 | iShares MSCI USA Islamic UCITS ETF, Key Investor Information, ISIN IE00B296QM64, iShares II plc (full text) | B, BlackRock sells the fund | *"invest so far as possible and practicable, and in a manner consistent with Shari'ah principles ... as interpreted by Islamic scholars including, in this instance, by the Shari'ah Panel (a panel of Islamic scholars appointed to provide guidance relating to the Fund's compliance with Shari'ah principles)"* | **Identity and the screen's rule.** The ISIN is ISUS's IBKR contract ISIN (STRATEGY_HISTORY.md:943-974), and the fund has an appointed Sharia panel, the CERTIFIED criterion. |
| 2 | MSCI Islamic Index Series Methodology, October 2024 (full text), §1, §2.2, §3.4 | B, MSCI sells index licences | §1 *"The MSCI Islamic Index Series uses Total Assets as the denominator ... The MSCI Islamic Index Methodology has been approved as Sharia compliant by MSCI's Sharia advisors' committee of Sharia scholars."* §2.2 table: *"Total Debt 33.33%"*, *"Sum of a company's cash and interest-bearing securities 33.33%"*. §3.4: *"MSCI's Sharia advisors will issue a periodic certification covering that period of review"* | The benchmark is screened on business activity AND on ratios, under an advisory committee that certifies each review. |
| 3 | Qadi, Sharma and Medda, "From Binary Screens to Continuous Compliance", UCL, arXiv:2512.22858v2, 11 March 2026 (full text) | Below A: an unrefereed preprint with no seller. It shapes; it does not decide. | §II.A *"Despite a shared objective, these standards are far from harmonised."*; *"MSCI's Islamic Index Series also uses total assets but with differentiated thresholds"*; the AAOIFI SS21 rule as it reports it: *"interest-bearing debt and interest-bearing deposits must each not exceed 30% of the firm's market capitalisation"*; §II.A.1 the denominators, liquidity treatment and averaging windows *"produce materially different compliance universes"* | **AGAINST** treating any one provider's label as THE verdict. MSCI's total-assets denominator is not AAOIFI's market-cap one. |
| 4 | Derigs and Marzban 2008, IJIMEFM 1(4):285-303 (**ABSTRACT ONLY**, paywalled) | A, peer-reviewed; no replication found | *"for every index there is a substantial number of assets which are specified as halal or haram ... but classified the opposite way for other indexes"* | **AGAINST**, the same point on 2008's screens and the S&P 500. It agrees with #3. |

**What the sources settle, and what they do not.**
* **Settled at B (two sellers, each about its own product, and consistent with our
  own IBKR record):** ISUS is the MSCI USA Islamic fund, screened by business
  activity and ratios, with a Sharia panel at the fund and an advisory committee at
  the index. The register's basis, *"conventional unscreened S&P 500 UCITS fund"*,
  is false.
* **Not settled, and not claimed:** that MSCI's screen satisfies AAOIFI. #3 says
  the denominators differ (total assets against market capitalisation), and #4 says
  providers' universes disagree. **This is why the honest word stays SCREENED and the
  eligibility registry's DR02 condition (an appointed Sharia authority) is untouched
  by any option.** AAOIFI SS21's own text is members-only and was not read; the
  30% is quoted only as #3 reports it.
* **The screen's own v1 method already decides at this level** (module
  docstring): *"Issuer-certified funds PASS: funds whose issuer maintains a Sharia
  supervisory board ... the screen defers to a named certification rather than
  re-deriving it."* ISDU, the same fund, passes on that rule today.

### STEP 3 of four: refine the options, and the recommendation

**One refinement tested and rejected: A' = correct the CODE only** (move ISUS from
STRUCTURAL_FAILS to CERTIFIED) and append no ratification. It breaks on the
register's own rule. `fold` keeps the FIRST screen, and `screen()` never re-asks,
so the stored FAIL stands and every reader still reads FAIL (step 1's C row,
unchanged). A' fixes only a FRESH register (tests, estate copies). **The stored
record changes only through a ratification, which `ratify()` documents as an
OPERATOR RULING.** That is why this is Hussain's.

**One refinement adopted into A: the basis text.** The ratification's basis says
what the screen rests on and what it does not claim. The proposed row (ready to
append through `instrument_screening.ratify`, NOT appended):

    instrument: ISUS   verdict: PASS   kind: ratification   ratified_on: <the ruling's date>
    basis: "operator ruling <date>, R-CL850-1 (A): ISUS is the iShares MSCI USA
    Islamic UCITS ETF, ISIN IE00B296QM64 (IBKR conid 59731455), the same fund as
    ISDU; the screen's issuer-certified rule applies (KIID: an appointed Shari'ah
    Panel; MSCI Islamic Index Series methodology approved by MSCI's Sharia
    advisors). The 2026-08-28 FAIL described a different fund. A SCREEN verdict,
    not a certificate and not AAOIFI-verified; the eligibility registry's
    CONDITIONAL (DR02, an appointed Sharia authority) governs deployment."

**The code half of A** (lands with the ruling, not before): `CERTIFIED["ISUS"]`
gets the same entry as ISDU, and `STRUCTURAL_FAILS["ISUS"]` is removed. A test pins
that a fresh register screens ISUS and ISDU alike.

**RECOMMENDATION: (A)**, with the basis text above. Reasons, from steps 1 and 2:
* It is the only option with **0** contradictions against the deployment authority.
* It applies the screen's own rule, under which ISDU, the same fund, already passes.
* It claims nothing the sources do not support. The SCREENED word and DR02 stay.

**What A does NOT do:** it does not touch the eligibility registry and it does not
assert "compliant" (S13, G1-CERT). It also does not settle MSCI-against-AAOIFI,
which is DR02's question and Hussain's.

**Ordering consequence for this cluster:** CL-847, which holds strategies already
admitted, lands only after this ruling. Under A it holds nothing today (step 1:
49/49 PASS). Under B or C its first act is to hold BH-ISUS-001.

### STEP 4 of four: pre-registered (7029105a), then run

Script: `scripts/mc_cl850_isus_options.py` (R24 literal *"R-CL850-1 step 4, prereg
7029105a"*). Output: `research/data/R-CL850/step4_result.json`. Two runs are
byte-identical (**R0 holds**).

| World | A | B | C |
|---|---|---|---|
| W1 (live register), held by the CL-847 hold | **none** | BH-ISUS-001 | BH-ISUS-001 |
| W1, contradictions with the eligibility registry | **0** | 1 (ISUS/ibkr CONDITIONAL vs NEEDS_LOOKTHROUGH) | 1 (ISUS/ibkr CONDITIONAL vs FAIL) |
| W2 (+ CL-844 quarantine, simulated on AMGN.US, DE.US, HON.US, SHEL.US, TTE.US), held | **HOLD-DE.US-1d** | BH-ISUS-001, HOLD-DE.US-1d | BH-ISUS-001, HOLD-DE.US-1d |
| W3 (a fresh register), ISUS / ISDU | with A's code half: PASS / PASS | (no code half): FAIL / PASS | same as B |

**P1 holds, P2 holds, P3 holds, P4 holds, R0 holds.** By the rule fixed before the
run, **A stays recommended.**

**What W2 adds:** under A the quarantine still bites. HOLD-DE.US-1d, the one pool
strategy on the five instruments, is held, and only it, so A neither masks nor
distorts a later quarantine. Under B and C, every quarantine would also sweep up
the held instrument. W2 also measures the reach of CL-847: once built, the
prepared quarantine holds exactly HOLD-DE.US-1d. Addendum 1326 recorded that as
out of reach of an admission-only hold (*"needs its own suspend act"*).

**Scenarios the research covered and the replay does not:** the MSCI-against-AAOIFI
denominator question (step 2, source #3) cannot be replayed on our stores. We hold no
issuer fundamentals for ISUS's constituents. It stays DR02's question, outside every
option, and is not claimed. The E-grade experiment the research leg proposed is to
screen ISUS's current holdings under both denominators. It is recorded as an E, not
run.

## CL-814 — the T2 data gate: (g) a measured spread, (h) the first tradable price

### Route (R4)

The claim, with its file and quote: the CL-814 row says *"A pass can reach T2 on
an interim cost with no measured spread, and a decision-price pass that fails at
+15 minutes (the first tradable price) is never detected"*. The locus is
`testing/promotion_judge.t2_promotion_gate`, conditions a-f, and none of them
asks either question.

The ruled text (addendum 665, 2026-10-09):
* the noise-share note: *"Drop the 10% cut-off. Any instrument with a strategy
  that passes or nearly passes needs a measured spread before promotion; until
  then it waits."* RATIFIED, *"proposal 1 is ratified"*, with the effect recorded
  then: *"all 11 non-void pass instruments owe a measured spread before
  promotion, and the IBKR names wait on the gateway login"*;
* the retention note: *"a strategy that passes at the decision price but fails at
  the first price we could really have traded is never passed on bars and never
  refused for it. It WAITS on finer data"*, RULED *"yes"*.

1. **Our own data (step 10, below)** answered most of the row.
2. **The docstring of an owner the row did not name:**
   `research/fill_convention.py`. Since R-CL476-1 (addendum 1019, 2026-11-02),
   *"The creation judge prices each decision at the fill its VENUE can give ...
   New judgements only."* So (h)'s MECHANISM exists for new passes, under other
   words (executable fill, latency plan, next open). The row's evidence grep
   (`FINER DATA|first.tradable|WAITING_ON_FINER`) could not find it: a
   vocabulary miss, which is the trap S4 names.
3. **Provenance and scope of that mechanism:** *"New judgements only"*. Every
   admitted strategy predates it (measured below).

**The step that answered: 2, then 3.** The (h) gap is NARROWER than the row
says. It is not "never detected" in general: it is the admitted pool, judged at
the decision close before R-CL476-1 and never re-judged.

### Own measurement (live stores, 2026-11-19)

Script: `scripts/measure_cl814_t2_data_gate.py --root <live tree>`. Output:
`research/data/R-CL814/measure_2026-11-19.json`. Measured spreads come from the
venue-fee measurements ledger (Kraken, `measured` true) and from the IBKR quote
sampler's store (only its `counted` REALTIME samples, as its own basis says).

* **Pool 49; T2 status 47 HOLDING_AT_T1 and 2 VOID.** No strategy has passed
  T2, so neither condition would demote anything today. Each would add a reason
  to keep holding.
* **(g):** only BTC-USD (Kraken), CHFZAR and EURUSD (IBKR realtime) have a
  measured spread, so (g) would hold **47 of 49**. The IBKR US and LSE names
  have no counted sample: every quote came back delayed (`counted 0`,
  2026-09-30 and 2026-10-20). That is what the ruling's *"the IBKR names wait on
  the gateway login"* foresaw, and a realtime data entitlement, not code, is what
  lifts it.
* **(h):** **48 of 48 pool pass rows** in the loop's passes store carry no
  `fill_convention` plan (one pool id has no pass row at all). Every admitted
  strategy was judged at the decision close.

### Classification and what follows

* **(g)** is RULED (proposal 1) and is a refusal at promotion: fail-closed, and
  it moves no strategy that is at T2 today (none is). Built in the shape of
  (f): a caller's lookup that, when set, refuses the gate with the reason
  WAITS ON A MEASURED SPREAD. The wiring is in `scripts/t2_live_run.py`, held by
  A4 (F131), so it lands when that claim is released.
* **(h)** collides with a SETTLED RULING (drill step 14): R-CL476-1 says *"New
  judgements only"*, and addendum 665 says such a pass *"WAITS on finer data"*.
  Applied at T2 to the legacy pool, (h) holds all 48 until each is re-judged at
  its executable fill, and no route re-judges a legacy pass today
  (`fill_convention.bound_rejudges_due` covers only rows priced under the bound).
  **Which of the two rulings governs the legacy pool is Hussain's question.** It
  goes as a four-step ask (R-CL814-1), not a build.

*Dated note, 2026-11-19, same day (A2):* in the gate, the measured-spread
condition is **(h) `h_measured_spread`**, not (g). A4's CL-815 (95c90732) landed
first and took (g) for `g_declared_horizon_rule`. This section's "(g)" and "(h)"
name the ROW's two parts: the spread, then the first tradable price. They are not
the gate's letters. With both merged, the related tests read 123 collected, 123
passed.

*Dated note, 2026-11-19 (A2, at CL-863's request; R-24 (c)):* this note's source
tables put the grade in a later column, and the R-24 (c) reader
(`tools/r24_conformance.py`, `_GRADE_ROW`) reads it from the FIRST. The A/B rows
of R-CL850-1's step 2, restated grade-first, with nothing added or changed:

| Grade | Source | Bears on |
|---|---|---|
| B | iShares MSCI USA Islamic UCITS ETF KIID, IE00B296QM64 (BlackRock sells the fund; read in full) | ISUS's identity and its appointed Shari'ah Panel |
| B | MSCI Islamic Index Series Methodology, Oct 2024, §1, §2.2, §3.4 (MSCI sells index licences; read in full) | business-activity and ratio screens, and the Sharia advisors' certification |
| B | iShares fund page, product 251393 (BlackRock) | the benchmark |
| A | AGAINST: Derigs and Marzban 2008, IJIMEFM 1(4):285-303 (ABSTRACT ONLY; paywalled) | providers classify the same stocks opposite ways |


## CL-970 — the report's data-gate line said the gate refuses the cell (A2, 2026-11-20)

**Route (R4).**
* The claim, with file and quote:
  `adaptive_apex/reporting/failure_learning.py` `data_gate_line` said *"the
  budget goes elsewhere by construction (the gate refuses the cell)"*.
* Step 2, the failing thing's own docstring: `data_gate.decide` is *"The
  instrument-level gate"*; *"The FIRST gating breach refuses"*.
* Step 4, who consumes the value: `scripts/loop_background.py` records
  `evaluate`'s verdict, and its own comment says *"it changes no verdict
  here"*. Only `_f03.refusal` (from `decide`) stops an instrument. A
  search of the loop for `untestable`, `can_test` and `CANNOT-TEST` finds
  no reader that skips a cell on the gate's verdict.
* Step 5, the store (derived from data: the live
  `data/loop_state/bg_data_gate.json`, run_on 2026-11-20, 4,234 records):
  * 3,118 ready;
  * **413 refused at instrument level** (`decision.refused_by` set, no
    cells evaluated);
  * **703 not ready by `evaluate` and NOT refused**: their cells proceed,
    and the verdict is recorded only.
* So the line credited a refusal to 703 instruments that the gate did not
  refuse.

**Differential.** Either (a) the report misstates a mechanism that does not
run, or (b) the mechanism should run and is missing.
* (a) is this row: K05, two owners disagree, the report against the loop's
  own comment.
* (b) is F03's founding question: whether a not-ready cell should be
  refused, a decision-path change and a ruling. It is NOT taken here.

**Gap (R3).** The report line had no reading of what the gate actually
refused. It said "refuses the cell" whatever happened.

**Built.** The line now counts the instrument-level refusals
(`decision.refused_by`) apart from the not-ready verdicts recorded only, and
says the gate refuses no cell.
* What it does that the check does not require: the line now carries the
  two counts, so a reader sees 413 against 703 instead of one word.

**Classification (drill step 6):** a report's text; no money, order,
universe or compliance; no number in a decision path. No ruling, matching
the row's cell.

**Pre-mortem.** If this fails in a month, it will be because the loop
started refusing cells on the gate's verdict and the line still says
"refuses no cell". The plant pins the current mechanism, so that change
would red it, which is the intended alarm.

Simulation leg (planted run): tests/test_cl970_data_gate_line.py (3 plants
RED and 1 twin GREEN on HEAD; with the fix, 4 passed). No figure moves.
