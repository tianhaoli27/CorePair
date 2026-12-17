#include "residual.hpp"
using namespace wf;
int main(int argc,char** argv)try{
 if(argc!=8)throw std::runtime_error("native-residual mode raw n view index prefix weights");auto t=now();auto g=read_graph(argv[2],std::stoi(argv[3]),false);auto a=now();RoleStore r(g,pattern(argv[4]));auto b=now();auto w=read_binary<U32>(argv[7]);residual::Counters c;auto f=residual::build(r,w,c);auto ans=f.project(w);string p=argv[6];auto [h,z]=ans.finish(p=="-"?"-":p+"0.csv");
 std::cout<<"load_ns,compile_ns,query_ns,active_inputs,guards,probes,witness_checks,replays,stored_exit_ids,rows,fingerprint\n"<<a-t<<','<<b-a<<','<<now()-b<<','<<c.singles<<','<<c.guards<<','<<c.probes<<','<<c.checks<<','<<c.replays<<','<<c.stored_exit_ids<<','<<z<<','<<h<<'\n';
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
