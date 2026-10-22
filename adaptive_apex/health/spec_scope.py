"""H35a — derivation scope = governance scope (ratified 2026-09-08, landed
with the v9 consolidation act 2026-09-09).

THE GAP, NAMED BEFORE THE BUILD (R3): H35's derivation read a singular "the
spec" — the health spec. A capability designed in any OTHER governing spec
(the live miss: the prospecting spec's vendor-catalogue discovery layer) was
invisible to the ABSENT scan, so it sat unwatched at G8 until a human found
it — H63's retroactive entry one. What this mechanism does that the planted
check does not require: it derives the SPEC LIST ITSELF from the repo
(glob + supersession markers), so a spec added tomorrow joins the derivation
set with no hand edit anywhere — the same derive-never-hand-maintain rule
the capability inventory already follows.

Scope of derivation, per the ruling: every ``amos_*.yaml`` at repo root not
marked SUPERSEDED in its opening comment block, PLUS — added 2026-09-10
(addendum 244, closing contradiction C5) — the GOVERNANCE REGISTER at
``config/governance_register.yaml``: the "register" half of H35a's own
"derived from the repo and the register", mapping vault-governed packages
to their ARCH-06 sections, because the vault is not repo YAML and this
scanner cannot read it directly. A register entry with governing sections
claims its package for the bidirectional check, carrying the register's
basis; ``exempt_candidate`` entries claim nothing until ruled. The
register ships PROVISIONAL and its status travels on every receipt it
influences — a reader can never mistake register-claimed coverage for
ratified coverage.

Bidirectional completeness: a governing spec mapping to no package is a
finding; a top-level ``adaptive_apex`` package claimed by no spec is a
finding; a ``.py`` path a spec designs that exists nowhere on disk is ABSENT
(G8) from the first scan. Meta-check every run: specs read N of M in force.

No wall clock in a decision path: ``run_on`` is threaded by the caller.
"""

from __future__ import annotations

import glob
import io
import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from adaptive_apex.governance.vault_path import vault_root as _vault_root

from .capability import capability_finding, capability_receipt
from .finding import Finding
from .ledger import CheckReceipt

#: How many opening lines may carry the supersession marker. The estate's
#: own marked files (v6 review, v7, v8) carry it within the first three.
_MARKER_LINES = 3
_SUPERSEDED_MARK = "SUPERSEDED"

#: Module-path references inside spec text. Bare prefixes (``runtime/x.py``)
#: are how the health spec cites modules that live under ``adaptive_apex/``;
#: normalisation below tries both roots before calling anything absent.
_PATH_RE = re.compile(
    r"\b((?:adaptive_apex|scripts|tools|runtime|research|execution|"
    r"compliance|prospecting|strategy_testing|health)/"
    r"[A-Za-z0-9_/]+\.py)\b")

#: Paths under these prefixes are never "designed capabilities" — tests pin
#: behaviour, they do not design it.
_NON_DESIGN_PREFIXES = ("tests/",)

#: The governance register (addendum 244): vault-section coverage the
#: repo glob cannot see. Optional — its absence is reported, never fatal.
REGISTER_RELPATH = os.path.join("config", "governance_register.yaml")

#: THE VAULT — H35a's THIRD SOURCE (v10b scope clarification, ratified
#: 2026-09-09, landed 2026-09-11, addendum 254): every in-force vault
#: document enters the derivation set; DRAFT- prefix and opening
#: SUPERSEDED markers are the estate's in-force conventions; a vault doc
#: cited as canon while DRAFT/superseded, or stale against what it pins,
#: is a GROUNDED-class finding; orphaned vault content surfaces through
#: the same bidirectional check.
VAULT_DEFAULT = str(_vault_root())     # F100: the one resolver
_VAULT_SCAN_DIRS = ("01-architecture", "03-decisions", "04-findings",
                    "05-build")
#: Sync-lag threshold in ledger addenda before a vault sync note is a
#: staleness finding — a priori, grade E, re-rulable (the C2 incident
#: was ~80 addenda of lag; 25 flags well before that).
VAULT_SYNC_LAG_LIMIT = 25


