#pragma once
#include "view.hpp"
using namespace wf;
// Direct decremental graph-simulation control, using data arcs and role counters.
// Each input arc is a single witness in a given child obligation. No compiled
// witness IDs, residual signatures, or boundary-cover joins are used here.
struct RoleStore{
    const Raw& g;Pattern p;CSR outgoing,incoming;vector<Ints> need_role;
    vector<unsigned char> live,failed,used;Ints count,lost,touched,disabled,affected;
    int n;
    RoleStore(const Raw& raw,Pattern pattern):g(raw),p(std::move(pattern)),need_role(p.labels.size()),
        live(p.labels.size()*g.n),failed(g.edges.size()),used(g.edges.size()),count(p.arcs.size()*g.n),n(g.n){
        affected.reserve(p.arcs.size());
        vector<std::pair<int,int>> out,in;
        for(int i=0;i<int(g.edges.size());++i){out.emplace_back(g.edges[i].u,i);in.emplace_back(g.edges[i].v,i);}
        outgoing=CSR(n,out);incoming=CSR(n,in);
        for(int i=0;i<int(live.size());++i){int l=p.labels[i/n];live[i]=(l<0||l==g.labels[i%n]);}
        for(int h=0;h<int(p.arcs.size());++h){
            auto a=p.arcs[h];need_role[a.v].push_back(h);
            for(auto e:g.edges)if(match(h,e)&&live[a.u*n+e.u]&&live[a.v*n+e.v])++count[h*n+e.u];
        }
        for(int h=0;h<int(p.arcs.size());++h)for(int u=0;u<n;++u)if(!count[h*n+u])kill(p.arcs[h].u*n+u);
        propagate(0);lost.clear();touched.clear();
        for(int i=0;i<int(g.edges.size());++i){auto e=g.edges[i];
            for(int h=0;h<int(p.arcs.size());++h){auto a=p.arcs[h];if(match(h,e)&&live[a.u*n+e.u]&&live[a.v*n+e.v]){used[i]=1;break;}}
        }
    }
    bool match(int h,Edge e)const{return p.arcs[h].type==0||p.arcs[h].type==e.type;}
    void kill(int r){if(live[r]){live[r]=0;lost.push_back(r);}}
    void dec(int h,int u){
        int r=p.arcs[h].u*n+u;if(!live[r])return;
        int i=h*n+u;touched.push_back(i);if(--count[i]==0)kill(r);
    }
    void propagate(size_t start){
        for(size_t j=start;j<lost.size();++j){
            int r=lost[j];
            for(int i:incoming[r%n])if(!failed[i]){
                auto e=g.edges[i];for(int h:need_role[r/n])if(match(h,e))dec(h,e.u);
            }
        }
    }
    void erase(int i){
        if(failed[i])throw std::logic_error("duplicate intervention");
        size_t start=lost.size();auto e=g.edges[i];failed[i]=1;disabled.push_back(i);
        // All pre-deletion target matches must be observed before any source is killed.
        // The public inputs are loop-free. The two-pass scheme covers loops as well.
        affected.clear();
        for(int h=0;h<int(p.arcs.size());++h)if(match(h,e)&&live[p.arcs[h].v*n+e.v])affected.push_back(h);
        for(int h:affected)dec(h,e.u);
        propagate(start);
    }
    void restore(size_t l=0,size_t t=0,size_t d=0){
        while(lost.size()>l){live[lost.back()]=1;lost.pop_back();}
        while(touched.size()>t){++count[touched.back()];touched.pop_back();}
        while(disabled.size()>d){failed[disabled.back()]=0;disabled.pop_back();}
    }
    template<class F> void each_live_edge(int h,int u,F emit)const{
        auto a=p.arcs[h];for(int i:outgoing[u]){auto e=g.edges[i];if(!failed[i]&&match(h,e)&&live[a.v*n+e.v])emit(i);}
    }
    Answer solve(const vector<U32>& w,Stats& st){
        if(w.size()!=g.edges.size())throw std::runtime_error("weight count");
        Answer out(live.size());Ints active;vector<unsigned char> isactive(w.size());vector<Ints> singles(w.size());
        for(int e=0;e<int(w.size());++e)if(w[e]){
            out.all.add(w[e]);if(!used[e])continue;
            ++st.relevant;erase(e);
            if(!lost.empty()){
                active.push_back(e);isactive[e]=1;singles[e]=lost;std::sort(singles[e].begin(),singles[e].end());
                for(int r:lost)out.single[r].add(w[e]);
            }
            restore();
        }
        st.groups=active.size();vector<int> seen(w.size(),-1),cs(count.size(),-1);
        // After the first active deletion a formerly silent second arc can start
        // a loss only as the last surviving support of a newly tight obligation.
        for(size_t z=0;z<active.size();++z){
            int e=active[z];erase(e);size_t l=lost.size(),t=touched.size();Ints candidates;
            for(int i:touched)if(count[i]==1&&cs[i]!=e){
                cs[i]=e;int h=i/n,u=i%n;if(!live[p.arcs[h].u*n+u])continue;
                each_live_edge(h,u,[&](int f){if(w[f]&&!isactive[f]&&seen[f]!=e){seen[f]=e;candidates.push_back(f);}});
            }
            auto test=[&](int f){
                erase(f);++st.replays;Wide m=Wide(w[e])*w[f];
                for(size_t j=l;j<lost.size();++j)if(!has(singles[f],lost[j]))out.excess[lost[j]]+=m;
                restore(l,t,1);
            };
            for(int f:candidates)test(f);
            for(size_t j=z+1;j<active.size();++j)test(active[j]);
            restore();
        }
        std::unordered_set<U64> quiet;
        for(int h=0;h<int(p.arcs.size());++h)for(int u=0;u<n;++u)if(live[p.arcs[h].u*n+u]&&count[h*n+u]==2){
            int first=-1;
            each_live_edge(h,u,[&](int e){if(w[e]&&!isactive[e]){if(first<0)first=e;else quiet.insert(key(first,e));}});
        }
        for(U64 x:quiet){int e=x>>32,f=U32(x);erase(e);erase(f);++st.replays;Wide m=Wide(w[e])*w[f];for(int r:lost)out.excess[r]+=m;restore();}
        st.keys=quiet.size();return out;
    }
};
#ifndef WF_ROLE_LIBRARY
int main(int argc,char** argv)try{
    if(argc<8)throw std::runtime_error("ROLE RAW N VIEW - OUTPUT|- WEIGHT...");
    U64 start=now();auto g=read_graph(argv[2],std::stoi(argv[3]),false);auto loaded=now();RoleStore store(g,pattern(argv[4]));auto ready=now();
    std::cout<<"policy,base_rows,load_ns,compile_ns,query_ns,groups,relevant,replays,quiet_keys,rows,fingerprint\n";
    for(int j=7;j<argc;++j){
        auto b=now();Stats st;auto w=read_binary<U32>(argv[j]);auto result=store.solve(w,st);
        string prefix=argv[6];auto [h,n]=result.finish(prefix=="-"?"-":prefix+std::to_string(j-7)+".csv");auto done=now();
        std::cout<<std::filesystem::path(argv[j]).filename().string()<<','<<std::accumulate(store.live.begin(),store.live.end(),0)<<','<<loaded-start<<','<<ready-loaded<<','<<done-b<<','<<st.groups<<','<<st.relevant<<','<<st.replays<<','<<st.keys<<','<<n<<','<<h<<'\n';
    }
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}

#endif
