#include "cost.hpp"
#include <iomanip>
using namespace cost;
int main(int argc,char** argv)try{
 if(argc!=7)throw std::runtime_error("mode graph n view bank export|-");
 auto begin=now();
 auto raw=read_graph(argv[2],std::stoi(argv[3]),false);auto loaded=now();
 auto s=compile_sim(raw,pattern(argv[4]));auto compiled=now();
 auto w=read_binary<U32>(argv[5]);if(w.size()!=size_t(s.m))throw std::runtime_error("bank size");
 Stats st;Builder b(s,st,false,false);auto setup=now();
 auto d=choose(b,w,argv[1]);auto prof=now();
 b.join("IMPLICIT");b.quiet_join();auto joined=now();
 b.replay();auto done=now();auto out=b.index.project(w);auto [hash,n]=out.finish(argv[6]);auto end=now();
 std::cout<<"load_ns,compile_ns,setup_ns,profile_ns,gate_probe_ns,join_ns,replay_ns,project_ns,query_ns,compact,active,classes,dictionary,keys,rows,base_rows,witnesses,hash,sampled,duplicates,partners,saved2,group,gate,budget,cutoff\n"
 <<loaded-begin<<','<<compiled-loaded<<','<<setup-compiled<<','<<prof-setup<<','<<d.duration_ns<<','<<joined-prof<<','<<done-joined<<','<<end-done<<','<<end-compiled<<','<<d.open<<','<<b.active_inputs<<','<<b.active_classes<<','<<b.dictionary_keys<<','<<st.keys<<','<<n<<','<<std::accumulate(s.base.begin(),s.base.end(),0)<<','<<s.ws.size()<<','<<hash<<','<<d.sampled<<','<<d.duplicates<<','<<d.partners<<','<<U64(2*d.saved)<<','<<d.group<<','<<d.gate<<','<<d.budget<<','<<d.cutoff<<'\n';
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}