def vault_in_force(vault_root: str) -> Dict[str, object]:
    """The derived in-force vault list. Returns {in_force: [relpaths],
    drafts: [...], superseded: [...], error: str|None}."""
    out = {"in_force": [], "drafts": [], "superseded": [], "error": None}
    if not os.path.isdir(vault_root):
        out["error"] = f"vault root absent: {vault_root}"
        return out
    for sub in _VAULT_SCAN_DIRS:
        base = os.path.join(vault_root, sub)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if not name.endswith(".md"):
                continue
            rel = f"{sub}/{name}"
            if name.startswith("DRAFT-"):
                out["drafts"].append(rel)
                continue
            try:
                with io.open(os.path.join(base, name),
                             encoding="utf-8") as f:
                    head = [next(f, "") for _ in range(3)]
            except OSError as exc:
                out["error"] = f"{rel}: {exc}"
                continue
            if any("SUPERSEDED" in line for line in head
                   if line.lstrip().startswith(("#", ">", "*"))):
                out["superseded"].append(rel)
            else:
                out["in_force"].append(rel)
    return out


def _ledger_head_addendum(repo_root: str) -> int:
    import re
    path = os.path.join(repo_root, "MILESTONE_LEDGER.md")
    if not os.path.exists(path):
        return 0
    head = 0
    with io.open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"## Addendum (\d+)", line)
            if m:
                head = max(head, int(m.group(1)))
    return head


