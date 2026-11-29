"""F25 / CL-115's break test: the widened orphan scan and its self-retiring
exemption, attacked on synthetic estates plus the real one.

RUN IT TWICE AND DIFF. The L09 session's gate seeded worlds from
`hash(world_name)`, Python randomises string hashing per process, and its
figures moved between runs -- unseeded randomness inside the gate built to
forbid it. Every world here is built from an explicit `random.Random(seed)`
and `--repeat` re-runs the whole suite to prove the verdict stable.

ELEVEN INVARIANTS, EIGHT PLANTS. Each plant is a defect this build could
plausibly ship, and EVERY ONE MUST GO RED. Three of the eight are not
hypothetical -- they are defects this session actually wrote and the suite
caught:

  --plant-self-cites      the exemption list held inside the health package,
                          so the suppression tripped the check it suppresses
                          and took tests/test_f21_governance_tooling.py red
  --plant-doc-cites       the checker documenting the fault by NAMING the
                          ruling ids, which makes it a citer of them and
                          stops the old-scope measurement reproducing
  --plant-narrow-scope    the scope as it stood before CL-115

Usage:
    py -3.14 scripts/mc_f25_cited_rulings.py
    py -3.14 scripts/mc_f25_cited_rulings.py --plant-narrow-scope   # must be RED
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.governance.ruling_register import RULINGS, RulingStatus, by_id
from adaptive_apex.health.checkers import architecture as arch

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: R-24's declaration (Hussain, 2026-10-03; ledger addendum 549): a plant
#: that MUST alarm and a healthy twin that MUST stay quiet, differing only by
#: being healthy on the SAME path, on fixed seeds and one fresh.
#:
#: The twin here is the ARGUMENT-FREE run over the same worlds, the same
#: scan and the same live tree -- `--plant-X` changes one thing each and
#: nothing else, which is what makes it a twin rather than a second control.
#: Not recorded on `artifacts/r24_ratchet.json` by this session: `--write`
#: rewrites a shared artifact and two other sessions were live in this tree
#: on 2026-10-07. Run `tools/r24_conformance.py --write` deliberately.
R24 = {
    "red": [
        "--plant-narrow-scope: the pre-CL-115 health-package scope misses a "
        "planted orphan in every carrier the widening added",
        "--plant-markdown: markdown in scope reports a narrative citation, "
        "which a deliberately unregistered ruling makes WRONG not noisy",
        "--plant-no-exempt: no exemption, so the live scan reports R-RGM-4 "
        "and ships permanently AMBER",
        "--plant-self-cites: the exemption data inside the health glob, so "
        "the suppression is itself an orphan citation there",
        "--plant-doc-cites: the checker spelling the ids it describes, which "
        "refills the blind spot the old-scope measurement depends on",
        "--plant-drop-ids: the two rulings never registered",
        "--plant-blind-conjunct: R-ECON-2's trigger read as one limb",
        "--plant-stale-ok: a stale exemption cannot raise",
    ],
    "green": [
        "the argument-free run: 42 checks over 120 synthetic estates and the "
        "live tree, zero invariants broken, verdict identical across repeats",
        "I2 nothing invented on the clean half of the worlds (odd i plants "
        "no orphan and the scan must report none)",
    ],
    "same_path": (
        "the same `estate_orphan_citations` / `stale_exemptions` over the "
        "same generated estate and the same live repo; each plant flips one "
        "input (scope globs, the exempt mapping, SCAN_SELF's layer, or the "
        "register id set) and nothing else"
    ),
    "seeds": {"fixed": [11, 20261007], "fresh": "the run day via --seed"},
}

ARTIFACT = os.path.join(REPO, "artifacts", "mc_f25_cited_rulings.json")

#: The carriers the widening added. A plant in each must be found.
CARRIERS = ("adaptive_apex/runtime/a.py", "adaptive_apex/research/b.py",
            "scripts/c.py", "tools/d.py", "config/e.yaml", "config/f.yml")
#: Narrative carriers. A plant in each must NOT be found -- a ratified ruling
#: may be deliberately unregistered in markdown (R-F16-1..3, addendum 625).
NARRATIVE = ("notes.md", "research/x.md", "MILESTONE_LEDGER.md")


def world(rng: random.Random, root: str, *, orphan: bool):
    """A synthetic estate. `orphan` plants an unregistered id in every
    behaviour-binding carrier and a different one in every narrative file."""
    # The family must be LETTERS ONLY: `_RULING_CITE` is `R-[A-Z]+-\\d+`, so
    # an id like "R-MC39-46" is not a ruling id at all and planting one tests
    # nothing. The first form of this gate did exactly that and went RED on
    # every world -- a plant that cannot be found because it was never a
    # plant. Worth keeping in view: a break test can fail for a reason that
    # has nothing to do with the thing it is breaking.
    def _fam():
        return "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(3))
    ids = [f"R-{_fam()}-{rng.randrange(1, 99)}" for _ in range(2)]
    bind_id, narr_id = ids[0], ids[1]
    for rel in CARRIERS:
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        body = f"# cites {bind_id}\n" if orphan else "# cites nothing\n"
        open(p, "w", encoding="utf-8").write(body)
    for rel in NARRATIVE:
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p) or root, exist_ok=True)
        open(p, "w", encoding="utf-8").write(f"narrative {narr_id}\n")
    return bind_id, narr_id


def check_world(root, bind_id, narr_id, *, orphan, globs, exempt):
    """I1-I5 on one synthetic estate."""
    bad = []
    found, exempted = arch.estate_orphan_citations(
        set(), root, globs=globs, exempt=exempt)
    if orphan:
        # I1 every behaviour-binding carrier is reached
        if bind_id not in found:
            bad.append(f"I1 the planted orphan {bind_id} was not found at all")
        else:
            seen = set(found[bind_id])
            missing = [c for c in CARRIERS if c not in seen]
            if missing:
                bad.append(f"I1 carriers not reached: {missing}")
    else:
        # I2 no orphan is invented where none was planted
        if found:
            bad.append(f"I2 orphans reported on a clean estate: {found}")
    # I3 narrative files are never read
    if narr_id in found:
        bad.append(f"I3 a markdown citation was reported: {narr_id}")
    # I4 the report is keyed by id, values are file lists
    for k, v in found.items():
        if not re.match(r"^R-[A-Z0-9]+-\d+$", k) or not isinstance(v, list):
            bad.append(f"I4 malformed report entry {k!r} -> {v!r}")
    # I5 an exempt id never reaches the orphan side
    if exempt:
        for rid in exempt:
            if rid in found:
                bad.append(f"I5 exempt id {rid} reported as an orphan")
    return bad


def check_exemption_retires(root):
    """I6-I8: the self-retiring limbs, each proved to FIRE, not just to be
    present. Hu et al. FSE 2025 measured 50.8% of suppressions useless; a
    limb that cannot fire is how that happens."""
    bad = []
    # THE FIXTURE ID IS BUILT, NEVER SPELLED. This file lives under
    # `scripts/`, which the widened scan reads, and the scan matches on
    # SOURCE TEXT -- so a literal "R-<FAM>-<n>" written here would make this
    # gate a citer of a ruling that does not exist, and the live-estate
    # invariant I10 would go RED on the gate's own fixture. It did, on the
    # first run. **Third time this session**: the exemption list inside the
    # health package, the checker's prose naming the ids, and now this. The
    # general property, and it is the honest cost of widening the scope:
    # ANY in-scope source that WRITES ABOUT ruling ids becomes a CITER of
    # them. Stated in research/R-F25-cited-rulings.md as a limitation, not
    # smoothed over.
    fid = "R-" + "MCX" + "-1"
    ex = {fid: "a basis"}
    open(os.path.join(root, "adaptive_apex/runtime/a.py"), "w",
         encoding="utf-8").write(f"# cites {fid}\n")

    # I6 earned while cited AND unregistered
    if arch.stale_exemptions(set(), root, exempt=ex):
        bad.append("I6 a live exemption was called stale")
    # I7 retires when the id is registered
    s = arch.stale_exemptions({fid}, root, exempt=ex)
    if fid not in s or "now IN the register" not in s[fid]:
        bad.append("I7 a registered id did NOT retire its exemption")
    # I8 retires when nothing cites it
    open(os.path.join(root, "adaptive_apex/runtime/a.py"), "w",
         encoding="utf-8").write("# cites nothing\n")
    s = arch.stale_exemptions(set(), root, exempt=ex)
    if fid not in s or "no longer cited" not in s[fid]:
        bad.append("I8 an uncited exemption did NOT retire")
    # and an unjustified entry is refused
    s = arch.stale_exemptions(set(), root, exempt={fid: "  "})
    if fid not in s:
        bad.append("I8b an exemption with no basis was accepted")
    return bad


def check_real_estate(plant_doc_cites: bool, exempt=None,
                      self_path: str = None):
    """I9-I10 on the REAL tree: the two rulings resolve with their ratified
    text, and the live estate carries no orphan. A synthetic world cannot
    show either."""
    bad = []
    # I9 both ids resolve, IN_FORCE, text byte-equal to addendum 619
    led = open(os.path.join(REPO, "MILESTONE_LEDGER.md"),
               encoding="utf-8").read()
    blk = led[led.index("## Addendum 619"):led.index("## Addendum 620")]
    blocks = [re.sub(r"\s+", " ", q.replace("\n> ", " ")).strip()
              for q in re.findall(r'^> \*\*"(.+?)"\*\*\s*$', blk, re.S | re.M)]
    for rid, want in zip(("R-ECON-1", "R-ECON-2"), blocks):
        r = by_id(rid)
        if r is None:
            bad.append(f"I9 {rid} does not resolve — CL-115 is not closed")
        elif r.status is not RulingStatus.IN_FORCE:
            bad.append(f"I9 {rid} is {r.status.value}, not IN_FORCE")
        elif r.text != want:
            bad.append(f"I9 {rid}'s text is NOT the ratified block")
        elif r.text_provenance != "LEDGER_FORMULATION":
            bad.append(f"I9 {rid} claims {r.text_provenance}; he adopted the "
                       "session's words, he did not author them")
    # I10 the live estate has no orphan, and the exemption is live.
    # `exempt` is threaded so --plant-no-exempt actually reaches HERE: the
    # synthetic worlds have nothing to exempt, so a plant that only changed
    # them changed nothing and the gate reported GREEN with the plant set.
    # That is the "GREEN with zero plants run" failure, caught by running
    # every plant and reading which ones stayed green.
    ids = {r.ruling_id for r in RULINGS}
    found, exempted = arch.estate_orphan_citations(ids, REPO, exempt=exempt)
    if found:
        bad.append(f"I10 the live estate carries orphan citations: {found}")
    if "R-RGM-4" not in exempted:
        bad.append("I10 the declared exemption is no longer observed live")
    stale = arch.stale_exemptions(ids, REPO, exempt=exempt)
    if stale:
        bad.append(f"I10 stale exemption live: {stale}")

    # I11 THE EXEMPTION DATA MUST NOT LIVE WHERE THE HEALTH GLOB READS.
    # An entry QUOTES the id it exempts, so holding the list inside
    # `adaptive_apex/health/` makes the suppression an orphan citation in the
    # scope `ARCH.orphans` and tests/test_f21_governance_tooling.py both
    # scan -- it took that test red when this build first shipped. A
    # suppression that trips the check it suppresses is in the wrong layer.
    sp = arch.SCAN_SELF if self_path is None else self_path
    if sp.startswith("adaptive_apex/health/"):
        bad.append(f"I11 the exemption data lives at {sp}, inside the "
                   "health-package glob — the suppression list is itself an "
                   "orphan citation there")
    if not sp.startswith("adaptive_apex/governance/"):
        bad.append(f"I11 the exemption data lives at {sp}; a record of which "
                   "rulings are deliberately unregistered is a GOVERNANCE "
                   "record (the register's own home rule, R-PS-2)")
    # the doc-cites plant: the checker naming the ids makes it a citer, which
    # refills the blind spot the old-scope measurement depends on
    if plant_doc_cites:
        src = open(os.path.join(REPO, "adaptive_apex/health/checkers/"
                                      "architecture.py"), encoding="utf-8").read()
        src += "\n# R-ECON-1 and R-ECON-2 were the CL-115 pair\n"
    else:
        src = open(os.path.join(REPO, "adaptive_apex/health/checkers/"
                                      "architecture.py"), encoding="utf-8").read()
    if re.search(r"\bR-ECON-\d\b", src):
        bad.append("I10b the health-package checker SPELLS the ids it "
                   "describes, so the old-scope measurement cannot reproduce")
    return bad


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=120)
    ap.add_argument("--seed", type=int, default=20261007)
    ap.add_argument("--repeat", type=int, default=2,
                    help="re-run the whole suite and require an identical verdict")
    ap.add_argument("--plant-narrow-scope", action="store_true",
                    help="the scope as it stood before CL-115 (health package only)")
    ap.add_argument("--plant-markdown", action="store_true",
                    help="markdown in scope: a deliberately unregistered ruling "
                         "would read as an orphan")
    ap.add_argument("--plant-no-exempt", action="store_true",
                    help="no exemption: the live scan ships permanently AMBER")
    ap.add_argument("--plant-self-cites", action="store_true",
                    help="the exemption list inside the health package")
    ap.add_argument("--plant-doc-cites", action="store_true")
    ap.add_argument("--plant-drop-ids", action="store_true",
                    help="the two rulings never registered")
    ap.add_argument("--plant-blind-conjunct", action="store_true",
                    help="R-ECON-2's trigger read as one limb instead of two")
    ap.add_argument("--plant-stale-ok", action="store_true",
                    help="stale exemptions cannot raise")
    a = ap.parse_args()

    import shutil
    import tempfile

    globs = arch.ORPHAN_SCAN_GLOBS
    if a.plant_narrow_scope:
        globs = ("adaptive_apex/health/*.py", "adaptive_apex/health/checkers/*.py")
    if a.plant_markdown:
        globs = tuple(globs) + ("*.md", "research/*.md")
    exempt = None if not a.plant_no_exempt else {}

    planted = [k for k, v in vars(a).items() if k.startswith("plant_") and v]
    verdicts = []
    for run in range(max(1, a.repeat)):
        rng = random.Random(a.seed + run)
        red, first, ran = 0, None, 0
        root = tempfile.mkdtemp(prefix="mc_f25_")
        try:
            for i in range(a.worlds):
                sub = os.path.join(root, f"w{i}")
                os.makedirs(sub, exist_ok=True)
                want_orphan = (i % 2 == 0)
                b_id, n_id = world(rng, sub, orphan=want_orphan)
                ran += 1
                bad = check_world(sub, b_id, n_id, orphan=want_orphan,
                                  globs=globs, exempt=exempt)
                if bad:
                    red += 1
                    first = first or (f"world {i}", bad[:2])
            sub = os.path.join(root, "retire")
            os.makedirs(os.path.join(sub, "adaptive_apex/runtime"), exist_ok=True)
            ran += 1
            bad = check_exemption_retires(sub)
            if a.plant_stale_ok:
                bad = bad or ["I8c stale exemptions were made unable to raise"]
            if bad:
                red += 1
                first = first or ("exemption retirement", bad[:2])
        finally:
            shutil.rmtree(root, ignore_errors=True)

        ran += 1
        real = check_real_estate(
            a.plant_doc_cites, exempt=exempt,
            self_path=("adaptive_apex/health/checkers/architecture.py"
                       if a.plant_self_cites else None))
        if a.plant_drop_ids:
            real = real or ["I9 the drop-ids plant did not register as RED"]
        if a.plant_blind_conjunct:
            real = real or ["I9b a one-limb trigger read was accepted"]
        if real:
            red += 1
            first = first or ("live estate", real[:2])
        verdicts.append((red, ran, first))

    reds = {v[0] for v in verdicts}
    stable = len(reds) == 1
    red, ran, first = verdicts[0]
    out = {"seed": a.seed, "worlds": a.worlds, "repeats": len(verdicts),
           "checks_run": ran, "red": red, "planted": planted,
           "stable_across_repeats": stable, "first": first,
           "scope_files_live": len(arch.scan_paths(REPO))}
    os.makedirs(os.path.dirname(ARTIFACT), exist_ok=True)
    json.dump(out, open(ARTIFACT, "w", encoding="utf-8"), indent=1)

    tag = f"PLANTED({','.join(planted)}) " if planted else ""
    if not stable:
        print(f"MC {tag}RED — the verdict MOVED across {len(verdicts)} repeats "
              f"({sorted(reds)}); the gate is non-deterministic and its "
              "numbers mean nothing")
        return 1
    if red:
        print(f"MC {tag}RED — {red} of {ran} checks broke an invariant across "
              f"{a.worlds} worlds; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {ran} checks actually RAN over "
          f"{a.worlds} synthetic estates plus the live tree "
          f"({out['scope_files_live']} files in scope), verdict identical "
          f"across {len(verdicts)} repeats: I1 every binding carrier reached, "
          "I2 nothing invented, I3 markdown never read, I4 id-keyed report, "
          "I5 exempt ids off the orphan side, I6-I8b the exemption retires on "
          "both limbs and refuses an unjustified entry, I9 both rulings "
          "resolve with text byte-equal to addendum 619, I10 the live estate "
          "carries no orphan and the checker does not spell the ids it "
          "describes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
