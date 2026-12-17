#include "kernel.hpp"
#include "test.hpp"
namespace workloads {
using namespace factors;
struct Query{I a,b;int type;};
void require(bool ok,const char*){check(ok);}
#include "sample.hpp"
}
using Hash=corepair_meta::Sha256;
using Weights4=array<I,4>;
static void record(Hash& h,I e,I f,span<const I> ids){
    I head[3]={e,f,I(ids.size())};
    h.update(head,sizeof(head));h.update(ids.data(),ids.size_bytes());
}
struct Digests{
    Hash oracle,original,compact;
    void emit(I e,I f,span<const I> truth,span<const I> a,span<const I> b){
        check(ranges::equal(a,b)&&ranges::equal(a,truth));
        record(oracle,e,f,truth);record(original,e,f,a);record(compact,e,f,b);
    }
    string finish(){
        auto h=oracle.finish();check(original.finish()==h&&compact.finish()==h);
        return h;
    }
};
static void atlas(){
    Stats stats;
    Digests answers,ledgers;Hash files,direct;
    ifstream is("idx/gen/atlas.txt");string tag;int a,n=0;vector<Edge> es;
    auto run=[&]{
        ++stats.graphs;sort(es.begin(),es.end(),[](auto x,auto y){return tie(x.u,x.v)<tie(y.u,y.v);});
        Graph g(es,n);
        for(int k=1;k<=7;k++){
            vector<int> ids;Graph h=induced_core(g,k,ids);
            if(!h.n)continue;
            vector<int> d(h.edge.size());iota(d.begin(),d.end(),0);
            const string root="tmp/core";auto snapshot=corepair_meta::array_digest(es);
            {
                corepair_meta::BuildGuard guard(root);
                Factors sink(root.c_str());sink.vertices(h,ids);
                auto ps=build_profiles(h,k,d,ids,sink);Access access;
                query(h,k,ids,ps,sink,access);sink.flush();
                guard.publish(k,snapshot,sink.nodes_hash,sink.edges_hash);
            }
            Store x(root,k);x.verify_integrity();
            Directory p;p.pack(x);p.transfer<false>("tmp/packed.bin",&files);
            ActiveDirectory w(h,k,ids,snapshot);
            auto ps=build_profiles(h,k,d,ids,w);Access access;
            query(h,k,ids,ps,w,access);w.finish();w.out.transfer<false>("tmp/direct.bin",&direct);
            check(corepair_meta::file_digest("tmp/packed.bin")==corepair_meta::file_digest("tmp/direct.bin"));
            Directory z;z.transfer<true>("tmp/direct.bin");
            certify(x,z,{},true,stats);
            Peel oracle(x);
            vector<vector<I>> single;
            for(I e=0;e<z.m;++e)single.push_back(oracle.run(e));
            Weights ww;ww.values=panel(z.m);
            vector<I> u,v,tmp,raw;
            array<vector<Row>,4> truth;
            for(auto& rows:truth)rows.resize(h.n);
            auto wt=[&](I e){
                auto [a,b,j]=x.edges[e];
                auto r=splitmix(u64(e)^(u64(7117)<<32))%1000;
                return Weights4{1,max<I>(1,65536/(x.degrees[a]+x.degrees[b])),ww.values[e],r<10?256u:r<100?16u:1u};
            };
            for(I e=0;e<z.m;++e){
                for(auto i:single[e])for(int t=0;t<4;t++)truth[t][i].single+=wt(e)[t];
                for(I f=0;f<e;f++){
                    const auto& both=oracle.run(e,f);raw.clear();
                    for(auto i:both){
                        raw.push_back(x.nodes[i]);
                        bool extra=!ranges::binary_search(single[e],i)&&!ranges::binary_search(single[f],i);
                        for(int t=0;t<4;t++){
                            Wide w=Wide(wt(e)[t])*wt(f)[t];
                            truth[t][i].total+=w;
                            if(extra)truth[t][i].excess+=w;
                        }
                    }
                    x.decode(e,f,u,tmp);z.decode(e,f,v,tmp);answers.emit(e,f,raw,u,v);
                }
            }
            for(auto p:{UNIT,INVERSE,EXTERNAL,SKEW}){
                auto ref=fused(x,{p},ww),val=project(z,{p},ww);
                equal_rows(truth[p],ref);equal_rows(truth[p],val);
                size_t bytes=h.n*sizeof(Row);
                ledgers.oracle.update(truth[p].data(),bytes);
                ledgers.original.update(ref.data(),bytes);ledgers.compact.update(val.data(),bytes);
            }
        }
    };
    bool seen=false;
    while(is>>tag>>a){
        if(tag=="GRAPH"){if(seen)run();es.clear();seen=true;}
        else if(tag=="NODES")n=a;
        else {int b=stoi(tag);es.push_back({min(a,b),max(a,b)});}
    }
    if(seen)run();
    check(stats.graphs==1253&&stats.cores==3126&&stats.checks==157886);
    auto digest=files.finish();check(direct.finish()==digest);
    cout<<"{\"graphs\":"<<stats.graphs<<",\"cores\":"<<stats.cores<<",\"points\":"<<stats.checks
        <<",\"four_projections\":"<<4*stats.cores<<",\"additional_weighted\":"<<stats.cores
        <<",\"point_sha\":\""<<answers.finish()<<"\",\"weight_sha\":\""<<ledgers.finish()
        <<"\",\"file_sha\":\""<<digest<<"\",\"errors\":0}\n";
}