def vault_scope_findings(run_on: str, repo_root: str, vault_root: str,
                         ) -> Tuple[List[Finding], Dict[str, object]]:
    """The three v10b vault checks (H35a scope clarification):
    (a) DRAFT/superseded vault docs CITED AS CANON in the repo's
        governing corpus — the GROUNDED citation class on the vault;
    (b) in-force vault docs cited by NOTHING (orphaned content, the
        bidirectional check's vault leg);
    (c) staleness: a vault file whose newest addendum sync marker lags
        the ledger head past VAULT_SYNC_LAG_LIMIT — the C2 class
        (months-stale claims misdirecting sessions), as machinery.
    """
    import re
    findings: List[Finding] = []
    vf = vault_in_force(vault_root)
    meta: Dict[str, object] = {"vault": vf, "vault_citation_issues": [],
                               "vault_orphans": [], "vault_stale": []}
    if vf["error"]:
        meta["vault_line"] = f"vault unreadable: {vf['error']}"
        return findings, meta
    corpus = ""
    # Corpus corrected 2026-09-11 (addendum 255, break-first on the
    # first live scan): rulings LIVE in the ledger — nine of the first
    # scan's ten "orphans" were ledger-cited ratified decisions; a
    # citation corpus without the record of ratification manufactures
    # orphans. The ledger and strategy history join the governing corpus.
    for name in (["CLAUDE.md", "MILESTONE_LEDGER.md",
                  "STRATEGY_HISTORY.md",
                  os.path.join("config", "governance_register.yaml")]
                 + sorted(glob.glob(os.path.join(repo_root,
                                                 "amos_*.yaml")))):
        p = name if os.path.isabs(name) else os.path.join(repo_root, name)
        if os.path.exists(p):
            corpus += _read_text(p)
    # (a) cited-as-canon while DRAFT/superseded. Break-first fix
    # (2026-09-11, same act): a citation that carries the DRAFT- prefix
    # is CORRECTLY LABELED — only unprefixed citations claim canon.
    # Without this, the scan flags its own drafts the moment the ledger
    # honestly mentions them (measured: 2 false positives on first run).
    for rel in vf["drafts"] + vf["superseded"]:
        stem = os.path.basename(rel).replace("DRAFT-", "")[:-3]
        canon_cites = (corpus.count(stem)
                       - corpus.count("DRAFT-" + stem))
        if stem and canon_cites > 0:
            kind = "DRAFT" if rel in vf["drafts"] else "SUPERSEDED"
            meta["vault_citation_issues"].append(rel)
            findings.append(capability_finding(
                run_on=run_on, name=rel, gap_class="G11",
                symptom=(f"vault document {rel} is {kind} but cited as "
                         "canon in the governing corpus — the GROUNDED "
                         "citation class extended to the vault (H35a "
                         "v10b scope)"),
                evidence=[f"stem {stem!r} found in repo governing "
                          f"corpus; vault status {kind}"],
                decision={
                    "choice": "fix",
                    "what": "point the citation at the in-force "
                            "successor or ratify the draft",
                    "why": "a superseded rule cited as canon is a "
                           "loophole in waiting",
                    "how": "the citing document's owner corrects the "
                           "reference by its own route",
                    "next_test": "the scan reports zero citation "
                                 "issues"}))
    # (b) orphans: in-force decision docs cited by nothing
    for rel in vf["in_force"]:
        if not rel.startswith("03-decisions/"):
            continue    # sections are register-claimed; decisions must earn cites
        stem = os.path.basename(rel)[:-3]
        if stem not in corpus:
            meta["vault_orphans"].append(rel)
    if meta["vault_orphans"]:
        findings.append(capability_finding(
            run_on=run_on, name="vault-orphans", gap_class="G11",
            symptom=(f"{len(meta['vault_orphans'])} in-force vault "
                     "decision record(s) cited by nothing in the "
                     "governing corpus — orphaned content per H35a's "
                     "bidirectional check (vault leg)"),
            evidence=[", ".join(meta["vault_orphans"][:6])
                      + ("..." if len(meta["vault_orphans"]) > 6 else "")],
            decision={
                "choice": "connect",
                "what": "cite each from the surface it governs, or "
                        "mark it superseded",
                "why": "a ruling nobody can find governs nothing",
                "how": "owner routes each per its subject",
                "next_test": "orphan list empty or every entry ruled "
                             "historical"}))
    # (d) B5 (charter build order, 2026-09-19): ARCH-06 SECTIONS cited by
    # no code, no test and no register package — the emitter's own citation
    # walk (the mandated parser; another document's section numbers, the
    # recorded misnumberings and the walk's own files excluded, B-077).
    # One finding per section, keyed on the SECTION: a standing gap is ONE
    # order however many nights it stands — the capability path's ids are
    # date-stamped, which would cut a fresh order nightly. The finding
    # names both readings (citation gap / mechanism gap) because the walk
    # cannot tell them apart; deciding which is the section owner's act.
    meta["vault_uncited_sections"] = []
    try:
        from adaptive_apex.reporting import l_emitter
        walk = l_emitter._vault(vault_root, repo_root)
    except Exception as exc:                                 # noqa: BLE001
        walk = {"error": f"{type(exc).__name__}: {exc}"[:160]}
    if not walk or walk.get("error"):
        meta["vault_sections_note"] = ("section walk unavailable: "
                                       + str((walk or {}).get("error", "no vault")))
    else:
        import dataclasses
        for sec in walk.get("sections", []):
            if sec.get("state") != "no repo artefact cites it":
                continue
            n = int(sec["n"])
            title = str(sec.get("title") or "")
            meta["vault_uncited_sections"].append(n)
            f = capability_finding(
                run_on=run_on, name=f"vault-section-S{n:02d}", gap_class="G11",
                symptom=(f"ARCH-06 section {n} ({title}) is cited by no code, "
                         "no test and no register package — a CITATION gap (a "
                         "mechanism exists and does not cite it) or a MECHANISM "
                         "gap (nothing implements it); which, is a reading "
                         "nobody has recorded (charter build order B5)"),
                evidence=[f"citation walk: {str(walk.get('generated_from', ''))[:90]}",
                          f"other-document refs {sec.get('other_doc_refs', 0)}; "
                          f"recorded misnumbering {bool(sec.get('misnumbered_refs'))}"],
                decision={
                    "choice": "connect",
                    "what": "read the section against the estate: cite the "
                            "implementing mechanism, or file the mechanism as "
                            "designed-absent (G8), or claim it in the register "
                            "with a basis",
                    "why": "a section no artefact cites governs nothing anyone "
                           "can find",
                    "how": "the section's owner reads it; the walk re-measures "
                           "nightly",
                    "next_test": "the walk reads the section as cited, pinned "
                                 "or register-claimed"})
            findings.append(dataclasses.replace(
                f, finding_id=f"F-VAULT-ARCH-S{n:02d}"))
    # (c) staleness vs ledger head
    head = _ledger_head_addendum(repo_root)
    for rel in ("04-findings/00-findings-register.md",
                "05-build/open-items.md"):
        path = os.path.join(vault_root, rel)
        if not os.path.exists(path):
            continue
        text = _read_text(path)
        marks = [int(m) for m in re.findall(r"[Aa]ddend\w* (\d{2,3})",
                                            text)]
        newest = max(marks) if marks else 0
        lag = head - newest
        if lag > VAULT_SYNC_LAG_LIMIT:
            meta["vault_stale"].append(f"{rel} (lag {lag})")
            findings.append(capability_finding(
                run_on=run_on, name=rel, gap_class="G2",
                symptom=(f"vault file {rel} last references addendum "
                         f"{newest} while the ledger head is {head} — "
                         f"lag {lag} exceeds the {VAULT_SYNC_LAG_LIMIT} "
                         "limit (a priori, grade E); the C2 stale-claim "
                         "class as machinery"),
                evidence=[f"newest sync marker {newest}; head {head}"],
                decision={
                    "choice": "fix",
                    "what": "append the dated sync note",
                    "why": "a stale vault claim misdirects sessions "
                           "(the RED-suite incident)",
                    "how": "the R4 sync-act pattern, dated notes only",
                    "next_test": "lag back under the limit"}))
    meta["vault_line"] = (f"vault docs in force {len(vf['in_force'])} "
                          f"(+{len(vf['drafts'])} draft, "
                          f"+{len(vf['superseded'])} superseded); "
                          f"citation issues "
                          f"{len(meta['vault_citation_issues'])}; "
                          f"decision orphans "
                          f"{len(meta['vault_orphans'])}; stale "
                          f"{len(meta['vault_stale'])}; uncited ARCH-06 "
                          f"sections "
                          + (str(len(meta["vault_uncited_sections"]))
                             if "vault_sections_note" not in meta
                             else f"n/a ({meta['vault_sections_note']})")
                          + " (B5)")
    return findings, meta


