import numpy as np
# MC of S-R5: loops of tasks with a true dependency DAG; schedulers differ (linear, naive-parallel, dependency-aware);
# the checker's two questions run on traces + the graph. Measures: tick makespan, waste flagged, races, false flags,
# and whether a mis-recorded dependency (graph error) fools the checker.
def make_loop(r,n_tasks,p_edge):
    dur=r.uniform(1,5,n_tasks); dag=np.zeros((n_tasks,n_tasks),bool)
    for i in range(n_tasks):
        for j in range(i+1,n_tasks):
            if r.random()<p_edge: dag[i,j]=True
    return dur,dag
def schedule(kind,dur,dag,r):
    n=len(dur); start=np.zeros(n); end=np.zeros(n)
    if kind=='linear':
        t=0
        for i in range(n): start[i]=t; end[i]=t+dur[i]; t=end[i]
    elif kind=='naive_parallel':   # everything at once, ignores dependencies (races)
        for i in range(n): start[i]=0; end[i]=dur[i]
    elif kind=='dependency_aware':  # start when all deps done
        for i in range(n):
            deps=np.where(dag[:,i])[0]; start[i]=max([end[d] for d in deps],default=0); end[i]=start[i]+dur[i]
    return start,end
def checker(start,end,dag_believed):
    n=len(start); flags=0; races=0
    for i in range(n):
        for j in range(n):
            if i==j: continue
            if dag_believed[i,j] and start[j]<end[i]-1e-9: races+=1            # j started before dependency i finished
            if not dag_believed[i,j] and not dag_believed[j,i] and abs(start[j]-end[i])<1e-9 and end[i]>0: flags+=1  # j waited exactly for unrelated i
    return flags,races
def run(kind,graph_error,seeds=200):
    out=dict(makespan=[],flags=[],races=[],false_flags=[],missed_races=[])
    for s in range(seeds):
        r=np.random.default_rng(s); dur,dag=make_loop(r,12,0.18)
        start,end=schedule(kind,dur,dag,r)
        believed=dag.copy()
        if graph_error>0:   # some edges missing from the recorded graph
            for i in range(12):
                for j in range(12):
                    if dag[i,j] and r.random()<graph_error: believed[i,j]=False
        f,rc=checker(start,end,believed)
        f_true,rc_true=checker(start,end,dag)
        out['makespan'].append(end.max()); out['flags'].append(f); out['races'].append(rc)
        out['false_flags'].append(max(0,f-f_true)); out['missed_races'].append(max(0,rc_true-rc))
    return {k:np.mean(v) for k,v in out.items()}
print(f"{'scheduler · graph quality':52s} {'tick time':>9s} {'waste flags':>11s} {'races':>6s} {'false flags':>11s} {'missed races':>12s}")
for kind in ['linear','naive_parallel','dependency_aware']:
    for ge in [0.0,0.3]:
        m=run(kind,ge); print(f"{kind+(' · graph missing 30% of edges' if ge else ' · graph exact'):52s} {m['makespan']:9.1f} {m['flags']:11.1f} {m['races']:6.1f} {m['false_flags']:11.1f} {m['missed_races']:12.1f}")
