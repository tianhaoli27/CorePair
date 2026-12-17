#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
#include <zlib.h>
using U=uint32_t;using L=uint64_t;
void put(std::ofstream& f,U v){f.write(reinterpret_cast<const char*>(&v),4);}
int main(int argc,char** argv)try{
 if(argc!=3)throw std::runtime_error("input.gz destination-directory");
 gzFile f=gzopen(argv[1],"rb");if(!f)throw std::runtime_error("gzip");gzbuffer(f,4U<<20);
 std::vector<L> arcs;arcs.reserve(30622564);std::vector<char> seen;char line[256];L rows=0,loops=0;
 while(gzgets(f,line,sizeof(line))){if(line[0]=='#')continue;char* end;U u=strtoul(line,&end,10),v=strtoul(end,&end,10);
  if(!u||!v)throw std::runtime_error("invalid source id");
  if(std::max(u,v)>=seen.size())seen.resize(size_t(std::max(u,v))+1);
  seen[u]=seen[v]=1;++rows;if(u==v){++loops;continue;}arcs.push_back((L(u)<<32)|v);}
 if(gzclose(f)!=Z_OK)throw std::runtime_error("gzip trailer");
 std::sort(arcs.begin(),arcs.end());auto last=std::unique(arcs.begin(),arcs.end());L dup=arcs.end()-last;arcs.erase(last,arcs.end());
 std::vector<U> ids,index(seen.size()),degree(seen.size());
 for(U i=0;i<seen.size();++i)if(seen[i]){index[i]=ids.size();ids.push_back(i);}
 for(L a:arcs)++degree[a>>32];
 std::filesystem::path dest=argv[2];std::filesystem::create_directories(dest);
 std::ofstream idfile(dest/"source-ids.u32",std::ios::binary),g(dest/"graph.db",std::ios::binary),w(dest/"unit.w",std::ios::binary);
 idfile.write(reinterpret_cast<char*>(ids.data()),4*ids.size());put(g,ids.size());put(g,arcs.size());
 for(U id:ids)put(g,degree[id]>=8);L high=0;
 for(L a:arcs){U u=a>>32,v=U(a);put(g,index[u]);put(g,index[v]);U t=degree[v]>=8?1:2;put(g,t);high+=t==1;put(w,1);}
 if(!idfile||!g||!w)throw std::runtime_error("output");
 std::cout<<"{\"raw_rows\":"<<rows<<",\"n\":"<<ids.size()<<",\"directed_arcs\":"<<arcs.size()<<",\"loops\":"<<loops<<",\"duplicates\":"<<dup<<",\"to_high_degree\":"<<high<<",\"outdegree_cut\":8}\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
