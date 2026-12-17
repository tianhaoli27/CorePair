#include "store.hpp"
#define WF_ROLE_LIBRARY
#include "role.cpp"
#include <random>
#include <set>
#include <sstream>
#include <iterator>
using namespace wf;
struct Request{int a,b;string type;};
const Ints empty;
const Ints& single(const Factors& f,int e){int g=f.group[e];return g<0?empty:f.single[g];}
const Ints& extra(const Factors& f,int e,int t){
 int a=f.group[e],b=f.group[t];if(a<0||b<0||a==b)return empty;
 auto k=key(a,b);auto it=std::lower_bound(f.keys.begin(),f.keys.end(),k,[](const PairFactor& p,U64 x){return key(p.a,p.b)<x;});
 return it!=f.keys.end()&&key(it->a,it->b)==k?f.extra[it->payload]:empty;
}
void pack(const Ints& ordinary,const Ints& excess,Ints& out){
 out.clear();auto i=ordinary.begin(),j=excess.begin();
 while(i!=ordinary.end()||j!=excess.end()){
  if(j==excess.end()||(i!=ordinary.end()&&*i<*j))out.push_back(2*(*i++));else out.push_back(2*(*j++)+1);
 }
}
void decode(const Factors& f,int e,int t,Ints& out,Ints& scratch){
 const auto &a=single(f,e),&b=single(f,t);scratch.clear();std::set_union(a.begin(),a.end(),b.begin(),b.end(),std::back_inserter(scratch));pack(scratch,extra(f,e,t),out);
}
struct Size{U64 facts=0,nonempty_pairs=0,row_tuples=0,bytes=0;};
U64 choose(U64 x){return x<2?0:x*(x-1)/2;}
Size cardinality(const Factors& f,const vector<U32>& ones){
 auto a=f.project(ones);Size s;vector<U64> mult(f.single.size());U64 silent=0;
 for(int e=0;e<int(ones.size());++e)if(ones[e]&&f.eligible[e]){++s.facts;int c=f.group[e];if(c>=0)++mult[c];silent+=single(f,e).empty();}
 s.nonempty_pairs=choose(s.facts)-choose(silent);for(auto p:f.keys)if(f.single[p.a].empty()&&f.single[p.b].empty())s.nonempty_pairs+=mult[p.a]*mult[p.b];
 for(int i=0;i<f.n;++i)s.row_tuples+=choose(s.facts)-choose(s.facts-U64(a.single[i].sum))+U64(a.excess[i]);
 s.bytes=16*s.nonempty_pairs+4*s.row_tuples+8;return s;
}
void write_result(std::ofstream& o,int e,int t,const Ints& rows){
 U32 v[3]={U32(e),U32(t),U32(rows.size())};o.write((char*)v,12);if(!rows.empty())o.write((char*)rows.data(),rows.size()*4);
}
U64 capbytes(const Factors& f){
 U64 sz=sizeof(f)+f.group.capacity()*sizeof(int)+f.eligible.capacity()+f.keys.capacity()*sizeof(PairFactor);
 for(const auto *v:{&f.single,&f.extra}){sz+=v->capacity()*sizeof(Ints);for(const auto& x:*v)sz+=x.capacity()*sizeof(int);}return sz;
}
vector<Request> make_queries(const Factors& f){
 vector<Ints> members(f.single.size());for(int e=0;e<int(f.group.size());++e)if(f.group[e]>=0)members[f.group[e]].push_back(e);
 std::map<string,vector<Request>> buckets;std::mt19937 rng(7117);std::set<U64> used;vector<Request> out;
 for(auto p:f.keys){int a=members[p.a].front(),b=members[p.b].front();int cnt=!f.single[p.a].empty()+int(!f.single[p.b].empty());string tag=cnt==2?"active-active":cnt==1?"active-quiet":"quiet-quiet";buckets[tag].push_back({a,b,tag});}
 for(int i=0;i<int(members.size());++i)if(members[i].size()>1&&!f.single[i].empty())buckets["same-class"].push_back({members[i][0],members[i][1],"same-class"});
 for(int i=0;i<12000;++i){int a=rng()%f.group.size(),b=rng()%f.group.size();if(a==b||!extra(f,a,b).empty())continue;
  string tag=single(f,a).empty()&&single(f,b).empty()?"empty":"covered";buckets[tag].push_back({a,b,tag});}
 for(auto& [type,qs]:buckets){std::shuffle(qs.begin(),qs.end(),rng);int n=0;for(auto q:qs)if(used.insert(key(q.a,q.b)).second){out.push_back(q);if(++n==48)break;}}
 return out;
}
int main(int argc,char**argv)try{
 if(argc!=6)throw std::runtime_error("raw n index queries.csv spool_stem");string stem=argv[5];auto t=now();auto f=open_index(argv[3]);auto opened=now()-t;
 auto qs=make_queries(f);std::ofstream requests(argv[4]);requests<<"id,a,b,stratum\n";for(size_t i=0;i<qs.size();++i)requests<<i<<','<<qs[i].a<<','<<qs[i].b<<','<<qs[i].type<<'\n';requests.close();
 auto g=read_graph(argv[1],std::stoi(argv[2]),false);auto p=now();RoleStore role(g,pattern("nested"));auto built=now()-p;
 std::map<int,Ints> cached;auto c0=now();for(auto q:qs)for(int e:{q.a,q.b})if(!cached.count(e)){role.erase(e);auto v=role.lost;std::sort(v.begin(),v.end());cached.emplace(e,std::move(v));role.restore();}auto cachetime=now()-c0;
 Ints ans,tmp,u,v,ordinary,both,exc;for(auto* vec:{&ans,&tmp,&u,&v,&ordinary,&both,&exc})vec->reserve(f.n);
 auto replay=[&](int e,int h,bool pre){
  if(pre){u=cached.at(e);v=cached.at(h);role.erase(h);}
  else{role.erase(e);u=role.lost;role.restore();role.erase(h);v=role.lost;std::sort(u.begin(),u.end());std::sort(v.begin(),v.end());}
  role.erase(e);both=role.lost;std::sort(both.begin(),both.end());ordinary.clear();exc.clear();std::set_union(u.begin(),u.end(),v.begin(),v.end(),std::back_inserter(ordinary));
  std::set_difference(both.begin(),both.end(),ordinary.begin(),ordinary.end(),std::back_inserter(exc));pack(ordinary,exc,ans);
 };
 std::ofstream receipt(stem+".timings.csv");receipt<<"rep,id,stratum,mode,query_ns,reset_ns,rows\n";
 std::ofstream direct(stem+".role",std::ios::binary),factor(stem+".factor",std::ios::binary);std::mt19937 rng(7117);
 vector<Ints> expected(qs.size());for(size_t id=0;id<qs.size();++id){auto q=qs[id];replay(q.a,q.b,false);expected[id]=ans;role.restore();write_result(direct,q.a,q.b,ans);decode(f,q.a,q.b,ans,tmp);if(ans!=expected[id])throw std::logic_error("pair bytes");write_result(factor,q.a,q.b,ans);}
 Ints order(qs.size());std::iota(order.begin(),order.end(),0);
 for(int rep=0;rep<8;++rep){std::shuffle(order.begin(),order.end(),rng);for(int id:order){auto q=qs[id];for(int pos=0;pos<3;++pos){int mode=(rep+id+pos)%3;auto start=now();if(!mode)decode(f,q.a,q.b,ans,tmp);else replay(q.a,q.b,mode==2);auto end=now();U64 reset=0;if(mode){role.restore();reset=now()-end;}
  if(ans!=expected[id])throw std::logic_error("timed pair");if(rep)receipt<<rep<<','<<id<<','<<q.type<<','<<(mode==0?"INDEX":mode==1?"ROLE":"ROLE-CACHED")<<','<<end-start<<','<<reset<<','<<ans.size()<<'\n';}}}
 auto full=cardinality(f,vector<U32>(g.edges.size(),1));Ints sample;for(auto q:qs){sample.push_back(q.a);sample.push_back(q.b);if(sample.size()>=100)break;}std::sort(sample.begin(),sample.end());sample.erase(std::unique(sample.begin(),sample.end()),sample.end());
 vector<U32> weights(g.edges.size());for(int e:sample)weights[e]=1;auto small=cardinality(f,weights);std::ofstream mat(stem+".mat",std::ios::binary);U64 zero=0,pairs=0,rows=0;mat.write((char*)&zero,8);
 for(size_t a=0;a<sample.size();++a)for(size_t b=a+1;b<sample.size();++b){replay(sample[a],sample[b],false);role.restore();if(!ans.empty()){++pairs;rows+=ans.size();U64 z=key(sample[a],sample[b]);mat.write((char*)&z,8);mat.write((char*)&rows,8);mat.write((char*)ans.data(),4*ans.size());}}
 mat.close();if(small.nonempty_pairs!=pairs||small.row_tuples!=rows||small.bytes!=std::filesystem::file_size(stem+".mat"))throw std::logic_error("explicit materialization baseline");
 std::cout<<"{\"queries\":"<<qs.size()<<",\"open_ns\":"<<opened<<",\"role_build_ns\":"<<built<<",\"trace_cache_build_ns\":"<<cachetime<<",\"index_bytes\":"<<std::filesystem::file_size(argv[3])<<",\"resident_owned_capacity_bytes\":"<<capbytes(f)<<",\"nonempty_pairs\":"<<full.nonempty_pairs<<",\"pair_row_tuples\":"<<full.row_tuples<<",\"explicit_fixed_layout_bytes\":"<<full.bytes<<",\"materialized_sample_bank\":"<<sample.size()<<",\"actual_sample_bytes\":"<<small.bytes<<",\"mismatches\":0}\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
