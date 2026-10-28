# F10 / CL-433 — R-CL216-3's break world, registered BEFORE the re-run is read

Session adaptive-apex-oneclick-prod-07, 2026-10-28. **RULED by Hussain**
(ledger addendum 953), verbatim "yes" to *"Keep today's Kraken charge, and
register a break world above the new bound before re-running the decision"*.
This file and the registration in `scripts/mc_cl216_cost_notional_basis.py`
land in a commit before any run reads the new world at the measured floor. Git's
order is the record of that, never this file's date.

## Why a world is owed

R-CL216-3's rule adopts P2 (touch plus the one-read buy-side walk) only if P2
keeps at least 95% of economic cells AND funds fewer uneconomic cells than P1 in
EVERY registered world AND every break world. Its break worlds were kappa 0.5
and 0.25, where kappa is the true walk as a multiple of the visible one. The
standing collector's pooled clean lower 95% bound is now **0.8814** (n 663,
pooled 3,420, run day 2026-10-27, read from mc_f10_cost_knowledge_and_bounds
I9). Fed in as `--kappa-floor 0.8814`, the floor drops both break worlds, and
the decision read P2 on "0 of 0 break worlds passed". This session ran that
once, on 2026-10-28, before this registration, and that reading is not a
decision. No run at the floor has read the world registered here.

## What is registered

One break world, at **kappa = 0.8814**. It is DERIVED FROM DATA: the harshest
kappa the measurement still admits at its own 95% level. If the bound is right,
this is the world P2 must survive. It runs at every sigma (0.56, 1.0, 1.5),
every sell-side asymmetry (0.5, 1, 2) and the three fixed seeds, as the other
break worlds do (27 worlds), and in P3's half-walk design (9 worlds).

## What each reading will mean (fixed before it is read)

| at `--kappa-floor 0.8814` | the rule decides | what is brought back |
|---|---|---|
| P2 passes all 54 registered worlds AND all 27 break worlds at 0.8814 | **P2** | P2, with the worst keep-rate under break, presented to Hussain. The charge does NOT move until he rules |
| P2 fails any break world at 0.8814 and P3 passes all its worlds | **P3** | P3, the same way |
| neither | **P1** | the touch charge stands ON a measurement with a break world inside it |

**Majors only is not one of the rule's outcomes.** The kappa is measured on
majors (R-CL223-1 forbids transferring it to minors). Whatever the rule decides
is presented with that limit beside it, never applied to minors on its
strength.

## The default run cannot move

At the default floor 0, the 0.5 and 0.25 break worlds still run, and they
already decide P1. Adding a world can only add a failure, never remove one, so
the default verdict, P1, is unchanged by construction.
