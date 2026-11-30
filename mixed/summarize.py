"""Summarize recorded prefix clocks without fitting or extrapolating a time."""
import csv
from pathlib import Path
from statistics import median
from run_sessions import CASES, FRACTIONS, save
ROOT = Path(__file__).resolve().parents[1]

def read(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))

def crossing(c,other,sustained):
    for i in range(len(c)):
        end=len(c) if sustained else i+1
        if all(c[j]<other[j] for j in range(i,end)):
            return i+1
    return '>trace'

def calculate(folder):
    summaries=[];prefix=[];banks=[]
    for case,_,_ in CASES:
        total={'case':case}
        for protocol,n in [('curve',16),('mixed',10)]:
            rows=read(folder/f'{case}_{protocol}.csv')
            seq={}
            for plan in 'ABC':
                times=[]
                for step in range(1,n+1):
                    trials=[r for r in rows if r['plan']==plan and int(r['step'])==step]
                    cold=[int(r['cold_prefix_ns'])/1e9 for r in trials]
                    resident=[int(r['resident_prefix_ns'])/1e9 for r in trials]
                    times.append(median(cold))
                    prefix.append(dict(case=case,protocol=protocol,step=step,plan=plan,cold_s=median(cold),
                                       min_cold_s=min(cold),max_cold_s=max(cold),resident_s=median(resident),
                                       min_resident_s=min(resident),max_resident_s=max(resident)))
                seq[plan]=times
                total[f'{protocol}_{plan}_wall_s']=median(int(r['process_ns'])/1e9 for r in trials)
                if plan=='C':
                    total[f'{protocol}_C_resident_s']=median(resident)
                    total[f'{protocol}_C_build_s']=median(int(r['build_ns'])/1e9 for r in trials)
                    total[f'{protocol}_C_open_s']=median(int(r['load_ns'])/1e9 for r in trials)
            # The final mixed point block counts as one operation for routing.
            for plan in 'AB':
                for name,keep in [('first',False),('sustained',True)]:
                    total[f'{protocol}_{name}_vs_{plan}']=crossing(seq['C'],seq[plan],keep)
        summaries.append(total)
        timed=read(folder/f'{case}_bank_timing.csv')
        fresh=read(folder/f'{case}_fresh_b.csv')
        for pct in FRACTIONS:
            rows=[r for r in timed if r['id']==f'u{pct}_71']
            c=median(int(r['operation_ns'])/1e9 for r in rows)
            matching=[r for r in fresh if int(r['percent'])==pct]
            if len(matching)!=3 or any(r['total']!=rows[0]['total'] or r['extra']!=rows[0]['excess'] for r in matching):
                raise ValueError((case,pct,'fresh B and bitmap C differ'))
            b=median(float(r['all_in_s']) for r in matching)
            banks.append(dict(case=case,percent=pct,fresh_B_s=b,supplied_bitmap_C_s=c,
                              fresh_over_resident=b/c,query_rows=3,eligible=rows[0]['eligible']))
    return summaries,prefix,banks

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,default=ROOT/'mixed/results')
    p.add_argument('--out',type=Path,default=ROOT/'mixed/results')
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    for name,rows in zip(('session_summary','prefix_medians','bank_projection'),calculate(a.raw)):
        save(a.out/(name+'.csv'),rows)
if __name__=='__main__':main()