def load_register(repo_root: str) -> Dict[str, object]:
    """Returns {package: {status, basis_line}} for entries that CLAIM
    coverage (status ``governed`` or ``partial`` with sections named),
    plus the register's own meta status. ``exempt_candidate`` and
    section-less entries claim nothing. Malformed register -> empty with
    the error surfaced (a broken register must not silently widen OR
    narrow scope)."""
    path = os.path.join(repo_root, REGISTER_RELPATH)
    out: Dict[str, object] = {"claims": {}, "status": "ABSENT",
                              "error": None}
    if not os.path.exists(path):
        return out
    try:
        import yaml
        raw = yaml.safe_load(_read_text(path))
        out["status"] = str(raw.get("meta", {}).get("status", "UNSTATED"))
        for pkg, entry in (raw.get("packages") or {}).items():
            status = str(entry.get("status", ""))
            sections = entry.get("sections") or []
            if status in ("governed", "partial") and sections:
                out["claims"][pkg] = {
                    "status": status,
                    "basis": f"register ({out['status']}): "
                             f"{', '.join(str(s) for s in sections[:4])}"
                             + ("..." if len(sections) > 4 else "")}
            elif status == "exempt":
                # 2026-09-10 (addendum 248): a RATIFIED exemption claims
                # its package — a recorded "needs no rulebook" is
                # coverage, a candidate is not (it keeps surfacing).
                out["claims"][pkg] = {
                    "status": status,
                    "basis": f"register ({out['status']}): ruled "
                             f"exemption — "
                             f"{str(entry.get('basis', ''))[:80]}"}
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


@dataclass(frozen=True)
class GoverningSpec:
    """One governing spec as DERIVED from the repo — never hand-listed.
    ``read_error`` non-None means the file was discovered but could not be
    read: it still counts toward M (in force) and NOT toward N (read), so
    the meta-line shows the shortfall instead of silently narrowing scope."""
    name: str
    path: str
    in_force: bool
    packages: Tuple[str, ...]
    referenced_paths: Tuple[str, ...]
    read_error: Optional[str] = None


def _read_text(path: str) -> str:
    with io.open(path, encoding="utf-8") as f:
        return f.read()


def _is_superseded(text: str) -> bool:
    head = text.splitlines()[:_MARKER_LINES]
    return any(_SUPERSEDED_MARK in line for line in head if
               line.lstrip().startswith("#"))


def spec_packages(text: str) -> Tuple[str, ...]:
    """Top-level package prefixes this spec's text touches, derived from its
    own module references — the spec maps to the packages it governs by what
    it names, not by a hand-kept table."""
    pkgs = set()
    for path in _PATH_RE.findall(text):
        if path.startswith(_NON_DESIGN_PREFIXES):
            continue
        parts = path.split("/")
        if parts[0] == "adaptive_apex" and len(parts) > 2:
            pkgs.add("adaptive_apex/" + parts[1])
        elif parts[0] in ("scripts", "tools"):
            pkgs.add(parts[0])
        else:
            # bare prefix convention: runtime/x.py means adaptive_apex/runtime
            pkgs.add("adaptive_apex/" + parts[0])
    return tuple(sorted(pkgs))


