# R-CL1518: R-24 (c) admits a note on any A/B row, while addendum 1833 admits a source only on its full text (F236-R24-SIM-LEG-FROM-WORDS)

**Four-step: step 2 of 4**

- **Session:** A6, worktree wt-A6, 2026-12-22.
- **Row:** CL-1518 (F236, joined by mechanism), logged 2026-12-22 by A3 (door lines 90405cca, vault ed2d8e7b). Needs a ruling: R-CL1518-1, *which rule governs a build note whose external leg is honestly empty: R-24 (c)'s three-leg admission or addendum 1833's full-text rule, and whether a NOT USED row may count as a leg.*
- **Read at:** HEAD 4e8247f0 (tools/r24_conformance.py unchanged since).

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim:** the landing check for R-24 (c) counts a graded leg from any table line that begins with an `A` or `B` cell. Addendum 1833 says a source counts only on its full text. So a note whose one external source cannot be read in full either cannot land or lands on a row that says the source was not used.

**File and quote:** `tools/r24_conformance.py`: `_GRADE_ROW = re.compile(r"^\|\s*(A|B)\s*\|", re.M)`, and `note_legs` sets `"graded_source": bool(_GRADE_ROW.search(text))`. `note_conforms` names the miss `"no graded (A/B) source row"`. `tools/safe_commit.py` (F74 / CL-863) refuses a NEW note that R-24 (c) does not admit. The row's text is never read.

**Step 1 (our own data):** measured on this tree, `research/data/R-CL1518/measure_rows.py` (output `measure_rows.json`), over all 953 `research/R-*.md`:
- 857 notes carry at least one A/B row, and 96 carry none.
- **5 notes meet the graded leg ONLY with rows that say NOT USED, SUMMARY-ONLY, UNFETCHABLE, abstract only or paywalled:** R-CL1007-1-negated-provisional-cue.md, R-CL1044-1-e2-3-instrument-four-steps.md, R-CL1179-weekly-monthly-arms.md, R-CL1458-router-two-records.md, R-CL616-7-deferred-ask-tracker.md. Each is admitted by the regex on rows that record no read.
- 84 further notes carry at least one such row beside a read one.
- The row's own case: A3's research/R-F268-quote-grade-and-collar.md was refused (`Nothing committed`). Its one external source (IBKR Client Portal API v1) returned HTTP 403.

