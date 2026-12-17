"""Render the standalone fresh-pass and measured Boolean-projection columns."""
import argparse, csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def render():
    with (ROOT/'mixed/results/bank_projection.csv').open() as f:
        rows={(r['case'],int(r['percent'])):r for r in csv.DictReader(f)}
    lines=[r"""\begin{table}[t]
\centering
\caption{Bank slices. B is the fresh standalone pass from normalized edges, including bank selection. C is a warm-resident projection from the supplied bitmap, including bitmap input, Boolean weight generation and ledger finalization. Three-trial medians.}
\label{tab:banks}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}r rr rr rr@{}}
\toprule
&\multicolumn{2}{c}{Amazon 5 (ms)}&\multicolumn{2}{c}{Pokec 8 (s)}&\multicolumn{2}{c}{Pokec 24 (s)}\\
\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(l){6-7}
Bank & B & C & B & C & B & C\\
\midrule"""]
    for pct in (1,5,10,25,50,100):
        line=[str(pct)+r'\%']
        for case in ('amazon5','pokec8','pokec24'):
            r=rows[case,pct];m=1000 if case=='amazon5' else 1
            line += [f"{m*float(r['fresh_B_s']):.{1 if m==1000 else 3}f}",
                     f"{m*float(r['supplied_bitmap_C_s']):.{2 if m==1000 else 3}f}"]
        lines.append(' & '.join(line)+r'\\')
    return '\n'.join(lines+[r"""\bottomrule
\end{tabular*}
\end{table}
"""])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.out:a.out.write_text(render())
    else:print(render(),end='')
