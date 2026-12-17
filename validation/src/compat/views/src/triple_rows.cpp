#define main oracle_main
#include "oracle.cpp"
#undef main
int main(int argc,char** argv)try{
 if(argc!=8)throw std::runtime_error("graph n view e f g root");
 const auto graph=read_graph(argv[1],std::stoi(argv[2]),false);const auto n=graph.n;
 const int e=std::stoi(argv[4]),f=std::stoi(argv[5]),g=std::stoi(argv[6]),u=std::stoi(argv[7]);
 Direct oracle(graph,argv[3]);auto base=oracle.fixed();std::vector<std::pair<int,int>> tests{{e,-1},{f,-1},{g,-1},{e,g},{f,g}};
 std::cout<<"a,b,root_R0,root_R1,lost_rows,surviving_direct_witnesses\n";
 for(auto [a,b]:tests){auto live=oracle.fixed(a,b);int lost=0;for(int i=0;i<oracle.size;++i)lost+=base[i]&&!live[i];
  auto edge=graph.edges[a];int retained=0;for(auto t:oracle.p.arcs)if((!t.type||t.type==edge.type)&&live[t.u*n+edge.u]&&live[t.v*n+edge.v])++retained;
  std::cout<<a<<','<<b<<','<<int(live[u])<<','<<int(live[n+u])<<','<<lost<<','<<retained<<'\n';}
 return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
