# G10 sequencing break-test — pre-registration (prod-7a, 2026-10-15)

Asked: Hussain via prod-35, "breaktest g10". Read-only; nothing is built.
Written BEFORE any measurement below was run; its sha256 is sent to prod-35
before the run.

## Orders compared
- K  KEEP: G10 after Z01 (addendum 578, as ruled).
- F  FORWARD: full G10 now (a required notional and fee model, bar date, resolved
     THROUGH the registry, cost basis on every fill — the row's own DoD).
- P  PARTIAL: the paper twin charges each fill the registry's per-side all-in
     cost at the deployed size, for instruments T2 can price at the deployed
     size only; every other instrument keeps the class rate.

## Measurements (today's stores, as of 2026-10-15; planted worlds seeded 7151, 7152, 7153)
M1  Strategies (c) would refuse at 30 fills BECAUSE OF THE CLASS RATE: (c) refuses
    on fills charged at the class rate (plus T2's restatement) AND contains on
    fills charged at the registry per-side all-in at the deployed size, both with
    the venue truth = registry. Computed on (c)'s own code (containment.contain_cost).
M2  Projected date each strategy reaches 30 fills, from its own fill rate since
    admission (Poisson; median and 90% interval); the first-ever T2 eligibility
    date under each order = earliest date some strategy has 30 fills AND (c)
    contains, where under K a refused strategy waits for G10's landing
    (= Z01 resolution + build time; Z01 resolves at the first SIZED row).
M3  Z01 under each order: evidence_sizing state and fraction per strategy on the
    twin's returns as charged (class rate) vs recharged at the registry per-side
    cost. Z01's own dependants read from the register.
M4  Build cost (files, importers, tests named) and claim overlap
    (tools/fold_claim.py status) per order.
M5  Decisions already taken on paper evidence (T1/T2 states, kills, demotions,
    lessons) that would change if fills had been charged through the registry.

## Planted validity of the M1 attribution (must pass or M1 is UNMEASURED)
- Plant A: venue truth = registry, twin at class rate -> attribution must name
  CLASS on >= 95% of worlds where (c) refuses.
- Plant B: venue truth = 3x the registry's spread, twin charging the registry
  (G10 built) -> attribution must name VENUE (not class) on >= 95%.

## Refutation rule (fixed now)
K is REFUTED if ANY of:
  (a) some strategy's projected median 30-fill date (M2) comes BEFORE the
      projected median Z01 resolution date plus G10's build time, and M1 names
      it class-refused — i.e. under K a class-rate refusal is actually issued;
  (b) M3: Z01's state or sized fraction changes for any strategy between class
      and registry charging (Z01 depends on G10 — the dependency runs the other way);
  (c) M5: any decision already taken would flip.
If K is not refuted: recommend K.
If K is refuted: recommend P if P removes every (a)/(b)/(c) case F removes with
fewer files touched; otherwise F.
Ties and UNMEASURED readings favour K (the ruled order carries no burden).
After the run the winner is attacked; an attack that flips the outcome is reported.
