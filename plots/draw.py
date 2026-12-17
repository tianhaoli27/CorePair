"""Draw figures at the final two-column (or one-column) size, in PDF points."""
import json, math, os
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor,Color
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont

root=Path(__file__).resolve().parent
d=json.loads((root/'values.json').read_text())
for location in (os.getenv("LIBERATION_DIR","."),"/usr/share/fonts/truetype/liberation","/usr/share/fonts/truetype/liberation2"):
    if (Path(location)/'LiberationSans-Regular.ttf').exists():break
else: raise SystemExit("Set LIBERATION_DIR to the path with LiberationSans-Regular.ttf and LiberationSans-Bold.ttf")
for f,v in [('R','Regular'),('B','Bold')]:
    fm.registerFont(TTFont(f,str(Path(location)/('LiberationSans-'+v+'.ttf'))))
blue,teal,red,gold,slate,ink,grid,white='#1D4E89','#177E89','#C1493B','#D18A2E','#5B6770','#172E43','#E2E6EA','#FFFFFF'
# Marker, dash pattern and fill also distinguish series on monochrome copies.
A=(blue,'o',[],True)
B=(red,'s',[4,2],False)
C=(teal,'t',[5,1.6,1.1,1.6],False)
D=(gold,'d',[1.2,1.7],True)
E=(slate,'v',[6,2.2],True)
R=(slate,'x',[1,1.7],False)
def page(file,h,w=506):
    global pdf,H,W
    W,H=w,h
    pdf=Canvas(str(root.parent/'figures'/(file+'.pdf')),pagesize=(w,h),initialFontName='R',invariant=1)
    pdf.setTitle(file.replace('_',' '));pdf.setAuthor("CorePair")
    pdf.setLineJoin(1)
def txt(x,y,s,z=7.75,align='l',bold=False,color=ink):
    s=str(s);fn='B' if bold else 'R'
    m=fm.stringWidth(s,fn,z)
    x-=m*dict(l=0,c=.5,r=1)[align]
    assert x>=-.05 and x+m<=W+.05 and y>0 and y+z*.3<H+.2,(x,y,s,m,W,H)
    pdf.setFillColor(HexColor(color));pdf.setFont(fn,z);pdf.drawString(x,H-y,s)
    return x+m
def sc(x,y,s,align='l',z=8):
    parts=[(t.upper(),z if not t.islower() else z*.83) for t in s]
    n=sum(fm.stringWidth(t,'R',fs) for t,fs in parts)
    x-=n*dict(l=0,c=.5,r=1)[align]
    for t,fs in parts:x=txt(x,y,t,fs)
    return x
def path(p,col,lw=.98,dash=(),fill=None,alpha=1):
    pdf.saveState()
    pdf.setStrokeColor(HexColor(col));pdf.setLineWidth(lw);pdf.setDash(list(dash))
    t=pdf.beginPath();t.moveTo(p[0][0],H-p[0][1])
    for x,y in p[1:]:t.lineTo(x,H-y)
    if fill:
        t.close();pdf.setFillColor(HexColor(fill));pdf.setFillAlpha(alpha)
    pdf.drawPath(t,stroke=int(lw>0),fill=int(bool(fill)))
    pdf.restoreState()
def seg(x,y,x1,y1,col=grid,lw=.5,ds=()):path([(x,y),(x1,y1)],col,lw,ds)
def mark(x,y,sty,r=1.95):
    col,m,ds,solid=sty
    f=col if solid else white
    if m=='o':
        pdf.setFillColor(HexColor(f));pdf.setStrokeColor(HexColor(col));pdf.setLineWidth(.82)
        pdf.circle(x,H-y,r,fill=1)
    elif m=='x':
        for s in [-1,1]:seg(x-r,y-r*s,x+r,y+r*s,col,1.05)
    else:
        pts={'s':[(-.9,-.9),(.9,-.9),(.9,.9),(-.9,.9)],'t':[(0,-1.15),(1.06,.85),(-1.06,.85)],'v':[(0,1.12),(-1,-.85),(1,-.85)],'d':[(0,-1.25),(-1,0),(0,1.25),(1,0)]}[m]
        path([(x+i*r,y+j*r) for i,j in pts],col,.88,fill=f)
