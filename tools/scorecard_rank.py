"""Deterministic R / V / T / U recompute for the strategy scorecard.

The scorecard's R1, V1, T1 and U1 header comments carry the pre-registered
ranking spec (owner-signed 2026-07-19 / 2026-07-21) and every one of them ends
with the same instruction: *"Do not hand-edit — recompute from the log."* This
module is that recompute, so the instruction is enforceable rather than
aspirational.

Pre-registered rules implemented here, verbatim from those comments:

  R_raw = P x G x D x C
    P  equal-weighted mean of the seven judgment dimensions (cols 9-15 of the
       judgments sheet), each dimension being the mean across judges.  Dim 16
       (Redundancy) is excluded from R by owner sign-off.
    G  product over the six gates.  D  ESS/DoF tier.  C  capacity tier.
  R = percentile rank of R_raw within the row's archetype family (col 24) for
      families n >= FLOOR; under-floor families take the global percentile
      across all rows.  **Ties = averaged rank.**
  T = majority verdict across the five judges (count >= 3).  Overrides, in
      order: judges with abstain_flag=true are excluded from the count, and
      >=2 abstentions force review; if no verdict reaches 3, review.
  U = 0.5 x U_verdict + 0.5 x U_spread.
      U_verdict = normalised Shannon entropy over {slot, review, reject}.
      U_spread  = mean over the eight dimensions of (max - min) of per-judge
                  scores, each normalised to a percentile across all 244.
      U_testable = the same mean over the seven backtest-resolvable dims.
  V = rank of [R x (0.5 + 0.5 x U_testable)], descending, verdict-tiered
      slot -> review -> reject.  Test cost enters only as a tie-breaker: gate 11
      "Pass (preliminary)" first among ties, then Strategy ID for determinism.

ABSTAIN HANDLING DIFFERS BETWEEN T AND U, BY THE SPEC'S OWN WORDING.  T1 says
"judges with abstain_flag=true are excluded from the count".  U1 says no such
thing; it says only "entropy over {slot, review, reject}", and its guard warns
that "two abstentions must not read as unanimity" — which is precisely the
artifact excluding them would create.  So U_verdict counts every recorded
verdict, T does not.  All 14 abstaining judgments carry a verdict and score
8/8 dimensions, so nothing is missing and U1's "below 2 scorers -> n/a" guard
never fires.

`verify()` returns the list of rows that disagree with those rules; the CLI's
default mode is a read-only check, and `--write` applies the recompute.
"""
from __future__ import annotations

import argparse
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

#: **REPOINTED AT THE ARCHIVE, 2026-08-27.** This module computes R, V, T and U
#: — the panel-derived quantities of the v1.7 scorecard. The live workbook was
#: replaced the same day by the creation loop's F-series template, which
#: produces none of them: nothing in loop spec v22 yields a conviction score or
#: an EVoI rank, and the seven panel columns have no counterpart there.
#:
#: **THIS IS NOT A CHECK BEING RELAXED TO PASS (R3).** The 244 rows and the
#: 1,220-row judgment log were not deleted; they were archived intact, with
#: every id keeping its `v1.7` suffix. The assertions are unchanged and run
#: against the same data — the data moved and this constant follows it. What is
#: guarded is now stated exactly: **the ARCHIVE's integrity**, which is
#: load-bearing rather than historical, because `known_knowns_inventory`
#: (R-EST-3s) routes those 244 rows back into the loop as new spawns citing
#: their v1.7 id. A corrupted archive breaks that citation route.
#:
#: The alternative was retiring ~28 tests. That would have discarded live
#: guarantees — item #25's averaged-rank rule, #32's V inversions, #34's
#: entropy correction — to avoid changing one path.
WORKBOOK = REPO_ROOT / "ARCHIVE_Strategy_Scorecard_v1.7_LLM_panel.xlsx"

#: The archive names the sheet for what it holds rather than for its former
#: role; the judgment log kept its name.
SHEET_SCORECARD = "v1.7 scorecard — all 244 rows"
SHEET_JUDGMENTS = "LLM judgments (per model)"

