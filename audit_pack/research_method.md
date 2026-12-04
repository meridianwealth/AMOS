# The Apex research method

**DRAFT - AWAITING OWNER APPROVAL.** No single definition of the method exists in the code, the ledger or the vault. The method was ruled in parts on different dates; this file assembles those parts VERBATIM from their sources and adds no step of its own. Read at AMOS commit 3007014e.

## Sources used

1. `MILESTONE_LEDGER.md` addendum 303 (2026-09-18): the first ruled shape, as summarised by addendum 411: "graded research -> break-test -> Monte Carlo if proposing something superior -> scenario-coverage check -> implement".
2. `MILESTONE_LEDGER.md` addendum 411 (2026-09-25, ledger line 47151): the method re-ruled, quoted below in full.
3. Ledger dated note under addendum 1221, commit a1a58fce (2026-11-14): the four-step method's origin (CL-718), quoted below.
4. `adaptive_apex/governance/ask_readiness.py` docstring (F197 / CL-769): the four steps as enforced in code, after the tightenings of 2026-11-17, 2026-11-18 and 2026-11-19 (R-CL79-1's send-back). The tightening notes themselves were not located as separate ledger entries in this pass; the docstring is the source for them.
5. `tools/r24_conformance.py` docstring: ruling R-24 (Hussain, 2026-10-03; ledger addendum 549), the two-way ratchet.
6. `CLAUDE.md` rules R1 (provenance at the moment of proposing) and R3 (build the gap, not the check), which every step must also satisfy.

## 1. The method as ruled on 2026-09-25 (addendum 411), Hussain verbatim

> okay let's do it in the following manner: make sure we do proper graded
> research before implementation. Primary sources first: journal papers, the
> practitioner's own book or blog, interview transcripts. Read at least one
> source that argues the other way. Grade every finding — **A**
> peer-reviewed and replicated · **B** practitioner-measured but
> self-published by someone selling something (say what) · **C** marketing or
> anecdote · **E** worth pre-registering as an experiment. Decide on A; let B
> shape; never lean on C. Reconcile the three sources rather than rank them:
> the code shows what actually runs, the vault shows what was intended and
> ruled, the research shows what is known to work each can be missing
> something the others supply. Where they disagree, work out *why* (stale
> document, unbuilt intent, an assumption the literature has since
> overturned) and decide on the reconciled picture not only that we should be
> break testing the research and see if we can double down and improvise on
> what's out there. if we do have a solution proposal which we think would be
> more superior we should put the solution into monte carlo to test it and
> then also double check if it misses scenarios that the research covered.
> before adopting it: reused holdout, hindsight labels, small N per cell,
> uncounted trials, cost differences, a settled ruling it re-opens, an
> existing module it duplicates. Fix what breaks; drop the fix if it can't be
> made honest. Only after that we implement.
>
> We will keep everything modular and will use a step by step approach. you
> need to work professionally and responsibly here. do as much as you can in
> one shot
>
> and solve any rulings you may need to solve on your own with proper
> research.
>
> before every build check the context as I don't want you to be in a
> position where your context is full mid build. once the context is full
> report back but till then you keep building. this is a very important
> mission and I don't want any loose ends

## 2. The four-step method's origin (2026-11-14, a1a58fce), Hussain verbatim

> the monte carlo shouldnt just be for a against be. what we need to first do is breaktest our two proposals and where they break we should brainstorm along with researching on finding patterns and anomalies. research should be related to what can be applied to our trading system but doesnt have to be limited to just the trading world. once we have refined options we should then simulate and compare

## 3. The four steps as the code enforces them (ask_readiness.py docstring, verbatim)

```
THE GAP, NAMED (R3). Hussain's four-step method (ruled 2026-11-14, tightened 2026-11-17 and
2026-11-18, and again 2026-11-19 on R-CL79-1's send-back) says an ask reaches him only after:
(1) every option is broken ALONE on our stores, (2) the sources are fetched and QUOTED from full
text, (3) the options are refined and the RECOMMENDATION is stated with its reason, (4) a
pre-registration is committed BEFORE any code, the gate script is committed ALONE after it, and
the results cite the pre-registration's commit. Each step is its own commit. Before this module
nothing read that order: amos-assistant read the commit times by hand, and on 2026-11-17 an ask
whose break-test landed three minutes AFTER its results (CL-758) was presented as ready.

WHAT THIS READS. A research note's own git history: for every commit that touched the note, the
headings it INTRODUCED, each classed by its words ("Step 1", "Step 2", "Step 3", a
pre-registration, results). Then it judges the NEWEST results against the pre-registration they
cite:
  O1  steps 1, 2 and 3 each landed before that pre-registration;
  O2  the newest step 3 (the recommendation) landed after the newest step 1 and step 2, so a
      late-broken option or a late source is followed by a restated recommendation;
  O3  steps 1, 2, 3 and the pre-registration each landed in their own commit;
  O4  no step 1, 2 or 3 landed between the pre-registration and the results;
  Q1  step 2 carries at least one verbatim quote, and every source marked abstract-only is also
      marked NOT USED;
  Q2  step 3 states a recommendation;
  G1  the pre-registration names its gate (`scripts/mc_*.py`), and each gate was first committed
      strictly after the pre-registration and strictly before the results, in a commit carrying
      nothing but gate scripts, and was not edited again before the results;
      *(F249 / CL-1060, 2026-12-04: except an EXISTING gate the test runs, which the pre-registration pins
      by its git blob and which is that blob at the results commit: it is the gate under test, fixed
      before the pre-registration, and the test's own gate (the wrapper that runs it) is held to G1;)*
```

## 4. Not covered here

- The R-24 "two way ratchet" named in ledger addendum 1612 ("make sure it goes through the two way ratchet and the four step method") is defined in the `tools/r24_conformance.py` docstring, verbatim:

> Ruling R-24 (Hussain, 2026-10-03; ledger addendum 549): every planted-control
> gate and every detector carries a plant that MUST alarm and a healthy twin that
> MUST stay quiet, the twin differing from the plant only by being healthy on the
> same path; both on fixed seeds (the ratchet) and one fresh seed.
- Whether this assembly is the method as Hussain intends it is his to approve; until then this file is a draft.
