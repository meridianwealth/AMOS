"""The Edge Prospecting Fabric — the fourth loop, upstream of the creation
loop's data gate, inside the forward-learning ring.

Spec: `amos_edge_prospecting_v4.yaml` (2026-09-01, ratified build order in
MILESTONE_LEDGER.md addendum 163). The fabric decides WHERE the next unit of
attention goes; it owns exactly two fact types — the targeting table and its
own decision ledger — and never writes the scorecard.
"""
