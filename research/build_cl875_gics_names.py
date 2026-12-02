"""R-CL875-1: build the sourced GICS name lists (2023 structure + pre-2023 names).

    py -3.14 -I research/build_cl875_gics_names.py STRUCTURE_XLSX S4_SUBIND_JSON OUT_JSON

STRUCTURE_XLSX is MSCI's "GICS structure and sub-industry definitions" workbook,
sheet "Effective close of Mar 17 2023" (msci.com, linked from
msci.com/indexes/index-resources/gics; fetched 2026-12-02). S4_SUBIND_JSON is
the {code: name} map parsed from section 1.2 of MSCI's "GICS Methodology",
April 2026. Neither source file is committed (the owners' copyright); their
sha256 prefixes are written into the output.

The pre-2023 names are S1's "Summary of March 17, 2023 GICS Structure
Changes" (S&P DJI and MSCI, 31 March 2022), its renamed and discontinued rows,
transcribed below row by row from the text extracted with pypdf.

Writes OUT_JSON: every 2023 sub-industry with its sector, group and industry
(code and name), and the pre-2023 vintage derived by reversing S1's rows.
No clock read, no network.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys

#: S1, SUB-INDUSTRY LEVEL, "New Name" rows: (code, old name, new name).
S1_SUB_RENAMED = (
    ("15103010", "Metal & Glass Containers", "Metal, Glass & Plastic Containers"),
    ("15103020", "Paper Packaging", "Paper & Plastic Packaging Products & Materials"),
    ("20106010", "Construction Machinery & Heavy Trucks", "Construction Machinery & Heavy Transportation Equipment"),
    ("20106020", "Industrial Machinery", "Industrial Machinery & Supplies & Components"),
    ("20302010", "Airlines", "Passenger Airlines"),
    ("20303010", "Marine", "Marine Transportation"),
    ("20304010", "Railroads", "Rail Transportation"),
    ("25101010", "Auto Parts & Equipment", "Automotive Parts & Equipment"),
    ("25504040", "Specialty Stores", "Other Specialty Retail"),
    ("30101040", "Hypermarkets & Super Centers", "Consumer Staples Merchandise Retail"),
    ("30201030", "Soft Drinks", "Soft Drinks & Non-alcoholic Beverages"),
    ("30202010", "Agricultural Products", "Agricultural Products & Services"),
    ("30302010", "Personal Products", "Personal Care Products"),
    ("40201020", "Other Diversified Financial Services", "Diversified Financial Services"),
    ("45301010", "Semiconductor Equipment", "Semiconductor Materials & Equipment"),
    ("60108010", "Specialized REITs", "Other Specialized REITs"),
)
#: S1, SUB-INDUSTRY LEVEL, "Discontinued" rows: (old code, name, old industry name).
S1_SUB_DISCONTINUED = (
    ("20304020", "Trucking", "Road & Rail"),
    ("25502020", "Internet & Direct Marketing Retail", "Internet & Direct Marketing Retail"),
    ("25503010", "Department Stores", "Multiline Retail"),
    ("25503020", "General Merchandise Stores", "Multiline Retail"),
    ("40102010", "Thrifts & Mortgage Finance", "Thrifts & Mortgage Finance"),
    ("45102020", "Data Processing & Outsourced Services", "IT Services"),
    ("60101060", "Residential REITs", "Equity Real Estate Investment Trusts (REITs)"),
)
#: S1, SUB-INDUSTRY LEVEL, "New" rows (absent before 2023).
S1_SUB_NEW = ("20304030", "20304040", "25503030", "40201050", "40201060",
              "60106010", "60106020", "60108020", "60108030", "60108040",
              "60108050")
#: S1, INDUSTRY LEVEL, "New Name" rows: (code, old name, new name).
S1_IND_RENAMED = (
    ("203020", "Airlines", "Passenger Airlines"),
    ("203030", "Marine", "Marine Transportation"),
    ("203040", "Road & Rail", "Ground Transportation"),
    ("251010", "Auto Components", "Automobile Components"),
    ("255030", "Multiline Retail", "Broadline Retail"),
    ("301010", "Food & Staples Retailing", "Consumer Staples Distribution & Retail"),
    ("303020", "Personal Products", "Personal Care Products"),
    ("402010", "Diversified Financial Services", "Financial Services"),
    ("601010", "Equity Real Estate Investment Trusts (REITs)", "Diversified REITs"),
)


def sha16(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:16]


def read_structure(xlsx):
    import openpyxl
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    ws = wb["Effective close of Mar 17 2023"]
    cur = {"sector": None, "group": None, "industry": None}
    out = {}
    for row in ws.iter_rows(values_only=True):
        cells = [c for c in row if c is not None and str(c).strip() not in ("", "\xa0")]
        i = 0
        while i + 1 < len(cells):
            code, name = cells[i], cells[i + 1]
            if isinstance(code, (int, float)) and isinstance(name, str):
                c = str(int(code))
                lvl = {2: "sector", 4: "group", 6: "industry", 8: "sub"}.get(len(c))
                if lvl is None:
                    i += 1
                    continue
                name = " ".join(name.split())
                # The sheet marks each change inline, e.g. "(New Name)",
                # "(Discontinued)", "(Sector Change, New Code & Definition
                # Update)", and footnotes with "*". A discontinued entry is
                # not part of the 2023 structure.
                if "(Discontinued)" in name:
                    if lvl != "sub":
                        cur[lvl] = (c, name)
                    i += 2
                    continue
                name = re.sub(r"\s*\((?:[^)]*(?:New|Definition|Change|Code))[^)]*\)",
                              "", name).replace("*", "").strip()
                if lvl == "sub":
                    out[c] = {"name": name, "industry": cur["industry"],
                              "group": cur["group"], "sector": cur["sector"]}
                else:
                    cur[lvl] = (c, name)
                    if lvl == "sector":
                        cur["group"] = cur["industry"] = None
                    if lvl == "group":
                        cur["industry"] = None
                i += 2
            else:
                i += 1
    return out


def main(argv=None) -> int:
    xlsx, s4json, out = (argv or sys.argv[1:])[:3]
    subs = read_structure(xlsx)
    with open(s4json, encoding="utf-8") as fh:
        s4 = json.load(fh)
    agree = {c: s4.get(c) == v["name"] for c, v in subs.items()}
    if len(subs) != 163 or set(subs) != set(s4) or not all(agree.values()):
        raise SystemExit(f"sources disagree: xlsx {len(subs)} subs, S4 {len(s4)}; "
                         f"name mismatches {[c for c, ok in agree.items() if not ok]}")
    v2023 = [{"code": c, "name": v["name"], "industry": v["industry"][1],
              "industry_code": v["industry"][0], "group": v["group"][1],
              "sector": v["sector"][1]} for c, v in sorted(subs.items())]
    ind_old = {c: old for c, old, _ in S1_IND_RENAMED}
    sub_old = {c: old for c, old, _ in S1_SUB_RENAMED}
    pre = []
    for r in v2023:
        if r["code"] in S1_SUB_NEW:
            continue
        ic = r["industry_code"]
        if r["code"].startswith("6010"):
            ind = "Equity Real Estate Investment Trusts (REITs)"
        else:
            ind = ind_old.get(ic, r["industry"])
        pre.append({"name": sub_old.get(r["code"], r["name"]), "industry": ind,
                    "sector": r["sector"], "code_2023": r["code"]})
    for code, name, ind in S1_SUB_DISCONTINUED:
        sector = {"2": "Industrials", "25": "Consumer Discretionary", "40": "Financials",
                  "45": "Information Technology", "60": "Real Estate"}
        pre.append({"name": name, "industry": ind,
                    "sector": sector.get(code[:2]) or sector[code[:1]],
                    "code_2023": None, "code_pre2023": code})
    doc = {
        "built_by": "research/build_cl875_gics_names.py",
        "sources": {
            "structure_xlsx": {"what": "MSCI GICS structure and sub-industry definitions, sheet 'Effective close of Mar 17 2023'", "sha256_16": sha16(xlsx)},
            "s4_methodology_2026": {"what": "MSCI GICS Methodology April 2026, section 1.2, parsed", "codes": len(s4)},
            "s1_change_doc": {"what": "S&P DJI and MSCI, Changes to the GICS structure effective March 2023 (31 March 2022), summary pages 10-12, sha256_16 5ff9c8cd300f7259"},
        },
        "v2023": v2023,
        "pre2023": pre,
        "counts": {"v2023": len(v2023), "pre2023": len(pre),
                   "pre2023_distinct_names": len({p["name"] for p in pre})},
    }
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from adaptive_apex.governance.gate_report import write_record
    where = write_record(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", out)
    print(json.dumps(doc["counts"]), where)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
