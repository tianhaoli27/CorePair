from common import *
for g in ('otc','epinions'):
 n,m,p=info(g);ws=sorted((Path('work/policies')/(g+'-sessions')).glob('w*.w'));assert len(ws)==16
 pref='work/spool/independent-session-'+g+'-'
 r=run(['work/bin/session_oracle',p,n,'nested',pref,*ws],'results/independent-session-runs.jsonl',2,graph=g)
 ref=[json.loads(l) for l in Path('results/session-checks.jsonl').read_text().splitlines()]
 for i,w in enumerate(ws):
  h=sha(pref+str(i)+'.csv');matches=[a for a in ref if a['graph']==g and a['i']==i+1]
  assert len(matches)==3 and all(x['ledger_sha256']==h for x in matches)
  log('results/independent-session-checks.jsonl',dict(graph=g,request=i+1,sha256=h,matched_modes=3))
 print(g,flush=True)
