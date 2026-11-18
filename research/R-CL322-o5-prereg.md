# R-CL322 — PRE-REGISTRATION: replaying O5 (declared kind) against O1 (every note, with copied grades)

Session A6, worktree wt-A6, F74 / CL-322, 2026-11-18. **Committed BEFORE any label is made or any figure computed.**
Follows `research/R-CL322-scope-results.md`: there, inferring a note's kind from its headings agreed with a blind
reading on only 10 of 20 notes, so O3 was overturned and O5 was proposed.

**Declared now:** this note is a pre-registration. Under O1 it reads nonconforming (no measurement, simulation or
agreement yet), exactly as the first pre-registration did. It keeps its `R-` name.

## What O5 is (restated so the replay tests this text)

Each new note declares `Kind: proposal | record | prereg`.
- A **proposal** puts options or a recommendation to a ruler. It is bound to all four legs.
- A **record** reports a build, a measurement or an incident. It is bound to the measurement leg and the Agreement
  line only.
- A **prereg** states intent before data. It is bound to nothing but its own commit, which comes before its run.
- An **undeclared** note is bound as a proposal.

Notes landed before O5 stay under today's ratchet (O1), which moves down only.

## The question the replay can answer

No note declares a kind today, so O5 cannot be replayed on declarations that do not exist. What can be tested before
adopting it is whether **kind is declarable consistently**. If two careful readers cannot agree on a note's kind,
the declaration is a judgement call that its author will make in their own favour. That is the classification gaming
Kaplow's bright-line argument warns of, and O5 would then be no better than O3.

## The sample

40 notes, drawn by `random.Random(20261118).sample(...)` from `sorted(n for n in os.listdir("research") if
n.startswith("R-") and n.endswith(".md"))` at this commit, excluding the four CL-322 notes
(`R-CL322-scope-prereg.md`, `R-CL322-scope-results.md`, `R-CL322-o5-prereg.md`, `R-CL322-o5-results.md`).
Chosen a priori: 40 makes Cohen's kappa's standard error about 0.1 at kappa near 0.6. That is coarse but enough to
separate "consistent" from "a coin".

## The labellers (blind to each other and to the legs)

- **L1**, me. I label from each note's title and its first 600 characters of non-heading, non-table text, using the
  definitions above. The labels are written to the results note's appendix before the legs are computed.
- **L2**, a separate agent given ONLY the definitions above and the same excerpt. It is not shown L1's labels or
  this note's hypotheses.
- Neither labeller sees the R-24 legs.

## The metrics, fixed now

1. **Agreement** between L1 and L2: the raw share, and Cohen's kappa over the three kinds.
2. Per option, on the 40, using L1's labels for O5 and recomputing with L2's:
   - required: notes bound to at least one leg
   - failing: required notes lacking a bound leg
   - hollow: required to carry a graded leg but having no graded table, no grade in any form, and no pointer
3. **Disagreement cost:** for the notes where L1 and L2 disagree, whether the disagreement changes what O5 binds
   (proposal vs record changes the graded and simulation legs; record vs prereg changes the measurement leg).

## What decides the ask (fixed now)

- **kappa >= 0.6** (substantial agreement, Landis & Koch 1977, chosen a priori as the conventional cut) **and** O5's
  hollow count is below O1's on the sample: O5 goes forward as the recommendation.
- **kappa < 0.6**: kind is not declarable consistently. The recommendation becomes **O1 with the copied grades**,
  plus the landing report, and O5 is put to the ruler only as a rejected option, with this figure.
- Either way, both options go to the ruler with their figures. The outcome is reported whichever way it goes.

*Dated addition, 2026-11-18, AFTER the run (session A6). The rules above are unchanged; this records what they
produced, so the note carries its legs.* Results: `research/R-CL322-o5-results.md` (30037003).

| Grade | Source, as graded in the results note |
|---|---|
| A | Kaplow (1992), Rules versus Standards, 42 Duke L.J. 557 |
| A | Cochrane Handbook ch. V, overviews of reviews |

Measured on our own notes (derived from data, the 40-note sample): raw agreement 35 of 40, Cohen's kappa 0.554. The
pre-registered simulation (replaying O1 and O5 on the same sample) gives failing 7 and 5, hollow 1 and 0.

**Agreement:** the legs agree that kind is not declarable consistently (kappa below the pre-registered 0.6), so the
decision rule above selects O1 with the copied grades.
