"""Typeset cold/resident mixed totals and measured sustained cold crossings."""
import argparse,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def render():
    with (ROOT/'mixed/results/session_summary.csv').open() as f: rows=list(csv.DictReader(f))
    names=['Amazon 5','AstroPh 10','DBLP 10','YouTube 8','Wiki-Talk 10','Pokec 8','Pokec 24']
    lines=[r"""\begin{table}[t]
\centering\small
\caption{Mixed session in seconds. Cold columns include process exit, plus graph/core setup (A, B) or build, write and fresh reader open (C). Resident C starts after opening. The last column gives the first sustained cold prefix win over A and B. Medians of three rotated orders.}
\label{tab:reweight}
\setlength{\tabcolsep}{2.3pt}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrrr@{}}
\toprule
 & \multicolumn{3}{c}{Cold session (s)} & Resident & Mixed $q^*$\\
\cmidrule(lr){2-4}
Core & A & B & C & C (s) & vs.\ A / B\\
\midrule"""]
    for name,r in zip(names,rows):
        vals=[float(r[f'mixed_{p}_wall_s']) for p in 'ABC']+[float(r['mixed_C_resident_s'])]
        lines.append(' & '.join([name,*[f'{v:.4f}' if v<.1 else f'{v:.3f}' for v in vals],
                      r['mixed_sustained_vs_A']+' / '+r['mixed_sustained_vs_B']])+r'\\')
    return '\n'.join(lines+[r"""\bottomrule
\end{tabular*}
\end{table}
"""])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.write_text(render())
