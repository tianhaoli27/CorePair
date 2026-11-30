"""Render Table 4 from the build, open, and positive active--active medians."""
import argparse
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES=[('amazon5','Amazon 5'),('astro10','AstroPh 10'),('dblp10','DBLP 10'),
       ('youtube8','YouTube 8'),('wiki10','Wiki-Talk 10'),('pokec8','Pokec 8'),('pokec24','Pokec 24')]

def render():
    folder=ROOT/'factors/results'
    with (folder/'layout_summary.csv').open() as f:
        layouts={r['case']:r for r in csv.DictReader(f)}
    with (folder/'point_summary.csv').open() as f:
        points={r['case']:r for r in csv.DictReader(f) if r['stratum']=='aa_plus'}
    lines=[r"""\begin{table}[t]
\centering
\caption{Persistent index and resident point latency for certified active--active pairs. Core/total gives factor payload and whole-index sizes. Open loads all 13 arrays in a fresh reader with a warm OS cache. Gain is sparse rollback P50 divided by decode P50.}
\label{tab:factor-point}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrrr@{}}
\toprule
Core & \shortstack{Build\\s} & \shortstack{Core/total\\MiB} & \shortstack{Open\\ms} & \shortstack{Decode $\mu$s\\P50/P99} & \shortstack{P50\\gain}\\
\midrule"""]
    for case,name in CASES:
        l,p=layouts[case],points[case]
        factor=sum(int(l[key]) for key in ['profile_bytes','extra_bytes','star_bytes'])
        lines.append(' & '.join([name,f"{float(l['build_wall_s']):.3f}",
            f"{factor/2**20:.2f}/{int(l['index_bytes'])/2**20:.2f}",
            f"{float(l['fresh_reader_load_ms']):.2f}",
            f"{int(p['decode_p50_ns'])/1000:.3f}/{int(p['decode_p99_ns'])/1000:.3f}",
            f"{float(p['speedup_p50']):.2f}"+r'$\times$'])+r'\\')
    return '\n'.join(lines+[r"""\bottomrule
\end{tabular*}
\end{table}
"""])
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.parse_args().out.write_text(render())
