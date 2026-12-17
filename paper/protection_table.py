#!/usr/bin/env python3
"""Write the published table from the verified pre/post intervention counts."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICIES = (
    ('a', r'First-order $a$'),
    ('degree_high', 'Highest degree'),
    ('degree_low', 'Lowest degree'),
    ('screen', r'Degree-$(k{+}1)$ screen'),
    ('b', r'Excess $b$'),
    ('hidden_b', r'Hidden mass $h$'),
    ('hidden_prop', r'Propagated $c$'),
)
CASES = (('amazon', 5, 1), ('pokec', 24, 1), ('pokec', 24, 5))
def pct(row, saved, baseline):
    numerator, denominator = int(row[saved]), int(row[baseline])
    if numerator == 0:
        return '0'
    if numerator == denominator:
        return '100'
    value = Decimal(100) * Decimal(numerator) / Decimal(denominator)
    if value > Decimal('99.995'):
        return f'{value:.5f}'
    if value < Decimal('0.01'):
        return f'{value:.3g}'
    return f'{value:.2f}'

def render(path):
    with path.open(newline='') as source:
        records={(r['graph'], int(r['k']), int(r['budget_pct']), r['policy']):r
                 for r in csv.DictReader(source)}
    result=[r"""\begin{table*}[t]
\centering
\caption{For a fixed bank and budget, All and Hidden give network-wide rescues (\% of original exits) over all and single-immune vertices. Figure~\ref{fig:utility}(b) counts rescues on pins. The highest-degree pins shown already survive every pair, yielding 0 rescues. Prop.~\ref{th:interior} guarantees survival in $\mathcal C_{k+2}$, which is empty on Amazon~5.}
\label{tab:objectives}
\begin{tabular}{@{}l rr rr rr@{}}
\toprule
& \multicolumn{2}{c}{Amazon 5, 1\%} & \multicolumn{2}{c}{Pokec 24, 1\%} & \multicolumn{2}{c}{Pokec 24, 5\%}\\
\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(l){6-7}
Policy & All & Hidden & All & Hidden & All & Hidden\\
\midrule"""]
    for key,name in POLICIES:
        cells=[]
        for case in CASES:
            r=records[(*case,key)]
            cells.extend((pct(r,'saved_all_exits','original_all_exits'),
                          pct(r,'saved_hidden_exits','original_hidden_exits')))
        result.append(' & '.join([name,*cells])+r'\\')
    result.append(r"""\bottomrule
\end{tabular}
\end{table*}
""")
    return '\n'.join(result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=ROOT/'protection/results/policy_outcomes.csv')
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    data=render(args.data)
    if args.out:args.out.write_text(data)
    else:print(data,end='')
