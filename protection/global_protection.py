#!/usr/bin/env python3
"""Extract and verify graph-wide and hidden losses prevented by 98 public pin replays.

Verify the bundled projections without a solver. Use rebuild for an end-to-end
extraction from the frozen table ZIP and the primary pin-replay receipts.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from pathlib import Path
from zipfile import ZipFile

CASES = (('amazon',5),('astro',10),('dblp',10),('youtube',8),('wiki',10),('pokec',8),('pokec',24))
POLICIES = ('a','degree_high','degree_low','screen','b','hidden_b','hidden_prop')
BUDGETS = (1,5)
FROZEN = '086c6803c5ff04013093b82a87b6ade362c1815eee74b535c67e4db2c458686d'
DO = ('vertices','immune_vertices','total_loss','hidden_loss','extra_loss')
COUNTERS = ('k','vertices','edges','core_v','core_e','bank','total_pairs','base','extra','total','single_loss','a0_bpos_mass','answer_fingerprint')


def expect(cond, msg):
    if not cond: raise ValueError(msg)


def get(z,suffix):
    name, = (n for n in z.namelist() if n.endswith(suffix))
    return z.read(name)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def table_bytes(rows):
    buf=io.StringIO(newline=''); out=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    out.writeheader(); out.writerows(rows); return buf.getvalue().encode('ascii')


def write_csv(path,rows):
    if path.suffix=='.gz':
        with path.open('wb') as raw, gzip.GzipFile(fileobj=raw,filename='',mode='wb',mtime=0) as f: f.write(table_bytes(rows))
    else: path.write_bytes(table_bytes(rows))


def read_csv(path):
    raw=path.read_bytes()
    if path.suffix=='.gz': raw=gzip.decompress(raw)
    return list(csv.DictReader(io.StringIO(raw.decode('ascii'))))


def parse_one(path):
    rows=read_csv(path); expect(len(rows)==1,str(path)); return rows[0]


def percent(num,den):
    with localcontext() as ctx:
        ctx.prec=40
        return format(Decimal(100)*Decimal(num)/Decimal(den),'.12f')


def pin_hash(vertices):
    h=hashlib.sha256()
    for v in sorted(vertices): h.update(v.to_bytes(4,'little'))
    return h.hexdigest()


def scoped_tables(frozen,sources):
    with frozen.open('rb') as f: expect(hashlib.file_digest(f,'sha256').hexdigest()==FROZEN,'Frozen release digest mismatch')
    with ZipFile(frozen) as root, ZipFile(io.BytesIO(get(root,'/baseline/CorePair_Pokec_Tier2_Data.zip'))) as tier:
        with ZipFile(io.BytesIO(get(tier,'/baseline/CorePair_SecondOrder_Resilience_Data.zip'))) as old:
            for g,k in CASES:
                s=sources[g,k]; m=s['node_table']
                data=gzip.decompress(tier.read(m)) if g=='pokec' else old.read(m)
                expect(sha(data)==s['node_sha256'],'Ledger digest '+m)
                yield (g,k),data


def dump_buckets(base,bins):
    return [{**base,'degree':d,**dict(zip(DO,vals))} for d,vals in sorted(bins.items())]


def add(buckets,d,a,b,N):
    r=buckets.setdefault(d,[0]*len(DO)); r[0]+=1; r[1]+=int(a==0); r[2]+=N; r[3]+=b if a==0 else 0; r[4]+=b


def extract(frozen, prior, out):
    out.mkdir(parents=True,exist_ok=True)
    util=prior/'utility'/'results'; anchors=prior/'anchors'/'results'
    sources={(r['graph'],int(r['k'])):r for r in read_csv(util/'sources.csv')}
    pins=defaultdict(lambda:defaultdict(set))
    with gzip.open(util/'shortlists.csv.gz','rt',newline='') as f:
        for r in csv.DictReader(f):
            key=r['graph'],int(r['k']); v=int(r['vertex']); n=int(sources[key]['core_n'])
            for p in POLICIES:
                rank=int(r['rank_'+p]);
                for t in BUDGETS:
                    if rank<=(n*t+99)//100: pins[key][t,p].add(v)
    deg_rows=[]; selected_rows=[]; counter_rows=[]; hidden_rows=[]; case_rows=[]
    for (g,k),raw in scoped_tables(frozen,sources):
        s=sources[g,k]; sub=anchors/f'{g}_k{k}'; case=json.loads((sub/'case.json').read_text()); full={}; all_buckets={}
        for r in csv.DictReader(io.StringIO(raw.decode('ascii'))):
            v,d,a,b,N=map(int,(r[x] for x in ('vertex','d_core','a_single','b_union_correction','all_pair_losses')))
            m=int(case['eligible_edges']); C=math.comb(m,2)
            expect(N==C-math.comb(m-a,2)+b,f'Per-vertex loss identity {g},{k},{v}')
            add(all_buckets,d,a,b,N)
            full[v]=(d,a,b,N)
        tag={'graph':g,'k':k}; case_rows.append({**tag,'core_n':case['core_n'],'full_bank_m':m,'pair_bank_size':C,
              'node_csv_sha256':case['frozen_ledger_sha256'],'canonical_graph_sha256':case['graph_sha256'],
              'frozen_table_member':s['node_table'],'frozen_data_zip_sha256':FROZEN})
        deg_rows.extend(dump_buckets(tag,all_buckets))
        for t,p in ((0,'control'),*((pct,method) for pct in BUDGETS for method in POLICIES)):
            stem='control' if t==0 else f'{p}_{t}pc'; path=sub/('control.csv' if t==0 else stem+'.stdout.csv')
            row=parse_one(path); run={**tag,'budget_pct':t,'policy':p}
            primary=str(path.relative_to(prior))
            counter_rows.append({**run,'primary_stdout':primary,'primary_stdout_sha256':sha(path.read_bytes()),
                                **{key:row[key] for key in COUNTERS if key!='k'}})
            if t==0: continue
            chosen=pins[g,k][t,p]; info=json.loads((sub/(stem+'.json')).read_text()); groups={}
            expect(len(chosen)==info['seats'] and pin_hash(chosen)==info['selected_ids_sha256'], 'Policy ID checksum '+primary)
            for v in chosen:
                d,a,b,N=full[v]; add(groups,d,a,b,N)
            selected_rows.extend(dump_buckets(run,groups))
            changed=sub/(stem+'.deltas.csv.gz'); in_pins=others=count=0
            for delta in read_csv(changed):
                v,orig,post,flag=map(int,(delta[x] for x in ('vertex','original_hidden','post_exit','pinned')))
                expect(full[v][1]==0 and full[v][3]==orig and 0<=post<orig and (v in chosen)==bool(flag), 'Hidden change '+primary)
                if flag: expect(post==0,'A pin exited'); in_pins+=orig-post
                else: others+=orig-post
                count+=1
            expect((count,in_pins,others)==(info['delta_vertices'],info['saved_on_pins'],info['saved_on_others']), 'Original-hidden observer '+primary)
            hidden_rows.append({**run,'seats':len(chosen),'selected_ids_sha256':info['selected_ids_sha256'],
                'primary_hidden_delta':str(changed.relative_to(prior)),'primary_hidden_delta_sha256':sha(changed.read_bytes()),
                'hidden_delta_vertices':count,'saved_hidden_on_pins':in_pins,'saved_hidden_on_others':others,
                'post_full_table_sha256':info['post_full_table_sha256']})
    for name,rows in (('cases.csv',case_rows),('solver_counters.csv',counter_rows),('hidden_deltas.csv',hidden_rows),
                      ('frozen_degree_totals.csv',deg_rows),('selected_degree_totals.csv.gz',selected_rows)):
        write_csv(out/name,rows)


def j_all(d,k,m):
    if d==k: return math.comb(m,2)-math.comb(m-d,2)
    if d==k+1: return math.comb(d,2)
    return 0


def bucket_sums(rows,k,m):
    c=Counter()
    for r in rows:
        d=int(r['degree']); n=int(r['vertices']); immune=int(r['immune_vertices'])
        expect(k<=d<=m and 0<=immune<=n and (d!=k or immune==0),'Degree/immune constraints')
        for f in DO: c[f]+=int(r[f])
        c['total_immediate']+=n*j_all(d,k,m)
        c['hidden_immediate']+=immune*j_all(d,k,m)
    return c


def grouped(rows,policies):
    out=defaultdict(list)
    for row in rows:
        key=(row['graph'],int(row['k']))
        if policies: key+=int(row['budget_pct']),row['policy']
        out[key].append(row)
    return out


def compute(raw):
    cases=grouped(read_csv(raw/'cases.csv'),False); counters=grouped(read_csv(raw/'solver_counters.csv'),True)
    deltas=grouped(read_csv(raw/'hidden_deltas.csv'),True); all_degrees=grouped(read_csv(raw/'frozen_degree_totals.csv'),False)
    chosen_degrees=grouped(read_csv(raw/'selected_degree_totals.csv.gz'),True); outcomes=[]
    for g,k in CASES:
        case,=cases[g,k]; ctrl,=counters[g,k,0,'control']; m=int(case['full_bank_m']); n=int(case['core_n']); C=math.comb(m,2)
        initial=bucket_sums(all_degrees[g,k],k,m)
        N=initial['total_loss']; H=initial['hidden_loss']; J=initial['total_immediate']; Jh=initial['hidden_immediate']
        expect(int(ctrl['bank'])==m and int(ctrl['core_v'])==n==initial['vertices'] and int(ctrl['total_pairs'])==C, 'Bank control')
        expect(int(ctrl['total'])==N==int(ctrl['base'])+int(ctrl['extra']) and int(ctrl['a0_bpos_mass'])==H
               and int(ctrl['extra'])==initial['extra_loss'] and 0<=Jh<=min(H,J) and J<=N,'Original degree sums')
        for t in BUDGETS:
            cell=[]
            for p in POLICIES:
                post,=counters[g,k,t,p]; delta,=deltas[g,k,t,p]; selected=bucket_sums(chosen_degrees[g,k,t,p],k,m)
                seats=(n*t+99)//100; extra_edges=math.comb(k+3,2)+(k+2)*seats
                expect(int(post['bank'])==m and int(post['total_pairs'])==C and int(post['core_v'])==n+k+3
                       and int(post['core_e'])==m+extra_edges and int(post['vertices'])==int(ctrl['vertices'])+k+3
                       and int(post['edges'])==int(ctrl['edges'])+extra_edges,'Changed fixed bank or scaffold size')
                expect(selected['vertices']==int(delta['seats'])==seats,'Pin count')
                Ns=N-int(post['total']); Np=selected['total_loss']; Nb=Ns-Np
                Hp=int(delta['saved_hidden_on_pins']); Hb=int(delta['saved_hidden_on_others']); Hs=Hp+Hb
                expect(int(post['total'])==int(post['base'])+int(post['extra']) and Np<=Ns<=N and Hp==selected['hidden_loss']
                       and 0<=Hp<=Np and 0<=Hb<=Nb and Hs<=H and H-Hs<=int(post['a0_bpos_mass']),'Rescue decomposition')
                Pd=selected['total_immediate']; Ph=selected['hidden_immediate']; Nprop=Ns-Pd; Hprop=Hs-Ph
                expect(0<=Ph<=Pd<=Np and 0<=Nprop<=N-J and 0<=Hprop<=min(H-Jh,Nprop) and Nprop>=Nb and Hprop>=Hb,'Round decomposition')
                cell.append({'graph':g,'k':k,'budget_pct':t,'policy':p,'seats':seats,'bank_edges':m,'bank_pairs':C,
                    'original_all_exits':N,'post_all_exits':N-Ns,'saved_all_exits':Ns,'saved_all_pct':percent(Ns,N),
                    'saved_all_on_pins':Np,'saved_all_on_bystanders':Nb,
                    'original_hidden_exits':H,'post_original_hidden_exits':H-Hs,'saved_hidden_exits':Hs,'saved_hidden_pct':percent(Hs,H),
                    'saved_hidden_on_pins':Hp,'saved_hidden_on_bystanders':Hb,
                    'original_all_immediate':J,'saved_all_immediate':Pd,'original_all_propagated':N-J,'saved_all_propagated':Nprop,
                    'saved_all_propagated_pct':percent(Nprop,N-J),'saved_all_propagated_on_pins':Np-Pd,'saved_all_propagated_on_bystanders':Nb,
                    'original_hidden_immediate':Jh,'saved_hidden_immediate':Ph,'original_hidden_propagated':H-Jh,'saved_hidden_propagated':Hprop,
                    'saved_hidden_propagated_pct':percent(Hprop,H-Jh),'saved_hidden_propagated_on_pins':Hp-Ph,'saved_hidden_propagated_on_bystanders':Hb})
            for rec in cell:
                x,y=rec['saved_all_exits'],rec['saved_hidden_exits']
                dominated=any(z['saved_all_exits']>=x and z['saved_hidden_exits']>=y and
                             (z['saved_all_exits']>x or z['saved_hidden_exits']>y) for z in cell)
                rec['undominated_among_seven_on_all_and_hidden']=int(not dominated)
            outcomes.extend(cell)
    expect(len(outcomes)==98 and len(counters)==105,'Release coverage')
    return outcomes


def main():
    p=argparse.ArgumentParser(description=__doc__); sp=p.add_subparsers(dest='action',required=True)
    build=sp.add_parser('rebuild'); build.add_argument('--frozen',required=True,type=Path);build.add_argument('--prior-artifact',required=True,type=Path)
    for cli in (build,sp.add_parser('verify')): cli.add_argument('--output',type=Path,default=Path(__file__).parent/'results')
    args=p.parse_args(); raw=args.output/'raw'; final=args.output/'policy_outcomes.csv'
    if args.action=='rebuild': extract(args.frozen,args.prior_artifact,raw)
    outcomes=compute(raw); content=table_bytes(outcomes)
    if args.action=='rebuild': final.write_bytes(content)
    else: expect(final.read_bytes()==content,'Stored policy_outcomes.csv disagrees with source projections')
    print(f'PASS {len(outcomes)} policy–budget–core cells, {len(CASES)} fixed banks, 105 integer solver counters. Outcome SHA-256 {sha(content)}')


if __name__=='__main__': main()