FAMILY_FLOOR = 8          # families below this rank on the global percentile
WAVE_K = 20               # first backtest wave = top-20 by V (W1 header comment)
DIMENSION_COLUMNS = range(9, 16)   # judgments I..O — the seven R dimensions
SPREAD_COLUMNS = range(9, 17)      # judgments I..P — all eight judged dimensions
JUDGMENT_VERDICT_COL = 17
JUDGMENT_ABSTAIN_COL = 7

# Short dimension names for the "widest" term of U's cell format; these mirror
# the judgments sheet headers, and `edge_durability` matches U1's own example.
DIMENSION_NAMES = {
    9: "mechanism_plausibility", 10: "not_contradicted_vs_history",
    11: "bias_risk", 12: "edge_durability", 13: "factor_spanning",
    14: "regime_conditionality", 15: "negative_skew", 16: "redundancy",
}

# Scorecard column indices (1-based), named so the call sites read as the spec does.
COL_ID, COL_GATE_DATA = 1, 11
COL_CAPACITY, COL_ESS = 14, 15
COL_R, COL_VERDICT, COL_DISPERSION, COL_V, COL_FAMILY = 18, 20, 21, 22, 24
COL_COUNTERPARTY = 25          # written elsewhere; never read as an input
COL_U_SHADOW = 26              # written by this module; never read as an input

# The columns whose values actually feed a derivation. Anything outside this set
# cannot influence R, V, T or U — the exclusion tests assert against it.
INPUT_COLUMNS = frozenset({COL_ID, 8, 9, 10, COL_GATE_DATA, 12, 13,
                           COL_CAPACITY, COL_ESS, COL_FAMILY})

GATE_FACTORS: dict[int, dict[str, float]] = {
    8:  {"Pass": 1.00},                                          # mandate
    9:  {"Pass": 1.00, "Review": 0.85},                          # deterministic-rule
    10: {"Pass (conditional)": 1.00, "Review": 1.00, "FLAG": 0.75},   # Sharia
    11: {"Pass (preliminary)": 1.00, "Review": 0.85},            # data-sufficiency
    12: {"Pass": 1.00, "Review": 0.90},                          # automatability
    13: {"Pass": 1.00, "Review": 0.85},                          # loss-boundedness
}
ESS_FACTORS = {"Strong": 1.00, "Adequate": 0.95, "Borderline": 0.85,
               "Thin": 0.80, "Poor": 0.70}
CAPACITY_FACTORS = {"High (broad/diversified universe)": 1.00, "Med": 0.95,
                    "Low–Med (few instruments/pairs)": 0.88}
VERDICT_TIERS = {"slot": 0, "review": 1, "reject": 2}
VERDICTS = ("slot", "review", "reject")


def _tier(cell: Any) -> str:
    """The gate/tier token is everything left of the em-dash rationale."""
    return str(cell).split("—")[0].strip()


def _leading_number(text: str) -> float:
    return float(re.match(r"\s*([0-9]*\.?[0-9]+)", str(text)).group(1))


def _optional_number(cell: Any) -> float | None:
    """A judge may leave a dimension unscored; such a cell is simply not a score."""
    if cell is None:
        return None
    match = re.match(r"\s*([0-9]*\.?[0-9]+)", str(cell))
    return float(match.group(1)) if match else None


def band_of(u: float) -> str:
    """U1's bands: Low <0.30 · Med 0.30-0.55 · High >0.55."""
    return "Low" if u < 0.30 else ("Med" if u <= 0.55 else "High")


def read_panel(workbook) -> dict[str, list[dict[str, Any]]]:
    """One entry per strategy, holding that strategy's judgments."""
    sheet = workbook[SHEET_JUDGMENTS]
    panel: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in range(2, sheet.max_row + 1):
        strategy_id = sheet.cell(row, 1).value
        if strategy_id is None:
            continue
        panel[str(strategy_id).strip()].append({
            "judge": str(sheet.cell(row, 2).value),
            "abstain": sheet.cell(row, JUDGMENT_ABSTAIN_COL).value in (True, "TRUE", "True"),
            "verdict": str(sheet.cell(row, JUDGMENT_VERDICT_COL).value or "").strip().lower(),
            "scores": {c: _optional_number(sheet.cell(row, c).value) for c in SPREAD_COLUMNS},
        })
    return panel


