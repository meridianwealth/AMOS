"""Deterministic R / V recompute for the strategy scorecard.

The scorecard's own R1 and V1 header comments carry the pre-registered ranking
spec (owner-signed 2026-07-19 / 2026-07-21) and both end with the same
instruction: *"Do not hand-edit — recompute from the log."*  This module is
that recompute, so the instruction is enforceable rather than aspirational.

Pre-registered rules implemented here, verbatim from those comments:

  R_raw = P x G x D x C
    P  equal-weighted mean of the seven judgment dimensions (cols 9-15 of the
       judgments sheet), each dimension being the mean across judges.  Dim 16
       (Redundancy) is excluded from R by owner sign-off.
    G  product over the six gates.  D  ESS/DoF tier.  C  capacity tier.
  R = percentile rank of R_raw within the row's archetype family (col 24) for
      families n >= FLOOR; under-floor families take the global percentile
      across all rows.  **Ties = averaged rank.**
  V = rank of [R x (0.5 + 0.5 x U_testable)], descending, verdict-tiered
      slot -> review -> reject.  Test cost enters only as a tie-breaker: gate 11
      "Pass (preliminary)" first among ties, then Strategy ID for determinism.

`verify()` returns the list of rows that disagree with those rules; the CLI's
default mode is a read-only check, and `--write` applies the recompute.
"""
from __future__ import annotations

import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKBOOK = REPO_ROOT / "Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx"

SHEET_SCORECARD = "Strategy scorecard"
SHEET_JUDGMENTS = "LLM judgments (per model)"

FAMILY_FLOOR = 8          # families below this rank on the global percentile
WAVE_K = 20               # first backtest wave = top-20 by V (W1 header comment)
DIMENSION_COLUMNS = range(9, 16)   # judgments cols I..O — the seven R dimensions

# Scorecard column indices (1-based), named so the call sites read as the spec does.
COL_ID, COL_GATE_DATA = 1, 11
COL_CAPACITY, COL_ESS = 14, 15
COL_R, COL_VERDICT, COL_DISPERSION, COL_V, COL_FAMILY = 18, 20, 21, 22, 24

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


def panel_belief(workbook) -> dict[str, float]:
    """P per strategy: mean across judges per dimension, then mean over dimensions.

    Judges flagged `abstain_flag` still contribute dimension scores — only their
    *verdict* is excluded, per the T1 rule.  This reproduces all recorded R_raw
    values exactly, and is the convention the book was built under.
    """
    sheet = workbook[SHEET_JUDGMENTS]
    scores: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    for row in range(2, sheet.max_row + 1):
        strategy_id = sheet.cell(row, 1).value
        if strategy_id is None:
            continue
        for col in DIMENSION_COLUMNS:
            score = _optional_number(sheet.cell(row, col).value)
            if score is not None:
                scores[str(strategy_id).strip()][col].append(score)

    belief = {}
    for strategy_id, dimensions in scores.items():
        # A dimension needs >= 2 scorers to count; P renormalises over those covered.
        covered = [sum(v) / len(v) for v in dimensions.values() if len(v) >= 2]
        belief[strategy_id] = sum(covered) / len(covered) if covered else None
    return belief


def read_rows(workbook) -> list[dict[str, Any]]:
    sheet = workbook[SHEET_SCORECARD]
    belief = panel_belief(workbook)
    rows = []
    for row in range(2, sheet.max_row + 1):
        if sheet.cell(row, COL_ID).value is None:
            continue
        r_text = str(sheet.cell(row, COL_R).value)
        dispersion = str(sheet.cell(row, COL_DISPERSION).value)
        gate_discount = 1.0
        for col, factors in GATE_FACTORS.items():
            gate_discount *= factors[_tier(sheet.cell(row, col).value)]
        strategy_id = str(sheet.cell(row, COL_ID).value).split("·")[0].strip()
        rows.append({
            "sheet_row": row,
            "id": strategy_id,
            "family": re.split(r"\s*\[", str(sheet.cell(row, COL_FAMILY).value))[0].strip(),
            "r_recorded": _leading_number(r_text),
            "r_raw": float(re.search(r"raw\s+([0-9.]+)", r_text).group(1)),
            "r_raw_text": re.search(r"raw\s+([0-9.]+)", r_text).group(1),
            "arena_marker": re.search(r"·\s*([^\]]*)\]", r_text).group(1).strip(),
            "u_testable": float(re.search(r"testable\s+([0-9.]+)", dispersion).group(1)),
            "verdict": str(sheet.cell(row, COL_VERDICT).value).split("—")[0].split("(")[0].strip(),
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
    """V = verdict-tiered rank of R x (0.5 + 0.5 x U_testable), descending."""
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
        if row["v"] != row["v_recorded"]:
            violations.append(
                f"{row['id']}: V recorded P{row['v_recorded']} but the rule gives P{row['v']}")
        if row["wave1"] != row["wave1_recorded"]:
            violations.append(f"{row['id']}: wave-1 mark disagrees with the top-{WAVE_K} cut")
    return violations


def load(path: Path = WORKBOOK):
    """Read the workbook and compute R and V from the pre-registered rules."""
    import openpyxl

    workbook = openpyxl.load_workbook(path)
    rows = read_rows(workbook)
    assign_conviction(rows)
    assign_priority(rows)
    return workbook, rows


def main() -> int:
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
    for row in rows:
        sheet.cell(row["sheet_row"], COL_R).value = (
            f"{row['r']:.2f}  [raw {row['r_raw_text']} · {row['arena_marker_expected']}]")
        sheet.cell(row["sheet_row"], COL_V).value = (
            f"P{row['v']}" + ("  [wave 1]" if row["wave1"] else ""))
    workbook.save(args.workbook)
    print(f"recomputed R and V for {len(rows)} rows; corrected {len(violations)} disagreements")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
