#include "view.hpp"
#include <random>
using namespace wf;
int main(int argc,char** argv)try{
 if(argc!=5)throw std::runtime_error("graph n k directory");auto g=read_graph(argv[1],std::stoi(argv[2]),true);int k=std::stoi(argv[3]);
 vector<std::pair<int,int>> adj;adj.reserve(2*g.edges.size());for(auto a:g.edges){adj.emplace_back(a.u,a.v);adj.emplace_back(a.v,a.u);}
 CSR csr(g.n,adj);Ints deg(g.n),q;vector<char> live(g.n,1);for(int u=0;u<g.n;++u){deg[u]=csr[u].size();if(deg[u]<k){q.push_back(u);live[u]=0;}}
 for(size_t i=0;i<q.size();++i)for(int v:csr[q[i]])if(live[v]&&--deg[v]<k){q.push_back(v);live[v]=0;}
 Ints bank;for(int e=0;e<int(g.edges.size());++e)if(live[g.edges[e].u]&&live[g.edges[e].v])bank.push_back(e);
 std::mt19937_64 rng(7117);std::shuffle(bank.begin(),bank.end(),rng);std::filesystem::path p=argv[4];std::filesystem::create_directories(p);
 for(int kbank:{24,2048,4096}){vector<U32>w(g.edges.size());int sz=std::min<int>(kbank,bank.size());for(int i=0;i<sz;++i)w[bank[i]]=i%7==0?UINT32_MAX:1+(i*13+size_t(bank[i])*37)%251;
  std::ofstream f(p/("b"+std::to_string(kbank)+".w"),std::ios::binary);f.write((char*)w.data(),4*w.size());}
 std::cout<<"{\"eligible_edges\":"<<bank.size()<<",\"core_rows\":"<<g.n-q.size()<<"}\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
