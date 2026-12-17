"""Share the same local two-loss block across explicit transfer and grouped execution."""
from pathlib import Path as P
import os
os.chdir(P(__file__).resolve().parent)
s=P('fast.cpp').read_text()
def change(a,b):
 global s
 assert s.count(a)==1
 s=s.replace(a,b)
change('vector<Seed> seeds;', '''vector<Seed> seeds;
    map<pair<int,int>,vector<int>> blocks;
    vector<int> flagged(m,-1),used(cN,-1);
    Num represented=0;''')
change('if(hi*2>=h&&touched.size()>1){','''bool whole=false;
            if(mode==2&&h==2&&touched.size()>1){
                vector<int> bucket;
                for(int x:touched)if(counts[x]==1&&failures.get(x).empty()){
                    auto xs=direct.get(x);
                    if(xs.empty()||xs.size()>2)continue;
                    int j=incidences[head[x]].w;
                    if(s.ws[j].input!=x)continue;
                    if(xs.size()==2){
                        int other=xs[0]==j?xs[1]:xs[0],c2=owner[other];
                        if(c2==c||used[c2]==c)continue;
                        auto v=s.ws[other];
                        if(v.a!=r&&v.b!=r&&s.cs[c2].owner!=r)continue;
                        used[c2]=c;
                    }
                    bucket.push_back(x);
                }
                if(bucket.size()>=2){
                    for(int x:bucket)flagged[x]=c;
                    int a=min(bucket[0],bucket[1]),b=max(bucket[0],bucket[1]);
                    represented+=Num(bucket.size())*(bucket.size()-1)/2;
                    seeds.push_back({a,b,r});whole=bucket.size()==touched.size();
                    auto ok=blocks.emplace(pair{a,b},move(bucket)).second;assert(ok);
                }
            }
            if(!whole&&hi*2>=h&&touched.size()>1){''')
change('if(counts[y]>d||','if((flagged[y]==c&&flagged[x]==c)||counts[y]>d||')
change('Num w=Num(mass[x])*mass[y];','''auto block=blocks.find({x,y});
        Num w=Num(mass[x])*mass[y];
        if(block!=blocks.end()){
            Num m=block->second.size();w=m*(m-1)/2;
        }''')
change('for(int e:members[x])for(int f:members[y])record(min(e,f),max(e,f),r);','''if(block!=blocks.end()){
                const auto& z=block->second;
                for(size_t i=0;i<z.size();i++)for(size_t j=0;j<i;j++)record(min(z[i],z[j]),max(z[i],z[j]),r);
            }else for(int e:members[x])for(int f:members[y])record(min(e,f),max(e,f),r);''')
change('stats["label_rows"]=minimal;', 'stats["blocks"]=blocks.size();stats["block_mass"]=represented;stats["label_rows"]=minimal;')
P('blocks.cpp').write_text(s)
r=P('run_fast.py').read_text().replace('fast','blocks')
r=r.replace('if len(sys.argv)>1:',"""suite=[r for r in suite if (r[0]=='family' and r[2]>=32) or r[1] in ('astro','dblp','grqc','amazon','star:128') and r[0]=='core' and r[3]==0]
if len(sys.argv)>1:""")
r=r.replace('(total if j else 1)','(total if j==1 else 1)')
P('run_blocks.py').write_text(r)
P('blocks_test.sh').write_text(P('fast_test.sh').read_text().replace('fast','blocks'))
P('blocks_build.sh').write_text(P('fast_build.sh').read_text().replace('fast','blocks').replace('core views truss family','core family').replace('core,truss,views,family','core,family'))
