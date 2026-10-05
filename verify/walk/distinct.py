"""The walk's findings, counted ONCE each.

WHY THIS EXISTS. On 2026-10-04 the walk reported 348 new sites against its
baseline and 318 gone. Neither accepting that diff nor reading it was
defensible. Partitioned, it is TEN actionable findings, and the factor of
thirty-five between those numbers is two separate inflations in the site
identity -- both measured, both recorded here, neither fixed by this tool.
This tool REPORTS; it changes no gate and no baseline.

    INFLATION 1 -- THE LENS, 4.8x. A site is `page|lens :: kind :: skeleton`,
    so one finding is counted once per lens. Measured: of the 310 new `look`
    sites, the 62 distinct skeletons are IDENTICAL under all five lenses --
    62 of 62, not 61. A finding that reads the same under every lens is one
    finding, and the lens is not part of the defect.

    INFLATION 2 -- THE WINDOW, on data tables. For a numeric finding the
    identity is the alphabetic skeleton of a CHARACTER WINDOW either side of
    the number (`tokens.skelAt`). On a repeating data table that window is
    the concatenated row text, so changing WHICH rows render shifts every
    window and re-keys every site at once. Measured: 62 `look` sites arrived
    and 59 departed in one emit -- the same findings, re-keyed, net +3.

WHAT THE LITERATURE SAYS, and it names this exactly. Avgustinov, Baars,
Henriksen, Lavender, Menzel, de Moor, Schaefer & Tibble, "Tracking Static
Analysis Violations Over Time", ICSE 2015 (grade A): *"neither location-based
matching nor similarity-based matching is strictly superior to the other"* --
their matcher tries SOURCE LOCATION first and falls back to a hash of the
surrounding context only for what location could not match. The walk has no
location stage at all: its key is pure context, which is the case the paper
says *"may not be able to identify violations even if their location has not
changed."* Spacco, Hovemeyer & Pugh, "Tracking defect warnings across
versions", MSR 2006 (grade A), is the same two-stage shape.

AND THE SOURCE THAT ARGUES THE OTHER WAY, which is why no fix ships here. Li
& Yang, "Tracking the Evolution of Static Code Warnings: the State-of-the-Art
and a Better Approach" (grade A; 2,014 commits over JClouds, Kafka,
Spring-boot and Guava, 3,451 warnings, manual ground truth) measures that
two-stage SOTA at **64.4% precision** and their StaticTracker at **90.3%**,
naming three causes of the shortfall: code refactoring, code shift and
**volatile metadata**. The third is this estate's case precisely. But
StaticTracker's remedy is refactoring detection over SOURCE, which does not
transplant to a rendered page -- so adopting the two-stage fingerprint here
would be adopting a method its own literature measures at 64%, for a failure
mode that literature attributes to something it does not fix.

A HYPOTHESIS TRIED AND REFUTED BEFORE BUILDING, recorded so it is not retried.
`siteKey` already excludes volatile content three times -- digits everywhere,
the served status word in `verdicts` (*"that word changes every time the
estate's condition changes, and the site does not"*) and the handler wording
in `toast`. So: fold served DATA words out of the numsite skeleton too, by
the same argument. **It cannot work, and the reason is itself a finding: the
instrument names the page prints are not in the served L at all** -- probed
`chainlink`, `celestia`, `bitcoin`, all absent from `state/L.json`'s 2,455
string tokens and all present in `ui/apex_v107.html`. The page holds a
symbol-to-name catalogue, which is labelling and not computing truth, so
there was no served vocabulary to fold.

Usage:
    python verify/walk/distinct.py <dump.json> [--baseline <baseline.json>]

`<dump.json>` is a finding set from `mc_walk.js --dump`.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path: str) -> set:
    with open(path, encoding="utf-8") as fh:
        return set(json.load(fh))


def split_site(site: str):
    """-> (page, lens, kind, skeleton). Returns None where the shape is not
    the expected three-part site, so a format change is visible rather than
    silently mis-parsed."""
    parts = site.split(" :: ")
    if len(parts) < 3:
        return None
    pg_lens, kind, skel = parts[0], parts[1], " :: ".join(parts[2:])
    if "|" not in pg_lens:
        return None
    page, lens = pg_lens.split("|", 1)
    return page, lens, kind, skel


def collapse(sites) -> dict:
    """(page, kind, skeleton) -> the set of lenses it was seen under."""
    out = collections.defaultdict(set)
    unparsed = 0
    for s in sites:
        t = split_site(s)
        if t is None:
            unparsed += 1
            continue
        page, lens, kind, skel = t
        out[(page, kind, skel)].add(lens)
    if unparsed:
        print(f"  WARNING {unparsed} site(s) did not parse as "
              f"page|lens :: kind :: skeleton — the format may have changed",
              file=sys.stderr)
    return out


def bigrams(x: str) -> set:
    return {x[i:i + 2] for i in range(len(x) - 1)} or {x}


def dice(a: str, b: str) -> float:
    """Character-bigram Dice coefficient. 1.0 identical, 0.0 disjoint."""
    A, B = bigrams(a), bigrams(b)
    return 2.0 * len(A & B) / (len(A) + len(B)) if (A or B) else 0.0


def pair_up(arrived_skels, gone_skels, floor=0.55):
    """Greedy best-first pairing of arrivals to departures by similarity.

    Returns (pairs, unpaired_arrivals). An arrival paired to a departure
    above `floor` is the SAME finding re-keyed; an unpaired arrival is a
    candidate for genuinely new and is NAMED rather than swallowed by its
    kind's re-keying verdict.

    Greedy rather than optimal: the assignment problem's exact solution
    would need Hungarian, and the residue is what matters here, not which
    particular departure a given arrival maps to. Stated because a greedy
    match can leave an arrival unpaired that an optimal one would have
    paired -- which errs toward REVIEWING too much, the safe direction.
    """
    cands = []
    for a in arrived_skels:
        for g in gone_skels:
            d = dice(a, g)
            if d >= floor:
                cands.append((d, a, g))
    cands.sort(key=lambda t: -t[0])
    used_a, used_g, pairs = set(), set(), []
    for d, a, g in cands:
        if a in used_a or g in used_g:
            continue
        used_a.add(a)
        used_g.add(g)
        pairs.append((a, g, d))
    return pairs, [a for a in arrived_skels if a not in used_a]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dump")
    ap.add_argument("--baseline",
                    default=os.path.join(HERE, "baseline.json"))
    ap.add_argument("--page", default="",
                    help="restrict the detail listing to one page")
    a = ap.parse_args()

    now = load(a.dump)
    base = load(a.baseline) if os.path.exists(a.baseline) else set()
    arrived, gone = now - base, base - now
    da, dg = collapse(arrived), collapse(gone)

    print(f"baseline {len(base):5d} sites   dump {len(now):5d} sites")
    print(f"RAW       {len(arrived):5d} arrived  {len(gone):5d} gone")
    print(f"DISTINCT  {len(da):5d} arrived  {len(dg):5d} gone   "
          f"(lens collapsed)")
    if da:
        print(f"lens inflation on the arrived set: "
              f"{len(arrived)/len(da):.1f}x")

    print()
    print(f"{'page':10s} {'kind':10s} {'ARRIVED':>8s} {'GONE':>6s}  note")
    pa = collections.Counter((k[0], k[1]) for k in da)
    pgn = collections.Counter((k[0], k[1]) for k in dg)
    for key in sorted(set(pa) | set(pgn),
                      key=lambda k: -(pa.get(k, 0) + pgn.get(k, 0))):
        A, G = pa.get(key, 0), pgn.get(key, 0)
        # A page with arrivals and departures in the same kind and of a
        # similar size is RE-KEYING, not gaining findings. Said rather than
        # left for the reader to infer, because that inference is the whole
        # difference between "348 new defects" and "net +3".
        note = ""
        if A and G and min(A, G) / max(A, G) > 0.5:
            note = f"RE-KEYING — net {A - G:+d}, not {A} new"
        elif A and not G:
            note = "genuinely new"
        print(f"{key[0]:10s} {key[1]:10s} {A:8d} {G:6d}  {note}")

    # Pair arrivals to departures WITHIN each (page, kind). An arrival with a
    # similar departure is the same finding re-keyed; an unpaired one is a
    # candidate for genuinely new and must be named. Classifying a whole kind
    # as re-keying would hide any real defect among its arrivals — the same
    # asymmetry the ablation had, and not to be repeated one tool later.
    paired = set()
    print()
    print("PAIRING arrivals to departures within each (page, kind):")
    for key in sorted({(k[0], k[1]) for k in da}):
        ar = [k[2] for k in da if (k[0], k[1]) == key]
        go = [k[2] for k in dg if (k[0], k[1]) == key]
        if not go:
            continue
        prs, unp = pair_up(ar, go)
        for ar_skel, _g, _d in prs:
            paired.add((key[0], key[1], ar_skel))
        print(f"   {key[0]}|{key[1]:10s} {len(prs):3d} of {len(ar):3d} "
              f"arrivals paired to a departure; {len(unp):3d} unpaired"
              + (f"  <- the real candidates" if unp else ""))

    review = {k: v for k, v in da.items() if k not in paired}
    print()
    print(f"THE REVIEW SET — {len(review)} distinct finding(s) with no "
          f"matching departure:")
    for k, lenses in sorted(review.items()):
        if a.page and k[0] != a.page:
            continue
        print(f"   {k[0]}|{k[1]}  x{len(lenses)} lens  {k[2][:90]}")
    print()
    print()
    print("Nothing here is approved, and no baseline is written. This tool")
    print("decides what a human has to read, and nothing else.")
    print("A PAIRING IS EVIDENCE, NOT PROOF: an arrival paired to a departure")
    print("is very likely that finding re-keyed, but similarity above a floor")
    print("is not identity. The pairing errs toward leaving an arrival")
    print("UNPAIRED, which reviews too much rather than too little.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
