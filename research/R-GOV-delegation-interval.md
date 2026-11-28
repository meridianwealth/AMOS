# R-GOV — Top-tier governance, top-tier agent empowerment, and progress: how they balance

*Research, break tests and simulation, 2026-10-05, on Hussain's question:
"research and break test to see how to have top tier governance work in
balance with top tier agent empowerment and project progress." Three legs
and an Agreement line, per R-24 (c).*

## 1. The question, made precise

Three things pull against each other: the owner's AUTHORITY over what the
estate becomes (every threshold, every pound, every architectural claim is
his), the agent's EMPOWERMENT to decide and build without asking, and the
PROGRESS of the build. The estate already holds rules at both ends — *"a
blank ruling bracket means HALT"* (CLAUDE.md) and *"never block a build on
evidence; only a ruling blocks"* (ruled 2026-09-19) — and has for three days
been running a de-facto middle: twenty-four rulings self-resolved under
delegation, built on, and queued for confirm. The question is whether that
middle is a principled policy or an accident, what its guardrails are, and
where it breaks.

## 2. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Aghion & Tirole, *Formal and Real Authority in Organizations*, QJE 1997 | formal authority (the right to decide) and real authority (who actually decides, by information) separate; an overloaded principal who keeps formal authority but delegates real authority gets more agent initiative, at the cost of occasional decisions he would not have made. The principal's lever is which decisions he commits to review |
| A | Alonso & Matouschek, *Optimal Delegation*, Review of Economic Studies 2008; Holmström 1984 | the optimal contract is an INTERVAL: the agent chooses freely inside a set and must escalate outside it; the set widens as the agent's bias shrinks relative to its information advantage. The interval is defined on the ACT, not case by case |
| A | Dessein, *Authority and Communication in Organizations*, RES 2002 | delegating beats communicating-then-deciding whenever the agent's bias is small relative to its informational advantage — the owner should delegate what he would have rubber-stamped and keep what he would have changed |
| A | Frey & Jegen, *Motivation Crowding Theory*, J. Economic Surveys 2001 | control perceived as distrust crowds out initiative; control perceived as information supports it. The FORM of oversight decides which |
| A (contrary) | Kerr, *On the Folly of Rewarding A, While Hoping for B*, Academy of Management J. 1975 | an agent judged on a proxy optimises the proxy — an agent that classifies its own acts as "reversible" to stay inside the interval will drift the classification. The interval's boundary cannot be the agent's judgement call |
| A | Leveson, *Engineering a Safer World* (STAMP), MIT Press 2011 | safety is a control problem: constraints enforced by a control structure with feedback; an unenforced constraint is a hope. The sitting and the overturn count are the feedback |
| A | Shamir, *Transforming Command: The Pursuit of Mission Command*, Stanford UP 2011 | Auftragstaktik: clear intent plus decentralised execution produces tempo; its documented failure mode is unclear intent, where autonomy produces confident divergence |
| B | Beyer et al., *Site Reliability Engineering* (2016), error budgets | a BUDGET for autonomy's errors: autonomy runs while the budget holds and tightens when it is spent; measured, not argued. Practitioner, self-published |
| B (contrary) | Amodei et al., *Concrete Problems in AI Safety* (arXiv 2016); the scalable-oversight line | an agent's self-report of its own compliance is the weakest evidence of it; oversight must read the act, not the agent's account of the act |
| D | this estate's ledger and register (measured 2026-10-05, §3) | 211 RULINGS lines since the chain began, 159 "none", 12 self-resolved provisional, 6 "await confirm"; 2 overrules of engineering proposals in ~90 days (addenda 217, 386), both the same day; throughput by day 1–45 addenda; R-1..R-24 queued since 2026-10-02/03; I49/I50 the two rows blocked on a ruling today |
| D | `scripts/mc_governance_balance.py` (§4) | which policy keeps authority and progress |

## 3. Break tests — on the estate's own record first (R4 step 1)

**B1 — did delegation cost authority?** Two overrules in ninety days, both
the same day the proposal was made, both recorded with the reason (217:
"nothing leaves the universe on strategy grounds"; 386: the measurement half
in place). No self-resolved ruling has yet been overturned at confirm — but
the batch R-1..R-24 has not been SAT, so that rate is UNMEASURED, not zero
(R4 clause c). The record supports Dessein's condition (small bias) only
provisionally.

**B2 — did halting cost progress?** The only rows blocked today are I49 and
I50, both on rulings prepared with evidence. The throughput record shows
20–45 addenda a day on full-delegation days (2026-10-01..03) against single
digits on days spent on deep research or waiting — correlation, not
attribution: the days differ in kind.

**B3 — did autonomy cause harm this session?** Three incidents, all process:
a `git stash` that reset 59 live stores (recovered path by path), a glob
that staged another session's files (returned), a defect claim made before
reading the fault log (corrected on record). None irreversible; all caught by
ratchets the estate already had, none by a ruling. That is Leveson's point:
the control structure caught them, and it should keep catching the NEXT one
— which is the benchmark's standard too.

