# DISCIPLINE helper: row churn between git-committed snapshots of targeting_table.json (read-only: git show only)
import json,subprocess,sys
repo=sys.argv[1]; path='data/prospecting/targeting_table.json'
log=subprocess.run(['git','-C',repo,'log','--reverse','--format=%h %ad','--date=short','--',path],capture_output=True,text=True).stdout.split('\n')
prev=None
for line in filter(None,log):
    h,d=line.split()
    out=subprocess.run(['git','-C',repo,'show',f'{h}:{path}'],capture_output=True,text=True,encoding='utf-8')
    if out.returncode: print(h,d,'(absent in this commit)'); continue
    t=json.loads(out.stdout); rows={(r['instrument'],r.get('venue')) for r in t['rows']}
    pats={r.get('patch_id') for r in t['rows']}
    msg=f"{h} {d} generated_on={t.get('generated_on')} rows={len(rows)} patches={len(pats)}"
    if prev is not None: msg+=f" entered={len(rows-prev)} left={len(prev-rows)}"
    print(msg); prev=rows
cur=json.load(open(sys.argv[2],encoding='utf-8')); rows={(r['instrument'],r.get('venue')) for r in cur['rows']}
print('live', cur['generated_on'], 'rows',len(rows), 'entered vs last git', len(rows-prev), 'left', len(prev-rows))
