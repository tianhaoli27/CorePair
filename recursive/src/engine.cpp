#include "store.hpp"
using namespace wf;
inline System make_view(const Raw& g,const string& q){
    return q.starts_with("k")?compile_core(g,std::stoi(q.substr(1))):compile_sim(g,pattern(q));
}
int main(int argc,char** argv)try{
    if(argc<8)throw std::runtime_error("MODE RAW N VIEW INDEX OUTPUT_PREFIX|- WEIGHT...");
    static_assert(std::endian::native==std::endian::little&&sizeof(int)==4);
    const U64 begin=now();string mode=argv[1],view=argv[4],idx=argv[5],prefix=argv[6];
    System s(0,0);Factors saved;Stats static_stats;U64 load_ns=0,compile_ns=0,build_ns=0,open_ns=0,disk=0;
    bool opening=mode=="OPEN", storing=mode.starts_with("SAVE-");
    if(!opening){
        auto g=read_graph(argv[2],std::stoi(argv[3]),view.starts_with("k"));
        auto loaded=now();load_ns=loaded-begin;s=make_view(g,view);compile_ns=now()-loaded;
    }
    int base_rows=std::accumulate(s.base.begin(),s.base.end(),0);
    auto clauses=s.clauses.size(),witnesses=s.ws.size();
    if(storing){
        string variant=mode.substr(5);auto start=now();vector<U32> unit(s.m,1);
        {Builder b(s,static_stats,variant!="ROW",(variant=="ABSORB"||variant=="IMPLICIT-ABS"));auto f=b.build(unit,variant);save(f,idx);}
        s=System(0,0);build_ns=now()-start;
    }
    if(storing||opening){auto start=now();saved=open_index(idx);disk=std::filesystem::file_size(idx);open_ns=now()-start;}
    std::cout<<"policy,base_rows,clauses,witnesses,load_ns,compile_ns,build_ns,open_ns,disk_bytes,query_ns,group_ns,join_ns,replay_ns,project_ns,groups,relevant,keys,replays,probes,anchor_rows,singleton_ids,boundary_ids,active_scar_profiles,absorbed_keys,reused_keys,grouped_members,extra_ids,factor_bytes,rows,fingerprint\n";
    for(int j=7;j<argc;++j){
        U64 start=now(),pt=0;auto w=read_binary<U32>(argv[j]);Stats st=static_stats;
        if(w.size()!=(storing||opening?saved.eligible.size():size_t(s.m)))throw std::invalid_argument("bank length");
        auto answer=[&](){
            if(storing||opening){auto ts=now();auto a=saved.project(w);pt=now()-ts;return a;}
            if(mode=="DELTA")return incremental(s,w,st);
            if(mode!="ROW"&&mode!="QROW"&&mode!="SET"&&mode!="ANCHOR"&&mode!="ABSORB"&&mode!="UNSAFE"&&mode!="TRIE"&&mode!="IMPLICIT"&&mode!="IMPLICIT-ABS")throw std::invalid_argument("mode");
            Builder b(s,st,mode!="ROW",(mode=="ABSORB"||mode=="IMPLICIT-ABS"));auto f=b.build(w,mode);
            auto ts=now();auto a=f.project(w);pt=now()-ts;return a;
        }();
        auto [hash,nonempty]=answer.finish(prefix=="-"?"-":prefix+std::to_string(j-7)+".csv");
        std::cout<<std::filesystem::path(argv[j]).filename().string()<<','<<base_rows<<','<<clauses<<','<<witnesses<<','<<load_ns<<','<<compile_ns<<','<<build_ns<<','<<open_ns<<','<<disk<<','<<now()-start<<','<<st.single<<','<<st.join<<','<<st.replay<<','<<pt<<','<<st.groups<<','<<st.relevant<<','<<st.keys<<','<<st.replays<<','<<st.probes<<','<<st.anchor_rows<<','<<st.singleton_rows<<','<<st.boundary_entries<<','<<st.nscar<<','<<st.absorbed<<','<<st.grouped_pairs<<','<<st.class_members<<','<<st.extra_ids<<','<<st.factor_bytes<<','<<nonempty<<','<<hash<<'\n';
    }
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}
