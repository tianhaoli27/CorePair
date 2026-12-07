"""Figure 7 shows measured cumulative latencies for three exact plans."""
import argparse, csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
ROOT=Path(__file__).resolve().parents[1]
def data(name):
    with (ROOT/'mixed/results'/name).open() as f:return list(csv.DictReader(f))
def render(out):
    rows=data('prefix_medians.csv')
    summary={r['case']:r for r in data('session_summary.csv')}
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7.5,'axes.spines.top':False,
                         'axes.spines.right':False,'pdf.fonttype':42,'axes.linewidth':.65})
    fig,axes=plt.subplots(1,3,figsize=(7.02,2.05))
    fig.subplots_adjust(left=.057,right=.989,bottom=.255,top=.76,wspace=.32)
    styles=[('A','Guarded residual (A)','#ac5320','-'),('B','Direct join (B)','#355678','-'),
            ('C','Index, build + open (C)','#006c64','-'),('C','Index, resident (C)','#006c64','--')]
    for ax,(case,label) in zip(axes,[('amazon5','Amazon, k = 5'),('pokec8','Pokec, k = 8'),('pokec24','Pokec, k = 24')]):
        for plan,_,color,style in styles:
            selected=[r for r in rows if r['case']==case and r['plan']==plan and r['protocol']=='curve']
            x=[int(r['step']) for r in selected]
            col='resident' if style=='--' else 'cold'
            vals=lambda key:[float(r[key]) for r in selected]
            ax.fill_between(x,vals('min_'+col+'_s'),vals('max_'+col+'_s'),color=color,alpha=.10,linewidth=0)
            ax.plot(x,vals(col+'_s'),color=color,ls=style,lw=1.4,marker='.' if style=='-' else None,ms=2.4)
        r=summary[case];ax.set_title(label,loc='left',fontsize=8.3,fontweight='bold',pad=3)
        ax.text(.035,.94,'$q^*$ vs. A / B = '+r['curve_sustained_vs_A']+' / '+r['curve_sustained_vs_B'],
                va='top',ha='left',transform=ax.transAxes,fontsize=6.7,
                bbox={'facecolor':'white','edgecolor':'none','alpha':.90,'pad':.8})
        ax.set_xlim(.8,16.2);ax.set_ylim(bottom=0);ax.set_xticks([1,4,8,12,16]);ax.tick_params(labelsize=6.8,pad=2,length=2.5)
        ax.grid(axis='y',color='#b7bdc4',lw=.45,alpha=.60);ax.set_axisbelow(True)
    fig.text(.011,.48,'Wall time (s)',va='center',rotation='vertical',fontsize=7.5)
    fig.text(.52,.064,'Policies completed',ha='center',fontsize=7.5)
    handles=[Line2D([0],[0],color=c,ls=s,lw=1.5,label=l) for _,l,c,s in styles]
    fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.52,1.02),frameon=False,ncol=4,
               handlelength=1.7,handletextpad=.45,columnspacing=1.35,fontsize=7.3)
    fig.savefig(out,metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);render(p.parse_args().out)
