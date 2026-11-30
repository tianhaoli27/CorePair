#!/usr/bin/env python3
"""End-to-end measured batch times on two graphs, including fresh factor construction."""
import argparse
import csv
from pathlib import Path
from statistics import median
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, FormatStrFormatter

ROOT=Path(__file__).resolve().parents[1]
LAYOUTS=(('direct','Recompute','#405264','s','--'),('factor','Build + reuse','#08776b','o','-'))

def draw(source, destination):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7,'axes.titlesize':7.5,
                         'axes.labelsize':7,'xtick.labelsize':6.5,'ytick.labelsize':6.5,
                         'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(1,2,figsize=(3.30,1.72))
    fig.subplots_adjust(left=.15,right=.98,top=.71,bottom=.29,wspace=.54)
    for ax,case,title in zip(axes,('amazon5','pokec24'),('Amazon, k = 5','Pokec, k = 24')):
        with (source/f'weighted_crossover_{case}.csv').open(newline='') as f:
            records=list(csv.DictReader(f))
        ax.set_title(title,loc='left',fontweight='bold',pad=3)
        counts=sorted({int(row['policies']) for row in records})
        ax.set_xticks(counts)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=3,min_n_ticks=3))
        ax.yaxis.set_major_formatter(FormatStrFormatter('%g'))
        ax.grid(axis='y',linewidth=.4,color='#d0d6d9')
        for mode,label,color,marker,style in LAYOUTS:
            samples=[[float(r['end_to_end_wall_s']) for r in records if r['mode']==mode and int(r['policies'])==k] for k in counts]
            if any(not xs for xs in samples):
                raise ValueError('Incomplete paired batch: '+case)
            mid=[median(x) for x in samples]
            ax.plot(counts,mid,label=label,c=color,marker=marker,ms=3.3,lw=1.1,ls=style,zorder=3)
            ax.fill_between(counts,[min(x) for x in samples],[max(x) for x in samples],color=color,alpha=.10,linewidth=0)
        ax.set_ylim(bottom=0)
        for spine in ax.spines.values():spine.set_linewidth(.6)
        ax.tick_params(length=2,width=.55,pad=2)
    axes[0].set_ylabel('Batch wall time (s)')
    fig.text(.55,.046,'Weight queries per batch',ha='center',fontsize=7)
    fig.legend(*axes[0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.55,1.005),frameon=False,ncol=2,fontsize=7,handlelength=2,columnspacing=1.4)
    fig.savefig(destination,metadata={'Creator':'CorePair','CreationDate':None,'ModDate':None})
    plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=ROOT/'weights/results')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();draw(a.source,a.out)
