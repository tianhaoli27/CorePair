#include "width.hpp"
#define WF_PATH_LIBRARY
#include "path.cpp"
int main(int argc,char** argv)try{
    if(argc<8)throw std::runtime_error("WIDTH|WIDTH0 RAW N VIEW - PREFIX POLICY...");
    auto start=now();string q=argv[4],mode=argv[1];bool core=q[0]=='k';auto g=read_graph(argv[2],std::stoi(argv[3]),core);auto load=now();
    auto s=core?compile_core(g,std::stoi(q.substr(1))):q=="path"?two_step(g):compile_sim(g,pattern(q));auto ready=now();
    std::cout<<"policy,load_ns,compile_ns,query_ns,group_ns,join_ns,replay_ns,groups,keys,replays,active_inputs,max_width,single_tests,active_quiet_tests,quiet_pair_tests,witness_checks,rows,fingerprint\n";
    for(int j=7;j<argc;++j){auto b=now();auto w=read_binary<U32>(argv[j]);if(w.size()!=size_t(s.m))throw std::logic_error("weights");
        Stats st;WidthStats ws;auto f=width_plan(s,w,mode=="WIDTH",st,ws);auto a=f.project(w);string prefix=argv[6];
        auto [h,n]=a.finish(prefix=="-"?"-":prefix+std::to_string(j-7)+".csv");
        std::cout<<std::filesystem::path(argv[j]).filename().string()<<','<<load-start<<','<<ready-load<<','<<now()-b<<','<<st.single<<','<<st.join<<','<<st.replay<<','<<st.groups<<','<<st.keys<<','<<st.replays<<','<<ws.active_inputs<<','<<ws.max_width<<','<<ws.single_tests<<','<<ws.active_quiet_tests<<','<<ws.quiet_pair_tests<<','<<ws.witness_checks<<','<<n<<','<<h<<'\n';}
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
