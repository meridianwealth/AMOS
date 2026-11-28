# R-I52 — how long each self-resolved ruling has waited, and whether the sitting can see it (CL-93)

*Research, break tests, simulation and build, 2026-10-05, under Hussain's
standing instruction for health-checker upgrades this session. Builds the
receipt `research/R-GOV-delegation-interval.md` §6 named as "the one thing to
build"; the HALT list, the sitting cap and the overturn bound stay X24's.*

## 1. Route — the claim, with its file and quote (R4)

CL-93 (vault `05-build/open-items.md`): *"Provisional self-resolutions age
with nothing reporting it"*, with the evidence *"the sitting presents every
item"*. R4 step 1, our own data: the sitting's queue
(`adaptive_apex/alerts/rulings.py` `queue`) measured on 2026-10-05 carries 62
items and **none of R-1..R-24**. Step 2, the module's own docstring: it reads
*"the ledger's addenda whose RULINGS line raises something"* — and its code
requires the word "raised" and drops a line that begins "none". Step 3, the
provisionals' own record: vault `05-build/health-checker-closure-build-order.md`
§6, *"Each is SELF-RESOLVED … and reads as self-resolved until his confirm"* —
a file the sitting never opens. The claim survives, and CL-93's evidence
sentence is wrong in the direction that matters (R4 clause a: two owners
disagree — the fault row and the queue's code — and that IS the finding).

## 2. Gap

**Missing:** a reading, from the provisionals' own records, of which wait on
the owner, for how long, and whether the sitting can see each. **What runs
today:** nothing reports them; the owner learns of a self-resolution only by
asking (addenda 561, 567: both misreadings were caught by his questions).

## 3. Differential

(a) The provisionals are confirmed and the record just doesn't say so; (b)
they are waiting and in the sitting under another id; (c) they are waiting
and invisible. Separated on the live record: (a) refuted — addendum 571 says
*"R-1..R-24 still await confirm"*, and no later sentence confirms one (§8
test 2 after the rule was fixed); (b) refuted — no queue item's text names an
R-id; (c) holds for 24 of 25.

## 4. Pre-mortem

The receipt failed in a month — why? (1) It read a waiting ruling as settled
and hid it — the dangerous direction. (2) It counted one ruling twice and the
owner stopped trusting the count. (3) It flooded the sitting and the owner
rubber-stamped 24 items in one tap. Each is a break test (§8); (3) is why the
receipt adds nothing to the queue.

## 5. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Aghion & Tirole, *Formal and Real Authority in Organizations*, QJE 1997 | the principal keeps formal authority only through the decisions he commits to review; an act he cannot see is real authority transferred without his knowing |
| A | Leveson, *Engineering a Safer World* (STAMP), MIT Press 2011 | a constraint without a feedback channel is a hope; the sitting is the channel, so what does not reach it is uncontrolled |
| A | Alonso & Matouschek, *Optimal Delegation*, RES 2008 | the delegation interval works only if acts outside it are escalated; an escalation that never arrives is an interval with no edge |
| A (contrary) | Parasuraman & Manzey, *Complacency and Bias in Human Use of Automation*, Human Factors 52(3), 2010 | under load, a reviewer of automated proposals accepts them without checking — a receipt that dumps 24 items on the sitting invites a one-tap batch accept, which is review in name only. Applied: the receipt NAMES, it does not enqueue; the sitting's own batch cap and one-way-first order (addendum 569) and X24's K govern how they are sat |
| D | the live records, 2026-10-05 | 25 waiting provisionals (R-1..R-22 less the withdrawn R-6, R-24, addenda 581 and 592); the sitting carries 1 (581) |
| D | `scripts/mc_governance_interval.py` | the rule against the first form and the sitting's reader on generated records |
| D | `scripts/mc_ai_governance_compare.py` (R-GOV2) | a reviewer facing a backlog rubber-stamps; a capped, irreversible-first sitting takes leaks 0.17 → 0 — the contrary source's point, measured |

## 6. Reconciliation

Code: the sitting reads "raised" lines and the register, so self-resolutions
recorded as self-resolutions never reach it. Vault: R-GOV §5 says they are
"listed for the sitting"; CL-93 believed they were. Research: the review
channel IS the control, and a flooded channel is no control either. The
disagreement is between the vault's belief and the code, and the reconciled
build is a receipt that makes the invisibility visible to the CHECKER — while
routing the items into the owner's queue is left to the owner (§7).

## 7. Classification

Inside the delegation interval: a nightly receipt in shadow; no money, no
order, no number in a decision path (the receipt's AMBER is decided by
invisibility, not by an age threshold). **Outside it, and not built:**
feeding the provisionals into the sitting changes what is sent to the
owner's phone — an external send, on X24's proposed HALT list. Filed as a
fault-log row with the remedy proposed.

## 8. Break tests, in the order they bit

1. **The first confirm rule hid two waiting rulings** — R-18 ("standing
   until his confirm — **R-18**": the noun) and R-24 ("the formulation
   proposed for confirm"). Fixed: past-tense verbs only (confirmed,
   ratified, "RESOLVED (Hussain").
2. **The sentence was still too coarse** — addendum 561's header confirms
   R-23 and mentions R-24 in passing, and R-24 read settled. Fixed: a confirm
   governs the NEAREST reference before it, within 80 characters (a range
   counts as one reference). 80 is **chosen a priori**: a clause, not a
   paragraph; the planted forms pass at it and the live record has no
   confirm further than that from its id.
3. **Addendum 506 counted R-20 twice** — its RULINGS paragraph wraps and
   names R-20 on its second line. Fixed: the paragraph is read whole.
4. **"R-6 withdrawn for R-6b" withdrew the successor.** Fixed: the id BEFORE
   the word is the one withdrawn.
5. **The simulation's second plant MISSED** — with every provisional line
   saying "raised", the sitting carried 0.71, not ~1. The cause: the form
   "none raised. Self-resolved …" (506's) fails the sitting's "starts with
   none" filter. **The sitting's second blind spot**, beside the unread build
   order; filed with the first. The plant was corrected to remove it.

**Checked before adopting:** no holdout; no hindsight label (each fix names
the live sentence that broke it, and the tests plant each form two-way); N
stated (25 live, 300 × 25 generated); no uncounted trial; no cost change;
settled rulings — R-GOV and X24 served, not re-opened, and nothing is added to
the owner's queue; duplicate module — none: the queue and the tickets are
read from `alerts/rulings.py`, the ratified-ruling register
(`governance/ruling_register.py`) holds no bare R-n id.

## 9. Simulation — `scripts/mc_governance_interval.py` (R24; both plants RED)

300 records × 25 provisionals, seed 20261005:

| reader | waiting read as settled (hidden) | settled read as waiting | waiting it carries |
|---|---|---|---|
| **RULE (this build)** | **0.00** | 0.00 | 1.00 |
| SENTENCE (the first form) | 0.59 | 0.00 | — |
| SITTING (the owner's queue today) | — | — | **0.05** |

The rule's zero is on forms generated from the live ones — the honest limit
the gate states; the live replay is the independent leg.

## 10. Result on the estate

`HC.governance.interval`, nightly at step 6s, in SHADOW (H68 refuses it a
prospective record — no sitting has yet answered a provisional): *24 of 25
provisionals awaiting confirm are INVISIBLE to the sitting (oldest 3 days)*;
overturn rate UNMEASURED; HALT-class leg SKIPPED (X24 unratified).

**Agreement:** the three legs agree. The literature (A) says formal authority
is kept only through what reaches review, and — contrary — that a flooded
review is no review; the measurement on the live records shows 24 of 25
self-resolutions never reaching the owner's sitting; the simulation shows the
rule listing every waiting provisional where the first form hid 59% and the
sitting carries 5%. **Where they disagree, the finding:** the contrary source
argues against the obvious fix (push them all to the sitting), so the build
stops at making the invisibility measurable and leaves the routing to the
owner — and the second plant's miss found a second way the sitting goes
blind.
