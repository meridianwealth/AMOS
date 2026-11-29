"""Propose open-item rows from two gate runs. Emits; never writes.

**The register is governance and no script edits it.** This prints candidate
rows and a machine-readable sidecar; a person reviews them, numbers them and
commits them. The register's own header carries the precedent that a
provisionally-numbered row is not yet an established tracked item, and
numbering is the reviewer's act.

**Why a separate reporter rather than a hook in the gate scorer.**

  1. It needs two runs. "The verdict moved" and "the build did not move it"
     are both diffs, and `m14_gate_score.py` holds one run with no prior in
     hand.
  2. A gate run is evidence. A run that also emitted governance rows would
     blur the measurement with the consequence drawn from it — the same
     separation §46.3 draws between removal and the review of removal.
  3. `scripts/check_claim.py` already has this shape and ends *"This tool
     reports; it does not conclude."* Its register parser is reused here
     rather than written a second time.
  4. Determinism: both dates come from the artifacts' own `run_date`. No
     clock is read.

**Suppression is load-bearing from the first run.** #19, #47, #52 and #54
already cover declines this would raise — #54 covers four of the six demoted
scenarios outright. A candidate whose scenario is already named in the
register is marked ALREADY RAISED rather than emitted.

**The silent count is printed.** A report that says only "4 rows" cannot be
told from one that examined four things.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:                             # pragma: no cover
    sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.scenarios.decline_evidence import Route      # noqa: E402

#: Derived from the route, never chosen. Case 4 quotes R3's own instruction
#: rather than paraphrasing it.
OWNER_BY_ROUTE = {
    Route.ARCH_GAP_RAISED: "Architecture",
    Route.OUT_OF_SCOPE_REGISTER: "Architecture",
    Route.R3_MECHANISM_ABSENT:
        "Engineering (re-diagnose) — do not rebuild on the same reading",
    Route.SCENARIO_DEFECT: "Engineering",
    Route.BLOCKED: "Engineering",
    Route.UNCLASSIFIED: "Engineering",
}

#: A script may propose an open row and none of the other statuses. The
#: register's live vocabulary also has ☑ CLOSED / ☑ Resolved / ☒ WITHDRAWN /
#: ▶ DEFERRED, all of which are a person's to write.
PROPOSED_STATUS = "☐ Open — **PROPOSED, not yet numbered**"


def load_artifact(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if "run_date" not in data:
        raise SystemExit(f"{path}: no run_date — cannot date a proposal from it")
    return data


def register_rows(vault: Path) -> list:
    """Every row of `05-build/open-items.md`, as `(number, text)`.

    Same parse as `check_claim.py:141-158`: split on `|`, read cells 1 and 5.
    """
    reg = Path(vault) / "05-build" / "open-items.md"
    if not reg.is_file():
        raise SystemExit(
            f"{reg} not found. Suppression cannot run without the register, "
            "and an emitter that skips suppression re-raises #54 on its first "
            "run. Pass --vault.")
    rows = []
    for line in reg.read_text(encoding="utf-8", errors="replace").split("\n"):
        if not line.startswith("| "):
            continue
        cells = line.split("|")
        if len(cells) > 5 and cells[1].strip().isdigit():
            rows.append((cells[1].strip(), line))
    return rows


#: A row in one of these states is settled and no longer covers anything.
#: Matched as WORDS against the status cell with markdown emphasis stripped —
#: the register writes `☑ **CLOSED 2026-08-06**`, so a literal `"☑ CLOSED"`
#: never matches and every closed row reads as open. `DEFERRED` is
#: deliberately absent: a deferred row is still live.
CLOSED_WORDS = ("CLOSED", "RESOLVED", "WITHDRAWN")


def is_open(row_text: str) -> bool:
    """Only an OPEN row covers a live candidate.

    A closed row must never suppress. #47 — *"Apex has no staleness control"*
    — is CLOSED 2026-08-06 and its body mentions A1-2 and A1-3 as context,
    3,800 characters in. Matching on the body alone let a settled row silence
    two scenarios that still decline, which is the opposite of what the
    register is for: if a row is closed and the scenarios still decline, that
    is the finding, and it must be raised rather than swallowed.
    """
    cells = row_text.split("|")
    status = (cells[5] if len(cells) > 5 else row_text).replace("*", "").upper()
    return not any(word in status for word in CLOSED_WORDS)


def already_raised(scenario_ids, rows) -> str:
    """The number of an OPEN row already covering any of these, or ""."""
    for number, text in rows:
        if not is_open(text):
            continue
        if any(sid in text for sid in scenario_ids):
            return number
    return ""


def evidence_key(route, scenario_ids, payload: str) -> str:
    """Stable and content-addressed, so re-running proposes nothing new until
    the evidence itself changes."""
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]
    span = f"{scenario_ids[0]}..{scenario_ids[-1]}" if len(scenario_ids) > 1 \
        else scenario_ids[0]
    return f"{route}:{span}:{digest}"


def declines_of(artifact: dict) -> dict:
    """`{scenario_id: route}` from a run's `declines` block.

    Absent in artifacts written before that block existed; an empty mapping is
    reported by the caller rather than treated as "no declines".
    """
    block = artifact.get("declines")
    if not block:
        return {}
    return {sid: "UNCLASSIFIED" for sid in block.get("unclassified", ())}


def verdicts_of(artifact: dict) -> dict:
    return {s["scenario_id"]: s.get("verdict")
            for s in artifact.get("scenarios", ())}


def build_candidates(prior: dict, current: dict, rows: list) -> dict:
    """Cases 1, 3 and 4. Case 2 comes from the repair record, not a diff."""
    from adaptive_apex.scenarios.apex_harness_m11 import classify, scenario_ids
    from adaptive_apex.scenarios.scenario_changes import (
    SCENARIO_CHANGES, ChangeKind)

    prior_scored = verdicts_of(prior)
    current_scored = verdicts_of(current)

    by_route: dict = {}
    for sid in scenario_ids():
        c = classify(sid)
        if c.kind == "RUN" or c.evidence is None:
            continue
        by_route.setdefault(c.evidence.route, []).append((sid, c.evidence))

    candidates, suppressed, silent = [], [], []

    # --- case 1: an architecture gap. §51.3 reserves amendment to the
    # authority, so every one of these needs a ruling by construction.
    for sid, ev in by_route.get(Route.ARCH_GAP_RAISED, []):
        candidates.append(_row(Route.ARCH_GAP_RAISED, [sid], ev,
                               "architecture gap raised under §51"))

    # --- case 3: the Milestone 8 register. Grouped into ONE row, following
    # #54's precedent of naming several scenario ids in a single row.
    #
    # **SELECTED BY REGISTER MEMBERSHIP, NOT BY ROUTE — changed 2026-08-18
    # under R-COV-13.** The ten used to be the whole of
    # `Route.OUT_OF_SCOPE_REGISTER`, so the route WAS the selector. They are
    # now `Route.BLOCKED`, which they share with five declines that are
    # genuinely engineering-blocked (an order path, a producer, a constructor
    # wiring). Routing on BLOCKED would sweep those five into this row and
    # hand them the wrong owner. The register is the authority for who is in
    # this set, so it is asked directly — consulted, not copied (R-002).
    from adaptive_apex.runtime.universe_applicability import (
        not_applicable_at_current_scope)

    register_gated = set(not_applicable_at_current_scope())
    m8 = [sid for sid, _ in by_route.get(Route.BLOCKED, [])
          if sid in register_gated]
    if m8:
        candidates.append(_row(
            Route.BLOCKED, sorted(m8), None,
            "BLOCKED under §46.3 pending a multi-instrument traded universe "
            "— reclassified 2026-08-18 from a Milestone 8 register status, "
            "which was not a §46 disposition at all and read as impossible "
            "rather than unbuilt. The unblocking condition is named and "
            "machine-checkable: `traded_universe` in `config/system.yaml` "
            "carrying more than one member. It reduces what the suite can "
            "demonstrate until then.",
            # RULING 3, 2026-08-18: explicit, because BLOCKED derives
            # Engineering and Engineering cannot trade a second instrument.
            owner="Architecture"))

    # --- case 5: BLOCKED ON A DATA SOURCE, raised one row each.
    #
    # **RULED 2026-08-20 (Hussain).** A BLOCKED scenario with a named unblocker
    # is exactly what the register exists to show, and leaving these unraised
    # hid three of the unscorable.
    #
    # **WHAT THEY WERE BEFORE THIS CASE EXISTED — measured, not assumed.**
    # C3-2, C3-3 and C3-4 were reclassified from `R3_MECHANISM_ABSENT` to
    # `BLOCKED` on 2026-08-19. Case 4 walks only `R3_MECHANISM_ABSENT`, so they
    # left the `silent` list; case 3 selects by REGISTER MEMBERSHIP and they are
    # not in the Milestone 8 register, so they did not arrive in its grouped
    # row either. **They were neither raised nor silent — they were invisible**,
    # which is a worse state than either and is the actual defect this case
    # closes.
    #
    # **WHY THE SELECTOR IS THE UNBLOCKER ITSELF, BY IDENTITY.** Routing on
    # BLOCKED alone would sweep in seven declines blocked on engineering work
    # (an order path, a producer, a scored detector) — the same mistake case 3
    # documents and refuses. Selecting on the two DATA-SOURCE anchors, held by
    # the modules that own the facts and compared with `is`, picks exactly the
    # scenarios blocked on data that does not arrive, cannot pick up an
    # engineering-blocked one, and would correctly pick up a future scenario
    # blocked on the same feed. Consulted, never copied — R-002's shape refused
    # the same way case 3 refuses it.
    #
    # ═══ WHAT THIS MECHANISM DOES NOT SEE — RECORDED 2026-08-20, NOT ACTED ON
    #
    # **45 of the 62 declined scenarios carrying evidence are neither raised
    # nor silent.** This function walks four routes — ARCH_GAP_RAISED, BLOCKED
    # (register-gated in case 3, data-source-blocked here), R3_MECHANISM_ABSENT
    # and SCENARIO_DEFECT — and **never touches UNCLASSIFIED at all**. Anything
    # outside those routes is not examined, so it appears in no row and in no
    # silent count: unaccounted for, which is a worse state than either.
    #
    # **Seven other BLOCKED declines are in exactly that state** — C1-1, C1-3,
    # H1-4, J2-3, K1-1, RG2-1, RG2-2 — and **all seven carry unblockers**, so
    # the rule the invariant test states ("an unblocker means a row") already
    # reaches them. They are not raised here because they are blocked on
    # ENGINEERING work, and widening the selector to catch them would have
    # raised ten scenarios where three were ruled.
    #
    # **Whether those seven are raised is the same question that was ruled for
    # C3 on 2026-08-20, and it is the operator's.** Recorded here rather than
    # resolved, so the next reader meets the gap at the mechanism that has it
    # instead of rediscovering it by measurement.
    # ═══
    from adaptive_apex.runtime.parameter_store import (
        cross_asset_estimator_inputs_unblocker)
    from adaptive_apex.runtime.spread_monitor import order_book_unblocker
    from adaptive_apex.scenarios.register_ceremony import KNOWN_DEFECTS

    data_source_unblockers = (order_book_unblocker(),
                              cross_asset_estimator_inputs_unblocker())

    for sid, ev in by_route.get(Route.BLOCKED, []):
        if sid in register_gated:
            continue  # case 3's grouped row already carries these ten.
        if not any(ev.unblocked_by is u for u in data_source_unblockers):
            continue  # blocked on engineering work, not on a data source.
        why = (
            "BLOCKED under §46.3 on a DATA SOURCE Apex does not receive. Not "
            "an engineering gap: no amount of code derives the missing input "
            "from what arrives, so a detector written today would observe "
            "nothing and the scenario would pass VACUOUSLY — which is why the "
            "decline is recorded against the input rather than against a "
            "missing symbol. The condition is named below and is "
            "machine-checkable.")
        if sid in KNOWN_DEFECTS:
            defect = KNOWN_DEFECTS[sid]
            why += (
                f" **A KnownDefect is recorded against one limb** (§46.3"
                f"({defect.ground.value}), {defect.recorded_on}): "
                f"`{defect.defect_quoted}`. The scenario is RETAINED and its "
                "other limb continues to grade; failures on the defective limb "
                "are expected rather than informative.")
        # **EXPLICIT ARCHITECTURE OWNER, RULED 2026-08-20 (Hussain).** BLOCKED
        # derives Engineering, and Engineering cannot act on either of these:
        # an order-book feed is a procurement decision and a non-crypto
        # estimator input is a governance one. Same shape as the M8 row's
        # override under R-COV-13 ruling 3, and for the reason `_row`'s own
        # docstring gives — deriving the owner "would have silently transferred
        # ten scenarios to a team with no means to act on them."
        candidates.append(_row(Route.BLOCKED, [sid], ev, why,
                               owner="Architecture"))

    # --- case 4: a build landed and the scenario still does not score. R3:
    # *"Where a build does not move the verdict, that is the finding."*
    for sid, ev in by_route.get(Route.R3_MECHANISM_ABSENT, []):
        was_declined = sid not in prior_scored
        still_declined = sid not in current_scored
        if was_declined and still_declined and ev.absent_symbol:
            module, _, symbol = ev.absent_symbol.partition(":")
            try:
                __import__(module)
                resolves = hasattr(sys.modules[module], symbol)
            except ImportError:
                resolves = False
            if resolves:
                candidates.append(_row(
                    Route.R3_MECHANISM_ABSENT, [sid], ev,
                    "a build landed and the scenario still does not score. "
                    "R3: *'Where a build does not move the verdict, that is "
                    "the finding — the gap was misidentified or is larger "
                    "than the build. Record it rather than building again on "
                    "the same reading.'*"))
                continue
        silent.append(f"{sid}: mechanism still absent — nothing to raise")

    # --- case 4, second shape: the waived surface WAS built and the scenario
    # is still unscoreable. J1-1's session calendar and G2-4's component
    # health were both built, on the day each was demoted, and neither
    # scenario became scoreable — their oracles discriminate only on an order
    # being placed. That is R3's finding exactly: the build did not move the
    # verdict, so the gap was misidentified or is larger than the build.
    #
    # These have no `absent_symbol` to test, and correctly so: the symbol
    # RESOLVES, and naming it would make the decline read as stale when it is
    # not. The condition is the scenario's own persistence — declined in the
    # prior run and declined still.
    for sid, ev in by_route.get(Route.SCENARIO_DEFECT, []):
        if sid in prior_scored or sid in current_scored:
            silent.append(f"{sid}: now scores — nothing to raise")
            continue
        candidates.append(_row(
            Route.SCENARIO_DEFECT, [sid], ev,
            "declined in both runs and the cycle cannot complete: the oracle "
            "cannot reach its substantive check, and where the surface it was "
            "waived for has since been built, the build did not move the "
            "verdict. R3: *'Record it rather than building again on the same "
            "reading.'*"))

    # --- case 2: a scenario change where the verdict moved.
    # §8.2 recorded this as underivable because no repair record existed. It
    # exists now (`scenario_changes.py`), so it is computed rather than
    # declared uncomputable — from the DECLARED changes, never from an
    # artifact diff, because several changes can land between two runs and a
    # run boundary cannot attribute movement to one of them.
    moved = []
    for change in SCENARIO_CHANGES:
        if change.pending:
            continue
        before = tuple(change.verdict_before or ())
        now = current_scored.get(change.scenario_id)
        if before and now is not None and str(before[0]) != str(now):
            moved.append(change)
    for change in moved:
        candidates.append(_row(
            Route.SCENARIO_DEFECT, [change.scenario_id], None,
            f"declared repair {change.change_id} landed and the verdict "
            "MOVED. §46.3: *'Where the verdict moves, the change is not a "
            "repair'* — raise under §51 and leave the scenario as it stands."))

    kept = []
    for cand in candidates:
        number = already_raised(cand["scenario_ids"], rows)
        if number:
            cand["suppressed_by"] = number
            suppressed.append(cand)
        else:
            kept.append(cand)

    return {
        "candidates": kept,
        "suppressed": suppressed,
        "silent": silent,
        # **REPAIRS ONLY, NOT EVERY DECLARED CHANGE.** This read
        # `len(SCENARIO_CHANGES)` until 2026-08-18, which was indistinguishable
        # from correct while the tuple was empty — and the first entry ever
        # added was a HARNESS_CHANGE_OUTSIDE_REPAIR, which §8.2's case 2 is
        # explicitly not about. Counting it as a repair would report a repair
        # nobody performed.
        "declared_repairs": sum(1 for c in SCENARIO_CHANGES
                                if c.kind is ChangeKind.REPAIR),
        "verdict_moved": len(moved),
    }


class OwnerOverrideRefused(Exception):
    """An explicit owner was supplied that the route already derives."""


def _row(route, scenario_ids, ev, why: str, *, owner: str = None) -> dict:
    """`owner` is DERIVED from the route unless explicitly overridden.

    **THE OVERRIDE EXISTS FOR EXACTLY ONE CASE, RULED 2026-08-18 (R-COV-13
    ruling 3).** When the Milestone 8 ten moved to `Route.BLOCKED`, they
    inherited BLOCKED's owner — Engineering — and that is wrong: **Engineering
    cannot unblock them.** Every other BLOCKED decline waits on something
    engineering can build (an order path, a producer, a constructor wiring).
    These ten wait on a decision to trade a second instrument, which is a
    governance call. Deriving the owner would have silently transferred ten
    scenarios to a team with no means to act on them.

    **The override is DECLARED, never silent, and a redundant one raises.**
    Same shape as `apex_harness._apply_overrides`: an override that changes
    nothing is not a no-op, it is a claim that the derivation is wrong where
    it is in fact right, and it would go stale invisibly if `OWNER_BY_ROUTE`
    ever changed to agree with it.
    """
    derived = OWNER_BY_ROUTE[route]
    if owner is not None and owner == derived:
        raise OwnerOverrideRefused(
            f"owner {owner!r} is what {route.value} already derives — a "
            "redundant override records a disagreement that does not exist")
    bits = [why]
    if ev is not None:
        if ev.record_field:
            bits.append(f"Oracle reads `{ev.record_field}`.")
        if ev.oracle_branch:
            bits.append(f"Branch: `{ev.oracle_branch}`.")
        if ev.absent_symbol:
            bits.append(f"Absent symbol: `{ev.absent_symbol}`.")
        # **Added 2026-08-20.** A BLOCKED row that does not state its own
        # unblocking condition is a row nobody can act on or retire. No row
        # emitted before this date carried an `unblocked_by` — checked, not
        # assumed — so no existing `evidence_key` changes.
        if ev.unblocked_by:
            bits.append(f"Unblocked by: {ev.unblocked_by}")
        if ev.sections_searched:
            bits.append("Sections searched: " + "; ".join(
                f"§{s} ({f})" for s, f in ev.sections_searched) + ".")
    body = " ".join(bits)
    return {
        "key": evidence_key(route.value, scenario_ids, body),
        "route": route.value,
        "scenario_ids": scenario_ids,
        "owner": derived if owner is None else owner,
        # **THE OBJECT, not a copy of its text.** `body` concatenates strings
        # and destroys identity; a caller that must prove the row consulted the
        # owning module rather than pasting its wording needs the object
        # itself. Deliberately outside `body`, so it is not hashed into `key`.
        "unblocked_by": ev.unblocked_by if ev is not None else None,
        "body": body,
        "blocks": f"Stage 1 scenario coverage; {len(scenario_ids)} of 176 unscored",
        "status": PROPOSED_STATUS,
    }


def render(row: dict) -> str:
    ids = ", ".join(row["scenario_ids"]) if len(row["scenario_ids"]) <= 6 \
        else f"{row['scenario_ids'][0]}..{row['scenario_ids'][-1]} " \
             f"({len(row['scenario_ids'])})"
    return (f"| —   | **{ids}.** {row['body']} Emitted by "
            f"`scripts/emit_register_rows.py`; key `{row['key']}`. "
            f"| {row['owner']} | {row['blocks']} | {row['status']} |")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prior", required=True, type=Path)
    ap.add_argument("--current", required=True, type=Path)
    ap.add_argument("--vault", required=True, type=Path)
    ap.add_argument("--emit", action="store_true",
                    help="also write the sidecar under artifacts/gate/")
    args = ap.parse_args(argv)

    prior, current = load_artifact(args.prior), load_artifact(args.current)
    rows = register_rows(args.vault)
    result = build_candidates(prior, current, rows)

    print(f"prior   : {args.prior.name}  (run_date {prior['run_date']})")
    print(f"current : {args.current.name}  (run_date {current['run_date']})")
    print(f"register: {len(rows)} numbered rows\n")

    if result["candidates"]:
        print("CANDIDATE ROWS — review, number, and commit by hand:\n")
        for row in result["candidates"]:
            print(render(row) + "\n")
    else:
        print("no candidate rows\n")

    for cand in result["suppressed"]:
        print(f"ALREADY RAISED — #{cand['suppressed_by']}: "
              f"{', '.join(cand['scenario_ids'])}")

    print(f"\n{len(result['candidates'])} candidates raised · "
          f"{len(result['silent'])} resolved silently · "
          f"{len(result['suppressed'])} suppressed as already raised · "
          f"case 2: {result['declared_repairs']} declared repairs, "
          f"{result['verdict_moved']} moved the verdict")
    if not result["declared_repairs"]:
        print("  (case 2 is computable but the repair record is empty — the "
              "historical repairs are not retro-blessed, so it emits nothing "
              "and says so rather than reading as clean.)")

    if args.emit:
        out = REPO_ROOT / "artifacts" / "gate" / \
            f"register_rows_{current['run_date']}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({
            "run_date": current["run_date"],
            "prior_run_date": prior["run_date"],
            "rows": result["candidates"],
            "suppressed": result["suppressed"],
            "silent": result["silent"],
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nwrote {out.relative_to(REPO_ROOT).as_posix()}")

    print("\n" + "=" * 72)
    print("This tool reports; it does not conclude. No row is numbered here "
          "and\nnothing is written to open-items.md.")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