def key(x,y,sty,s,only=False,sm=False):
    if not only:seg(x,y-2.6,x+17,y-2.6,sty[0],1.1,sty[2])
    mark(x+(2 if only else 8.5),y-2.6,sty,2.05)
    x+=8 if only else 20
    return sc(x,y,s) if sm else txt(x,y,s,7.85)
def lin(v):return v
def lg(v):return math.log10(v)
def sy(v):return (v*.75/.9 if v<=.5 else .5*(.75/.9+lg(v/.5)))
class Ax:
    def __init__(self,x,y,w,h,xlim,ylim,xt,yt,xlabel='',xs=lin,ys=lin,unit=''):
        self.x=x;self.y=y;self.w=w;self.h=h
        def scale(v,fun,rng):return (fun(v)-fun(rng[0]))/(fun(rng[1])-fun(rng[0]))
        self.X=lambda v:x+w*scale(v,xs,xlim)
        self.Y=lambda v:y+h*(1-scale(v,ys,ylim))
        for t in yt:
            v,l=t if isinstance(t,tuple) else (t,f'{t:g}')
            py=self.Y(v)
            seg(x,py,x+w,py)
            txt(x-4,py+2.6,l,7.6,'r')
        for t in xt:
            v,l=t if isinstance(t,tuple) else (t,f'{t:g}')
            px=self.X(v)
            seg(px,y+h,px,y+h+2.4,slate,.65)
            txt(px,y+h+10.6,l,7.6,'c')
        seg(x,y,x,y+h,slate,.75);seg(x,y+h,x+w,y+h,slate,.75)
        if xlabel:txt(x+w/2,y+h+22,xlabel,8.5,'c')
    def draw(self,data,sty,step=1,r=1.8):
        x,y=self.X,self.Y
        if len(data[0])==4:
            path([(x(a),y(l)) for a,b,l,u in data]+[(x(a),y(u)) for a,b,l,u in data[::-1]],sty[0],0,fill=sty[0],alpha=.13)
        part=[];pts=[]
        for v,z,*rest in data:
            if z is None:
                if part:pts.append(part)
                part=[]
            else:part.append((x(v),y(z)))
        if part:pts.append(part)
        for ss in pts:
            assert all(self.x-.01<=i<=self.x+self.w+.01 and self.y-.01<=j<=self.y+self.h+.01 for i,j in ss),(ss,sty,self.y,self.h)
            path(ss,sty[0],1.05,sty[2])
            for j,(i,z) in enumerate(ss):
                if j%step==0 or j==len(ss)-1:mark(i,z,sty,r)
