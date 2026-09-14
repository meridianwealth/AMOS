# Screenshot masks — every masked locator, one line of reason each
An unexplained mask is a hole in the gate.

| Locator | Reason |
|---|---|
| `#lvchip` | the bridge overlay's live-count chip — its counts change with every wiring session by design (it reports liveness, it is not design truth) |
| `.shrib` | the SHADOW/MAKE ribbon — session-mode text the oracle varies by mode, not by data |
| `#gridchip` | the grid-inspector chip — a dev affordance whose content follows pointer state |

| `canvas` (trade + chart pages only) | the oracle's price-tape canvas redraws from Math.random on every render — nondeterministic by the design side's own construction, so pixels cannot testify; DESIGN-SIDE ASK on record: a seeded test mode so the canvas check can come back (the spec's "canvas pages are mandatory" is void for an unseeded canvas) |

| `text=watching close vs 20-bar` (the tape status line) | renders drift figures from the same Math.random tape as the canvas — re-rolls every render; same design-side seeded-mode ask as the canvas |

| `#obwrap`, `.ttop` (trade page) | the synthetic L2 book and pair-stats strip — MX-03's own '[SIM] demo' data, Math.random per render until witnessed feeds land (S3); unmasked the moment real L2 arrives |

NOT masked, deliberately: the header clock/date and asOf/tick strings — the
emit is frozen while the gate runs (the tester emits hourly; a mid-run emit
would be a real race worth seeing), and masking time everywhere would blind
the gate to the staleness rendering when the staleness CR lands. If flake
appears here, the mask gets added WITH its reason, not silently.