**Step 2 (the failing thing's own docstring):** `note_legs`: *"Which of the three legs a research note carries ... a graded A/B source, a D measurement on our own stores, a simulation — three legs that share a source are one leg."* The leg is defined as a SOURCE graded A or B. A row that records the source as not read is not one. The regex reads the grade cell only.

**Step 6 (the record):** addendum 1833 (Hussain, 2026-12-22): a source counts only on its FULL text, and an unread one is marked NOT USED until it arrives. R-24 (c) (the three legs) is ruled, and F236 / CL-888's R-CL888-1 (ii) and -2 (f) are RATIFIED (ledger 6d451fde): the simulation leg is read from a declared FILE, not from words. Clause (a) of R4 applies: two owners disagree, and the disagreement IS the finding.

**The step that answered:** step 6 with step 2. The check reads a leg from words, as CL-888 found for the simulation leg, and the two rulings have since diverged on what a source is.

### 1.1 R-CL1518-1, the options, each broken alone

- **O1 — status quo:** any A/B row counts. *Breaks:* certifies research addendum 1833 says did not happen. Measured: 5 notes are admitted on unread rows alone. It also teaches padding: the cheapest way past a 403 is a NOT USED row.
- **O2 — a row counts only when it is read:** an A/B row whose text says NOT USED, SUMMARY-ONLY or UNFETCHABLE is not a leg. No escape is offered. *Breaks:* A3's note, and any build whose only source is unreachable, can never land. That stalls a build on evidence, and the ruled "never block a build on evidence" (re-ruled; feedback on record) forbids it. It also re-grades 5 landed notes as non-conforming. The ratchet reads that as a regression, so the census must take them by name.
- **O3 — O2 plus an honest empty leg, declared and listed:** an unread row is not a leg, AND a note may declare `**Graded leg: none read in full** (<why>, the asks <ids>)`. It is then admitted at landing, LISTED BY NAME wherever the ratchet or the landing report reads it (the F74 / CL-863 pattern for the four-step line), and its addendum must carry the open literature ask. *Breaks to test:* the declaration becomes the new padding, because it costs one line. The counter is that it is named in every report and must cite an ask id that exists. Is that enough? To be measured in step 2 against how CL-863's four-step line has been used.
- **O4 — read the refetch record instead of the note's words:** the graded leg is met when the note's `.refetch.json` (refetch_check) shows at least one A/B source fetched in full. *Breaks:* most build notes carry no refetch record (refetch runs where a note asks Hussain). It ties every build note to a paid or network step. It is also not offline-checkable at landing when the record is absent.
- **O5 — drop the graded leg for build notes:** R-24 (c) applies to proposals only. *Breaks:* it re-opens a settled ruling (R-24 (c)), which is the break-test's named failure. Dropped.

**Leaning after step 1 (not a recommendation yet):** O3, with O4's record read where it exists. To be broken against graded sources in step 2: graded evidence on checklists that certify on presence (Goodhart / Campbell) and the one that argues the other way (a declared exception becomes a routine bypass).

## 2. Step 2 — graded research, and the options broken against it

### 2.1 Own measurement: has CL-863's declared exception turned into a bypass?

O3 copies CL-863's pattern: declare the exception and get admitted, LISTED BY NAME. So the first question is how that pattern has been used. Measured on this tree with `research/data/R-CL1518/measure_four_step_line.py` (output `measure_four_step_line.json`, committed at step 1), derived from data over every `research/R-*.md` carrying `**Four-step: step k of 4**`:

- **106 notes declare the line. 56 of them still miss an R-24 (c) leg.**
- **24 of those 56 were first committed more than 14 days before 2026-12-22.** 23 still declare step 1 and 1 declares step 3. 18 miss the graded leg and 9 miss the Agreement line.
- **Nothing reads that list.** Grep over every non-research file: `four_step_step` is read only by `landing_reasons` (to admit) and by `survey` (to count, `notes_four_step_in_progress`). No health check, ratchet clause or report ages it or names an owner. The "LISTED BY NAME" promise in `tools/r24_conformance.py:208-211` is a tally, and a tally can only be read by someone who goes looking.
- Of the 5 notes admitted on unread rows alone (step 1), 2 also declare step 1 (R-CL1044-1, R-CL616-7). The other 3 (R-CL1007-1, R-CL1179, R-CL1458) declare nothing. They are admitted only because the regex reads the grade cell.

**What this shows (scope):** a declared exception with no end date, and no reader, became a standing state for about a quarter of its users. This is one store and one exception, which is small N. It does not show *why* the notes stalled: some four-step notes append their later steps but never update the step-1 line, so a stale line can sit on a finished note. It does show the mechanism O3 would copy has no way to end. **O3 as written in step 1 inherits that defect.**

### 2.2 The estate's own vocabulary for an unread source

`adaptive_apex/governance/refetch_record.py` (RULED, R-CL616-4 D2, addendum 1630) already defines the states. An author marks a row **NOT USED**, and refetch skips it. The checker marks a row **UNFETCHABLE** or **SUMMARY-ONLY** (`UNREAD`), and those rows are "LISTED for Hussain and never passed or held". So a row that says it was not read is already, by a ruled module, not evidence. The landing regex is the one reader that disagrees, which is a stale reader rather than a new policy. Any option must use these words and must not coin new ones.

**No literature-ask record exists.** S4 search: `capability_inventory --check literature / "full text" / refetch`, a Grep for `READING LIST|literature ask` over `*.py`, and the newest-mtime listing of the live `data/governance/`. Addendum 1833's asks travel as messages to amos-assistant (`coord_events.jsonl`). An option that requires "cite the ask id" therefore needs a record that does not exist. Inventing one would be new scope this row does not need.

### 2.3 Graded sources (full text only, per addendum 1833)

All three PDFs were fetched by this session's research leg on 2026-12-22 and read in full. They are cited by sha256 prefix and not committed.

| Grade | Source (read in full) | Finding, quoted | Scope |
|---|---|---|---|
| A | Bicchieri, Gächter, Molleman & Nosenzo (2025), "Group identity and peer effects in rule-following", J. Econ. Behav. Organ. 239:107264, CC BY; https://pure.uva.nl/ws/files/266400974/Group_identity_and_peer_effects_in_rule_following.pdf (sha256 b33d95e966fc85dd) | Abstract: *"examples of rule violations trigger further rule violations, even though overall rule compliance remains high."* Compliance was 60.2% after observing no violation and 54.5% after observing 1 in 7 (p < 0.001). Pre-registered AEARCTR-0010950, N = 7,033. | US online workers, a 4-minute maze task, unsanctioned violations, no punishment. It does NOT test a declared, sanctioned exception, and it does NOT show that a no-exception rule does better. Its replication is the authors' claim; that paper was not read. |
| C | Campbell (1976), "Assessing the Impact of Planned Social Change", reprinted JMDE 7(15) 2011; https://jmde.com/index.php/jmde_1/article/download/297/292 (sha256 8e5c0735c0ef6b28) | p.34: *"The more any quantitative social indicator is used for social decision-making, the more subject it will be to corruption pressures."* p.34, on covert evasion: *"Failure to record all citizens' complaints ... are simple evasions which are hard to check."* | The author calls his evidence *"predominantly anecdotal"*. It is graded C and **not leaned on**: it names the risk and decides nothing. |
| E | Simkin & Roychowdhury (2003), "Read before you cite!", arXiv cond-mat/0212043; https://arxiv.org/pdf/cond-mat/0212043 (sha256 366ca10fbdaf6701) | p.1: *"only about 20% of citers read the original"* (R ≈ 0.17 to 0.22, from repeated misprints among 4,300 citations). | One model, one cited paper, physics, before 2003. It shows that a citation can be present without being read, which is what the regex certifies. It is worth pre-registering here. On our own store, the equivalent measure is §1.0's count of unread-only rows. |

**NOT USED (full text not reached; asked of Hussain through amos-assistant under addendum 1833):**
- Banja, J. (2010), "The normalization of deviance in healthcare delivery", Business Horizons 53(2):139-148, doi:10.1016/j.bushor.2009.10.006. PMC2821100 returned reCAPTCHA. Europe PMC returned 403.
- Koppel, R. et al. (2008), "Workarounds to barcode medication administration systems", JAMIA 15(4):408-423, doi:10.1197/jamia.M2616. PMC2442264 returned reCAPTCHA. OUP showed the abstract only.

**What the graded leg does and does not settle.** No full-text source measures the two questions that separate O2 from O3. Does a declared, named exception turn into a routine bypass? Does a check with no exception drive covert workarounds? Both are open on the literature, and no option rests on the two NOT USED sources. The A-graded finding is narrower: violations that are *visible* breed more violations. It argues against O1, where 5 notes stand silently on unread rows. It does not choose between O2 and O3. The question that does separate them is answered on our own store (§2.1): a declared exception with no end and no reader became a standing state.

### 2.4 The options broken again

- **O1 — status quo:** broken. It certifies unread sources (§1.0: 5 notes), and the A source warns that a visible, uncorrected violation spreads.
- **O2 — an unread row is not a leg, with no exception:** still breaks on "never block a build on evidence". It also contradicts `refetch_record`'s own design, which LISTS unread rows for Hussain and never holds on them. Kept only as the comparison arm.
- **O3 — O2 plus a declared, listed empty leg:** **broken as written in step 1.** §2.1 shows the pattern it copies became standing for 24 of 56 notes. The repair, **O3′**, needs three conditions:
  - the declaration `**Graded leg: none read in full**` is admitted only beside at least one A/B row marked unread, so it points at a named source awaited;
  - the reader of unread rows uses `refetch_record`'s own words (NOT USED, UNFETCHABLE, SUMMARY-ONLY, plus "abstract only" and "paywalled" as measured in §1.0);
  - the declared notes are listed by name **with their age**, and a note past a stated age becomes a named item that someone reads. The age is chosen a priori and is a new number, PROVISIONAL.
  O3′ does NOT require an ask id, because no literature-ask record exists (§2.2).
- **O4 — read the refetch record:** a refinement inside O3′, not a rival. Where `research/<stem>.refetch.json` exists, its UNREAD verdicts override the note's words for that row. Where it does not exist (most build notes), the words are read.
- **O5:** dropped at step 1. It re-opens R-24 (c).

**Leaning after step 2:** O3′ with O4 inside it, to be recommended at step 3 with its break-test against the seven checks.
