"""Recompute the join and independent maintenance tables from the raw records."""
import csv
import json
from collections import Counter
from decimal import Decimal as D, ROUND_HALF_UP
from itertools import permutations
from pathlib import Path
from statistics import median
import argparse

HERE = Path(__file__).resolve().parent
RESULTS = HERE / 'results'
NAMES = ['plain', 'grouped', 'lazy']
DISPLAY = {'amazon':'Amazon', 'astro':'AstroPh', 'dblp':'DBLP', 'grqc':'GrQc'}

def ms(x, digits=3):
    return f"{x.quantize(D(1).scaleb(-digits),rounding=ROUND_HALF_UP):,.{digits}f}"

def rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def measurements(path):
    raw = rows(path)
    data = rows(RESULTS/'counts.csv')
    assert len(data)==9 and len(raw)==12*len(data)
    table = []
    for i,rec in enumerate(data):
        name = rec['graph']
        k, m = int(rec['k']), int(rec['m'])
        r = [d for d in raw if all(d[l]==rec[l] for l in ('graph','k','m'))]
        assert sorted(int(d['rep']) for d in r)==list(range(12))
        assert Counter(d['order'] for d in r)==Counter({''.join(p):2 for p in permutations('012')})
        times = [median(D(d[x+'_query_ms']) for d in r) for x in NAMES]
        tests = [int(rec[x+'_tests']) for x in NAMES]
        assert min(times)>0 and tests[0]>=max(tests[1:])
        if name=='cycle':
            assert tests==[m*(m-1)*(m-2)//2,0,m*(2*m-5)]
            assert all(int(rec[b])==0 for b in ['K','Q','B','aa_hits'])
            assert (int(rec['n']),int(rec['M']),int(rec['postings']),int(rec['local_classes']))==(4*m+1,8*m,m*m,2*m)
            label = 'Cycle'
        else:
            label = f'{DISPLAY[name]} {k}'
            expected={'amazon':(208384,630799,3678352),'astro':(158774,30545,43405),'dblp':(180276,507447,1528781)}
            assert (m,int(rec['Q']),int(rec['B']))==expected[name]
        if i==6: table.append(r'\midrule')
        cells = [label, f'{m:,}',f"{int(rec['postings']):,}", f"{int(rec['local_classes']):,}"]
        cells.extend(f'{x:,}' for x in tests)
        cells.extend(ms(x) for x in times)
        table.append(' & '.join(cells) + r' \\')
    return '\n'.join(table)+'\n'

def maintenance():
    table = []
    for name,seed,q,keys in [('grqc',7118,1,1),('amazon',7117,57,51),('dblp',7117,56,37)]:
        records = [json.loads(x) for x in (RESULTS/'maintenance'/(name+'.bank.jsonl')).read_text().splitlines()]
        picked, = [d for d in records if d.get('chosen')]
        assert picked['seed']==seed
        g = picked['gate'][0]
        assert g['Q']==q and g['K']==keys
        for trial in picked['gate']:
            assert trial['sha256']==g['sha256'] and not trial['mismatches']
        values=[]
        for n in (1,8):
            pair=[]
            for method in ('planB','seq'):
                a=[d for d in records if 'wall_ns' in d and d['route']==method and d['threads']==n]
                assert sorted(d['rep'] for d in a)==[0,1,2]
                assert all(d['bank']==picked['bank'] and d['sha256']==g['sha256'] and d['B']==g['B'] for d in a)
                if method=='seq':
                    gate, = [d['gate'] for d in records if d.get('route')=='seq' and 'gate' in d and d['gate']['threads']==n]
                    assert gate['Q']==q and gate['errors']==0 and gate['sha256']==g['sha256']
                    assert all(d['bank_sha256']==gate['bank_sha256'] for d in a)
                else:
                    assert all(d['Q']==q and d['K']==keys for d in a)
                pair.append(D(median(d['wall_ns'] for d in a))/D(1000000))
            values.extend([r'\textbf{'+ms(x,2)+'}' if x==min(pair) else ms(x,2) for x in pair])
            print(f"{name} {n} worker(s)   GS / B = {ms(pair[1]/pair[0],2)}")
        table.append(' & '.join([DISPLAY[name]+' '+str(picked['k']),f"{picked['bank']:,}"]+values)+r' \\')
    return '\n'.join(table)+'\n'

def main():
    if not __debug__: raise RuntimeError("Run Python with assertions enabled")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',type=Path,help='Place both LaTeX table bodies in a new directory')
    p.add_argument('--timings',type=Path,help='Summarize a fresh, full 12-round measurement instead')
    args=p.parse_args()
    table=measurements(args.timings or RESULTS/'paired.csv')
    print(table)
    tables={'localrows.tex':table,'gsrows.tex':maintenance()}
    if args.write:
        args.write.mkdir(parents=True,exist_ok=False)
        for file,data in tables.items(): (args.write/file).write_text(data)
    elif not args.timings:
        for file,data in tables.items():
            assert data==(HERE/'tables'/file).read_text(), file
        print('Both LaTeX table bodies match.')
if __name__=='__main__':main()
