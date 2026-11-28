"""
Print a paper-live monitoring report.

Usage:
    python -m adaptive_apex.run_paper_live_report
    python -m adaptive_apex.run_paper_live_report --dir artifacts/paper
    python -m adaptive_apex.run_paper_live_report --json
"""
from __future__ import annotations

import argparse
import json

from adaptive_apex.reporting.paper_live_report import build_paper_live_report, format_report


def main():
    ap = argparse.ArgumentParser(description="Paper-live monitor report")
    ap.add_argument(
        "--dir",
        default="artifacts/paper",
        help="Directory containing decisions/entries/realized_trades JSONL files",
    )
    ap.add_argument(
        "--json",
        action="store_true",
        help="Output raw JSON instead of formatted text",
    )
    args = ap.parse_args()

    report = build_paper_live_report(artifacts_dir=args.dir)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_report(report))


if __name__ == "__main__":
    main()
