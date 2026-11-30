"""Typeset cold/resident mixed totals and measured sustained cold crossings."""
import argparse,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def render():
    with (ROOT/'mixed/results/session_summary.csv').open() as f: rows=list(csv.DictReader(f))
    names=['Amazon 5','AstroPh 10','DBLP 10','YouTube 8','Wiki-Talk 10','Pokec 8','Pokec 24']
    lines=[r"""\begin{table}[t]
\centering
\caption{Mixed session in seconds, including 1,024 interacting-pair explanations. Cold columns include process exit, plus graph/core setup (A, B) or build, write and fresh reader open (C). Resident C starts after opening. The last column gives the sustained cold crossing against A/B. $>10$ means none within the trace. Medians of three rotated orders.}
\label{tab:reweight}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrrr@{}}
\toprule
 & \multicolumn{3}{c}{Cold session (s)} & Resident & Mixed $q^*$\\
\cmidrule(lr){2-4}
Core & A & B & C & C (s) & vs.\ A / B\\
\midrule"""]
    for name,r in zip(names,rows):
        vals=[float(r[f'mixed_{p}_wall_s']) for p in 'ABC']+[float(r['mixed_C_resident_s'])]
        def crossing(value):return r'$>10$' if value=='>trace' else value
        lines.append(' & '.join([name,*[f'{v:.4f}' if v<.1 else f'{v:.3f}' for v in vals],
                      crossing(r['mixed_sustained_vs_A'])+' / '+crossing(r['mixed_sustained_vs_B'])])+r'\\')
    return '\n'.join(lines+[r"""\bottomrule
\end{tabular*}
\end{table}
"""])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.write_text(render())
