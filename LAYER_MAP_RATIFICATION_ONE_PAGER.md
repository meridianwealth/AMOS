# LAYER MAP — one-pager for ratification (H65 item 1)

**Status: RATIFIED 2026-09-09 by Hussain (ledger addendum 239).**
Drafted 2026-09-09 (v9 landing act, addendum 237; span dispositions and
the §1a modularity clause added same day on the operator's design
point), ratified the same day in session. What is ratified is the
**rules and the span dispositions** — the row list itself is DERIVED nightly
(`coverage_closure.derive_layer_map`) and never hand-maintained (H35a's
rule), so a new capability lands in a layer the day it exists.

## 1. The four layers (the standard's own names)

| Layer | What lives there | Test for membership |
|---|---|---|
| **BODY** | Market-touching machinery: execution, connectors, order-path compliance gates, runtime state, vendor data, series | Could a defect here directly move money or misstate a fill? |
| **BODY_BRAIN** | Decision-making: research, prospecting fabric, strategy testing, alpha, features/indicators/stats | Does it decide or score WHAT to do, without touching the market itself? |
| **ASSURANCE_KERNEL** | The health checker estate: checkers, ATTESTED, findings/work orders, graphs, the v9 layers | Does it watch, prove, or diagnose — while being forbidden to edit any loop? |
| **SHADOW** | The H38b shadow-ledger lineage: would-be decisions scored against counterfactuals, earning future authority | Does it record what WOULD have been done, applying nothing? |

## 1a. Residence, not usage — the modularity clause

The map assigns each capability ONE **home** (who owns and answers for
it). It says NOTHING about who may **use** it: any layer may consume any
component through its interface — that is the estate's own
wire-do-not-duplicate rule, which *mandates* cross-layer reuse (the
Assurance Kernel already reuses Body Brain's `research/monte_carlo.py`
by standing rule). Cross-layer USE is governed where it belongs: at the
joints (H40's questions + H65's crossing metadata), never by this map.
A G9 finding is therefore never "used in two places" — it is "one job's
CODE split across two homes" or "a home that contradicts the function"
(e.g. market-touching code resident in the kernel, which may not act).
*(Clause added 2026-09-09 on the operator's design point: the system is
modular precisely so a component can serve more than one place.)*

## 2. The assignment rule (ratifying this ratifies the map)

Longest-matching path prefix, per `coverage_closure._LAYER_RULES`:
`health/`, `governance/`, `evidence/` → ASSURANCE_KERNEL; `execution/`,
`connectors/`, `compliance/`, `runtime/`, `data_vendors/`, `series/`,
`scripts/` → BODY; `research/`, `prospecting/`, `strategy_testing/`,
`alpha/`, `features/`, `indicators/`, `stats/` → BODY_BRAIN. A capability
whose implementations span rules, or match none, is a **G9 question** —
surfaced, never guessed.

## 3. Span dispositions (the eight current G9 questions)

All eight are recommended resolved by **home package**; seven of eight
are term-match artifacts (a requirement term like "ledger" or "monitor"
matched files in a second package), not genuine straddles:

| Capability | Recommended layer | Basis |
|---|---|---|
| health.ledger, health.monitors, health.checkers, health.authority, health.remediation_controller, health.interface_questions | ASSURANCE_KERNEL | Health-spec requirements; cross-package matches are term artifacts |
| prospecting.taxonomy, prospecting.timeframe_labels | BODY_BRAIN | Fabric-spec requirements; same artifact class |

**Rule proposed with the dispositions:** where a capability's
requirement HOME SPEC is unambiguous, home spec wins the layer; a
genuine straddle (code in two layers doing one job) stays a G9 finding.

## 4. What ratification changes

G9 placement findings graduate from AMBER-only questions to normal
findings checked against this map; `layer_map.json` drops its
PROVISIONAL stamp (the generator reads the ratification state from this
file's Status line); the ask closes in the ledger with a dated cite.

---
**Ratification line (Hussain):** ratified in session — "okay ratified",
after the §1a modularity clause and the one-line necessity answer
("saves us from silent misplacement") · date: **2026-09-09** · recorded:
MILESTONE_LEDGER.md addendum 239.
