#define COUNT_SUPPORT
#include "residual.hpp"
int main(int argc,char**argv)try{
 if(argc!=4)throw std::runtime_error("graph n weights");
 auto g=wf::read_graph(argv[1],std::stoi(argv[2]),false);RoleStore s(g,wf::pattern("outcycle"));
 auto w=wf::read_binary<wf::U32>(argv[3]);residual::Counters c;residual::build(s,w,c);
 std::cout<<"{\"visits\":"<<c.support_visits<<",\"guards\":"<<c.guards<<",\"replays\":"<<c.replays<<"}\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