def panel_belief(panel) -> dict[str, float]:
    """P per strategy: mean across judges per dimension, then mean over dimensions.

    Judges flagged `abstain_flag` still contribute dimension scores — only their
    *verdict* is excluded, per the T1 rule.  This reproduces all recorded R_raw
    values exactly, and is the convention the book was built under.
    """
    belief = {}
    for strategy_id, judgments in panel.items():
        per_dimension = defaultdict(list)
        for judgment in judgments:
            for col in DIMENSION_COLUMNS:
                if judgment["scores"][col] is not None:
                    per_dimension[col].append(judgment["scores"][col])
        # A dimension needs >= 2 scorers to count; P renormalises over those covered.
        covered = [sum(v) / len(v) for v in per_dimension.values() if len(v) >= 2]
        belief[strategy_id] = sum(covered) / len(covered) if covered else None
    return belief


def judge_percentiles(panel) -> dict[tuple[str, int], dict[float, float]]:
    """Per judge, per dimension: percentile rank of each score ACROSS ALL 244.

    U1 step 1, and the reason it exists: "raw spread otherwise measures a judge's
    personality, not disagreement about this strategy."  Averaged-rank ties and
    an (n-1) denominator, the same convention R's percentile uses.
    """
    pool: dict[tuple[str, int], list[float]] = defaultdict(list)
    for judgments in panel.values():
        for judgment in judgments:
            for col in SPREAD_COLUMNS:
                if judgment["scores"][col] is not None:
                    pool[(judgment["judge"], col)].append(judgment["scores"][col])

    table = {}
    for key, values in pool.items():
        n = len(values)
        ranks = {}
        for value in set(values):
            below = sum(1 for v in values if v < value)
            equal = sum(1 for v in values if v == value)
            ranks[value] = ((below + (equal + 1) / 2) - 1) / (n - 1) if n > 1 else 0.0
        table[key] = ranks
    return table


def aggregated_verdict(judgments) -> str:
    """T1's LOCKED RULE, overrides in the order the comment states them."""
    abstentions = sum(1 for j in judgments if j["abstain"])
    if abstentions >= 2:
        return "review"                      # a thin panel is not a mandate
    counted = Counter(j["verdict"] for j in judgments if not j["abstain"])
    for verdict, n in counted.items():
        if n >= 3:
            return verdict
    return "review"                          # maximal disagreement IS review


def verdict_entropy(judgments) -> float:
    """U_verdict: normalised Shannon entropy over {slot, review, reject}.

    Every recorded verdict counts, including those from abstaining judges — U1
    states no exclusion and explicitly guards against two abstentions reading as
    unanimity, which is what excluding them would produce.
    """
    verdicts = [j["verdict"] for j in judgments if j["verdict"] in VERDICTS]
    n = len(verdicts)
    if n == 0:
        return 0.0
    counts = Counter(verdicts)
    entropy = -sum((c / n) * math.log(c / n) for c in counts.values())
    return entropy / math.log(len(VERDICTS))


def dimension_ranges(judgments, percentiles, columns):
    """Per dimension: max - min of the percentile-normalised scores."""
    ranges = {}
    for col in columns:
        values = []
        for judgment in judgments:
            score = judgment["scores"][col]
            if score is None:
                continue
            table = percentiles.get((judgment["judge"], col), {})
            if score in table:
                values.append(table[score])
        if len(values) >= 2:          # below 2 scorers a dimension drops from the mean
            ranges[col] = max(values) - min(values)
    return ranges


def verdict_pattern(judgments) -> str:
    counts = Counter(j["verdict"] for j in judgments if j["verdict"] in VERDICTS)
    return "-".join(str(c) for _, c in counts.most_common())


