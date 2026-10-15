"""The closed set per theme — which variants the creation loop may run (CL-44).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Addendum 533 R3 (CL-44, RATIFIED
2026-10-03) rules *"two variants per theme per instrument on the first pass
... a third variant is admitted only by a dated ruling naming what it
tests"*. Nothing read it. The loop ran every family on every instrument: the
momentum theme EIGHT variants per cell and short-term reversal SEVEN, which
is the corner addendum 533's own break test placed at a 17% family-wise false
pass and 28% power, and the reason the 2026-09-01 widening added ten rule
forms and, by CL-18's measurement, roughly no breadth (CL-31: "recorded so no
seventeenth `ma_cross` variant is added expecting breadth").

WHAT IT DOES, AND WHAT NO CHECK REQUIRES
========================================
`config/theme_variants.yaml` declares, per theme of `shape_family_map`'s
vocabulary, the first-pass pair and every dated admission beyond it. `load`
REFUSES a declaration that breaks the ruling — a pair over the cap, a family
filed under another theme's pair, an admission without a date, a ruling or
the words naming what it tests — so the cap cannot be widened by an edit that
does not carry its ruling. `allowed` answers per (family) and says WHY. A
family the vocabulary does not theme (none is hunted) is never capped,
because the cap has nothing to count it against; that is stated, not hidden.

**It counts against the THEME, which is keyed on the RULE (family), never on
the shape.** `cross_sectional` carries both cross-sectional momentum and the
low-volatility ranking, and they are different themes; a shape-keyed cap
would have counted them together.

WHAT IT DOES NOT DO
===================
It does not choose by score: the pair is fixed in the file and read, never
computed from a result. It does not change the judge: addendum 533 R3 also
retires "the present grids of 9-12 points ... as search space", and the live
judge still uses its family's grid as the SPA model set and the deflation
basis (`scripts/loop_background.py` `judge_survivor`). Whether that is a
"search space" in the ruling's sense touches R-CL-23 (KC4 = SPA "on the same
pool") and is named as open scope on F04's register row, not decided here.

THE CAP WAS RAISED FROM 2 TO 8 on 2026-10-15 (CL-254, ledger addendum 723,
Hussain: "cl 254 8"): every hunted price variant of momentum (8) and of
short-term reversal (7) now runs on the first pass, each counted by the
cross-rule KC4 door. The cap's measurement holds only while that door GATES;
`RULED_CAP`'s comment carries it.

DETERMINISM: a file read and pure lookups. No clock, no randomness.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, Mapping, Optional, Tuple

from adaptive_apex.research import shape_family_map as sfm

PATH = os.path.join("config", "theme_variants.yaml")

#: The ruled cap. Read from the file AND pinned here: a file that declares
#: another number is refused, because the number is a ruling and the file is
#: not where it changes.
#: ~~RULED_CAP = 2~~ — addendum 533 R3 (CL-44), RATIFIED 2026-10-03.
#: RAISED to 8 by CL-254, RULED by Hussain 2026-10-15 (ledger addendum 723,
#: "cl 254 8"), on the bar that the family false pass stays under its 0.05
#: limit. Measured against the SHIPPED cross-rule door (addendum 720, B2's
#: world, theme plus 6 rules): false pass 0.025 / 0.030, power 0.39 / 0.40
#: (seeds 20261015 / 11), against 0.015 and 0.11 at 2. It HOLDS ONLY WHILE
#: `cross_rule_door.CROSS_RULE_POLICY` is GATE: reverted to RECORD, the
#: measurement no longer applies and the cap returns to Hussain (addendum 723).
RULED_CAP = 8


class ThemeCapMisuse(Exception):
    """A declaration that would let a variant run without its ruling."""


@dataclass(frozen=True)
class Admission:
    family: str
    theme: str
    ruled: str
    ruling: str
    tests: str


@dataclass(frozen=True)
class Verdict:
    allowed: bool
    family: str
    theme: Optional[str]
    reason: str
    admission: Optional[Admission] = None


@dataclass(frozen=True)
class ThemePlan:
    cap: int
    first_pass: Mapping[str, Tuple[str, ...]]
    admissions: Tuple[Admission, ...] = field(default=())
    vocabulary: str = sfm.THEME_VOCABULARY_VERSION

    def allowed(self, family: str) -> Verdict:
        theme = sfm.theme_of(family)        # KeyError on an unmapped family
        if theme is sfm.UNTHEMED:
            return Verdict(True, family, None,
                           f"{family} carries no theme in {self.vocabulary}; "
                           "the cap has nothing to count it against")
        pair = self.first_pass.get(theme, ())
        if family in pair:
            return Verdict(True, family, theme,
                           f"first-pass variant of {theme} ({', '.join(pair)})")
        adm = next((a for a in self.admissions if a.family == family), None)
        if adm is not None:
            return Verdict(True, family, theme,
                           f"admitted beyond the {theme} pair by {adm.ruling} "
                           f"({adm.ruled}): {adm.tests}", adm)
        return Verdict(False, family, theme,
                       f"theme cap: {theme} runs {list(pair)} on the first "
                       f"pass (addendum 533 R3, cap {self.cap} by addendum 723); {family} is "
                       "a further variant and runs only by a dated ruling "
                       "naming what it tests")

    def census(self, families) -> Dict[str, Dict[str, list]]:
        """Per theme: which of `families` run and which are withheld."""
        out: Dict[str, Dict[str, list]] = {}
        for fam in families:
            v = self.allowed(fam)
            row = out.setdefault(v.theme or "UNTHEMED",
                                 {"run": [], "withheld": []})
            row["run" if v.allowed else "withheld"].append(fam)
        return out


def from_mapping(doc: Mapping) -> ThemePlan:
    """Validate a declaration and build the plan. Refuses, never repairs."""
    cap = doc.get("cap")
    if cap != RULED_CAP:
        raise ThemeCapMisuse(
            f"cap {cap!r} is not the ruled {RULED_CAP} (addendum 723, CL-254); the "
            "number changes by ruling, not by editing this file")
    first = {}
    for theme, fams in (doc.get("first_pass") or {}).items():
        if theme not in sfm.THEMES:
            raise ThemeCapMisuse(
                f"theme {theme!r} is not in {sfm.THEME_VOCABULARY_VERSION} "
                f"{sfm.THEMES}")
        fams = tuple(fams or ())
        if len(fams) > cap:
            raise ThemeCapMisuse(
                f"{theme} declares {len(fams)} first-pass variants over the "
                f"ruled cap {cap}: a further variant runs only by a dated "
                f"admission")
        if len(set(fams)) != len(fams):
            raise ThemeCapMisuse(f"{theme} names a variant twice: {fams}")
        for fam in fams:
            if sfm.FAMILY_THEME.get(fam, "?") != theme:
                raise ThemeCapMisuse(
                    f"{fam} is listed under {theme} but its theme in "
                    f"{sfm.THEME_VOCABULARY_VERSION} is "
                    f"{sfm.FAMILY_THEME.get(fam, 'unmapped')!r}")
        first[theme] = fams
    adms = []
    for raw in doc.get("admissions") or ():
        a = Admission(**{k: str(raw.get(k) or "").strip() for k in
                         ("family", "theme", "ruled", "ruling", "tests")})
        missing = [k for k in ("family", "theme", "ruled", "ruling", "tests")
                   if not getattr(a, k)]
        if missing:
            raise ThemeCapMisuse(
                f"admission {raw!r} lacks {missing}: R3 admits a further "
                "variant only by a DATED ruling NAMING what it tests")
        if len(a.ruled) != 10 or a.ruled[4] != "-" or a.ruled[7] != "-":
            raise ThemeCapMisuse(f"admission date {a.ruled!r} is not a date")
        if sfm.FAMILY_THEME.get(a.family, "?") != a.theme:
            raise ThemeCapMisuse(
                f"admission {a.family} under {a.theme}: its theme is "
                f"{sfm.FAMILY_THEME.get(a.family, 'unmapped')!r}")
        if a.family in first.get(a.theme, ()):
            raise ThemeCapMisuse(f"{a.family} is already a first-pass variant")
        adms.append(a)
    return ThemePlan(cap=cap, first_pass=first, admissions=tuple(adms))


def load(root: str = ".") -> ThemePlan:
    import yaml
    with open(os.path.join(root, PATH), encoding="utf-8") as fh:
        return from_mapping(yaml.safe_load(fh) or {})
