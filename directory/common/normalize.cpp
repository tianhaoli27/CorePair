// Normalize the pinned simple undirected graph in memory, preserving numeric vertex order.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <iostream>
#include <zlib.h>
#include <sys/resource.h>
#include <stdexcept>
using U=uint32_t;
struct Edge {U a,b;bool operator==(const Edge&) const=default;bool operator<(const Edge& e) const{return a==e.a ? b<e.b : a<e.a;}};
int main(int argc,char**argv){
 if(argc!=5)return 2;
 gzFile in=gzopen(argv[1],"rb"); if(!in)return 3;
 gzbuffer(in,1<<19);
 std::vector<Edge> es;es.reserve(strtoull(argv[4],nullptr,10));
 std::vector<unsigned char> has;
 char buf[4096];size_t records=0;
 while(gzgets(in,buf,sizeof(buf))){
   if(*buf=='#'||*buf=='%')continue;
   char*e=buf; auto a=strtoul(buf,&e,10); if(e==buf)continue;
   auto p=e;auto b=strtoul(e,&e,10);if(e==p||a>50000000||b>50000000)throw std::runtime_error("bad input");
   records++;
   if(a==b)continue;
   if(a>b)std::swap(a,b);
   if(b>=has.size())has.resize(b+1);
   has[a]=has[b]=1; es.push_back({U(a),U(b)});
 }
 if(gzclose(in)!=Z_OK)return 4;
 std::vector<U> ids,rank(has.size());
 for(U i=0;i<has.size();i++)if(has[i]){rank[i]=ids.size();ids.push_back(i);}
 std::sort(es.begin(),es.end()); es.erase(std::unique(es.begin(),es.end()),es.end());
 for(auto&[a,b]:es){a=rank[a];b=rank[b];}
 auto save=[](auto&v,const char*name){FILE*f=fopen(name,"wb"); if(!f||fwrite(v.data(),sizeof(v[0]),v.size(),f)!=v.size()||fclose(f)!=0)throw std::runtime_error("write failed");};
 save(es,argv[2]);save(ids,argv[3]);
 rusage z{};getrusage(RUSAGE_SELF,&z);
 std::cout<<"{\"rows\":"<<records<<",\"n\":"<<ids.size()<<",\"m\":"<<es.size()<<",\"normalize_rss_kib\":"<<z.ru_maxrss<<"}\n";
}
