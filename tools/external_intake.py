r"""EXTERNAL FINDINGS INTAKE — list a commissioned report's findings on receipt, dispose each, read them
against the fault register (F27 / CL-1262, PROVISIONAL R-CL1262-1).

    py -3.14 tools/external_intake.py seed --report R01-EXT-2026-11-30 --title "..." --received 2026-11-30 \
        --carried-by amos-assistant --source "<where the report is>" --findings findings.tsv
    py -3.14 tools/external_intake.py dispose R01-EXT-2026-11-30:K10 "COVERED CL-1246"
    py -3.14 tools/external_intake.py status [--on YYYY-MM-DD] [--report KEY]

`findings.tsv` holds one finding per line: `<ID><TAB><text>`; every finding is seeded PENDING. A disposition is
`ROW CL-n` (normally written by the fault door when a row is logged with `"sources"`), `COVERED CL-n`,
`REJECTED: <reason>` or `DEFERRED <YYYY-MM-DD>: <reason>`. `dispose` refuses a disposition the reader would
read WRONG. `status` prints one line per finding and a tally; it changes nothing.

Who seeds a list (provisional, until Hussain rules R-CL1262-1): the session that RECEIVES the report, today
amos-assistant. The library and its basis: `adaptive_apex/governance/external_intake.py`.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import external_intake as EI   # noqa: E402
from adaptive_apex.governance import row_relations as RR     # noqa: E402


def _register(vault: Path = None) -> dict:
    from adaptive_apex.governance.vault_path import vault_root
    p = vault or (vault_root() / "05-build" / "open-items.md")
    return RR.parse_rows(Path(p).read_text(encoding="utf-8"))


def _today() -> str:
    """The date, read once at the tool's edge (the reader takes it as a parameter)."""
    import datetime as _dt
    return _dt.date.today().isoformat()


def seed(args, repo: Path = REPO) -> int:
    findings = []
    for line in Path(args.findings).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        fid, _, text = line.partition("\t")
        findings.append({"id": fid.strip(), "text": text.strip(), "disposition": "PENDING"})
    lst = {"report": args.report, "title": args.title, "received": args.received,
           "carried_by": args.carried_by, "source": args.source, "findings": findings}
    probs = EI.list_problems(lst)
    if probs:
        print("REFUSED: " + "; ".join(probs))
        return 1
    p = EI.lists_dir(repo) / f"{args.report}.json"
    if p.exists():
        print(f"REFUSED: {p} exists; a list is seeded once, then disposed entry by entry")
        return 1
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(EI.dump(lst, "\r\n").encode("utf-8"))
    print(f"SEEDED {p.relative_to(repo)}: {len(findings)} finding(s), all PENDING. Stage it by explicit path.")
    return 0


def dispose(args, repo: Path = REPO, vault: Path = None, on: str = None) -> int:
    rep, _, fid = args.qid.partition(":")
    p = EI.lists_dir(repo) / f"{rep}.json"
    if not p.exists():
        print(f"REFUSED: no list {p.name}")
        return 1
    raw = p.read_bytes().decode("utf-8")
    lst = json.loads(raw)
    hit = [f for f in lst["findings"] if f["id"] == fid]
    if not hit:
        print(f"REFUSED: {rep} holds no finding {fid}")
        return 1
    hit[0]["disposition"] = args.disposition.strip()
    st = [r for r in EI.intake_status([lst], _register(vault), on=on or _today()) if r["id"] == args.qid][0]
    if st["state"] == "WRONG":
        print(f"REFUSED: {args.qid} would read WRONG: {st['why']}")
        return 1
    p.write_bytes(EI.dump(lst, "\r\n" if "\r\n" in raw else "\n").encode("utf-8"))
    print(f"{args.qid}: {args.disposition.strip()} ({st['state']}). Stage {p.relative_to(repo)} by explicit path.")
    return 0


def status(args, repo: Path = REPO, vault: Path = None) -> int:
    lists = [l for l in EI.load_lists(repo) if not args.report or l["report"] == args.report]
    res = EI.intake_status(lists, _register(vault), on=args.on or _today())
    for r in res:
        extra = f" bare-cited by {', '.join(r['bare'][:6])}" if r["bare"] and not r["cited"] else ""
        print(f"  {r['state']:7s} {r['id']:28s} {r['disposition'][:48]:48s}"
              f"{' CITED ' + ','.join(r['citing']) if r['cited'] else ''}{' ' + r['why'] if r['why'] else ''}{extra}")
    t = Counter(r["state"] for r in res)
    print(f"{len(res)} finding(s) over {len(lists)} list(s): " + ", ".join(f"{k} {t.get(k, 0)}" for k in EI.STATES))
    return 1 if t.get("WRONG") else 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("seed")
    for f in ("--report", "--title", "--received", "--carried-by", "--source", "--findings"):
        s.add_argument(f, required=True)
    d = sub.add_parser("dispose")
    d.add_argument("qid")
    d.add_argument("disposition")
    t = sub.add_parser("status")
    t.add_argument("--on")
    t.add_argument("--report")
    a = ap.parse_args(argv)
    return {"seed": seed, "dispose": dispose, "status": status}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