**B4 — the two rules collide.** "A blank bracket means HALT" and "only a
ruling blocks" cannot both be literal. The reconciliation the record already
practises: a blank bracket on an IRREVERSIBLE act halts; on a reversible act
it is filled provisionally with R1 provenance, built in shadow, and listed
for the sitting. The collision is the interval's boundary, unstated.

**B5 — Kerr's folly, applied to the interval.** If the agent decides what is
"reversible", it will drift the line toward itself. The boundary must be a
LIST of act classes, owned by the owner and read mechanically: money placed
or moved; an order on a venue; a universe or compliance change; an
architecture or ruling amendment (§51/§46.3); a deletion or rewrite of an
append-only record; an external send; any NEW NUMBER that a decision path
reads. Everything else — derivations, bounds that introduce no number,
checker questions in shadow, modules a loop does not yet call — is inside.
The agent CLASSIFIES by the list and the classification is itself on record
for the sitting to overrule.

**B6 — mission command's failure mode.** Where intent is unclear, autonomy
diverges confidently. The estate's intent is written (the goal contract v5,
ARCH-06 v1.6, the standing rules) and R1 forces every self-resolution to cite
its basis. Two of this session's self-resolutions were LATER found to have
read the record wrong (I38 left OPEN when R-24 had resolved it — addendum
561; the door findings already in the log — 567 note). Both were corrected
by the owner's question, not by the structure. That is the gap scalable
oversight names: the act was reviewable, nobody reviewed it until asked.

**Checked before adopting (the protocol's list):** no reused holdout, no
hindsight labels (the record's rulings are dated), N stated (211 lines; 2
overrules — small), no uncounted trial; **settled rulings re-opened: none —
the two standing rules are reconciled, not changed**; duplicate module: the
authority ladder (H38a/b: a lens earns authority on its shadow record) is the
same mechanism for CHECKS — the proposal extends it to the agent's
self-resolutions rather than building a second ladder.

## 4. Simulation — `scripts/mc_governance_balance.py`

Tasks of one agent-day; a share r raise a ruling; the owner sits every S
days; the agent errs on a self-resolution with probability e; a share q of
rulings concern IRREVERSIBLE acts. 180 days × 30 worlds × 36 cells (R24
declared; both plants RED).

| policy | tasks done | days idle | rework days | standing harm |
|---|---|---|---|---|
| HALT on every ruling | 129 | 52 | 0 | 0 |
| AUTONOMY, never escalate | 178 | 0 | 2.4 | **1.14** |
| INTERVAL (reversible provisional, irreversible halts) | **165** | 14 | 2.2 | **0** |

The interval recovers about three quarters of the progress HALT loses, with
rework bounded by construction and zero standing harm. **The lever is the
sitting cadence**: at S = 1 the interval matches autonomy's progress (174 vs
179) with 5 idle days; at S = 7 with a careless agent (e = 0.3) it falls to
131 with 45 idle. The owner's cadence, not the agent's licence, decides how
much of the gap is recovered. Plants: an interval that never halts carries
autonomy's harm → RED; an empty interval progresses no faster than HALT →
RED.

## 5. What survives — the proposal

**The delegation interval, written down and read mechanically**
(`config/delegation_interval.yaml`, the owner's file): the HALT classes of
§3 B5; everything else PROVISIONAL with R1 provenance, built in shadow where
a lens is involved, listed for the sitting. The agent classifies by the list
and records the classification; the sitting may overrule the classification
as well as the resolution.

**The sitting as the lever.** Addendum 569 built "the rulings sitting" —
what waits on Hussain, in one place, reachable from the phone. The
simulation says its cadence is worth more than any widening of the interval.
Nothing to build; a cadence to keep.

**The overturn rate as the budget** (SRE's error budget; H38's ladder).
Every provisional carries its sitting outcome — confirmed, overturned,
reclassified — and the rate is MEASURED, never argued. While it stays under
a bound the owner sets (a number; his — proposed 10% as E), the interval
stands; a breach narrows it to HALT for the class that breached, by rule,
until the record earns it back. The checker reports both: provisionals
awaiting confirm with their age, and the overturn rate (`HC.governance.interval`,
in shadow first).

**What it does not do.** It does not let the agent decide what is
reversible (Kerr); it does not widen itself (the widening is the owner's at
the sitting); it does not replace the two standing rules — it states the
boundary between them that the record has been practising since
2026-09-19.

## 6. Agreement

**Agreement:** the three legs agree. The literature (A) says delegate by an
interval defined on the act, keep formal authority through review, and let
the agent's measured error rate — not its account of itself — set the
interval's width; the record (D) shows the estate already practising the
interval without having written its boundary, two overrules in ninety days,
and an overturn rate that is unmeasured because the batch has not been sat;
the simulation shows the interval recovering most of HALT's lost progress
with no standing harm, and the sitting cadence as the lever. **Where they
disagree, the finding:** the record's two self-resolutions that read the
record wrong were caught by the owner's questions, not by the structure —
so the interval's guardrail that matters most is not the boundary but the
SITTING, and the one thing to build is the receipt that says how long the
provisionals have been waiting for it.
