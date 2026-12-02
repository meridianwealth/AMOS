# R-F71: futures permission owners (CL-221) and the external Sharia authority (CL-789)

- **Session:** A4, worktree wt-A4, 2026-12-02.
- **Cluster:** F71-PERMISSION-OWNERS-DISAGREE, rows CL-221, CL-789. Dispatched from batch B-2026-12-02 (Hussain, 2026-12-02: "batch approved and sessions cleared with build order called"), labelled RESEARCH ONLY to station 3 (ruling-blocked).
- **Read at:** HEAD 1e9f6b17.
- **What this note is:** research only. Nothing is built, nothing is asked. Both rows are kept kinds under FIX_DRILL step 6 (compliance, the universe, an external act), so the "build the recommendation PROVISIONAL" route (ledger 0766b79b, 2026-12-01) has no build to take here: the only acts are Hussain's.

## 0. Why CL-221 is researched now and not raised

CL-221 is RULED and DEFERRED: R-CL221-1 (addendum 1060) (iii) *"the assistant raises it again, with F71's research then done first, once the first strategies are promoted to T2 and Stage 1 is exited"*; (iv) *"prod-7a's F71 research-only hand is stood down ... to be handed again at (iii)"*.

The occasion is unmet, measured this session: `py -3.14 scripts/score_milestone.py --on 2026-12-02` reads *"M5.stage1_exit: exit evidence INCOMPLETE"*, and its item 3 reads *"repeatable paper outcome: UNMEASURED (NO_RECORD) — no T2 status record"*.

F71 came back to a batch anyway because CL-789 joined the cluster and is not deferred: `adaptive_apex/governance/dispatcher.py` skips a DEFERRED cluster only when *"every open row he ruled while holding its question to a named later occasion"*. **R4 clause (a): two owners contradict.** R-CL221-1 (iv) says the CL-221 hand is stood down until the occasion; the dispatcher's rule hands a mixed cluster. Read here as: the CL-789 half is a live research hand; the CL-221 half is research PREPARED for the occasion (the ruling's own "F71's research first"), held on this note, and NOT raised to Hussain. Raising it now would be the re-ask R2 forbids. Flagged to amos-assistant as a reading, not acted on.

## 1. Route (R4), CL-221

