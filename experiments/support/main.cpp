#include <bits/stdc++.h>
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#define main export_main
#include "gen/build_factors.cpp"
#undef main
#pragma GCC diagnostic pop
#include "gen/index.hpp"
namespace fs=std::filesystem;
#include "gen/moments.hpp"
using namespace std;
static void check(bool condition){if(!condition)throw logic_error("validation");}
#include "project.hpp"
using Pair=array<I,2>;
static vector<Pair> trace(const string& f){
    ifstream src(f); vector<Pair> q; I a,b;
    while(src>>a>>b)q.push_back({a,b});
    return q;
}
static u64 ns(){return chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now().time_since_epoch()).count();}
static long peak(){rusage r{};getrusage(RUSAGE_SELF,&r);return r.ru_maxrss;}
static void equal_rows(const vector<Row>& a,const vector<Row>& b){
    check(a.size()==b.size());
    if(a.size())check(memcmp(a.data(),b.data(),a.size()*sizeof(Row))==0);
}
// Recompute every affected degree from raw adjacencies in synchronous waves.
struct Peel {
    I k;
    vector<vector<pair<I,I>>> lists;
    vector<I> stamp,visited,front,after,fallen;
    I t=0;
    const Store& x;
    Peel(const Store& idx):k(idx.identity.k),lists(idx.nodes.size()),stamp(lists.size()),visited(lists.size()),x(idx){
        for(I e=0;e<x.edges.size();e++){
            auto [a,b,h]=x.edges[e];
            lists[a].emplace_back(b,e);lists[b].emplace_back(a,e);
        }
    }
    const vector<I>& run(I e,I f=nil){
        t++;front.clear();fallen.clear();
        for(I i:{e,f})if(i!=nil){front.push_back(x.edges[i].u);front.push_back(x.edges[i].v);}
        while(!front.empty()){
            after.clear();
            for(I v:front){
                if(stamp[v]==t||visited[v]==t)continue;
                visited[v]=t;
                I d=0;
                for(auto [u,i]:lists[v]){
                    d+=(stamp[u]!=t&&i!=e&&i!=f);
                    if(d>=k)break;
                }
                if(d<k)after.push_back(v);
            }
            for(I v:front)visited[v]=0;
            front.clear();
            for(I v:after){stamp[v]=t;fallen.push_back(v);}
            for(I v:after)for(auto [u,i]:lists[v])if(stamp[u]!=t)front.push_back(u);
        }
        sort(fallen.begin(),fallen.end());return fallen;
    }
};
struct Stats{u64 graphs=0,cores=0,checks=0,ledgers=0,hits=0,isolated=0;};
static void certify(const Store& x,const Directory& z,const vector<Pair>& pairs,bool all,Stats& stats){
    check(x.nodes==z.nodes&&x.degrees==z.degrees&&x.edges.size()==z.m);
    check(x.identity.snapshot==string(z.snapshot.begin(),z.snapshot.end()));
    Peel oracle(x);
    vector<I> p,q,r,s;
    vector<I> bank;
    if(all){bank.resize(z.m);iota(bank.begin(),bank.end(),0);}
    else {
        vector<I> subset(z.m);iota(subset.begin(),subset.end(),0);
        shuffle(subset.begin(),subset.end(),mt19937(7117));
        subset.resize(min<size_t>(subset.size(),64));
        bank.swap(subset);
        for(int i=0;i<32&&i<int(pairs.size());i++){
            bank.push_back(pairs[i][0]);bank.push_back(pairs[i][1]);
        }
        sort(bank.begin(),bank.end());bank.erase(unique(bank.begin(),bank.end()),bank.end());
    }
    vector<vector<I>> F;
    for(auto e:bank)F.push_back(oracle.run(e));
    Weights w;w.values.resize(z.m);
    auto compare=[&](I e,I f,const vector<I>& base) {
        vector<I> expected;
        for(auto i:base)expected.push_back(x.nodes[i]);
        x.decode(e,f,p,q);z.decode(e,f,r,s);check(p==expected&&r==p);
        z.decode(f,e,r,s);check(r==expected);stats.checks++;
    };
    for(auto [e,f]:pairs)compare(e,f,oracle.run(e,f));
    for(I j=0;j<bank.size();j++)w.values[bank[j]]=j%5==0?nil:(j%5==1?0:j+3);
    vector<Row> truth(x.nodes.size());
    for(I i=0;i<bank.size();i++){
        I e=bank[i];
        for(I v:F[i])truth[v].single+=w.values[e];
        for(I j=0;j<i;++j){
            I f=bank[j]; auto& both=oracle.run(e,f);
            compare(e,f,both);
            Wide mass=Wide(w.values[e])*w.values[f];
            for(I v:both){
                truth[v].total+=mass;
                if(!binary_search(F[i].begin(),F[i].end(),v)&&!binary_search(F[j].begin(),F[j].end(),v)){
                    truth[v].excess+=mass;++stats.hits;
                }
            }
        }
    }
    equal_rows(truth,project(z,{EXTERNAL},w));
    equal_rows(truth,dense(x,{EXTERNAL},w));
    equal_rows(truth,fused(x,{EXTERNAL},w));
    stats.ledgers++;
    w.values=panel(z.m);
    for(auto policy:{UNIT,INVERSE,EXTERNAL,SKEW}){
        Spec sp{policy}; auto ref=dense(x,sp,w);
        equal_rows(ref,project(z,sp,w));equal_rows(ref,fused(x,sp,w));++stats.ledgers;
    }
    if(z.m>z.entries.size())stats.isolated++;
    ++stats.cores;
}
static void atlas(){
    Stats stats;ifstream is("gen/atlas.txt");
    string tag;int a,n=0;vector<Edge> es;
    auto run=[&]{
        ++stats.graphs;sort(es.begin(),es.end(),[](Edge x,Edge y){return tie(x.u,x.v)<tie(y.u,y.v);});
        Graph g(es,n);
        for(int k=1;k<=7;++k){
            vector<int> ids;Graph h=induced_core(g,k,ids);
            if(!h.n){check(h.edge.empty());continue;}
            string file="tmp/atlas";
            vector<int> bank(h.edge.size());iota(bank.begin(),bank.end(),0);
            {
                corepair_meta::BuildGuard guard(file);
                Factors sink(file.c_str());sink.vertices(h,ids);
                auto ps=build_profiles(h,k,bank,ids,sink);Access access;
                query(h,k,ids,ps,sink,access);sink.flush();
                guard.publish(k,corepair_meta::array_digest(es),sink.nodes_hash,sink.edges_hash);
            }
            Store x(file,k); Directory z;z.pack(x);
            z.transfer<false>("tmp/atlas.bin");
            Directory copy;copy.transfer<true>("tmp/atlas.bin");
            certify(x,copy,{},true,stats);
        }
    };
    bool seen=false;
    while(is>>tag>>a){
        if(tag=="GRAPH"){if(seen)run();es.clear();seen=true;}
        else if(tag=="NODES")n=a;
        else {int b=stoi(tag);es.push_back({min(a,b),max(a,b)});}
    }
    if(seen)run();
    check(stats.graphs==1253);
    cout<<"{\"graphs\":"<<stats.graphs<<",\"nonempty\":"<<stats.cores<<",\"ledgers\":"<<stats.ledgers
        <<",\"pairs\":"<<stats.checks<<",\"excess\":"<<stats.hits<<",\"has_null_edge\":"<<stats.isolated<<",\"errors\":0}\n";
}
static void mark(corepair_meta::Sha256& sha,const vector<I>& v){
    u64 n=v.size();sha.update(&n,8);sha.update(v.data(),4*n);
}
template<class T> static void measure(T& z,const vector<Pair>& qs,bool use_dense){
    I m;
    if constexpr(is_same_v<T,Directory>)m=z.m;
    else m=z.edges.size();
    vector<I> a,b;
    a.reserve(z.nodes.size());b.reserve(a.capacity());
    corepair_meta::Sha256 hh,hh2;
    for(auto [e,f]:qs){z.decode(e,f,a,b);mark(hh,a);}
    vector<u64> elapsed;elapsed.reserve(qs.size());
    for(auto [e,f]:qs){
        auto start=ns();z.decode(e,f,a,b);auto dt=ns()-start;
        elapsed.push_back(dt);mark(hh2,a);
    }
    auto sha=hh.finish();check(sha==hh2.finish());
    cout<<",\"answers\":\""<<sha<<"\",\"points_ns\":[";
    for(size_t i=0;i<elapsed.size();++i)cout<<(i?",":"")<<elapsed[i];
    cout<<"]";
    for(auto policy:{UNIT,INVERSE,EXTERNAL,SKEW}){
        Weights w;
        if(policy==EXTERNAL)w.values=panel(m);
        auto start=ns();vector<Row> out;
        if constexpr(is_same_v<T,Directory>)out=project(z,{policy},w);
        else out=use_dense?dense(z,{policy},w):fused(z,{policy},w);
        auto dt=ns()-start;
        cout<<",\""<<labels[policy]<<"_ns\":"<<dt<<",\""<<labels[policy]<<"_sha\":\""<<corepair_meta::array_digest(out)<<"\"";
    }
}
int main(int argc,char** argv)try{
    if(argc==2){atlas();return 0;}
    check(argc==5);
    string method=argv[1],path=argv[2],file=argv[3];
    vector<Pair> qs=trace(argv[4]);
    if(method=="validate"){
        Store x(path);x.verify_integrity();
        Directory d;d.pack(x);d.transfer<false>(file);
        Directory z;z.transfer<true>(file);
        Stats s;certify(x,z,qs,false,s);
        cout<<"{\"eligible\":"<<z.entries.size()<<",\"m\":"<<z.m<<",\"ledger_checks\":"<<s.ledgers<<",\"point_checks\":"<<s.checks<<",\"extra\":"<<s.hits<<",\"bins\":"<<z.freq.size()<<",\"errors\":0}\n";
        return 0;
    }
    u64 start=ns();
    if(method=="pack"){
        Store x(path);u64 read=ns();
        Directory d;d.pack(x);u64 convert=ns();d.transfer<false>(file);u64 end=ns();
        cout<<"{\"open_ns\":"<<read-start<<",\"convert_ns\":"<<convert-read<<",\"write_ns\":"<<end-convert;
    }else if(method=="support"){
        Directory d;d.transfer<true>(file);u64 read=ns();
        cout<<"{\"open_ns\":"<<read-start;measure(d,qs,false);
    }else{
        Store x(path);u64 read=ns();
        cout<<"{\"open_ns\":"<<read-start;measure(x,qs,method=="dense");
    }
    cout<<",\"peak_kib\":"<<peak()<<"}\n";
}catch(const exception& e){cerr<<e.what()<<endl;return 2;}