// Independent threshold crossing in simultaneous rounds on the immutable core.
struct Frontier{
    const Store& x;
    vector<I> left,tag,removed,q;
    vector<I> off;
    vector<Pair> arcs;
    I epoch=0;
    explicit Frontier(const Store& s):x(s),left(s.nodes.size()),tag(left.size()),removed(left.size()),
                                     off(left.size()+1),arcs(2*s.edges.size()){
        for(I v=0;v<s.nodes.size();v++)off[v+1]=off[v]+s.degrees[v];
        check(off.back()==arcs.size());auto ptr=off;
        for(I e=0;e<s.edges.size();e++){
            auto [u,v,a]=s.edges[e];check(u<v&&v<left.size());
            arcs[ptr[u]++]={v,e};arcs[ptr[v]++]={u,e};
            if(e)check(tie(s.edges[e-1].u,s.edges[e-1].v)<tie(u,v));
        }
        for(I v=0;v<left.size();v++)check(ptr[v]==off[v+1]);
    }
    span<const Pair> adj(I v)const{return span<const Pair>(arcs).subspan(off[v],off[v+1]-off[v]);}
    const vector<I>& run(I e,I f=nil){
        ++epoch;check(epoch>0);q.clear();
        auto lose=[&](I v){
            if(removed[v]==epoch)return;
            if(tag[v]!=epoch){tag[v]=epoch;left[v]=x.degrees[v];}
            if(--left[v]<I(x.identity.k)){q.push_back(v);removed[v]=epoch;}
        };
        for(auto id:{e,f})if(id!=nil){lose(x.edges[id].u);lose(x.edges[id].v);}
        for(size_t i=0;i<q.size();){
            size_t end=q.size();
            while(i<end)for(auto [v,j]:adj(q[i++]))if(j!=e&&j!=f)lose(v);
        }
        sort(q.begin(),q.end());return q;
    }
};

// Derive candidate keys from independently recomputed singleton closures.
static void completeness(const Store& x,const Directory& z,const Frontier& g){
    vector<vector<Pair>> post(x.nodes.size());
    for(I a=0;a<x.singles.size();a++){
        auto f=x.singles.row(a);
        for(I v:f)for(auto [u,e]:g.adj(v))if(!ranges::binary_search(f,u))post[u].push_back({a,v});
    }
    vector<u64> positive;
    vector<I> member;
    I center=0;
    for(I u=0;u<x.nodes.size();u++){
        auto& row=post[u];I slack=x.degrees[u]-z.k;
        if(!slack){check(row.empty());continue;}
        if(row.empty()&&slack>1)continue;
        vector<vector<I>> sets;vector<I> groups;
        for(auto [a,v]:row){
            if(groups.empty()||a!=groups.back()){groups.push_back(a);sets.emplace_back();}
            sets.back().push_back(v);
        }
        bool need=slack==1;
        for(I i=0;i<groups.size();++i){
            auto& a=sets[i];check(a.size()<=slack);
            need|=a.size()==slack;
            if(row.size()<=slack)continue;
            for(I j=0;j<i;++j){
                auto& b=sets[j];if(a.size()+b.size()<=slack)continue;
                size_t size=a.size();
                for(I v:b)size+=!ranges::binary_search(a,v);
                if(size>slack)positive.push_back(Store::key(groups[j],groups[i]));
            }
        }
        if(!need)continue;
        member.clear();
        for(auto [v,e]:g.adj(u))if(x.edges[e].group&S){
            member.push_back(e);
            for(I i=0;i<groups.size();i++)if(sets[i].size()==slack&&!ranges::binary_search(sets[i],v))
                positive.push_back(Store::key(groups[i],e|S));
        }
        if(slack==1&&member.size()>=2){
            check(center<x.centers.size()&&x.centers[center]==u);
            check(ranges::equal(member,x.members.row(center)));++center;
        }
    }
    ranges::sort(positive);positive.erase(unique(positive.begin(),positive.end()),positive.end());
    check(x.keys==positive&&x.centers.size()==center);
}

#include "full.hpp"