**The claim (the row's):** the futures permission has owners that disagree. **File and quote:** `adaptive_apex/compliance/sharia.py:41` `PROHIBITED_INSTRUMENT_TYPES = {"future", "option", "cfd", "perpetual", "swap"}`, and `:75-80` returns `reason="PROHIBITED_INSTRUMENT_TYPE"` before any class sign-off is read; ledger line 20984, R-CL-21: *"Futures eligible: fully funded, deliverable/council-listed compliant, authority confirms contract before real money; ... Sharia gate instrument-agnostic"*.

Step 4 (who CONSUMES the value) answered, and it found more owners than the row names. Measured on this tree (grep over `adaptive_apex/`, `scripts/`, `tools/`, `config/`, `data/prospecting/`; `tools/capability_inventory.py --check futures` names 10 modules):

| # | Owner | What it says of futures | Reads it in the live path? |
|---|---|---|---|
| O1 | R-CL-21 (ledger alias table, line 20984) | eligible on three conditions; gate instrument-agnostic | text only |
| O2 | R-CL221-1 (addendum 1060) (i)-(ii) | spot only in every class; the gate's refusal governs in effect; no futures code, schedule, universe entry or research series admitted | the ruling in force |
| O3 | `compliance/sharia.py` `PROHIBITED_INSTRUMENT_TYPES` | refuses future, option, cfd, perpetual, swap by type | yes, pre-trade |
| O4 | `compliance/crypto_screening.py` `OUTSIDE_RING_FENCE` (:108) and `spot_conditions` (:268) | `"outside the initial ring fence and not approved: "` over `("futures", "perpetuals", "leveraged tokens", "inverse tokens", "synthetic tokens")` | yes, per crypto asset |
| O5 | `data/compliance/authority_signoff.json` `classes_covered` | spot_equity, spot_crypto, physical_metal, spot_forex; no futures class | yes, `require_authority` |
| O6 | `prospecting/screening_gate.py` `futures_screener_v1` | R-CL-21's three conditions as a screen; terms-PASS *"auto-admits for research/paper"* | **no production caller**; only `tests/test_futures_screener_and_parallel_tick.py` |
| O7 | `prospecting/budget_governor.py` + `data/prospecting/envelope_phase1.json` `futures_require_authority_confirmation: true` | pilot capital for a futures contract needs contract-level authority confirmation | yes, but no futures instrument reaches it |
| O8 | `compliance/instrument_screening.py` | *"Futures-structured funds and ETNs FAIL"* | yes, fund screen |
| O9 | AAOIFI Shari'ah Standard No. 20 (external) | futures not permitted (quoted in `research/R-F13-breadth-and-theme.md` line 45; read in full text here, section 4) | no |
| O10 | ledger dated note 2026-10-12, RULED (line 81031), restating addendum 137 | *"what is bought and held must always pass screening - spot only, swap-free, no leverage, no options or futures positions - unchanged"*; futures-form series may be read as information (*"study, never trade"*) | the ruling in force for holdings |

O10 was found by the futures-risk research leg, not by the code grep: it is a ledger ruling with no code symbol. It is a tenth owner, and it agrees with the gate.

**What the step-4 table shows.** In effect every LIVE owner (O2-O5, O7, O8) agrees: no futures. The disagreement left is between O1 (a ruled text never struck) and everything else, plus one dormant seam (O6) that, if wired, would admit futures to research and paper against R-CL221-1 (ii). O6 is a SEAM by S5, not a defect while it has no caller; it is named so that whoever wires it reads (ii) first.

## 2. Route (R4), CL-789

**The claim:** no external Sharia authority is appointed, so every asset's screen stands on the interim self-appointment at tier S4. **File and quote:** `adaptive_apex/compliance/crypto_screening.py` (the precedent path, read at 1e9f6b17): *"interim self-assessed screening only — not yet ratified by an appointed Sharia authority (DR02)"*, with `evidence=Evidence.S4`; `data/compliance/authority_signoff.json` (live store) `"authority"`: *"Hussain (operator) — INTERIM self-appointment until the next update; an external authority supersedes this record when appointed"*.

Step 6 (the ledger) answered: addendum 150 (2026-08-31) *"the Sharia authority is the operator himself, as an interim self-appointment 'till the next update'"*; addendum 562 §5: *"Hussain's act on this row is unchanged: commission the appointment. It is the longest external lead time in the register"*. No later ruling on GOV-Q6 / X01 (A1's read, `research/R-CL771-unowned-open-items.md` line 142, re-checked by grep here: no addendum after 562 rules on X01).

The defect claim SURVIVES: it is not a code fault, it is an act not yet taken. Nothing for engineering to build; the research below is what Hussain needs to take the act well.

## 3. Differential, gap, classification, pre-mortem

**Differential (CL-221).** Three candidate gaps:
- (G1) The owners disagree **in effect**: some live path admits a futures contract while the gate refuses it. Refuted by section 1: every live owner refuses (O2-O5, O7, O8, O10), and the one admitting reader (O6) has no production caller.
- (G2) The owners disagree **on the record only**: R-CL-21's text (O1) still reads "futures eligible" and "Sharia gate instrument-agnostic", unstruck, beside a later ruling (O2) and a ruled note (O10) that say otherwise. Supported: grep finds no struck or dated correction of R-CL-21's alias row (line 20984).
- (G3) A **latent** admission: O6 would admit futures to research and paper the day it is wired. Supported as a seam (S5), not a defect.
What separates G1 from G2/G3 is a production caller of a futures-admitting path. There is none, and the planted run pins that (section 8).

**Gap (R3).** What is missing: one governing statement of futures eligibility that every owner reads. What the system does today without it: refuses futures everywhere that runs, on the gate's type rule (O3) and R-CL221-1 (ii), while R-CL-21's text and a dormant screener say the opposite. The question of which owner SHOULD govern is the one R-CL221-1 (iii) holds for the occasion.

**Differential (CL-789).** (H1) an act not taken: no outside authority was ever commissioned. (H2) an authority exists but is not recorded. H2 is refuted: `authority_signoff.json` names only the interim self-appointment, and no addendum after 562 records an appointment. **Gap:** no outside Sharia authority, so every screen is tier S4, a house determination. The system says so honestly today (`crypto_screening.py` `tier_limited_by`).

**Classification (step 6).** CL-221: compliance and the universe, **STOP, park for the sitting**, and in any case deferred by ruling. CL-789: an external act (an engagement, possibly money). **STOP.** Nothing here is built. The planted-run test (section 8) builds no mechanism: it reads code and pins R-CL221-1 (ii) as ruled.

**Pre-mortem.** "This research failed in a month: why?"
- (a) It was read as a re-ask of CL-221 before the occasion. Mitigated: section 0, and it is not presented.
- (b) A vendor's certificate was taken as making AMOS "compliant". Mitigated: section 6 keeps G1-CERT and the screened/compliant split.
- (c) A second-hand SS-20 wording entered a decision. Mitigated: SS-20 is quoted from the full SBP text (section 4); the second-hand rows are marked.
- (d) The planted run reds on a legitimate wiring of O6 at the occasion. Intended: the docstring says to retire it by dated note when he rules.

## 4. Research, graded (step 8)

Scale (addendum 411): **A** peer-reviewed and replicated, or an official standard read in FULL TEXT (normative, graded as primary; not an empirical claim); **B** practitioner or vendor, self-published, the interest named; **C** marketing, press or anecdote; **E** worth pre-registering. Depth is stated per row. Three research legs (subagents, 2026-12-02) fetched the sources. Where a leg reached only an abstract, I extracted the PDF the fetch saved and read it, marked **full text (A4)**. PDFs that were extracted are in the session scratchpad, which does not survive a clear: the URLs are the durable record.

### 4.1 The Sharia status of futures

| Grade | #, depth | Source | Quote | Scope |
|---|---|---|---|---|
| A | F1, A (normative), full text (A4) | AAOIFI SS-20 as adopted by the State Bank of Pakistan, Circular C3, Appendix A (https://www.sbp.org.pk, the C3 circular's appendix) | cl. 5/1/2: *"The Shari'ah rule for Futures. It is not permitted according to the Shari'ah to undertake futures contracts either through their formation or trading. [see para. 3/3]"*; cl. 2/2/3 defines futures as contracts settled *"through set-off between the parties, or cash settlement or through counter-contracts, but they rarely end in actual delivery and possession"*; cl. 3/2/2/1: a deferred-price contract on a described commodity is *"not permitted, because [it amounts] to a Salam contract in which the capital of Salam (Ras al-Mal) is not paid promptly"*; cl. 5/1: the rule for derivatives *"is based on the rule for the contracts employed within their framework"* | SBP's adoption, with its clarifications. AAOIFI's own text is for members only and was not read. |
| A | F2, A (normative), full text (leg) | IIFA (OIC) Res. 63 (1/7), Jeddah 1992, https://iifa-aifi.org/en/32438.html | deferred contract with delivery: *"not permissible in Shariah because of the postponement of the two elements of the exchange"*; *"It may be amended to meet the well-known conditions of Salam sale; and if it does so, it shall become permissible."*; the offsettable form: *"essentially not permissible by Shariah"*; options are not permissible | OIC-wide, 1992, before crypto |
| A | F3, A (normative), full text (leg) | IIFA Res. 147 (5/16), Dubai 2005, https://iifa-aifi.org/en/32905.html; Res. 85 (2/9) on salam, https://iifa-aifi.org/en/32507.html | confirms Res. 63; *"It is also not permissible to sell a commodity that has been purchased through Salam before taking delivery of it."*; salam capital *"should – in principle – be received promptly during majlis al-aqd"* | OIC |
| A | F4, A (normative), full text (A4). **Argues the other way.** | Securities Commission Malaysia, *Resolutions of the SC Shariah Advisory Council*, 2nd ed., pp. 75-81 | 11th meeting, 26 Nov 1997: *"the futures contract on crude palm oil is permissible as it is in accordance with Shariah principles"*; reason: *"specifications such as quantity, type, price and delivery date are made known ... Therefore there is no element of gharar"*; condition: *"for as long as they are free from the element of riba and gambling"*. 13th meeting, 19 Mar 1998: stock index futures *"does not contradict Shariah principles"* where *"the index component is made up of Shariah-compliant securities"* | Malaysia only. SC press release 2006 (leg, primary) adds single-stock futures. |
| A | F5, A (peer-reviewed journal), full text (A4), OCR. **Argues the other way.** | Kamali, M.H. (1996), "Islamic Commercial Law: An Analysis of Futures", AJISS 13(2), p.212 | on the claimed consensus against bay' al-kali' bi al-kali' (both counter-values deferred): *"evidence shows that such an ijmā' is unfeasible"* | One scholar's argument, 1996. Not replicated as a ruling outside Malaysia. |
| C | F6, C, full text (leg) | SeekersGuidance answer, 2 Oct 2025; Mohammed Amin, IFN column 2024 (practitioner opinion, for) | perpetuals *"remain impermissible (haram) even if no interest is involved"*; and, for: *"I didn't see why a properly drafted perpetual contract ... should be prohibited"* | Single-scholar or personal opinion. **No standard-setter text on crypto perpetuals was found.** |

### 4.2 Futures risks, retail mistakes, institutional controls (Hussain's question of 2026-11-03)

| Grade | #, depth | Source | Quote | Scope |
|---|---|---|---|---|
| A | R1, A-equivalent (rule), excerpt (leg) | 17 CFR 1.73, https://www.law.cornell.edu/cfr/text/17/1.73 | FCMs must *"Establish risk-based limits ... based on position size, order size, margin requirements"*, *"use automated means to screen orders for compliance with the limits"*, and stress-test *"under extreme but plausible conditions ... at least once per week"* | US clearing FCMs; binds the broker |
| A | R2, A-equivalent (standard), info page (leg) | CPMI-IOSCO PFMI 2012, https://www.bis.org/cpmi/info_pfmi.htm | initial margin at *"a single-tailed confidence level of at least 99 percent"* over the close-out period | Clearing houses |
| B | R3, B (FIA is the futures industry's trade association), full text (A4) | FIA, *Best Practices for Automated Trading Risk Controls and System Safeguards*, July 2024 | s.1.5: *"A kill switch is a control that, when activated, immediately disables all trading activity ... preventing the ability to enter new orders and cancelling all working orders"*; s.1.1 maximum order size | Industry practice; the seller is the futures industry |
| A | R4, A-equivalent (regulator data, aggregated), press release (leg) | ESMA, 27 Mar 2018 | *"74-89% of retail accounts typically lose money"* | **CFDs, not exchange futures**; accounts, not traders |
| A | R5, A (working paper of the published JFM study), full text (A4) | Barber, Lee, Liu, Odean, "Do Individual Day Traders Make Money? Evidence from Taiwan" | *"in the typical six month period, more than eight out of ten day traders lose money"*; *"Heavy day traders earn gross profits, but their profits are not sufficient to cover transaction costs"* | **Taiwan stocks**, 1995-99; not futures. Kuo and Lin (JBF 2013) on Taiwan futures was not reached. |
| A | R6, A (peer-reviewed, AFT 2026), abstract (leg) | Jia, Moallemi, Wang, Zeng, "Who Loses and Why?" | *"Leverage converts adverse price moves into forced liquidations, which exit at prices far worse than any voluntary trade"*; *"algorithmic takers approximately break even"* | Hyperliquid perpetuals. Abstract only: shapes, does not decide. |
| A | R7, A (BIS working paper), full text (A4) | Schmeling, Schrimpf, Todorov, "Crypto carry", BIS WP 1087, 2023 | carry *"can become very large (up to 60% p.a.)"*; *"risky due to spikes in margins and liquidations amid drawdowns"*; *"carry is a significant predictor of liquidations in futures positions"* | Crypto futures and perpetuals |
| A | R8, A-equivalent (the venue's own spec) (leg) | Kraken, Equity Protection Process | *"When your Margin Account Equity falls below the Liquidation Margin, Kraken automatically attempts to close your position"*; at unwind *"the remaining portfolio value of the margin account is transferred to your counterparties"* | Kraken Derivatives, non-US |
| A | R9, A-equivalent (regulator), press release (leg) | CFTC Release 8315-20, Nov 2020 | WTI May contract fell *"from $17.73 per barrel to settle at -$37.63 per barrel on April 20, the day before the contract expired"* | One delivered contract, one event |
| B | R10, B (State Street sells ETFs, against futures), full text (leg). **Argues the other way** on cost. | SSGA, "ETFs vs futures" | futures are *"'cheap' when implied financing is sub-SOFR"*; holders *"need to continuously manage cash and finance rates"* | US index products |

### 4.3 Appointing an outside Sharia authority (CL-789)

| Grade | #, depth | Source | Quote | Scope |
|---|---|---|---|---|
| A | A1, A (normative), full text (A4) | IFSB-10, *Guiding Principles on Shari'ah Governance Systems*, 2009 | Principle 1.1: the structure *"should be commensurate and proportionate with the size, complexity and nature of its business"*; fn 12 allows *"outsourcing such function to a Shari'ah advisory firm"*; fn 13: a single member *"would almost certainly put an IIFS at a disadvantage in terms of the collective wisdom and credibility"* and *"the independence of an individual member ... would be more questionable"*; para 41: *"A Shari'ah board can only be deemed 'independent' when none of its members has a blood or intimate relationship with the IIFS ... or its officers"*; an advisory firm is independent only if not a related party | Addressed to institutions offering Islamic financial services and their supervisors; binds no UK private operator |
| A | A2, A (normative), full text (A4) | Bank Negara Malaysia, *Shariah Governance* policy document, BNM/RH/PD 028-100, 20 Sep 2019 | S 12.5: a member *"must not serve the same IFI for more than nine"* years; S 12.7: *"must not accept any appointment in more than one licensed Islamic bank, one licensed takaful operator and one prescribed institution"*; S 11.4: attendance at least 75% | Malaysian licensees only |
| A | A3, A (peer-reviewed), abstract (leg). **Argues the other way.** | Garas (2012), IJIMEFM 5(2); El-Gamal, "Limits and Dangers of Shari'a Arbitrage" (working paper, full text, leg) | conflicts relate to *"the relation between the SSB members and the BoDs, and the membership in Islamic funds"*; *"strict adherence to Islamic principles is normally reduced to approval by shari'a boards"* (El-Gamal fn 2) | Banks and funds. Says that certification can add little real assurance. |
| B | A4, B, primary vendor text (leg) | Musaffa (sells subscriptions and portfolios), methodology page; Zoya (sells subscriptions), help page; Cusp Wealth release (certified by Amanie Advisors, which sells certification) | Musaffa: methodology certified by Amanah Advisors, *"do not guarantee compliance or outcomes under all circumstances"*; Zoya: *"our independent interpretation of these publicly available methodologies"*; Cusp: fatwa covering *"investment platform, screening methodology and operational structure"* | The three market models: certify the methodology, advise without a certificate, or a platform fatwa |
| C | A5, C (2009 trade press; 2012 journalism quoting a data vendor) (leg) | Opalesque 2009; Spear's 2012 | review retainer *"US$20,000 to US$55,000 (median of US$40,000)"*; *"top ten scholars ... 40 per cent of all board memberships"* | Funds and banks; old. **No price for a one-person operator was found.** |

## 5. Reconciliation (step 9): code, vault/ledger, research

- **CL-221.** The code (O3, O4, O8) and the ledger rulings in force (O2, O10) agree with the research's majority view: AAOIFI (F1) and the IIFA (F2, F3) prohibit futures by contract form. R-CL-21 (O1) disagrees. **Why:** an **assumption the literature has overturned**, or more exactly one it never held. R-CL-21's three conditions (fully funded, deliverable or council-listed, authority confirms) match no standard-setter's text. They come nearest to the IIFA salam route (F2), but miss two of its conditions: the price paid to the seller at contracting (F3, F1 cl. 3/2/2/1), and no resale before delivery (F3). An exchange-traded futures position, fully collateralised and deliverable, is still offsettable, and SS-20 defines futures by exactly that (cl. 2/2/3). The "council-listed compliant" limb is the Malaysian SAC route (F4), which judges effects (no gharar, no gambling) rather than form. It is a recognised minority position, A-grade as a normative text, but limited to Malaysia, and the SAC's own index-futures resolution concedes that *"contemporary ulama"* do not permit them. **R-CL-21 is the stale document; the gate is the reconciled owner today.** Which view AMOS follows is a Sharia authority's question (R4 clause (a)). That is why CL-789 is the precondition for CL-221, not a separate matter: without an outside authority, there is nobody to ask.
- **Hussain's 2026-11-03 question.** The research says a futures position adds risks spot does not have, each with a measured or primary source: forced liquidation at prices worse than any voluntary exit (R6, R8), carry and funding cost up to 60% a year in crypto (R7), expiry and delivery gaps (R9), and venue-side unwind (R8). Institutions control them in layers: margin at 99% one-tailed (R2), pre-trade limits and weekly stress tests at the broker (R1), and kill switches and order-size caps at the trader (R3). The estate's spot framework already has the trader-side layer (`capital_framework.py`, `live_risk.py`, the kill switch, account_sync, venue_guard; addendum 1060). It has nothing for margin, liquidation distance, roll or funding. The measured retail losses (R4, R5) are on CFDs and Taiwan stocks, not exchange futures. The one source that separates systematic traders from manual ones (R6, abstract) finds the systematic ones break even, so retail loss rates are not a forecast for AMOS.
- **CL-789.** Code and ledger agree: interim self-appointment, tier S4. The research adds a point the record does not state. **By IFSB-10 para 41 (A1), an operator self-appointment cannot be "independent"**, because the member and the institution are the same person. The self-appointment is honest as a house determination (S4), and it could never become an independent ratification. Every option in the research leaves G1-CERT's "compliant" gate where it is.

## 6. What the research says for each act (inform only: nothing is recommended to be done now)

**CL-221, for the occasion R-CL221-1 (iii) names (not before):**
1. On the majority standard (AAOIFI SS-20, IIFA), futures in every form AMOS could reach are prohibited, so the owner question would be answered by striking R-CL-21's eligibility clause and making O3 the stated rule.
2. On the Malaysian SAC route, a futures contract on a compliant underlying is admissible, free of riba and gambling. R-CL-21's "council-listed" limb points there. Adopting it needs an outside authority that holds that view (CL-789 first), and a futures risk framework that does not exist (section 5).
3. Crypto perpetuals have no standard-setter text either way (F6). On F2's form test, a perpetual is the offsettable form the IIFA calls not permissible. That classification is this note's reading, not a source's.
4. The gate's refusal also covers option, cfd, perpetual and swap. Options and swaps-as-practised are prohibited by SS-20 and the IIFA (F1, F2). No standard-setter text on CFDs was found.

**CL-789, the act Hussain takes when he chooses (addendum 562 §5: the longest external lead time):** the market offers three models (A4):
- (a) a single outside adviser on retainer: least cost; IFSB-10 fn 13 calls a single member weaker on credibility and independence;
- (b) a firm certifies the screening methodology (the Musaffa/Amanah model): the claim becomes "methodology certified by X", with implementation still the operator's;
- (c) a firm's board issues a platform fatwa (the Cusp/Amanie model): the strongest outward claim, with renewal terms unknown.
IFSB-10 para 41's related-party test and BNM S 12.5/12.7 (tenure and seat caps) are the standards' own guards against the capture A3 describes. They are good practice for AMOS, not obligations (A1 and A2 bind licensees only; no FCA text was found). **No fee for a one-person operator was found**, so any figure here would be grade C and old (A5). Before a decision, one E-grade step: ask two or three firms for written scope and fee. That is an external send, and it is his.

## 7. Break-test of this research (step 14)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** N/A. No figure is fitted and no strategy is scored.
- **Cost differences:** the carry and funding cost (R7, up to 60% p.a.) is a cost that spot does not carry. Any futures proposal at the occasion would need it registered in `cost_registry.py` before backtest. Recorded, not acted on.
- **A settled ruling it re-opens:** R-CL221-1. Not re-opened: section 0, and nothing is presented. O10 (2026-10-12) reads *"no options or futures positions"*. R-CL221-1 (ii) says no futures *"research series ... admitted to the hunt"*, while O10 and addendum 137 let a futures-form series be **read as information**. These are compatible: reading a series as a signal is not admitting a contract to the hunt. Named so the occasion reads both.
- **An existing module it duplicates:** none built. The planted run reads O3, O4 and O6 and adds no rule.

## 8. Measurement and simulation legs

**Own measurement (step 10), measured on this tree at 1e9f6b17:** the owner map of section 1 (grep and capability inventory); `score_milestone.py --on 2026-12-02` for the occasion (section 0); `crypto_screening.py`'s S4 precedent path; the live `data/compliance/authority_signoff.json`, read once without writing.

**Simulation leg (planted run):** tests/test_f71_futures_owner_map.py. No figure, threshold or policy moves, so there is no Monte Carlo. Two RED plants: a gate that has lost the future type, and a planted tree that wires `futures_screener_v1`. Each must be read as admitting. Their GREEN twins are the live gate refusing all five derivative types and the live tree carrying no caller. 5 collected, 5 passed (2026-12-02). It reads code only, no live store.

**Agreement:** the three legs agree that every running path refuses futures, and that the majority Sharia standard (AAOIFI SS-20 in full text, IIFA) prohibits them by contract form. They DISAGREE in two places. (1) R-CL-21's text against everything else: a stale ruled text whose conditions match no standard-setter, nearest to the IIFA salam route but missing pay-at-contract and no-resale. (2) The research itself is split, with a recognised minority (SC Malaysia SAC; Kamali) admitting futures on a compliant underlying. Which side AMOS follows needs an authority AMOS does not have (CL-789). On CL-789 the legs agree: the act is untaken. The research adds that a self-appointment cannot meet IFSB-10's independence test.

## 9. Leftovers (for the occasion and for the assistant)

- R-CL-21's eligibility text (ledger line 20984) stands unstruck against R-CL221-1 and O10. Striking it IS the owner decision. For the occasion, not now.
- `futures_screener_v1` (O6) is a dormant admitting seam, pinned unwired by the planted run.
- The dispatcher hands a mixed cluster (one deferred row plus one live row), which R-CL221-1 (iv) did not foresee (section 0). For the assistant to read; not logged as a fault, because the dispatcher's rule is stated and the hand was approved in batch B-2026-12-02.
- Sources not reached: AAOIFI's own SS-20, SS-10 and GS-1 texts (members only), Kuo and Lin 2013 (Taiwan futures), CME SPAN, a current FCA statement, and any fee for a one-person operator.
