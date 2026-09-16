# Screenshot masks — every masked locator, one line of reason each
An unexplained mask is a hole in the gate.

| Locator | Reason |
|---|---|
| `#lvchip` | the bridge overlay's live-count chip — its counts change with every wiring session by design (it reports liveness, it is not design truth) |
| `.shrib` | the SHADOW/MAKE ribbon — session-mode text the oracle varies by mode, not by data |
| `#gridchip` | the grid-inspector chip — a dev affordance whose content follows pointer state |




| `text=/Good (morning|afternoon|evening)/` (overview) | the wall-clock greeting — time-of-day word changes with the reader's clock; ruled dynamic, the one legitimately reader-clock element (the masthead DATE is edition-of-emit, W2, and stays unmasked) |
| `text=/p95 frame|warming up/` (settings) | the CR-024 page-vitals value — live frame p95/worst/long-task counts, dynamic by design (a self-measurement, not a baseline) |

NOT masked, deliberately: the header clock/date and asOf/tick strings — the
emit is frozen while the gate runs (the tester emits hourly; a mid-run emit
would be a real race worth seeing), and masking time everywhere would blind
the gate to the staleness rendering when the staleness CR lands. If flake
appears here, the mask gets added WITH its reason, not silently.

*Struck 2026-09-15 (CR-025, signed): the canvas, tape status line and L2 book masks are RETIRED — the seeded test-mode PRNG (?seed=N) + freeze makes all three pixel-deterministic (verify/seed_determinism.spec.js proves it). Pixels now testify; no mask needed.*