def discover_specs(repo_root: str) -> List[GoverningSpec]:
    """Every ``amos_*.yaml`` at repo root, in-force flag from the opening
    comment block. DERIVED: adding a spec file tomorrow adds it here with no
    edit to any list."""
    specs: List[GoverningSpec] = []
    for path in sorted(glob.glob(os.path.join(repo_root, "amos_*.yaml"))):
        try:
            text = _read_text(path)
        except OSError as exc:
            # discovered but unreadable: in force until proven superseded,
            # and the failed read is VISIBLE in the meta-line (N < M).
            specs.append(GoverningSpec(
                name=os.path.basename(path), path=path, in_force=True,
                packages=(), referenced_paths=(),
                read_error=f"{type(exc).__name__}: {exc}"))
            continue
        specs.append(GoverningSpec(
            name=os.path.basename(path),
            path=path,
            in_force=not _is_superseded(text),
            packages=spec_packages(text),
            referenced_paths=tuple(sorted(set(_PATH_RE.findall(text)))),
        ))
    return specs


def _exists_under(repo_root: str, ref: str) -> bool:
    if os.path.exists(os.path.join(repo_root, ref)):
        return True
    # bare-prefix normalisation: runtime/x.py -> adaptive_apex/runtime/x.py
    return os.path.exists(os.path.join(repo_root, "adaptive_apex", ref))


def _estate_packages(repo_root: str) -> List[str]:
    """Top-level adaptive_apex packages ON DISK — the governance side of the
    bidirectional check comes from the estate itself."""
    root = os.path.join(repo_root, "adaptive_apex")
    if not os.path.isdir(root):
        return []
    out = []
    for entry in sorted(os.listdir(root)):
        full = os.path.join(root, entry)
        if (os.path.isdir(full) and not entry.startswith(("_", "."))
                and os.path.exists(os.path.join(full, "__init__.py"))):
            out.append("adaptive_apex/" + entry)
    return out


