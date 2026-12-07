# R-CL1082-1 — the sitting re-asks a raise whose question a LATER addendum ruled (F35, CL-1082)

Session A2, worktree wt-A2, 2026-12-07. CL-1082 was logged by A2 through the door (vault 9c616329). amos-assistant
asked for its four steps in F35, PROVISIONAL, so the cluster can close.

**Four-step: step 2 of 4**

## 1. The question

`adaptive_apex/alerts/rulings.py` `_ledger_items` retires a raise only by:
- a dated item disposition (`_item_retired`: *"This is how a session that READ both records retires an item;
  nothing is inferred."*);
- a note that it was taken in place;
- a blanket ratification of provisionals.

Nothing reads a LATER addendum that rules the raise's own question. ADD-1529 (R-CL994-1) is on the sitting today
though 1542 *"RATIFIED by Hussain as recommended"* R-CL994-1. That is an R2 re-ask.

**The decision:** how such a raise leaves the sitting. It changes what reaches his sitting, so it is his. Options:
- **A.** A reader retires a raise automatically when a later ruled CLAUSE names every one of its question ids.
- **B.** Written dispositions only, one per answered raise, after a session reads both records (the module's own
  rule), with nothing inferred.
- **C.** A REPORT: the reader names each such raise as "answered later?" with the ruling it found, and retires
  nothing. A session reads both records and writes the disposition (B's act, found by C's reader).

## 2. Step 1 — each option broken alone on the stores

Measured on the live ledger at afed88d4 with `research/measure_cl1082_clause_reader.py`, `_ledger_items('.')` at
**181** items:

| reader | rule | raises it would retire |
|---|---|---|
| segment-level (measured under CL-1007) | any id of the raise named anywhere in a later ruled segment | 89 of 183 |
| clause-level | an id named in a later ruled SENTENCE (affirmed verb, no partial or deferral word) | 25 |
| clause-level, ALL ids | every question id of the raise ruled in such a sentence later | **19** |

**Broken cases seen in the measurement:**
- ADD-789 and ADD-790 ask R-CL244-9 and -10; 791 rules only -10.
- ADD-1541 asks R-LAW-2 and R-LAW-4; 1567 rules R-LAW-4 for A8 alone.
- ADD-1624 asks R-CL695-1 and -3; -1 was ruled BEFORE the raise.

The ALL-ids rule refuses these. Two of the 19 need a hand reading:
- ADD-760: R-CL224-1, "amended in its liquid case" at 765;
- ADD-1054: R-CL203-1, inside 1058's R-CL203-2 sentence.

The rest each name the raise's own id in a sentence that RULES or RATIFIES it (for example ADD-1529 /
R-CL994-1 at 1542, and ADD-1634 / R-CL1073-1 and -2 at 1642).

- **A, broken.** An automatic retirement whose matches include amendments (760) and cross-references (1054) retires
  on inference. The module's own rule (*"nothing is inferred"*) and CL-1007's measured 89 say why that is unsafe. A
  wrong retirement silently hides an owed question, the failure the sitting route exists to prevent.
- **B, broken alone.** It has no finder. 19 answered raises sat unfound until this measurement, and a session must
  read the whole ledger to find the next one.
- **C, not broken on the record.** It retires nothing by inference: the fail-closed direction. Its cost is a
  written act per item, which is B's. It is the finder B lacks.

**Agreement:** A breaks on the module's own rule and on 760 and 1054. B breaks on discovery. C survives as B's finder.

## 3. Step 2 — graded sources, full text, at each break

Read by a research leg on 2026-12-07. The fetch tool returned longer sentences in consecutive pieces, joined here
as the tool gave them.

| Grade | Source | Depth, and use |
|---|---|---|
| A | Parasuraman, Sheridan, Wickens, *A model for types and levels of human interaction with automation*, IEEE Trans. SMC-A 30(3):286-297, 2000, DOI 10.1109/3468.844354, read at https://www.slideshare.net/slideshow/psw-67316430/67316430 | full text (an unofficial upload, not checked against the IEEE copy; the first 100,000 of 180,956 characters read): A's and C's break |
| A | Parasuraman & Manzey, *Complacency and Bias in Human Use of Automation: An Attentional Integration*, Human Factors 52(3):381-410, 2010, DOI 10.1177/0018720810376055 | abstract-only, NOT USED for the decision: quoted as the argument the other way |

- Parasuraman et al. 2000, s IV.C: *"For decision and action automation, however, high levels should be implemented only for low-risk situations (indicated by the upper arrow in the middle scale in Fig. 4)."* That is A's break. Retiring a raise from his sitting is decision automation over an owed ruling, which is not low-risk: a wrong retirement hides his question.
- Parasuraman et al. 2000, s IV.C: *"High levels of information acquisition and analysis automation can be pursued and implemented if the resulting system can be shown to be reliable."* That is C: a reader that FINDS and REPORTS candidates is information automation.
- Parasuraman & Manzey 2010, abstract, **arguing the other way**: *"Automation bias results in making both omission and commission errors when decision aids are imperfect."* A report-only aid is still over-trusted. C's reader is imperfect (ADD-760 is a false match), so the session that writes the disposition must read both records, not the report.

**Agreement:** the two sources agree that automating the DECISION is the risk, and that even an information aid
is over-trusted. Step 1's measurement shows the aid IS imperfect (760). That points to C with a required reading
step, never to A.
