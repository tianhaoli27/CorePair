#!/usr/bin/env python3
"""Associate executable-open and evidence-close notifications, never substitute for process timings."""
from summarize import P,D,jsonl,json
events=jsonl(D/'file-events.jsonl')
observed={}
for event in events[1:]:
    if event['event']=='open':
        open_event=event
    if event['event']!='write-close':continue
    path=event['file']
    lineno=event['line_count']
    row=jsonl(D/path)[lineno-1]
    if 'wall_ns' not in row:continue
    engine=row.get('route',row.get('operation'))
    expected='build/'+{'planB':'planB','build':'build_factors'}.get(engine,'bench')
    assert open_event['file']==expected,(event,row)
    observed[path,lineno]=dict(file=path,line=lineno,engine=engine,wall_ns=row['wall_ns'],
        open_notice_ns=open_event['epoch_ns'],write_notice_ns=event['epoch_ns'])
for name in ['grqc.bank','amazon.bank','dblp.bank','pokec.points']:
    path=name+'.jsonl'
    for i,x in enumerate(jsonl(D/path),1):
        if 'wall_ns' in x:assert (path,i) in observed,(path,i)
assert len(observed)==51
with (D/'timing-boundaries.jsonl').open('w') as out:
    for row in observed.values():print(json.dumps(row),file=out)
print(len(observed),'timed children with separate file event observations')
