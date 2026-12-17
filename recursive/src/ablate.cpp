#include "store.hpp"
using namespace wf;
int main(int argc,char** argv)try{
 if(argc!=9)throw std::runtime_error("mode graph n view bank export|- profile index|-");
 string mode=argv[1];auto begin=now();auto raw=read_graph(argv[2],std::stoi(argv[3]),false);auto loaded=now();auto s=compile_sim(raw,pattern(argv[4]));auto compiled=now();
 auto w=read_binary<U32>(argv[5]);if(w.size()!=size_t(s.m))throw std::runtime_error("bank size");
 Stats st;Builder b(s,st,mode!="NONE",false);b.implicit=true;b.quiet.assign(s.m,0);b.only_empty_scar=mode=="BIT";b.ignore_retained_witnesses=mode=="NAIVE";b.measure_signature=std::stoi(argv[7])!=0;
 auto a=now();b.profile(w);auto prof=now();b.join("IMPLICIT");b.quiet_join();auto joined=now();b.replay();auto done=now();
 auto out=b.index.project(w);auto [hash,n]=out.finish(argv[6]);if(string(argv[8])!="-")save(b.index,argv[8]);auto end=now();
 std::cout<<"load_ns,compile_ns,profile_ns,join_ns,replay_ns,query_ns,scar_ns,map_ns,scar_bytes,scar_ids,temp_bytes,map_keys,active_inputs,active_classes,scar_nonempty,replays,keys,base_rows,witnesses,rows,fingerprint\n"
  <<loaded-begin<<','<<compiled-loaded<<','<<prof-a<<','<<joined-prof<<','<<done-joined<<','<<end-compiled<<','<<b.scar_ns<<','<<b.dictionary_ns<<','<<b.retained_scar_bytes<<','<<b.retained_scar_ids<<','<<b.largest_temp<<','<<b.dictionary_keys<<','<<b.active_inputs<<','<<b.active_classes<<','<<st.nscar<<','<<st.replays<<','<<st.keys<<','<<std::accumulate(s.base.begin(),s.base.end(),0)<<','<<s.ws.size()<<','<<n<<','<<hash<<'\n';
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
