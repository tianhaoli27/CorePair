#include "view.hpp"
#include <sstream>
using namespace wf;
using Bytes=vector<unsigned char>;
// Direct synchronous greatest fixed point on original directed arcs. State bits
// are R0 and R1; the third temporary bit denotes a negative witness into R0.
Bytes fixed(const Raw& g,int a,int b,bool nested){
 Bytes rows(g.n,nested?3:1),next(g.n);
 for(;;){std::fill(next.begin(),next.end(),0);
  if(nested){for(int i=0;i<int(g.edges.size());++i)if(i!=a&&i!=b){auto e=g.edges[i];if(e.type==1)next[e.u]|=rows[e.v];else next[e.u]|=(rows[e.v]&1)<<2;}
   for(auto& x:next)x=(x&1)|((x&6)==6?2:0);
  }else{for(int i=0;i<int(g.edges.size());++i)if(i!=a&&i!=b){auto e=g.edges[i];next[e.u]|=rows[e.v];}}
  if(next==rows)return rows;rows.swap(next);
 }
}
Ints diff(const Bytes& base,const Bytes& cur,int roles){Ints lost;for(int t=0;t<roles;++t)for(int i=0;i<int(base.size());++i)if((base[i]&~cur[i])&(1<<t))lost.push_back(t*int(base.size())+i);return lost;}
int main(int argc,char** argv)try{
 if(argc!=6)throw std::runtime_error("raw n nested|outcycle requests.csv output");auto g=read_graph(argv[1],std::stoi(argv[2]),false);bool nested=string(argv[3])=="nested";auto base=fixed(g,-1,-1,nested);
 std::map<int,Ints> cache;std::ifstream in(argv[4]);std::ofstream out(argv[5],std::ios::binary);string line;std::getline(in,line);int count=0;U64 total=0;
 while(std::getline(in,line)){std::replace(line.begin(),line.end(),',',' ');std::istringstream r(line);int id,a,b;r>>id>>a>>b;if(!r||a==b)throw std::logic_error("request");
  for(int e:{a,b})if(!cache.count(e))cache[e]=diff(base,fixed(g,e,-1,nested),nested?2:1);
  auto lost=diff(base,fixed(g,a,b,nested),nested?2:1);U32 head[]={U32(a),U32(b),U32(lost.size())};out.write((char*)head,12);
  for(int row:lost){U32 kind=!(has(cache[a],row)||has(cache[b],row));U32 item=2*row+kind;out.write((char*)&item,4);}
  ++count;total+=lost.size();
 }
 std::cout<<"{\"pairs\":"<<count<<",\"single_recomputations\":"<<cache.size()<<",\"row_kinds\":"<<total<<"}\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
