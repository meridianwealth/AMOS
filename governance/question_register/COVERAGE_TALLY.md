# Coverage tally — Sheet → register

Source: fold-in Sheet, revision 100, 44 tabs, 8,448 rows. Checked row by row by ID on 2026-11-16. Missing: 0.

| Status | Tabs | Meaning |
|---|---|---|
| IN_REGISTER | 12 | Questions, tests, families, rules, stage, lens coverage — loaded by the agent |
| REFERENCE | 18 | Opened on demand (provisions, parameters, checks, routes, builds, baseline, issues, glossary, crosswalks) |
| AUDIT_TRAIL | 11 | Provenance only (raw text, traces, file lists, readmes, script runs) — stays in the Sheet |
| SUPERSEDED | 2 | Schema false-pass tests → now enforced by schema + validator |
| RESOLVED | 1 | Label collisions → resolved by decision 2 (estate IDs canonical) |

## By tab

| Tab | Rows | Status | Destination | Missing |
|---|---|---|---|---|
| Questions_Canonical | 132 | IN_REGISTER | existing/stage_*.json | 0 |
| P2_Questions_New | 15 | IN_REGISTER | existing/stage_*.json | 0 |
| P3_Questions | 89 | IN_REGISTER | existing/part3.json | 0 |
| P2_CQ_Updates | 63 | IN_REGISTER | merged as part2_extension | 0 |
| Provisions | 392 | REFERENCE | reference/provisions/ | 0 |
| P2_Provisions | 90 | REFERENCE | reference/provisions/ | 0 |
| P3_Provisions | 450 | REFERENCE | reference/provisions/ | 0 |
| P2_Parameters | 207 | REFERENCE | reference/parameters.json | 0 |
| P2_Unknowns_Conflicts | 171 | REFERENCE | reference/unknowns_conflicts.json | 0 |
| P2_Estate_Checks | 416 | REFERENCE | reference/estate_checks.json | 0 |
| P2_Route_Actions | 117 | REFERENCE | reference/route_actions.json | 0 |
| P2_Implementation_Items | 251 | REFERENCE | reference/implementation_items.json | 0 |
| P2_Stage1_Criteria | 7 | REFERENCE | reference/stage1_criteria_p2.json | 0 |
| P3_Estate_Facts | 73 | REFERENCE | reference/baseline_facts.json | 0 |
| P3_Test_Register | 284 | IN_REGISTER+REFERENCE | tests/canonical_78.json + reference/tests_other_families.json | 0 |
| P3_78_Plan | 78 | IN_REGISTER | tests/canonical_78.json | 0 |
| LF_Questions | 160 | IN_REGISTER | families/LF*.json | 0 |
| LF_Families | 19 | IN_REGISTER | families/LF*.json | 0 |
| Q_Framing_Review | 236 | IN_REGISTER | existing/*.json framing | 0 |
| Lens_Coverage | 37 | IN_REGISTER | index.json lens_coverage (+patterns) | 0 |
| Stage_Definition | 13 | IN_REGISTER | index.json stage | 0 |
| LF_Design | 11 | IN_REGISTER | index.json rules | 0 |
| Question_Trace | 606 | AUDIT_TRAIL | raw source variants of questions → provenance only; canonical forms are in register | 0 |
| P2_Question_Trace | 218 | AUDIT_TRAIL | raw source variants → provenance only | 0 |
| Source_Sections | 581 | AUDIT_TRAIL | source section index | 0 |
| Raw_Text_Deduped | 3031 | AUDIT_TRAIL | raw text | 0 |
| Files | 56 | AUDIT_TRAIL | file inventory | 0 |
| P2_Files | 340 | AUDIT_TRAIL | file inventory | 0 |
| README | 10 | AUDIT_TRAIL | fold-in notes | 0 |
| P2_README | 7 | AUDIT_TRAIL | fold-in notes | 0 |
| Schema_Tests | 12 | SUPERSEDED | false-pass findings → enforced by schema/answer_record.schema.json + validator | 0 |
| P2_Schema_Tests | 15 | SUPERSEDED | same as above | 0 |
| Prefold_Issues | 13 | REFERENCE | reference/open_issues.json (true status; 5 open decisions in index.json) | 0 |
| P2_Prefold_Issues | 12 | REFERENCE | reference/open_issues.json | 0 |
| Element_Profiles | 38 | REFERENCE | reference/glossary.json | 0 |
| Vocabularies | 41 | REFERENCE | reference/glossary.json | 0 |
| P3_README | 7 | AUDIT_TRAIL | fold-in method/meta (Part 3) | 0 |
| P3_Gap_Findings | 5 | REFERENCE | reference/crosswalks.json | 0 |
| P3_Coverage_v913 | 30 | REFERENCE | reference/crosswalks.json | 0 |
| P3_Crosswalks | 66 | REFERENCE | reference/crosswalks.json | 0 |
| P3_Script_Runs | 21 | AUDIT_TRAIL | fold-in method/meta (Part 3) | 0 |
| P3_Label_Collisions | 14 | RESOLVED | resolved by decisions 2–4 | 0 |
| P3_Issues | 8 | REFERENCE | reference/open_issues.json (renumbered IS-26–29) | 0 |
| LF_README | 6 | AUDIT_TRAIL | summary | 0 |

## Checks
- Question traces: 824 source variants, all map to register questions (9 discarded as noise by design).
- Part 2 extensions: 63/63 merged into existing questions.
- Families: 23 LF families + 21 existing families (stage 00, A–T) + Part 3 group.
- Questions: 216 LF + 236 existing = 452.
- Lenses: 37/37 meet policy (dedicated family and ≥10 questions); run tools/lens_coverage.py to re-check.
- Open decisions surfaced: IS-03, IS-08, IS-13, IS-20, IS-25.
