"""P-R28 cold start — the known-knowns inventory seeded into patch evidence.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The first allocated tick
(2026-09-02) showed the degeneracy the spec anticipated: with empty ledgers
every patch's finds are zero, the index collapses to the exploration bonus,
and the smallest patches win on sqrt-of-small-n alone. P-R28's words:
"empty ledgers must not mean uniform ignorance when published maps exist."
What the system does in its absence: focus lands by patch SIZE, not by
where edge was ever documented.

THE MAPPING, EFFECT BY EFFECT (R1 — every edge carries its citation)
=====================================================================
Seeds come only from `research/known_knowns.py` (the ratified inventory —
no fourth copy of the citations; they are read from it at import):

* **trend** -> every asset class. Moskowitz–Ooi–Pedersen 2012 covers 58
  instruments across classes (grade A, from the inventory row); for crypto
  specifically, Liu–Tsyvinski 2021, 'Risks and Returns of Cryptocurrency',
  RFS, documents time-series momentum (grade A, added here because the
  inventory row's citation predates crypto — the note below the seed says
  so).
* **value, low_volatility, seasonality, short_term_reversal** -> equity
  patches: each inventory citation (Fama–French 1992; Ang et al 2006 /
  Frazzini–Pedersen 2014; Lakonishok–Smidt 1988; Jegadeesh 1990) is a
  cross-section-of-STOCKS result. Applying them to crypto would be a
  transfer the sources do not document.
* **breakout** (grade B) -> every class at HALF weight: B shapes, never
  decides (the research protocol's own grading discipline).
* **carry** -> no seed: the documented form needs the short leg / funding
  legs outside this universe scope; the inventory note says as much.
* **volatility_risk_premium** -> no seed: maps to a family with no
  convention (SPEC SILENT, per its own inventory note).

**THE CLASS KEY (F324 / CL-1404).** The classes are keyed by the fabric's
own spelling, `universe_graph.ASSET_CLASSES`, which is how every patch id
begins. Until 2026-12-11 forex was keyed "fx" (the compliance vocabulary),
matched no patch, and forex was never seeded, silently: a class absent from
the map reads exactly like a deliberate non-seed. Now the map is checked at
import (`check_class_keys`, a misspelling refuses), and `seed_coverage`
names, per universe, the classes seeded, the known classes deliberately
unseeded, and any class the vocabulary does not know: a new asset class
entering is the event on which C-D13 re-arms (contract Q18).

Each seeded effect contributes PSEUDO-EVIDENCE: SEED_FINDS_PER_EFFECT finds
over SEED_LOOKS pseudo-looks. Both a priori, grade E, sized so ONE real
phase of measured evidence outweighs the seed (the anti-chasing posture:
priors start things, measurements finish them).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Mapping, Sequence

from adaptive_apex.prospecting.attention_index import PatchEvidence
from adaptive_apex.prospecting.universe_graph import ASSET_CLASSES
from adaptive_apex.research.known_knowns import INVENTORY, by_name

#: Pseudo-counts per documented grade-A effect — a priori, grade E. Sized
#: so a patch with ~40 real looks outweighs its seed (K_shrinkage is 8).
SEED_FINDS_PER_EFFECT = 1.0
SEED_LOOKS = 10.0

#: Grade-B effects shape at half weight, never decide (research protocol).
GRADE_B_WEIGHT = 0.5

#: Which inventory effects seed which asset classes. Effects absent here
#: are deliberate non-seeds; the module docstring names each reason.
EFFECT_CLASS_MAP = {
    "trend": ("crypto", "equity", "forex", "commodity"),
    "value": ("equity",),
    "low_volatility": ("equity",),
    "seasonality": ("equity",),
    "short_term_reversal": ("equity",),
    "breakout": ("crypto", "equity", "forex", "commodity"),
}



class ColdStartMisuse(Exception):
    """The seed was keyed by a class no patch carries."""


def check_class_keys(mapping: Mapping[str, Sequence[str]]) -> None:
    """Refuse a class key outside `ASSET_CLASSES`: a key no patch id carries
    seeds nothing and says nothing (F324 / CL-1404, the "fx" spelling)."""
    bad = sorted({c for classes in mapping.values() for c in classes
                  if c not in ASSET_CLASSES})
    if bad:
        raise ColdStartMisuse(
            f"cold-start class key(s) {bad} match no patch class "
            f"{ASSET_CLASSES} (universe_graph.ASSET_CLASSES): the class "
            "would silently receive no seed")


check_class_keys(EFFECT_CLASS_MAP)


def seed_coverage(patch_ids: Sequence[str]) -> Mapping[str, object]:
    """Per universe, what the seed covers: `seeded` (class -> find-weight),
    `unseeded` (known classes with no mapped effect, deliberate), and
    `unknown` (classes outside `ASSET_CLASSES`: a new class entering, on
    which C-D13 re-arms, never read as a deliberate non-seed)."""
    classes = sorted({p.split("/", 1)[0] for p in patch_ids})
    weights = {c: seed_weight_for_class(c) for c in classes}
    return {
        "seeded": {c: w for c, w in weights.items()
                   if c in ASSET_CLASSES and w > 0},
        "unseeded": tuple(c for c in classes
                          if c in ASSET_CLASSES and weights[c] <= 0),
        "unknown": tuple(c for c in classes if c not in ASSET_CLASSES),
    }


def seed_weight_for_class(asset_class: str) -> float:
    """Total seeded find-weight for one asset class, from the inventory."""
    total = 0.0
    for name, classes in EFFECT_CLASS_MAP.items():
        if asset_class in classes:
            effect = by_name(name)
            weight = GRADE_B_WEIGHT if effect.grade == "B" else 1.0
            total += SEED_FINDS_PER_EFFECT * weight
    return total


def seeded(evidence: Sequence[PatchEvidence]) -> list:
    """Merge P-R28 pseudo-evidence into measured patch evidence. Measured
    numbers are never altered — seeds ADD pseudo looks/finds/spend, so the
    seed's influence decays exactly as real evidence accumulates."""
    out = []
    for ev in evidence:
        asset_class = ev.patch_id.split("/", 1)[0]
        seed_finds = seed_weight_for_class(asset_class)
        if seed_finds <= 0:
            out.append(ev)
            continue
        # F183 / CL-718: `replace`, not a field-by-field rebuild, so every
        # other field (the judged passes among them) reaches the allocator
        # as measured: a rebuild dropped any field it did not list to its
        # default. The seed touches looks, finds and spend only; passes are
        # NEVER seeded (a pseudo-pass would be a fabricated gate outcome).
        out.append(replace(
            ev,
            looks=ev.looks + int(SEED_LOOKS),
            finds=ev.finds + seed_finds,
            spend=ev.spend + SEED_LOOKS,
        ))
    return out


def seed_note() -> str:
    """One line for ledger bases: what seeded, from where (R1)."""
    named = ", ".join(sorted(EFFECT_CLASS_MAP))
    return (f"P-R28 cold-start seed: {named} from research/known_knowns.py "
            f"({len(INVENTORY)} inventory rows; {SEED_FINDS_PER_EFFECT} "
            f"find / {SEED_LOOKS} pseudo-looks per grade-A effect, B at "
            f"{GRADE_B_WEIGHT}; a priori, grade E)")
