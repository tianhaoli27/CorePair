#!/usr/bin/env python3
"""Independent arithmetic and complete Atlas receipt checks, optionally hashing original prior stdouts/deltas."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import defaultdict
from decimal import Decimal, localcontext
from pathlib import Path


def must(condition, msg):
    if not condition: raise ValueError(msg)


def read(path):
    op=gzip.open if path.suffix=='.gz' else open
    with op(path,'rt',newline='',encoding='ascii') as f: return list(csv.DictReader(f))


def cell(r): return r['graph'],int(r['k']),int(r['budget_pct']),r['policy']
def case(r): return r['graph'],int(r['k'])


def check_rounds(results):
    atlas=json.loads((results/'atlas_round_checks.json').read_text()); compressed=(results/'atlas_round_checks.csv.gz').read_bytes(); data=gzip.decompress(compressed)
    must(hashlib.sha256(data).hexdigest()==atlas['all_threshold_rows_csv_sha256'],'Atlas by-case digest')
    rows=list(csv.DictReader(io.StringIO(data.decode('ascii')))); must(len(rows)==atlas['graph_thresholds']==7225,'Atlas table cardinality')
    for name in rows[0]:
        if name not in ('graph','k'): must(sum(int(x[name]) for x in rows)==atlas[name], 'Atlas '+name)
    for r in rows:
        R={k:int(v) for k,v in r.items()}
        must(R['pin_pair_replays']==R['pairs']*R['vertices'],'Atlas pin/case coordinates')
        must(R['saved_all_on_pins']==R['all_exits'] and R['saved_hidden_on_pins']==R['hidden_exits'],'Each original exit covered by exactly one matching possible pin')
        must(R['saved_all']-R['immediate_all']==R['saved_propagated'] and R['saved_hidden']-R['immediate_hidden']==R['saved_propagated_hidden'],'First-wave attribution')
        must(R['bystander_immediate_rescues']==0,'An immediate bystander was saved')
    must((atlas['graphs'],atlas['pairs'],atlas['hidden_exits'],atlas['immediate_hidden'],atlas['bystander_immediate_rescues'])==(1253,157886,43167,15682,0),'Atlas frozen count')
    return atlas


def verify(results,prior=None):
    raw=results/'raw'; all_rows=read(results/'policy_outcomes.csv'); oracle=check_rounds(results)
    source={cell(r):r for r in read(raw/'solver_counters.csv')}; observed={cell(r):r for r in read(raw/'hidden_deltas.csv')}
    projected_sources=0
    if prior is not None:
        for group,field in ((source,'primary_stdout'),(observed,'primary_hidden_delta')):
            for r in group.values():
                path=prior/r[field]
                must(hashlib.sha256(path.read_bytes()).hexdigest()==r[field+'_sha256'], 'Raw source '+str(path))
                projected_sources+=1
    pops=defaultdict(list); sl=defaultdict(list)
    for row in read(raw/'frozen_degree_totals.csv'): pops[case(row)].append(row)
    for row in read(raw/'selected_degree_totals.csv.gz'): sl[cell(row)].append(row)
    pool=defaultdict(list); saved=defaultdict(dict)
    for r in all_rows:
        key=cell(r); g,k,t,p=key; Q={s:int(r[s]) for s in r if s not in ('graph','policy') and not s.endswith('_pct')}
        ctrl=source[g,k,0,'control']; post=source[key]; d=observed[key]
        m=int(ctrl['bank']); all_before=int(ctrl['total']); all_after=int(post['total']); all_saved=all_before-all_after
        pop=pops[g,k]; selected=sl[key]
        def initial_direct(row):
            deg=int(row['degree'])
            # Number of incident/nonincident pairs plus pairs of distinct incident edges.
            if deg==k: return deg*(m-deg)+deg*(deg-1)//2
            if deg==k+1: return deg*(deg-1)//2
            return 0
        def calc(rows, hidden):
            total=sum(int(v['hidden_loss' if hidden else 'total_loss']) for v in rows)
            direct=sum(initial_direct(v)*int(v['immune_vertices' if hidden else 'vertices']) for v in rows)
            return total,direct
        for label,hidden in (('all',False),('hidden',True)):
            base,J=calc(pop,hidden); direct_pins,I=calc(selected,hidden)
            if hidden: gone=int(d['saved_hidden_on_pins'])+int(d['saved_hidden_on_others'])
            else: gone=all_saved
            expect={'original_'+label+'_exits':base,'saved_'+label+'_exits':gone,'saved_'+label+'_on_pins':direct_pins,
                'saved_'+label+'_on_bystanders':gone-direct_pins,'original_'+label+'_immediate':J,'saved_'+label+'_immediate':I,
                'original_'+label+'_propagated':base-J,'saved_'+label+'_propagated':gone-I,
                'saved_'+label+'_propagated_on_pins':direct_pins-I,'saved_'+label+'_propagated_on_bystanders':gone-direct_pins}
            for metric,value in expect.items():must(Q[metric]==value,key.__repr__()+' '+metric)
            with localcontext() as ctx:
                ctx.prec=44
                for name,num,den in ((f'saved_{label}_pct',gone,base),(f'saved_{label}_propagated_pct',gone-I,base-J)):
                    exact=Decimal(num)*100/Decimal(den);must(exact.quantize(Decimal('0.000000000001'))==Decimal(r[name]),key.__repr__()+' '+name)
            must(Q['post_original_hidden_exits' if hidden else 'post_all_exits']==base-gone,'Matched original population after pinning')
        must(int(ctrl['base'])+int(ctrl['extra'])==all_before and int(post['base'])+int(post['extra'])==all_after,'Base+extra identity')
        must((int(post['core_e'])-m)==(k+3)*(k+2)//2+(k+2)*Q['seats'] and int(post['core_v'])-int(ctrl['core_v'])==k+3,'Clique and pin incidence counts')
        must(int(post['bank'])==m and int(ctrl['total_pairs'])==int(post['total_pairs'])==Q['bank_pairs']==m*(m-1)//2,'Original bank')
        pair=(Q['saved_all_exits'],Q['saved_hidden_exits']);pool[g,k,t].append((p,pair,Q['undominated_among_seven_on_all_and_hidden']));saved[g,k,p][t]=pair
    for key,scope in pool.items():
        for p,(x,y),flag in scope:
            dominated=any(x1>=x and y1>=y and (x1,y1)!=(x,y) for other,(x1,y1),_ in scope)
            must(flag==int(not dominated),'Pareto flag '+repr(key))
    for group in saved.values():must(group[1][0]<=group[5][0] and group[1][1]<=group[5][1],'Nested budget monotonicity')
    must(len(all_rows)==98 and len(pool)==14 and len(saved)==49 and len(source)==105 and len(pops)==7,'Evidence grid')
    print(f'PASS 98 all/hidden/round objective rows, 49 nested interventions, 14 Pareto cells, {oracle["pin_pair_replays"]:,} Atlas pin-pair replays, '
          f'{oracle["explicit_scaffold_replays"]:,} literal support-clique replays; {projected_sources} original source file SHA-256 checks.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--results',type=Path,default=Path(__file__).parent/'results');p.add_argument('--prior-artifact',type=Path)
    a=p.parse_args();verify(a.results,a.prior_artifact)
