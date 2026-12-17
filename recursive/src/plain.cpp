#include "pairs.hpp"
using namespace wf;
int main(int argc,char** argv)try{
    if(argc<8)throw std::runtime_error("IMPLICIT0 RAW N VIEW - PREFIX POLICY...");
    auto start=now();auto raw=read_graph(argv[2],std::stoi(argv[3]),false);auto loaded=now();auto s=compile_sim(raw,pattern(argv[4]));auto ready=now();
    std::cout<<"policy,load_ns,compile_ns,query_ns,groups,keys,replays,rows,fingerprint\n";
    for(int j=7;j<argc;++j){auto b=now();auto w=read_binary<U32>(argv[j]);Stats st;Builder build(s,st,false,false);auto f=build.build(w,"IMPLICIT");auto a=f.project(w);
        string prefix=argv[6];auto [h,n]=a.finish(prefix=="-"?"-":prefix+std::to_string(j-7)+".csv");
        std::cout<<std::filesystem::path(argv[j]).filename().string()<<','<<loaded-start<<','<<ready-loaded<<','<<now()-b<<','<<st.groups<<','<<st.keys<<','<<st.replays<<','<<n<<','<<h<<'\n';
    }
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