def read_rows(workbook) -> list[dict[str, Any]]:
    sheet = workbook[SHEET_SCORECARD]
    panel = read_panel(workbook)
    belief = panel_belief(panel)
    percentiles = judge_percentiles(panel)

    rows = []
    for row in range(2, sheet.max_row + 1):
        if sheet.cell(row, COL_ID).value is None:
            continue
        strategy_id = str(sheet.cell(row, COL_ID).value).split("·")[0].strip()
        judgments = panel[strategy_id]

        r_text = str(sheet.cell(row, COL_R).value)
        dispersion = str(sheet.cell(row, COL_DISPERSION).value)
        gate_discount = 1.0
        for col, factors in GATE_FACTORS.items():
            gate_discount *= factors[_tier(sheet.cell(row, col).value)]

        # --- U, derived from the judgments log ---
        spread_all = dimension_ranges(judgments, percentiles, SPREAD_COLUMNS)
        spread_testable = dimension_ranges(judgments, percentiles, DIMENSION_COLUMNS)
        u_spread = sum(spread_all.values()) / len(spread_all) if spread_all else None
        u_testable = (sum(spread_testable.values()) / len(spread_testable)
                      if spread_testable else None)
        u_verdict = verdict_entropy(judgments)
        u_value = round(0.5 * u_verdict + 0.5 * u_spread, 2)
        widest_col = max(spread_all, key=spread_all.get)
        scorers = sum(1 for j in judgments
                      if any(j["scores"][c] is not None for c in SPREAD_COLUMNS))

        # The superseded measure, retained for reference only (open item #34).
        counted = [j["verdict"] for j in judgments if not j["abstain"]]
        dissent = ((len(counted) - max(Counter(counted).values())) / len(counted)
                   if counted else 0.0)

        # Band recorded on the sheet: "(Med)" in the old format, the second
        # dot-separated token in U1's documented one. Both are read.
        band_match = re.search(r"\(([A-Za-z]+)\)", dispersion)
        if not band_match:
            parts = [p.strip() for p in dispersion.split("·")]
            band_recorded = parts[1] if len(parts) > 1 else None
        else:
            band_recorded = band_match.group(1)

        rows.append({
            "sheet_row": row,
            "id": strategy_id,
            "family": re.split(r"\s*\[", str(sheet.cell(row, COL_FAMILY).value))[0].strip(),
            "r_recorded": _leading_number(r_text),
            "r_raw": float(re.search(r"raw\s+([0-9.]+)", r_text).group(1)),
            "r_raw_text": re.search(r"raw\s+([0-9.]+)", r_text).group(1),
            "arena_marker": re.search(r"·\s*([^\]]*)\]", r_text).group(1).strip(),
            "verdict": aggregated_verdict(judgments),
            "verdict_recorded": str(sheet.cell(row, COL_VERDICT).value
                                    ).split("—")[0].split("(")[0].strip().lower(),
            "verdict_cell": str(sheet.cell(row, COL_VERDICT).value),
            "verdict_pattern": verdict_pattern(judgments),
            "u_verdict": u_verdict,
            "u_verdict_dissent": dissent,
            "u_spread": u_spread,
            "u_testable": round(u_testable, 2),
            "u": u_value,
            "u_band": band_of(u_value),
            "u_recorded": _leading_number(dispersion),
            "band_recorded": band_recorded,
            "testable_recorded": float(re.search(r"testable\s+([0-9.]+)", dispersion).group(1)),
            "widest_dimension": DIMENSION_NAMES[widest_col],
            "widest_delta": spread_all[widest_col],
            "coverage": f"{scorers}/{len(judgments)}",
            "v_recorded": int(re.match(r"\s*P(\d+)", str(sheet.cell(row, COL_V).value)).group(1)),
            "wave1_recorded": "wave 1" in str(sheet.cell(row, COL_V).value),
            "plain_ohlcv": _tier(sheet.cell(row, COL_GATE_DATA).value) == "Pass (preliminary)",
            "r_raw_recomputed": round(
                belief[strategy_id]
                * gate_discount
                * ESS_FACTORS[_tier(sheet.cell(row, COL_ESS).value)]
                * CAPACITY_FACTORS[_tier(sheet.cell(row, COL_CAPACITY).value)], 3),
        })
    return rows


