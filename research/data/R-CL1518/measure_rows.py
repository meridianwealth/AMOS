"""CL-1518 step 1 (read-only): research notes whose R-24 (c) graded leg is met only by A/B rows that
say NOT USED / SUMMARY-ONLY / UNFETCHABLE, and notes with no A/B row at all."""
import glob, json, os, re, sys
ROW = re.compile(r"^\|\s*(A|B)\s*\|.*$", re.M)
UNREAD = re.compile(r"NOT USED|SUMMARY-ONLY|UNFETCHABLE|abstract only|paywalled", re.I)
out = {"notes": 0, "with_ab": 0, "ab_all_unread": [], "ab_some_unread": 0, "no_ab": 0}
for p in sorted(glob.glob(os.path.join(sys.argv[1], "research", "R-*.md"))):
    t = open(p, encoding="utf-8", errors="replace").read()
    out["notes"] += 1
    rows = ROW.findall(t) and [m.group(0) for m in ROW.finditer(t)]
    if not rows:
        out["no_ab"] += 1; continue
    out["with_ab"] += 1
    unread = [r for r in rows if UNREAD.search(r)]
    if unread and len(unread) == len(rows):
        out["ab_all_unread"].append(os.path.basename(p))
    elif unread:
        out["ab_some_unread"] += 1
out["ab_all_unread_n"] = len(out["ab_all_unread"])
print(json.dumps(out, indent=1))
