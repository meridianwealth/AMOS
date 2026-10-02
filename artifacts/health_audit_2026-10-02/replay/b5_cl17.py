"""CL-17: creation's flat cost constant vs the registry, per instrument. Needs CODE EXECUTION
(the registry is built in code; the creation charge is a constant in a script; no store holds either)."""
import sys, io, os, ast, csv
from datetime import date
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
R = r'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod'
sys.dont_write_bytecode = True
sys.path.insert(0, R)
from adaptive_apex.execution import cost_registry as cr
src = open(os.path.join(R, 'scripts', 'loop_background.py'), encoding='utf-8').read()
consts = {}
for node in ast.walk(ast.parse(src)):
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
            and node.targets[0].id in ('CLASS_COST', 'DEFAULT_COST'):
        consts[node.targets[0].id] = eval(compile(ast.Expression(node.value), 'x', 'eval'))
default_bps = consts['DEFAULT_COST'] * 1e4
class_bps = {k: v * 1e4 for k, v in consts['CLASS_COST'].items()}
print('creation charge, bps round trip: default', round(default_bps, 2), 'class', class_bps)
reg = cr.build_default_registry()
today = date(2026, 10, 2)
seen = {}
for s in reg.schedules:
    if s.covers(today, today):
        seen[(s.instrument_id, s.venue, s.account_class)] = s


def last_close(sym):
    p = os.path.join(R, 'data', 'cache', sym.replace('.', '_') + '_ohlcv.csv')
    if not os.path.exists(p):
        return None
    rows = list(csv.DictReader(open(p, encoding='utf-8')))
    return float(rows[-1].get('close') or 0) or None


for (ins, ven, acct), s in sorted(seen.items()):
    px = last_close(ins) if s.needs_share_price else None
    creation = class_bps['crypto'] if ven == 'kraken' else class_bps['forex'] if ins.endswith('.FOREX') else default_bps
    out = []
    for size in (1000.0, 2400.0, 10000.0):
        try:
            b = reg.resolve(instrument_id=ins, venue_id=ven, account_class=acct, side='BUY', size_usd=size,
                            as_of_timestamp=today, share_price_usd=px)
            q = reg.resolve(instrument_id=ins, venue_id=ven, account_class=acct, side='SELL_TO_CLOSE', size_usd=size,
                            as_of_timestamp=today, share_price_usd=px)
            out.append(f'{b.total_bps + q.total_bps:8.2f}')
        except Exception as e:
            out.append(f'{type(e).__name__}')
    print(f'  {ins:<13} {ven:<7} share px (unadjusted close, ohlcv cache) {px}  registry RT bps @1k/2.4k/10k: {out}  creation charges {creation:.2f}')
