# Pre-registered shadow-challenge parameters (P-R5)

**Written 2026-09-02, before the first allocator tick.** Changing any value
after a tick has used it is a phase re-ruling, KC4-countable (R-CL-17).

| parameter | value | basis (R1) |
|---|---|---|
| shadow slice | 10% of L0/L1 looks per tick | chosen a priori — the reusable-holdout/H9 lesson sized small enough not to starve focus; grade E until the router measures the slice's yield |
| promotion margin | shadow patch yield must exceed the weakest focused patch's yield by ≥ 20% (relative) | chosen a priori; grade E — mirrors T-R17's anti-churn posture |
| promotions per tick | at most 1, displaced patch named in the ledger | spec P-R5, verbatim |
| rotation | seeded deterministic rotation over non-focus patches, seed = tick ordinal | standing rule: no unseeded randomness |
