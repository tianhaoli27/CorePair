#!/usr/bin/env python3
"""Vector structural spectrum from the exact verified CSV, at final page width."""
import argparse
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter

STYLES={
    'amazon': ('Amazon', '#00659b','o','-'),
    'dblp': ('DBLP', '#88548c','s','--'),
    'pokec': ('Pokec', '#14745c','^','-.'),
    'livejournal': ('LiveJournal', '#b75a13','D',':'),
    'orkut': ('Orkut', '#263747','v','-'),
}
PANELS=[
    ('deep_fraction','(a) Deep-core edges (%)','pct'),
    ('active_fraction','(b) Active edges (%)','smallpct'),
    ('csr_fraction','(c) Core CSR probed (%)','smallpct'),
    ('profile_query_s','(d) Profile + query (ms)','ms'),
    ('peak_rss_bytes','(e) Peak RSS (GiB)','rss'),
    ('propagated_fraction','(f) Hidden losses propagated (%)','pct'),
]

def number(x,pos):
    return f'{x:g}'

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('table',type=Path);ap.add_argument('destination',type=Path)
    a=ap.parse_args()
    with a.table.open() as f:rows=list(csv.DictReader(f))
    assert len(rows)==25
    matplotlib.rcParams.update({'font.family':'DejaVu Sans','font.size':6.8,'axes.labelsize':6.8,
         'axes.titlesize':7.1,'pdf.fonttype':42,'ps.fonttype':42,'axes.linewidth':0.5,
         'xtick.major.size':2.2,'ytick.major.size':2.2,'xtick.major.width':0.5,'ytick.major.width':0.5,
         'lines.linewidth':1.05,'text.color':'#18222c','axes.labelcolor':'#18222c',
         'xtick.color':'#34414a','ytick.color':'#34414a'})
    fig,axs=plt.subplots(2,3,figsize=(7.05,3.13))
    fig.subplots_adjust(left=.065,right=.986,top=.795,bottom=.115,wspace=.31,hspace=.46)
    handles=[]
    for i,(ax,(metric,title,kind)) in enumerate(zip(axs.flat,PANELS)):
        ax.set_title(title,loc='left',fontweight='semibold',pad=4)
        ax.set_xlim(-.006,1.036)
        ax.spines[['right','top']].set_visible(False)
        ax.spines[['left','bottom']].set_color('#74818a')
        ax.grid(axis='y',color='#d7dce0',linewidth=.45,zorder=0)
        ax.tick_params(which='both',pad=2)
        if kind=='pct':
            ax.set_ylim(-4,105);ax.set_yticks([0,50,100])
        elif kind=='smallpct':
            ax.set_yscale('symlog',linthresh=.5,linscale=.75,base=10)
            ax.set_ylim(-.06,140);ax.set_yticks([0,1,10,100]);ax.yaxis.set_major_formatter(FuncFormatter(number))
        elif kind=='ms':
            ax.set_yscale('log',base=10);ax.set_ylim(.045,8000)
            ax.set_yticks([.1,1,10,100,1000]);ax.yaxis.set_major_formatter(FuncFormatter(number))
        else:
            ax.set_yscale('log',base=10);ax.set_ylim(.02,8)
            ax.set_yticks([.03,.1,.3,1,3]);ax.yaxis.set_major_formatter(FuncFormatter(number))
        ax.xaxis.set_major_locator(FixedLocator([0,.25,.5,.75,1]))
        ax.xaxis.set_major_formatter(FuncFormatter(number))
        if i>=3: ax.set_xlabel(r'Threshold $k/k_{\max}$',labelpad=1.5)
        else: ax.tick_params(labelbottom=False)
        ax.minorticks_off()
        for name,(label,color,marker,ls) in STYLES.items():
            part=sorted([r for r in rows if r['graph']==name],key=lambda r:int(r['k']))
            xs=[int(r['k'])/int(r['maximum_k']) for r in part]
            scale=100 if 'pct' in kind else 1000 if kind=='ms' else 1/(2**30)
            ys=[float(r[metric])*scale if r[metric] else math.nan for r in part]
            line,=ax.plot(xs,ys,color=color,marker=marker,ls=ls,ms=3.15,
                 mfc='white' if name=='dblp' else color,mec=color,mew=.58,label=label,zorder=3)
            if i==0: handles.append(line)
    fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.515,.985),ncol=5,frameon=False,
               handlelength=1.7,handletextpad=.4,columnspacing=1.7,fontsize=7.1)
    a.destination.parent.mkdir(exist_ok=True,parents=True)
    fig.savefig(a.destination,format='pdf',metadata={'Title':'Real-graph threshold spectrum',
                           'Author':'','CreationDate':None,'ModDate':None})
    plt.close(fig)
if __name__=='__main__':main()