def assign_conviction(rows: list[dict[str, Any]]) -> None:
    """R = averaged-rank percentile of R_raw within the row's ranking arena."""
    sizes = Counter(row["family"] for row in rows)
    global_arena = [row["r_raw"] for row in rows]
    family_arenas: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        family_arenas[row["family"]].append(row["r_raw"])

    for row in rows:
        size = sizes[row["family"]]
        if size >= FAMILY_FLOOR:
            arena, marker = family_arenas[row["family"]], f"fam n={size}"
        else:
            arena, marker = global_arena, "global fallback"
        below = sum(1 for value in arena if value < row["r_raw"])
        equal = sum(1 for value in arena if value == row["r_raw"])
        averaged_rank = below + (equal + 1) / 2       # shared across the tied block
        row["r"] = round((averaged_rank - 1) / (len(arena) - 1), 2)
        row["arena_marker_expected"] = marker


def assign_priority(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """V = verdict-tiered rank of R x (0.5 + 0.5 x U_testable), descending.

    U_testable is the recomputed value, not the recorded one, so V rests on a
    figure derived from the judgments log rather than read back off the sheet.
    """
    queue = sorted(rows, key=lambda row: (
        VERDICT_TIERS[row["verdict"]],
        -(row["r"] * (0.5 + 0.5 * row["u_testable"])),
        0 if row["plain_ohlcv"] else 1,
        row["id"],
    ))
    for position, row in enumerate(queue, start=1):
        row["v"] = position
        row["wave1"] = position <= WAVE_K
    return queue


def dispersion_cell(row) -> str:
    """U1's documented CELL FORMAT, populated in full."""
    return (f"{row['u']:.2f} · {row['u_band']} · verdict {row['verdict_pattern']} · "
            f"spread {row['u_spread']:.2f} · widest: {row['widest_dimension']} "
            f"Δ{row['widest_delta']:.2f} · testable {row['u_testable']:.2f} · "
            f"coverage {row['coverage']}")


def verify(rows: list[dict[str, Any]]) -> list[str]:
    """Return one message per row that disagrees with the pre-registered rules."""
    violations = []
    for row in rows:
        if row["r_raw_recomputed"] != row["r_raw"]:
            violations.append(
                f"{row['id']}: R_raw recorded {row['r_raw']} but the judgments log "
                f"gives {row['r_raw_recomputed']}")
        if row["r"] != row["r_recorded"]:
            violations.append(
                f"{row['id']}: R recorded {row['r_recorded']:.2f} but the averaged-rank "
                f"percentile is {row['r']:.2f}")
        if row["arena_marker"] != row["arena_marker_expected"]:
            violations.append(
                f"{row['id']}: arena marker '{row['arena_marker']}' but the row ranks in "
                f"'{row['arena_marker_expected']}'")
        if row["verdict"] != row["verdict_recorded"]:
            violations.append(
                f"{row['id']}: T recorded '{row['verdict_recorded']}' but the locked rule "
                f"gives '{row['verdict']}'")
        if row["u"] != row["u_recorded"]:
            violations.append(
                f"{row['id']}: U recorded {row['u_recorded']:.2f} but the U1 rule gives "
                f"{row['u']:.2f}")
        if row["u_band"] != row["band_recorded"]:
            violations.append(
                f"{row['id']}: U band recorded '{row['band_recorded']}' but U={row['u']:.2f} "
                f"is '{row['u_band']}'")
        if row["u_testable"] != row["testable_recorded"]:
            violations.append(
                f"{row['id']}: U_testable recorded {row['testable_recorded']:.2f} but the "
                f"judgments log gives {row['u_testable']:.2f}")
        if row["v"] != row["v_recorded"]:
            violations.append(
                f"{row['id']}: V recorded P{row['v_recorded']} but the rule gives P{row['v']}")
        if row["wave1"] != row["wave1_recorded"]:
            violations.append(f"{row['id']}: wave-1 mark disagrees with the top-{WAVE_K} cut")
    return violations


SHADOW_HEADER = "U_verdict_dissent_shadow  ▸ reference only"
SHADOW_COMMENT = """U_VERDICT — DISSENT-FRACTION MEASURE.  SHADOW COLUMN, REFERENCE ONLY.

The superseded measure, kept so the correction is auditable rather than merely
asserted. Until 2026-07-30 the U column's verdict term was computed as
(n - majority) / n over the non-abstaining judges — a dissent fraction — while
U1 specifies "normalised Shannon entropy over {slot, review, reject}". The
dissent model reproduced the recorded values 244/244; the specified entropy
reproduced 46/244. See open item #34.

The two measures are not a rounding apart. Dissent cannot separate a 3-2 split
from a 3-1-1 split — both score 0.400 — where entropy gives 0.613 and 0.865. It
is blind to whether disagreement is concentrated or fragmented, which is the
distinction entropy was chosen to capture, and it caps at 0.600 where the
specified measure reaches 0.960.

NOT AN INPUT TO ANYTHING. This column does not feed U, the band, V, R or T, and
no judge reads it. `tests/test_dissent_shadow_excluded.py` proves that by
mutation rather than assertion: it writes a sentinel into all 244 rows and
requires every derived value to come out bit-for-bit identical.

Do not restore this measure by copying it back into U. The rule that governs is
U1's, and U1 says entropy."""


def _ensure_shadow_header(sheet) -> None:
    """Create the shadow column's header and comment if they are not there yet."""
    import copy

    from openpyxl.comments import Comment

    header = sheet.cell(1, COL_U_SHADOW)
    if header.value == SHADOW_HEADER:
        return
    header.value = SHADOW_HEADER
    header._style = copy.copy(sheet.cell(1, COL_DISPERSION)._style)
    header.comment = Comment(SHADOW_COMMENT, "Adaptive Apex", height=420, width=560)


def load(path: Path = WORKBOOK):
    """Read the workbook and compute R, V, T and U from the pre-registered rules."""
    import openpyxl

    workbook = openpyxl.load_workbook(path)
    rows = read_rows(workbook)
    assign_conviction(rows)
    assign_priority(rows)
    return workbook, rows


def main() -> int:
    for _s in (__import__("sys").stdout, __import__("sys").stderr):  # CL-853: UTF-8 before anything prints (stdlib-only tool)
        getattr(_s, "reconfigure", lambda **_k: None)(encoding="utf-8", errors="backslashreplace")
    from adaptive_apex.research.library_retired import refuse
    refuse("tools/scorecard_rank.py")            # CL-575
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true",
                        help="apply the recompute to the workbook (default: verify only)")
    parser.add_argument("--workbook", type=Path, default=WORKBOOK)
    args = parser.parse_args()

    workbook, rows = load(args.workbook)
    violations = verify(rows)

    if not args.write:
        print(f"{len(rows)} rows checked; {len(violations)} disagree with the "
              f"pre-registered rules")
        for message in violations[:40]:
            print("  ", message)
        return 1 if violations else 0

    sheet = workbook[SHEET_SCORECARD]
    _ensure_shadow_header(sheet)
    for row in rows:
        sheet.cell(row["sheet_row"], COL_R).value = (
            f"{row['r']:.2f}  [raw {row['r_raw_text']} · {row['arena_marker_expected']}]")
        sheet.cell(row["sheet_row"], COL_DISPERSION).value = dispersion_cell(row)
        sheet.cell(row["sheet_row"], COL_V).value = (
            f"P{row['v']}" + ("  [wave 1]" if row["wave1"] else ""))
        sheet.cell(row["sheet_row"], COL_U_SHADOW).value = (
            f"{row['u_verdict_dissent']:.2f}")
    workbook.save(args.workbook)
    print(f"recomputed R, V, T and U for {len(rows)} rows; "
          f"corrected {len(violations)} disagreements")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
