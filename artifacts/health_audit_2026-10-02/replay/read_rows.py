import sys, os, re, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
p = os.path.expanduser('~/Documents/AMOS-vault/05-build/open-items.md')
want = set(sys.argv[1:])
lines = open(p, encoding='utf-8').read().split('\n')
hdr = None
for i, l in enumerate(lines):
    if 'fault log' in l.lower() and l.startswith('#'):
        print('SECTION at line', i+1, l)
    m = re.match(r'\|\s*\**(CL-\d+)\**\s*\|', l)
    if l.startswith('|') and 'CL-' not in l[:12] and ('Where' in l and 'Evidence' in l):
        hdr = [c.strip() for c in l.strip().strip('|').split(' | ')]
        print('HEADER line', i+1, hdr)
    if m and (not want or m.group(1) in want):
        cells = [c.strip() for c in l.strip().strip('|').split(' | ')]
        print('='*100)
        print('LINE', i+1, 'ncells', len(cells), 'len', len(l))
        for j, c in enumerate(cells):
            name = hdr[j] if hdr and j < len(hdr) else str(j)
            print(f'--[{name}]--')
            print(c)
