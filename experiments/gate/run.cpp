#include "gate.hpp"
using namespace pilot;
int main(int argc,char** argv)try{
 if(argc!=7)throw std::runtime_error("mode graph n view bank export|-");
 string mode=argv[1];
 Mode route;
 if(mode=="NONE")route=Mode::Plain;
 else if(mode=="BIT")route=Mode::Bit;
 else if(mode=="GATE")route=Mode::Adaptive;
 else if(mode=="FORCE")route=Mode::Force;
 else throw std::runtime_error("bad mode");
 auto begin=now();
 auto raw=read_graph(argv[2],std::stoi(argv[3]),false);auto loaded=now();
 auto s=compile_sim(raw,pattern(argv[4]));auto compiled=now();
 auto w=read_binary<U32>(argv[5]);if(w.size()!=size_t(s.m))throw std::runtime_error("bank size");
 Stats st;Builder b(s,st,false,false);auto setup=now();
 auto d=profile(b,w,route);auto prof=now();
 b.join("IMPLICIT");b.quiet_join();auto joined=now();
 b.replay();auto done=now();auto out=b.index.project(w);auto [hash,n]=out.finish(argv[6]);auto end=now();
 std::cout<<"load_ns,compile_ns,setup_ns,profile_ns,gate_probe_ns,join_ns,replay_ns,project_ns,query_ns,compact,upper,active,classes,dictionary,keys,rows,base_rows,witnesses,hash\n"
 <<loaded-begin<<','<<compiled-loaded<<','<<setup-compiled<<','<<prof-setup<<','<<d.cost<<','<<joined-prof<<','<<done-joined<<','<<end-done<<','<<end-compiled<<','<<d.open<<','<<d.upper<<','<<b.active_inputs<<','<<b.active_classes<<','<<b.dictionary_keys<<','<<st.keys<<','<<n<<','<<std::accumulate(s.base.begin(),s.base.end(),0)<<','<<s.ws.size()<<','<<hash<<'\n';
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