def scope_report(run_on: str, repo_root: str,
                 specs: Optional[Sequence[GoverningSpec]] = None,
                 vault_root: Optional[str] = None,
                 ) -> Tuple[List[CheckReceipt], List[Finding], Dict[str, object]]:
    """The nightly H35a pass. Returns (receipts, findings, meta).

    Findings, per the ruling's own three classes:
      * designed-absent — a ``.py`` path an in-force spec designs that exists
        nowhere on disk: ABSENT, G8, from the FIRST scan;
      * spec outside the derivation set — an in-force spec naming no package
        (nothing to derive requirements from);
      * package without a governing spec — an on-disk package no in-force
        spec claims.
    Meta-check: ``specs read N of M in force`` on every run — a spec that
    failed to read is a visible shortfall, never a silent narrowing (the H33
    miss class this amendment fixes).
    """
    receipts: List[CheckReceipt] = []
    findings: List[Finding] = []

    if specs is None:
        specs = discover_specs(repo_root)
    in_force = [s for s in specs if s.in_force]
    read_ok = [s for s in in_force if s.read_error is None]
    claimed: Dict[str, List[str]] = {}
    absent_seen: Dict[str, str] = {}

    for spec in in_force:
        for pkg in spec.packages:
            claimed.setdefault(pkg, []).append(spec.name)
        for ref in spec.referenced_paths:
            if ref.startswith(_NON_DESIGN_PREFIXES):
                continue
            if not _exists_under(repo_root, ref) and ref not in absent_seen:
                absent_seen[ref] = spec.name
        if not spec.packages:
            findings.append(capability_finding(
                run_on=run_on, name=spec.name, gap_class="G12",
                symptom=(f"governing spec {spec.name} is outside the "
                         "derivation set: it maps to no package, so no "
                         "requirement can be derived from it"),
                evidence=[f"spec {spec.name} read in full; zero module "
                          "references found by the derivation scan"],
                decision={
                    "choice": "connect",
                    "what": f"name the packages {spec.name} governs, in the "
                            "spec's own text",
                    "why": "H35a: a governing spec the derivation cannot "
                           "read requirements from is a silent scope gap",
                    "how": "the spec's owner adds module references or "
                           "retires the spec",
                    "next_test": "scope_report shows the spec with a "
                                 "non-empty package mapping"}))

    for ref, spec_name in sorted(absent_seen.items()):
        findings.append(capability_finding(
            run_on=run_on, name=ref, gap_class="G8",
            symptom=(f"ABSENT: {spec_name} designs {ref}; no implementation "
                     "exists anywhere in its governed package (H35a: "
                     "flagged from the first scan, not on a later miss)"),
            evidence=[f"referenced by {spec_name}; not on disk at {ref} nor "
                      f"under adaptive_apex/ ({run_on} scan)"],
            decision={
                "choice": "create",
                "what": f"capability for {ref}",
                "why": "a spec-designed capability with no implementation "
                       "is exactly the vendor-catalogue miss class",
                "how": "through the H36 creation gate — existing/"
                       "composition/interface/configuration each shown "
                       "insufficient first",
                "next_test": "scope_report no longer lists the path as "
                             "designed-absent"}))

    register = load_register(repo_root)
    for pkg, claim in register["claims"].items():
        claimed.setdefault(pkg, []).append(claim["basis"])

    # v10b (addendum 254): the vault, H35a's third source. OPT-IN by
    # explicit root — planted worlds must never read the estate vault
    # (the planted-world hygiene rule; the clean-world pin caught the
    # default-to-real-vault draft leaking estate findings into tmp
    # worlds). The live caller (full_assurance) passes VAULT_DEFAULT.
    if vault_root is not None:
        vault_findings, vault_meta = vault_scope_findings(
            run_on, repo_root, vault_root)
        findings.extend(vault_findings)
    else:
        vault_meta = {"vault_line": "vault: not scanned (no root "
                                    "supplied — planted-world mode)"}

    for pkg in _estate_packages(repo_root):
        if pkg not in claimed:
            findings.append(capability_finding(
                run_on=run_on, name=pkg, gap_class="G11",
                symptom=(f"package {pkg} has no governing spec: no in-force "
                         "spec claims it, so nothing derives requirements "
                         "for it (H35a bidirectional completeness)"),
                evidence=[f"in-force specs read: "
                          f"{[s.name for s in in_force]}; none references "
                          f"{pkg}"],
                decision={
                    "choice": "escalate",
                    "what": f"a governing spec (or an explicit exemption) "
                            f"for {pkg}",
                    "why": "an ungoverned package is assurance-invisible — "
                           "the miss class H35a exists to close",
                    "how": "owner rules which spec governs it or writes one",
                    "next_test": "scope_report shows the package claimed by "
                                 "an in-force spec"}))

    n, m = len(read_ok), len(in_force)
    meta = {"specs_read": n, "specs_in_force": m,
            "line": f"specs read {n} of {m} in force",
            "designed_absent": sorted(absent_seen),
            "packages_unclaimed": [p for p in _estate_packages(repo_root)
                                   if p not in claimed],
            "register_status": register["status"],
            "register_claims": len(register["claims"]),
            "register_error": register["error"],
            "vault_line": vault_meta.get("vault_line", "vault: n/a"),
            "vault_meta": vault_meta}
    if register["error"]:
        findings.append(capability_finding(
            run_on=run_on, name=REGISTER_RELPATH, gap_class="G2",
            symptom=(f"governance register unreadable: "
                     f"{register['error']} — coverage silently narrows "
                     "to repo-derivable packages until repaired"),
            evidence=[f"{REGISTER_RELPATH} present but failed to parse"],
            decision={"choice": "fix",
                      "what": "repair the register file",
                      "why": "a broken register is the vendor-catalogue "
                             "miss class wearing a config extension",
                      "how": "yaml-validate and restore the last good "
                             "content from git",
                      "next_test": "scope_report shows register_error "
                                   "None"}))
    receipts.append(capability_receipt(
        run_on=run_on, question_id="H35a.scope",
        outcome="GREEN" if (n == m and not findings) else "AMBER",
        detail=(f"{meta['line']}; designed-absent {len(absent_seen)}; "
                f"unclaimed packages {len(meta['packages_unclaimed'])}; "
                f"register {register['status']} claims "
                f"{len(register['claims'])}"),
        inputs_note=f"repo glob amos_*.yaml at {repo_root} + "
                    f"{REGISTER_RELPATH}; supersession markers honoured"))
    return receipts, findings, meta
