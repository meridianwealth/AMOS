import zipfile, re, sys, xml.etree.ElementTree as ET
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
z=zipfile.ZipFile(sys.argv[1])
ss=[ ''.join(t.text or '' for t in si.iter('{%s}t'%NS['m'])) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS)]
rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
rmap={r.get('Id'):r.get('Target') for r in rels}
wb=ET.fromstring(z.read('xl/workbook.xml'))
want=sys.argv[2]
for s in wb.find('m:sheets',NS):
    if s.get('name')!=want: continue
    rid=s.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
    x=ET.fromstring(z.read('xl/'+rmap[rid].lstrip('/').replace('xl/','')))
    for row in x.iter('{%s}row'%NS['m']):
        cells=[]
        for c in row.findall('m:c',NS):
            v=c.find('m:v',NS); 
            if v is None: continue
            val=v.text
            if c.get('t')=='s': val=ss[int(val)]
            elif val and re.fullmatch(r'0\.\d+',val):
                f=float(val)*86400; val=f"{val}={int(f//3600):02d}:{int(f%3600//60):02d}:{int(round(f%60)):02d}"
            cells.append(f"{c.get('r')}={val!r}")
        if cells: print(' | '.join(cells)[:int(sys.argv[3]) if len(sys.argv)>3 else 4000])
