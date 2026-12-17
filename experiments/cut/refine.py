"""Build the deficit-bound propagator and use the same paired driver."""
from pathlib import Path as P
import os
os.chdir(P(__file__).resolve().parent)
s=P('engine.cpp').read_text()
def apply(old,new):
 global s
 assert s.count(old)==1,old
 s=s.replace(old,new)
apply('vector<Seed> seeds;','''vector<Seed> seeds;
    vector<int> gap(cN,1);
    // The largest coverage by any single cause bounds the number of
    // additional losses required before inspecting a clause.
    CSR failures(m);
    failures.build([&](auto add){for(int r=0;r<n;++r)for(int x:unit[r])add(x,r);});''')
apply('terms+=incidences.size();','gap[c]=max(1,h-2*hi);\n            terms+=incidences.size();')
apply('auto [x,y,row]=seeds[p];advance();','''auto [x,y,row]=seeds[p];advance();
        for(int z:{x,y})for(int r:failures.get(z))row_epoch[r]=-tick;''')
apply('''            if(r<0)return false;
            auto& u=unit[r];
            return !u.empty()&&(binary_search(u.begin(),u.end(),x)||binary_search(u.begin(),u.end(),y));''','''            return r>=0&&row_epoch[r]==-tick;''')
apply('''                        int d=0;
                        for(int i=a.start;i<a.end;i++)d+=already(s.ws[i]);
                        probes+=a.end-a.start;
                        lost[c]=d;
                    }
                    if(++lost[c]<limit[c])continue;''','''                        lost[c]=0;
                    }
                    int d=++lost[c];
                    if(d<gap[c])continue;
                    if(d==gap[c]&&gap[c]<limit[c]){
                        int base=0;
                        for(int i=a.start;i<a.end;i++)base+=already(s.ws[i]);
                        probes+=a.end-a.start;
                        lost[c]+=base;
                    }
                    if(lost[c]<limit[c])continue;''')
P('fast.cpp').write_text(s)
r=P('run.py').read_text().replace('logs/','logs/fast/').replace("'logs/'","'logs/fast/'")
r=r.replace("logs/fast/fast/","logs/fast/").replace("logs/fast/directed.jsonl","logs/directed.jsonl").replace("sha('engine.cpp')","sha('fast.cpp')")
r=r.replace("select='tmp/'+kind","select='tmp/fast-'+kind").replace("suite=[","suite=[('family','clique'+str(x),x,0) for x in (16,32,64,128)]+[")
r=r.replace("if name.startswith('star:'):",'''if kind=="family":
     total=k*(k-1)//2
     assert obj["Q"]==total and obj["B"]==total*(k+1) and obj["M"]==0 and obj["K"]==(total if j else 1)
     import array
     assert content==array.array('Q',[0]*(2*k+3)+[total]+[0]*(k+2)+[total]*k).tobytes()
    if name.startswith('star:'):''')
P('run_fast.py').write_text(r)
P('fast_test.sh').write_text(P('test.sh').read_text().replace('engine.cpp','fast.cpp'))
s=P('build.sh').read_text().replace('engine.cpp','fast.cpp').replace('truss; do','truss family; do').replace('tmp/$f','tmp/fast-$f').replace('tmp/{core,truss,views}', 'tmp/fast-{core,truss,views,family}').replace('logs/compiled.sha256','logs/fast/compiled.sha256')
P('fast_build.sh').write_text(s)
