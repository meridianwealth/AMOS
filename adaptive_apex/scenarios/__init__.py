"""ARCH-06 §46 scenario suite, wired against Apex (Milestone 9).

Domains E (cost and economics) and F (governance and authority) only. The
remaining domains are Milestone 11's job and extend the same pattern.

Three separable things live here, and conflating them is how a scenario
suite starts reporting passes it did not earn:

  `run_record`    the contract. Every oracle reads this and nothing else.
  `family_e` /
  `family_f`      the oracles — ported from the Meridian pack with their
                  logic unchanged, because an oracle rewritten to suit the
                  system it judges is not an oracle.
  `apex_harness`  the bridge that drives **real Apex** and writes down what
                  it actually did. This did not exist in the reference pack
                  and is the substance of Milestone 9.
  `gate_scorer`   ARCH-06 §46.4-§46.5 scoring, ported unchanged.
"""
