"""Measured marks only. Rebuild supports.json from the ordered replay records
and the independent representation controls included in sampling/."""
from pathlib import Path
import sys, csv, json, hashlib
import draw as g
from draw import page, txt, path, mark, seg, head, Ax, A, B, C, D, E, slate, ink, blue, red, teal, grid
root=Path(__file__).resolve().parent
data=root/'supports.json'
def prepare(src):
    dig={}
    def read(name):
        p=(src/'results/processed' if name=='V' else src/'reference')/(name+'.csv')
        dig[name]=hashlib.sha256(p.read_bytes()).hexdigest()
        return list(csv.DictReader(p.open()))
    v=read('V')
    seeds={z['case']:[float(z[t]) for t in ['disc','recall']] for z in v if z['method']=='seedonly'}
    for z in read('B_scores'):
        if z['method']=='seedonly':
            assert seeds[z['case']]==[float(z[t]) for t in ('disc','recall')]
    lj=[{k:float(z[k]) for k in ('pct','cost','recall','disc','hL1','below','trials','q')} for z in v if z['case']=='livejournal8' and z['method'] in ('seedonly','control')]
    assert [r['pct'] for r in lj]==[-1,1,10,50,100]
    cells=read('D_cells')
    st=next(r for r in read('D_struct') if r['case']=='amazon5_mix')
    am=[]
    for rule in ('P','C0','G','X'):
        r=next(z for z in cells if (z['case'],z['rule'],z['rep'],z['exe'])==('amazon5_mix',rule,'C','J'))
        assert r['scheduled']==st[rule+'_scheduled'] and r['active']=='1024' and r['size']=='2048'
        am.append([int(r['scheduled']),float(r['wall']),int(r['acted'])])
    gaps=read('D_gaps')
    gap={}
    for rule in ('P','X'):
        rows=[r for r in gaps if r['rule']==rule]
        assert len({(r['case'],r['rep']) for r in rows})==len(rows)==14
        gap[rule]=[sum(int(r[key+'_within10']) for r in rows) for key in ['wall','service','joint']]
    return dict(seeds=seeds,lj=lj,am=am,gap=gap,sources=dig)
data.write_text(json.dumps(prepare(root.parent/'sampling'),indent=2)+'\n')
v=json.loads(data.read_text())
def screen():
    page('screening',119)
    head(0,8,'(a) First joint deficits')
    head(222,8,'(b) LiveJournal 8 recall')
    head(378,8,'(c) Hidden count error')
    g.key(2,21,C,'Coverage',True);g.key(57,21,B,'Top-100 recall',True)
    txt(197,21,'%',8,'r',True)
    for t in [40,60,80,100]:
        x=66+(t-40)*2.10
        seg(x,26,x,106); txt(x,116,t,7.6,'c')
    seg(66,106,192,106,slate,.75)
    for i,(k,l) in enumerate([('astro10','AstroPh 10'),('amazon5','Amazon 5'),('dblp10','DBLP 10'),('pokec8','Pokec 8'),('pokec24','Pokec 24'),('livejournal8','LiveJournal 8')]):
        cov,rec=v['seeds'][k]
        y=32+13.4*i
        txt(0,y+2.6,l,8)
        x=66+(rec*100-40)*2.10;z=66+(cov*100-40)*2.10
        seg(x,y,z,y,slate,.8,[2,1.3]);mark(x,y,B,2.45);mark(z,y,C,2.2)
        if i in (3,5):txt(x-5,y+2.5,round(100*rec),7.6,'r',True,red)
    txt(222,21,'Top-100 recall (%)',8.3)
    ax=Ax(223,29,134,64,(490,770),(0,106),[500,575,650,725],[0,25,50,75,100],'Marginal time (ms)')
    txt(378,21,'Absolute error / mass (%)',8.3)
    for i,(r,style,l) in enumerate(zip(v['lj'],[B,E,D,A,C],['Seed','1%','10%','50%','All'])):
        x,y=ax.X(r['cost']),ax.Y(r['recall']*100)
        assert 223<=x<=357 and 29<=y<=93
        mark(x,y,style,2.5)
        txt(x+[5,6,6,-6,-6][i],y+[1,1,2,2,3][i],l,7.7,'l' if i<3 else 'r',True,style[0] if i!=2 else ink)
        y=34+i*13.5
        txt(378,y+2.7,l,7.9)
        end=402+r['hL1']*300
        seg(402,y,482,y,grid,.5)
        seg(402,y,end,y,style[0],1.1,style[2])
        mark(end,y,style,2.3)
        txt(505.5,y+2.7,f"{100*r['hL1']:.1f}",7.75,'r',True)
    seg(402,27,402,96,slate,.75);mark(402,88,C,2.3)
    txt(441,115,'LiveJournal 8',8.2,'c')
    g.pdf.save()
def attribution():
    page('attribution',113)
    head(0,8,'(a) Scheduled branches');head(214,8,'(b) Process time');head(350,8,'(c) Pairs within a factor of 1.10')
    txt(0,20,'Amazon 5',8.35);txt(195,20,'Count (log scale)',8.2,'r')
    txt(214,20,'Same CSR and journal (ms)',8.2)
    g.key(350,20,B,'Raw',True);g.key(401,20,A,'Full certificate',True)
    for x0,x1 in [(72,143),(214,301)]:
        seg(x0,26,x0,97,slate,.75)
        for i in range(4):seg(x0,34+18*i,x1,34+18*i)
    for x0,dx,labs in [(72,71,['1','1,000','10⁶']),(214,87,['0','100','200'])]:
        seg(x0,97,x0+dx,97,slate,.75)
        for i,t in enumerate(labs):
            x=x0+dx*i*(3/6.5 if x0==72 else .5)
            seg(x,97,x,99.1,slate,.6);txt(x,109,t,7.65,'c')
    for i,((a,t,_),l,sty) in enumerate(zip(v['am'],['Raw','Corona','+ Silent stars','+ Active tests'],[B,E,D,A])):
        y=34+i*18
        txt(0,y+2.7,l,8.15,bold=i==3)
        for start,end in [(72,72+71*g.lg(a)/6.5),(214,214+87*t/200)]:
            seg(start,y,end,y,sty[0],1.2,sty[2]);mark(end,y,sty,2.6)
        txt(195,y+2.7,f'{a:,}',7.95,'r',i==3,blue if i==3 else ink)
        txt(332,y+2.7,f'{t:.2f}',7.95,'r',i==3,blue if i==3 else ink)
    for i,label in enumerate(['End to end','Profile + query','Joint loop']):
        y=33+26*i
        txt(350,y-1,label,7.9,bold=True)
        a,b=v['gap']['P'][i],v['gap']['X'][i]
        txt(505,y-1,f'{a}/14  →  {b}/14',7.85,'r',True)
        y+=7;seg(352,y,500,y,grid,.75)
        for j in range(15):
            x=352+148*j/14;seg(x,y-1.65,x,y+1.65,slate,.43)
        x=352+a*148/14;z=352+b*148/14
        seg(x,y,z,y,slate,1.02,[2,1.7]);mark(x,y,B,2.55);mark(z,y,A,2.35)
    seg(352,97,500,97,slate,.75)
    for j in range(0,15,2):
        x=352+148*j/14
        seg(x,97,x,99.1,slate,.6)
        txt(x,109,j,7.65,'c')
    g.pdf.save()
screen()
attribution()