def head(x,y,s):txt(x,y,s,8.9,bold=True)
def stress():
    page('03_layout',231)
    for x,sty,s in [(44,B,'Explicit'),(147,C,'Pruned explicit'),(265,A,'Implicit CSR'),(370,R,'Reconstruction only')]:key(x,8,sty,s)
    for i,(p,title) in enumerate(zip(d['stress'],['(a) Process time (ms)','(b) Profile + query (ms)','(c) Peak RSS (MiB)','(d) Fixed hubs (ms)','(e) CSR visits (thousands)','(f) Dense boundary (ms)'])):
        x=23+169*(i%3);y=32+108*(i//3)
        head(x-1,y-7,title)
        if i<3:
            ax=Ax(x,y,136,65,(-3,99),(0,[106,76,69][i]),[0,20,40,60,80,96],[[0,25,50,75,100],[0,20,40,60],[0,20,40,60]][i],'Deep edges (%)')
        else:
            ax=Ax(x,y,136,65,(4.8,2600) if i!=5 else (3.5,150),[(.054,28),(.25,1100),(2,445)][i-3],[6,32,256,2048] if i!=5 else [4,8,16,32,64,128],[[.1,1,10],[1,10,100,1000],[3,10,30,100,300]][i-3],'Saturated row length' if i!=5 else 'Biclique row length  k + 1',lg,lg)
        for name,sty,sz in [('Explicit',B,2.15),('Pruned',C,1.85),('Implicit',A,1.3),('Rebuild',R,1.6)]:
            if name in p:ax.draw(p[name],sty,r=sz)
    pdf.save()
def capacity():
    page('04_capacity',115,241)
    colors=[blue,teal,gold,red]
    for k,(x,s) in enumerate(zip([1,71,147,196],['Read + CSR','Core + bank','Kernel','Finalize'])):
        pdf.setFillColor(HexColor(colors[k]));pdf.rect(x,H-8,8,6,stroke=0,fill=1)
        txt(x+11,8,s,7.7)
    left=59
    for a in (0,3,6,9,12):
        x=left+a*13.57;seg(x,14,x,90)
        txt(x,100,a,7.6,'c')
    for i,(n,j,*vs) in enumerate(d['capacity']):
        y=15+i*11.8+(i//3)*4
        if j==2:txt(48,y+6.8,'LiveJournal' if i==1 else 'Orkut',8.4,'r',True)
        txt(55,y+6.8,j,7.5,'r',color=slate)
        x=left
        for k,v in enumerate(vs):
            w=13.57*v;pdf.setFillColor(HexColor(colors[k]));pdf.rect(x,H-y-8.3,w,8.3,stroke=0,fill=1)
            if k==1:
                pdf.saveState();p=pdf.beginPath();p.rect(x,H-y-8.3,w,8.3);pdf.clipPath(p,stroke=0)
                for z in range(-9,int(w)+1,4):seg(x+z,y+8.3,x+z+8.3,y,'#8EB9BE',.44)
                pdf.restoreState()
            x+=w
    seg(left,14,left,90,slate,.75);seg(left,90,239,90,slate,.75)
    txt(148,112,'Full pass (s)',8.5,'c')
    pdf.save()
def spectrum():
    page('05_thresholds',208)
    styles=[A,B,C,D,E]
    for x,sty,s in zip([32,125,212,301,417],styles,['Amazon','DBLP','Pokec','LiveJournal','Orkut']):key(x,8,sty,s)
    for i,title in enumerate(['(a) Deep edges (%)','(b) Active edges (%)','(c) CSR entries read (%)','(d) Profile + query (ms)','(e) Peak RSS (GiB)','(f) Hidden exits propagated (%)']):
        x=24+(i%3)*169;y=32+86*(i//3)
        head(x-2,y-7,title)
        lim,yt,fn=([(-6,108),[0,50,100],lin] if i in (0,5) else [(-.12,160),[0,1,10,100],sy] if i in (1,2) else [(.046,3200),[.1,1,10,100,1000],lg] if i==3 else [(.018,8.4),[.03,.1,.3,1,3],lg])
        ax=Ax(x,y,137,64,(-.024,1.032),lim,[] if i<3 else [0,.25,.5,.75,1],yt,'' if i<3 else 'Threshold / maximum coreness',lin,fn)
        for g,sty in zip(d['spectrum'].values(),styles):
            ax.draw([[p[0]/p[1],p[i+2]] for p in g],sty,r=1.72)
    pdf.save()
def support_spectrum():
    page('spectrum',122)
    styles=[A,B,C,D,E]
    for x,sty,s in zip([32,125,212,301,417],styles,['Amazon','DBLP','Pokec','LiveJournal','Orkut']):key(x,8,sty,s)
    for i,title in enumerate(['(a) Deep edges (%)','(b) Active edges (%)','(c) CSR entries read (%)','(d) Profile + query (ms)','(e) Peak RSS (GiB)','(f) Hidden exits propagated (%)']):
        if i>=3:break
        x=24+(i%3)*169;y=32+86*(i//3)
        head(x-2,y-7,title)
        lim,yt,fn=([(-6,108),[0,50,100],lin] if i in (0,5) else [(-.12,160),[0,1,10,100],sy] if i in (1,2) else [(.046,3200),[.1,1,10,100,1000],lg] if i==3 else [(.018,8.4),[.03,.1,.3,1,3],lg])
        ax=Ax(x,y,137,64,(-.024,1.032),lim,[0,.25,.5,.75,1],yt,'Threshold / maximum coreness',lin,fn)
        for g,sty in zip(d['spectrum'].values(),styles):
            ax.draw([[p[0]/p[1],p[i+2]] for p in g],sty,r=1.72)
    pdf.save()
def weights():
    page('06_reuse',132)
    for x,sty,s in [(25,B,'A   Guarded residual'),(151,C,'B   Direct join'),(254,A,'C   Build and open'),(384,D,'C   Resident')]:key(x,8,sty,s)
    for i,(name,u) in enumerate(d['weights'].items()):
        x=20+169*i
        head(x-1,25,['(a) Amazon 5 (s)','(b) Pokec 8 (s)','(c) Pokec 24 (s)'][i])
        txt(x+138,25,'q* vs. A / B    '+str(u['q'][0])+' / '+str(u['q'][1]),7.75,'r',color=slate)
        ax=Ax(x,33,138,74,(.65,16.35),(0,1.85 if i==0 else 12),[1,4,8,12,16],[0,.5,1,1.5] if not i else [0,3,6,9,12],'Policies completed')
        for j,(k,sty) in enumerate([('A',B),('B',C),('C',A),('C-open',D)]):ax.draw(u[k],sty,2,r=1.47)
    pdf.save()
def utility():
    page('07_protection',136)
    head(53,8,'(a) Agreement with singleton exposure')
    head(275,8,'(b) Hidden exits prevented on the pins')
    key(56,21,A,'Total exposure',True);key(147,21,B,'Excess exposure',True)
    key(278,21,R,'Degree screen',True);key(357,21,B,'Excess',True);key(422,21,C,'Hidden',True)
    for l,w,lim in [(55,183,1),(278,221,100)]:
        for j in range(5):
            x=l+j*w/4;seg(x,26,x,110);txt(x,120,f'{lim*j/4:g}',7.6,'c')
        seg(l,110,l+w,110,slate,.75)
        txt(l+w/2,132,'Top-100 Jaccard overlap' if lim==1 else 'Share of all hidden exits (%)',8.5,'c')
    for i,(label,total,extra,degree,b,h) in enumerate(d['pins']):
        y=32+i*12
        txt(49,y+2.55,label,7.85,'r')
        seg(55+183*extra,y,55+183*total,y,'#B9C6D0',.92)
        mark(55+183*total,y,A,2.24);mark(55+183*extra,y,B,2.22)
        seg(278+degree*2.21,y,278+h*2.21,y,'#B9C6D0',.92)
        mark(278+2.21*degree,y,R,2.2);mark(278+2.21*b,y+1.9,B,2.03);mark(278+2.21*h,y-1.9,C,2.1)
    pdf.save()
def directed():
    page('09_directed',149)
    for x,title in zip([18,186,354],['(a) Bank crossover','(b) Two-hop rewrite','(c) Epinions session']):head(x,8,title)
    txt(sc(18,20,'Role / Implicit',z=8.5)+2,20,'wall time',8.5)
    txt(186,20,'Full process (ms)',8.5);txt(354,20,'Cumulative time (s)',8.5)
    ax=Ax(19,46,138,78,(.425,119),(.32,555),[.5,2,10,50,100],[1,10,100],'Bank (% of arcs)',lg,lg)
    seg(ax.x,ax.Y(1),ax.x+ax.w,ax.Y(1),slate,.78,[1,1.7])
    key(19,34,A,'OTC');key(84,34,B,'Epinions')
    for g,sty in zip(['otc','epinions'],[A,B]):
        ax.draw(d['cross'][g],sty)
        l,u=d['bracket'][g]
        mark(ax.X(math.sqrt(l*u)),ax.Y(1),(sty[0],'d',[],False),2.3)
    ax=Ax(187,46,138,78,(48,42500),(1.5,525),[64,512,(4096,'4,096'),(32768,'32,768')],[3,10,30,100,300],'Intermediate fan-out',lg,lg)
    for x,g,l,sty,r in zip([175,220,267],d['fan'],['Union','Width','Split'],[B,C,A],[2.05,1.85,1.35]):
        key(x,34,sty,l,sm=l=='Width');ax.draw(d['fan'][g],sty,r=r)
    ax=Ax(356,46,140,78,(.6,16.4),(.072,200),[1,4,8,12,16],[.1,1,10,100],'Requests completed',lin,lg)
    for x,g,l,sty in zip([343,390,451],d['session'],['Role','Implicit','Index'],[B,C,A]):
        key(x,34,sty,l,sm=l!='Index');ax.draw(d['session'][g],sty,2,1.6)
    pdf.save()
if __name__=='__main__':
    for make in [stress,capacity,spectrum,support_spectrum,weights,utility,directed]:make()
