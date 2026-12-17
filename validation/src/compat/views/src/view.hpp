#pragma once
#include <algorithm>
#include <bit>
#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <numeric>
#include <span>
#include <stdexcept>
#include <string>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>
namespace wf {
using std::vector; using std::string; using U32=uint32_t; using U64=uint64_t; using Wide=unsigned __int128;
using Ints=vector<int>;
inline U64 now(){using namespace std::chrono;return duration_cast<nanoseconds>(steady_clock::now().time_since_epoch()).count();}
inline string decimal(Wide x){string s; do{s+=char('0'+x%10);x/=10;}while(x);std::reverse(s.begin(),s.end());return s;}
inline bool has(const Ints& s,int v){return std::binary_search(s.begin(),s.end(),v);}
inline U64 key(int a,int b){if(a>b)std::swap(a,b);return (U64(U32(a))<<32)|U32(b);}
struct Stats {
    U64 prep=0, single=0, join=0, replay=0, probes=0, keys=0, replays=0, groups=0, relevant=0;
    U64 absorbed=0, singleton_rows=0, boundary_entries=0, nscar=0, extra_ids=0, class_members=0;
    U64 input_pairs=0, factor_bytes=0, anchor_rows=0, grouped_pairs=0;
};
struct Edge {int u,v,type;};
struct Raw {int n;Ints labels;vector<Edge> edges;};
template<class T> vector<T> read_binary(const string& filename){
    std::ifstream f(filename,std::ios::binary|std::ios::ate);
    auto len=f.tellg();if(!f||len<0||len%sizeof(T))throw std::runtime_error("invalid file "+filename);
    vector<T> x(size_t(len)/sizeof(T));f.seekg(0);
    if(len&&!f.read(reinterpret_cast<char*>(x.data()),len))throw std::runtime_error("incomplete "+filename);
    return x;
}
inline Raw read_graph(const string& path,int n,bool core){
    auto data=read_binary<U32>(path); Raw g{n,{},{}};
    if(core){
        if(data.size()%2)throw std::runtime_error("edge stream length");
        g.edges.reserve(data.size()/2);
        for(size_t i=0;i<data.size();i+=2)g.edges.push_back({int(data[i]),int(data[i+1]),1});
    }else{
        if(data.size()<2 || int(data[0])!=n || data.size()!=2+size_t(n)+3*size_t(data[1]))throw std::runtime_error("graph header");
        g.labels.assign(data.begin()+2,data.begin()+2+n);g.edges.reserve(data[1]);
        for(size_t i=2+n;i<data.size();i+=3)g.edges.push_back({int(data[i]),int(data[i+1]),int(data[i+2])});
    }
    for(auto e:g.edges)if(e.u<0||e.v<0||e.u>=n||e.v>=n)throw std::runtime_error("vertex range");
    return g;
}
struct CSR {
    Ints offsets,values;
    CSR()=default;
    CSR(int n,const vector<std::pair<int,int>>& pairs):offsets(n+1),values(pairs.size()){
        for(auto [u,v]:pairs)++offsets.at(u+1);
        std::partial_sum(offsets.begin(),offsets.end(),offsets.begin());auto p=offsets;
        for(auto [u,v]:pairs)values[p[u]++]=v;
    }
    std::span<const int> operator[](int i)const {return std::span<const int>(values).subspan(offsets[i],offsets[i+1]-offsets[i]);}
};
struct Pattern {Ints labels;vector<Edge> arcs;};
inline Pattern pattern(const string& name){
    if(name=="outcycle")return {{-1},{{0,0,0}}};
    if(name=="positive")return {{-1},{{0,0,1}}};
    if(name=="signed")return {{-1,-1},{{0,0,1},{0,1,2},{1,0,1}}};
    if(name=="nested")return {{-1,-1},{{0,0,1},{1,1,1},{1,0,2}}};
    if(name=="deptnested")return {{-1,-1,0},{{0,0,0},{1,1,0},{1,2,0},{2,0,0}}};
    if(name=="alt")return {{-1,-1},{{0,1,1},{1,0,2}}};
    if(name=="depart")return {{0,1,-1},{{0,1,0},{1,0,0},{0,2,0},{2,1,0}}};
    if(name=="deptcycle")return {{0,1,2},{{0,1,0},{1,2,0},{2,0,0}}};
    if(name=="alias")return {{0,0,1,2,1,3},{{0,2,0},{0,3,0},{2,5,0},{1,4,0}}};
    if(name=="leaf")return {{-1,-1},{{0,1,0}}};
    throw std::runtime_error("unknown pattern "+name);
}
struct Clause {int row,need,begin,end;};
struct Witness {int clause,input,dep;};
struct System {
    int n=0, m=0;vector<unsigned char> base,eligible;
    vector<Clause> clauses;vector<Witness> ws;
    vector<std::pair<int,int>> extra_inputs; // additional conjuncts for the support-family counterexample
    CSR byinput,bydep;
    System(int rows,int inputs):n(rows),m(inputs),base(rows,1),eligible(inputs,1){}
    void clause(int row,int threshold){int j=int(ws.size());clauses.push_back({row,threshold,j,j});}
    void witness(int input,int dep){
        int c=int(clauses.size())-1;ws.push_back({c,input,dep});++clauses[c].end;
    }
    void invert(){
        vector<std::pair<int,int>> atoms=extra_inputs, dependents;
        atoms.reserve(atoms.size()+ws.size());dependents.reserve(ws.size());
        for(int j=0;j<int(ws.size());++j){
            if(ws[j].input>=0)atoms.emplace_back(ws[j].input,j);
            if(ws[j].dep>=0)dependents.emplace_back(ws[j].dep,j);
        }
        byinput=CSR(m,atoms);bydep=CSR(n,dependents);
    }
};
struct Machine {
    const System& s;Ints count, rows,removed;vector<unsigned char> dead,off;
    explicit Machine(const System& sys):s(sys),dead(s.n),off(s.ws.size()){
        count.reserve(s.clauses.size());for(auto c:s.clauses)count.push_back(c.end-c.begin);
    }
    void kill(int r){if(!dead[r]){dead[r]=1;rows.push_back(r);}}
    void drop(int w){
        if(off[w])return;
        off[w]=1;removed.push_back(w);int i=s.ws[w].clause;
        if(--count[i]<s.clauses[i].need)kill(s.clauses[i].row);
    }
    void propagate(size_t start){
        for(size_t j=start;j<rows.size();++j)for(int w:s.bydep[rows[j]])drop(w);
    }
    void erase(int input){
        size_t start=rows.size();for(int w:s.byinput[input])drop(w);propagate(start);
    }
    void undo(size_t r=0,size_t w=0){
        while(rows.size()>r){dead[rows.back()]=0;rows.pop_back();}
        while(removed.size()>w){int j=removed.back();removed.pop_back();off[j]=0;++count[s.ws[j].clause];}
    }
};
inline System normalize(System& s){
    s.invert();
    Machine h(s);
    for(int r=0;r<s.n;++r)if(!s.base[r])h.kill(r);
    for(auto c:s.clauses)if(c.end-c.begin<c.need)h.kill(c.row);
    h.propagate(0);
    System out(s.n,s.m);out.eligible=s.eligible;
    for(int r=0;r<s.n;++r)out.base[r]=!h.dead[r];
    Ints new_id(s.extra_inputs.empty()?0:s.ws.size(),-1);
    for(auto c:s.clauses)if(out.base[c.row]){
        out.clause(c.row,c.need);
        for(int j=c.begin;j<c.end;++j)if(!h.off[j]){
            if(!new_id.empty())new_id[j]=int(out.ws.size());
            out.witness(s.ws[j].input,s.ws[j].dep);
        }
    }
    for(auto [e,w]:s.extra_inputs)if(new_id[w]>=0)out.extra_inputs.emplace_back(e,new_id[w]);
    out.invert();return out;
}
inline System compile_sim(const Raw& raw,const Pattern& p){
    System src(raw.n*int(p.labels.size()),raw.edges.size());
    vector<std::pair<int,int>> raw_adj;raw_adj.reserve(raw.edges.size());
    for(int e=0;e<int(raw.edges.size());++e)raw_adj.emplace_back(raw.edges[e].u,e);
    CSR outgoing(raw.n,raw_adj);
    for(int r=0;r<int(p.labels.size());++r)for(int u=0;u<raw.n;++u){
        int row=r*raw.n+u;
        if(p.labels[r]>=0&&p.labels[r]!=raw.labels[u]){src.base[row]=0;continue;}
        for(auto a:p.arcs)if(a.u==r){
            src.clause(row,1);
            for(int e:outgoing[u]){
                auto v=raw.edges[e];
                if((a.type==0||a.type==v.type)&&(p.labels[a.v]<0||p.labels[a.v]==raw.labels[v.v]))
                    src.witness(e,a.v*raw.n+v.v);
            }
        }
    }
    return normalize(src);
}
inline System compile_core(const Raw& raw,int k){
    vector<std::pair<int,int>> arcs;arcs.reserve(2*raw.edges.size());
    for(int i=0;i<int(raw.edges.size());++i){auto e=raw.edges[i];arcs.emplace_back(e.u,i);arcs.emplace_back(e.v,i);}
    CSR adj(raw.n,arcs);System src(raw.n,raw.edges.size());
    for(int u=0;u<raw.n;++u){
        src.clause(u,k);for(int i:adj[u]){auto e=raw.edges[i];src.witness(i,e.u==u?e.v:e.u);}
    }
    auto s=normalize(src);
    for(int e=0;e<s.m;++e){auto v=raw.edges[e];s.eligible[e]=s.base[v.u]&&s.base[v.v];}
    return s;
}
struct Moment {
    Wide sum=0,squares=0;
    void add(Wide w){sum+=w;squares+=w*w;}
    void merge(const Moment& m){sum+=m.sum;squares+=m.squares;}
    Wide pairs()const{return (sum*sum-squares)/2;}
};
struct Answer {
    vector<Moment> single;vector<Wide> excess;Moment all;
    explicit Answer(int n):single(n),excess(n){}
    std::pair<U64,int> finish(const string& path)const{
        std::ofstream f;if(path!="-"){f.exceptions(std::ios::badbit|std::ios::failbit);f.open(path);f<<"row,a,b,N\n";}
        U64 hash=1469598103934665603ULL;int rows=0;
        auto mix=[&](U64 x){hash=(hash^x)*1099511628211ULL;};
        for(int i=0;i<int(single.size());++i){
            auto a=single[i];auto b=excess[i];
            if(!a.sum&&!b)continue;
            Moment left{all.sum-a.sum,all.squares-a.squares};Wide n=all.pairs()-left.pairs()+b;
            if(f.is_open())f<<i<<','<<decimal(a.sum)<<','<<decimal(b)<<','<<decimal(n)<<'\n';
            mix(i);for(Wide v:{a.sum,b,n}){mix(U64(v));mix(U64(v>>64));}++rows;
        }
        if(f.is_open())f.close();
        return {hash,rows};
    }
};
}
