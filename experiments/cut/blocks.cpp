#include "api.hpp"
namespace cut {
using namespace std;
#ifdef CERTIFY
void record(int,int,int);
#endif
struct Link {int w,prev;};
struct Seed {
    int a,b,row;
    auto operator<=>(const Seed&) const=default;
};
struct CSR {
    vector<int> off,v;
    explicit CSR(int n):off(n+1){}
    template<class F> void build(F visit) {
        visit([&](int e,int){if(e>=0)++off[e+1];});
        partial_sum(off.begin(),off.end(),off.begin());
        v.resize(off.back());auto p=off;
        visit([&](int e,int w){if(e>=0)v[p[e]++]=w;});
    }
    span<const int> get(int i)const{return span<const int>(v).subspan(off[i],off[i+1]-off[i]);}
};
static Num hashrow(Num x) {
    x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
    x=(x^(x>>27))*0x94d049bb133111ebULL;
    return x^(x>>31);
}
Answer solve(const Model& s,const vector<int>& bank,int mode,Clock& clk) {
    Answer out;const int n=s.n,m=s.m,cN=s.cs.size(),wN=s.ws.size();
    auto& stats=clk.log;
    stats["witnesses"]=wN;stats["clauses"]=cN;
    auto begin=clk.start;
    out.data.resize(size_t(n)*2);
    vector<int> owner(wN),limit(cN);
    for(int i=0;i<cN;i++){
        auto c=s.cs[i];limit[i]=c.end-c.start-c.need+1;
        assert(c.need>0&&limit[i]>0);
        fill(owner.begin()+c.start,owner.begin()+c.end,i);
    }
    CSR dependency(n),direct(m);
    dependency.build([&](auto add){for(int j=0;j<wN;++j){auto w=s.ws[j];add(w.a,j);if(w.a!=w.b)add(w.b,j);}});
    direct.build([&](auto add){for(int j=0;j<wN;++j)add(s.ws[j].input,j);});
    vector<int> row_epoch(n),clause_epoch(cN),lost(cN),w_epoch(wN);
    vector<int> q,member(m,-1),mass(m);
    vector<vector<int>> unit(n);
    vector<vector<int>> members;
#ifdef CERTIFY
    members.resize(m);
#endif
    vector<int> sorted=bank;
    if(!is_sorted(sorted.begin(),sorted.end()))sort(sorted.begin(),sorted.end());
    clk.mark("adjacency_ns");
    int tick=0;
    auto advance=[&](){
        if(++tick==INT_MAX){
            fill(row_epoch.begin(),row_epoch.end(),0);
            fill(clause_epoch.begin(),clause_epoch.end(),0);
            fill(w_epoch.begin(),w_epoch.end(),0);
            tick=1;
        }
        q.clear();
    };
    Num nclasses=0,atoms=0;
    {
        unordered_map<Num,vector<int>> dictionary;
        vector<int> sizes(mode==2?m:0);
        for(int x:sorted){
            advance();
            auto fire=[&](int j){
                if(w_epoch[j]==tick)return;
                w_epoch[j]=tick;
                int c=owner[j],r=s.cs[c].owner;
                if(row_epoch[r]==tick)return;
                if(clause_epoch[c]!=tick){clause_epoch[c]=tick;lost[c]=0;}
                if(++lost[c]==limit[c]){q.push_back(r);row_epoch[r]=tick;}
            };
            for(int j:direct.get(x))fire(j);
            for(size_t p=0;p<q.size();++p)for(int j:dependency.get(q[p]))fire(j);
            int label=x;
            // Optional sharing requires equal final rows and no surviving direct read.
            if(mode==2&&!q.empty()){
                bool safe=true;
                for(int j:direct.get(x)){
                    auto w=s.ws[j];
                    if(row_epoch[s.cs[owner[j]].owner]!=tick&&(w.a<0||row_epoch[w.a]!=tick)
                       &&(w.b<0||row_epoch[w.b]!=tick)){safe=false;break;}
                }
                if(safe){
                    Num hash=0;for(int r:q)hash+=hashrow(r+1);
                    auto& chain=dictionary[hash];
                    for(int y:chain){
                        if(size_t(sizes[y])!=q.size())continue;
                        bool eq=true;
                        for(int r:q)if(!binary_search(unit[r].begin(),unit[r].end(),y)){eq=false;break;}
                        if(eq){label=y;break;}
                    }
                    if(label==x){chain.push_back(x);sizes[x]=q.size();}
                }
            }
            ++mass[label];member[x]=label;
#ifdef CERTIFY
            members[label].push_back(x);
#endif
            if(label==x){++nclasses;atoms+=q.size();for(int r:q)unit[r].push_back(x);}
            out.single+=q.size();for(int r:q)++out.data[r];
        }
    }
    stats["classes"]=nclasses;stats["stored_units"]=atoms;
    clk.mark("singleton_ns");
    vector<Seed> seeds;
    map<pair<int,int>,vector<int>> blocks;
    vector<int> flagged(m,-1),used(cN,-1);
    Num represented=0;
    vector<int> gap(cN,1);
    // The largest coverage by any single cause bounds the number of
    // additional losses required before inspecting a clause.
    CSR failures(m);
    failures.build([&](auto add){for(int r=0;r<n;++r)for(int x:unit[r])add(x,r);});
    Num terms=0,attempts=0,dominated=0,max_local=0;
    {
        // A clause fails after h distinct losses. One member of a minimal
        // doubleton accounts for at least half. Count its partner only on
        // occurrences that survive this first member.
        vector<int> blocked(m,-1),last(m,-1),counts(m),head(m,-1),inword(wN,-1);
        vector<Link> incidences;
        vector<int> touched;
        int epoch=0;
        for(int c=0;c<cN;c++){
            int h=limit[c];
            if(h==1)continue;
            auto [r,need,l,u]=s.cs[c];
            touched.clear();incidences.clear();
            for(int x:unit[r])blocked[x]=c;
            int hi=0;
            for(int j=l;j<u;j++){
                auto add=[&](int x){
                    if(x<0||last[x]==j)return;
                    last[x]=j;
                    if(blocked[x]==c){++dominated;return;}
                    if(!counts[x])touched.push_back(x);
                    incidences.push_back({j,head[x]});head[x]=int(incidences.size())-1;
                    hi=max(hi,++counts[x]);
                };
                auto [e,a,b]=s.ws[j];
                if(e>=0)add(member[e]);
                if(a>=0)for(int x:unit[a])add(x);
                if(b>=0&&a!=b)for(int x:unit[b])add(x);
            }
            gap[c]=max(1,h-2*hi);
            terms+=incidences.size();max_local=max(max_local,Num(incidences.size()));
            bool whole=false;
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
            if(!whole&&hi*2>=h&&touched.size()>1){
                for(int x:touched)if(2*counts[x]>=h){
                    if(++epoch==INT_MAX){fill(inword.begin(),inword.end(),-1);epoch=1;}
                    int d=counts[x];
                    if(d>1)for(int i=head[x];i!=-1;i=incidences[i].prev)inword[incidences[i].w]=epoch;
                    for(int y:touched){
                        if((flagged[y]==c&&flagged[x]==c)||counts[y]>d||(counts[y]==d&&y>=x)||counts[y]+d<h)continue;
                        ++attempts;
                        bool pass;
                        if(d==1)pass=incidences[head[x]].w!=incidences[head[y]].w;
                        else{
                            int left=h-d;
                            for(int j=head[y];j!=-1&&left;j=incidences[j].prev)
                                if(inword[incidences[j].w]!=epoch)--left;
                            pass=left==0;
                        }
                        if(pass)seeds.push_back({min(x,y),max(x,y),r});
                    }
                }
            }
            for(int x:touched){counts[x]=0;head[x]=-1;}
        }
    }
    stats["singleton_incidence"]=terms;stats["peak_clause_terms"]=max_local;
    stats["pair_candidates"]=attempts;stats["dominated_incidence"]=dominated;
    stats["raw_seeds"]=seeds.size();
    sort(seeds.begin(),seeds.end());
    seeds.erase(unique(seeds.begin(),seeds.end()),seeds.end());
    stats["local_minima"]=seeds.size();
    clk.mark("products_ns");
    // Propagate one interned pair label at a time. Clauses see the
    // singleton background lazily and count a shared witness exactly once.
    Num minimal=0,decoded=0,probes=0,subsumed=0;
    for(size_t p=0;p<seeds.size();){
        auto [x,y,row]=seeds[p];advance();
        for(int z:{x,y})for(int r:failures.get(z))row_epoch[r]=-tick;
        auto block=blocks.find({x,y});
        Num w=Num(mass[x])*mass[y];
        if(block!=blocks.end()){
            Num m=block->second.size();w=m*(m-1)/2;
        }
        do{
            auto r=seeds[p++].row;row_epoch[r]=tick;q.push_back(r);
        }while(p<seeds.size()&&seeds[p].a==x&&seeds[p].b==y);
        auto covered=[&](int r){
            return r>=0&&row_epoch[r]==-tick;
        };
        auto already=[&](const Witness& v){
            int label=v.input<0?-1:member[v.input];
            return label==x||label==y||covered(v.a)||covered(v.b);
        };
        for(size_t ptr=0;ptr<q.size();ptr++){
            int u=q[ptr];
            for(int j:dependency.get(u)){
                int c=owner[j];const auto& a=s.cs[c];int r=a.owner;
                if(row_epoch[r]==tick||w_epoch[j]==tick)continue;
                w_epoch[j]=tick;
                if(covered(r)){++subsumed;continue;}
                if(limit[c]>1){
                    if(already(s.ws[j]))continue;
                    if(clause_epoch[c]!=tick){
                        clause_epoch[c]=tick;
                        lost[c]=0;
                    }
                    int d=++lost[c];
                    if(d<gap[c])continue;
                    if(d==gap[c]&&gap[c]<limit[c]){
                        int base=0;
                        for(int i=a.start;i<a.end;i++)base+=already(s.ws[i]);
                        probes+=a.end-a.start;
                        lost[c]+=base;
                    }
                    if(lost[c]<limit[c])continue;
                }
                row_epoch[r]=tick;q.push_back(r);
            }
        }
        ++out.K;out.Q+=w;out.B+=w*q.size();minimal+=q.size();decoded=max(decoded,Num(q.size()));
        for(int r:q){
            out.data[n+r]+=w;
#ifdef CERTIFY
            if(block!=blocks.end()){
                const auto& z=block->second;
                for(size_t i=0;i<z.size();i++)for(size_t j=0;j<i;j++)record(min(z[i],z[j]),max(z[i],z[j]),r);
            }else for(int e:members[x])for(int f:members[y])record(min(e,f),max(e,f),r);
#endif
        }
    }
    stats["blocks"]=blocks.size();stats["block_mass"]=represented;stats["label_rows"]=minimal;stats["peak_label_front"]=decoded;
    stats["residual_probes"]=probes;stats["propagated_dominations"]=subsumed;
    clk.mark("deltas_ns");
    stats["compute_ns"]=clk.start-begin;
    return out;
}
}
