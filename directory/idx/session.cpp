#include "kernel.hpp"
using Request=array<I,2>;
static u64 stamp(){
    return chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now().time_since_epoch()).count();
}
template<class Index>
static void play(const Index& idx,const vector<Request>& qs,const Weights& external){
    vector<u64> latency(qs.size());
    vector<I> ans,temp;
    ans.reserve(idx.nodes.size());temp.reserve(idx.nodes.size());
    vector<I> payload;
    vector<u64> lens;
    payload.reserve(4096*16);lens.reserve(4096);
    auto start=stamp();
    for(size_t i=0;i<qs.size();i++){
        auto [e,f]=qs[i];
        auto t=stamp();idx.decode(e,f,ans,temp);latency[i]=stamp()-t;
        lens.push_back(ans.size());
        payload.insert(payload.end(),ans.begin(),ans.end());
    }
    u64 points=stamp()-start;
    array<vector<Row>,4> results;
    array<u64,4> duration;
    for(auto p:{UNIT,INVERSE,EXTERNAL,SKEW}){
        auto t=stamp();
        if constexpr(is_same_v<Index,Directory>)results[p]=project(idx,{p},external);
        else results[p]=fused(idx,{p},external);
        duration[p]=stamp()-t;
    }
    corepair_meta::Sha256 h;size_t at=0;
    for(u64 n:lens){
        h.update(&n,8);if(n)h.update(payload.data()+at,n*4);
        at+=n;
    }
    check(at==payload.size());
    cout<<",\"points_ns\":"<<points<<",\"answers\":\""<<h.finish()<<"\",\"returned\":"<<at;
    for(int i=0;i<4;i++)cout<<",\""<<labels[i]<<"_ns\":"<<duration[i]<<",\""<<labels[i]<<"_sha\":\""<<corepair_meta::array_digest(results[i])<<"\"";
    cout<<",\"ns\":[";
    for(size_t j=0;j<qs.size();j++)cout<<(j?",":"")<<latency[j];
    cout<<"]";
}
int main(int argc,char** argv){
    check(argc==5);string mode=argv[1];string path=argv[2];
    ifstream s(argv[3]);vector<Request> qs;I e,f;while(s>>e>>f)qs.push_back({e,f});
    check(qs.size()==4096);
    I m=stoul(argv[4]);auto t=stamp();Weights external;external.values=panel(m);
    cout<<"{\"supply_ns\":"<<stamp()-t;
    if(mode=="standard"){
        t=stamp();Store x(path);auto dt=stamp()-t;
        check(x.edges.size()==m);
        cout<<",\"open_ns\":"<<dt;play(x,qs,external);
    }else{
        check(mode=="direct");t=stamp();Directory z;z.transfer<true>(path);
        check(z.m==m&&z.nodes.size()==z.degrees.size()&&z.keys.size()+1==z.extras.off.size());
        check(ranges::is_sorted(z.nodes)&&ranges::is_sorted(z.keys));
        for(auto l:{&z.singles,&z.extras,&z.members,&z.stars})
            check(l->off.front()==0&&l->off.back()==l->v.size()&&ranges::is_sorted(l->off));
        auto dt=stamp()-t;
        cout<<",\"open_ns\":"<<dt;play(z,qs,external);
    }
    rusage u{};getrusage(RUSAGE_SELF,&u);cout<<",\"rss_kib\":"<<u.ru_maxrss<<"}\n";
}
