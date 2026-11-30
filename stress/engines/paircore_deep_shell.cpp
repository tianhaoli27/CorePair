// Exact fixed-k resilience against two independent, distinct edge removals.
// Edge format: pairs of little-endian uint32 in an undirected simple graph.
#include <algorithm>
#include <array>
#include <cstdlib>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <filesystem>
#include <functional>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>
#include <sys/resource.h>
using std::vector;
using u64=uint64_t;
using Wide=unsigned __int128;
using Clock=std::chrono::steady_clock;
double clock_s(){return std::chrono::duration<double>(Clock::now().time_since_epoch()).count();}
std::string dec(Wide n){if(!n)return "0";std::string s;while(n){s.push_back('0'+(n%10));n/=10;}std::reverse(s.begin(),s.end());return s;}
Wide c2(u64 a){return a<2?0:Wide(a)*(a-1)/2;}
struct Edge{int u,v;};
struct Arc{int v,e;};
struct Graph{
  int n=0;
  vector<Edge> edge;
  vector<int> off;
  vector<Arc> arc;
  Graph(vector<Edge> es,int nv):n(nv),edge(std::move(es)),off(nv+1),arc(2*edge.size()){
    for(auto [u,v]:edge){++off[u+1];++off[v+1];}
    std::partial_sum(off.begin(),off.end(),off.begin());
    auto ptr=off;
    for(int e=0;e<(int)edge.size();++e){auto [u,v]=edge[e];arc[ptr[u]++]={v,e};arc[ptr[v]++]={u,e};}
  }
  int degree(int v)const{return off[v+1]-off[v];}
  template<class F> void each(int u,F f)const{for(int i=off[u];i<off[u+1];++i)f(arc[i]);}
};
struct DSU{vector<int> p;explicit DSU(int n):p(n,-1){}int root(int x){return p[x]<0?x:p[x]=root(p[x]);}
  void join(int a,int b){a=root(a);b=root(b);if(a==b)return;if(p[a]>p[b])std::swap(a,b);p[a]+=p[b];p[b]=a;}};
Graph induced_core(const Graph& g,int k,vector<int>& old_ids){
  vector<int>d(g.n),q,keep(g.n,-1);for(int i=0;i<g.n;i++){d[i]=g.degree(i);if(d[i]<k)q.push_back(i);}
  for(size_t j=0;j<q.size();j++)g.each(q[j],[&](Arc a){if(--d[a.v]==k-1)q.push_back(a.v);});
  int n=0;for(int i=0;i<g.n;i++)if(d[i]>=k){keep[i]=n++;old_ids.push_back(i);}
  vector<Edge> es;for(auto [u,v]:g.edge)if(keep[u]>=0&&keep[v]>=0)es.push_back({keep[u],keep[v]});
  return Graph(std::move(es),n);
}
// The live vertices at threshold k+2 survive every pair of edge failures.
struct DeepScreen {
  u64 vertices = 0;
  u64 internal_edges = 0;
  vector<int> retained_edges;
};
DeepScreen screen_interior(const Graph& g, int k) {
  const long long threshold = static_cast<long long>(k) + 2;
  vector<int> degree(g.n), queue;
  for (int u = 0; u < g.n; ++u) {
    degree[u] = g.degree(u);
    if (degree[u] < threshold) queue.push_back(u);
  }
  for (size_t i = 0; i < queue.size(); ++i) {
    g.each(queue[i], [&](Arc a) {
      if (degree[a.v] >= threshold && --degree[a.v] < threshold) queue.push_back(a.v);
    });
  }
  DeepScreen out;
  out.vertices = g.n - queue.size();
  for (int e = 0; e < static_cast<int>(g.edge.size()); ++e) {
    auto [u, v] = g.edge[e];
    if (degree[u] >= threshold && degree[v] >= threshold) ++out.internal_edges;
    else out.retained_edges.push_back(e);
  }
  return out;
}
struct Record{int node;vector<int> unavailable;};
struct Scenario{int edge,weight;vector<int> fell;vector<Record> boundary;
  explicit Scenario(int e,int w=0):edge(e),weight(w){}
};
struct Simulator{
  const Graph& g;int k;u64 epoch=0;vector<u64> stamp,dead;vector<int> loss,queue;
  Simulator(const Graph& gr,int threshold):g(gr),k(threshold),stamp(g.n),dead(g.n),loss(g.n){}
  const vector<int>& run(int e,int f){
    ++epoch;queue.clear();
    auto decrement=[&](int u){
      if(stamp[u]!=epoch){stamp[u]=epoch;loss[u]=0;}
      if(++loss[u]==g.degree(u)-k+1){dead[u]=epoch;queue.push_back(u);}
    };
    for(int a:{e,f})if(a!=-1){decrement(g.edge[a].u);decrement(g.edge[a].v);}
    for(size_t j=0;j<queue.size();j++)g.each(queue[j],[&](Arc a){if(a.e!=e&&a.e!=f&&dead[a.v]!=epoch)decrement(a.v);});
    return queue;
  }
  void profile(Scenario& sc){
    sc.fell=run(sc.edge,-1);std::sort(sc.fell.begin(),sc.fell.end());
    vector<std::pair<int,int>> missing;
    for(int u:sc.fell)g.each(u,[&](Arc a){if(dead[a.v]!=epoch)missing.emplace_back(a.v,u);});
    auto [u,v]=g.edge[sc.edge];
    if(dead[u]!=epoch&&dead[v]!=epoch){missing.emplace_back(u,v);missing.emplace_back(v,u);}
    std::sort(missing.begin(),missing.end());
    for(auto [x,y]:missing){if(sc.boundary.empty()||sc.boundary.back().node!=x)sc.boundary.push_back({x,{}});sc.boundary.back().unavailable.push_back(y);}
  }
};
int overlap(const vector<int>&a,const vector<int>&b){int n=0;size_t i=0,j=0;while(i<a.size()&&j<b.size()){if(a[i]<b[j])++i;else if(b[j]<a[i])++j;else{++i;++j;++n;}}return n;}
bool witnesses(const Record&a,const Record&b,int slack){int sum=a.unavailable.size()+b.unavailable.size();return sum>slack && sum-overlap(a.unavailable,b.unavailable)>slack;}
struct Entry{int group;const Record* record;};
u64 key(int a,int b){return (u64(std::min(a,b))<<32)|unsigned(std::max(a,b));}
struct Result{Wide total=0,extra=0;u64 pairs=0,witnesses=0,scans=0,silent_synergy=0,group_pairs=0,max_extra=0,replays=0,stars=0;vector<u64> node;};
using Sink=std::function<void(int,int,int)>;
using StarSink=std::function<void(int,const vector<int>&,const vector<int>&)>;
Result evaluate(const Graph&g,int k,const vector<Scenario>&gs,const vector<int>&edges,const std::string& mode,Wide base,const Sink& emit,const StarSink& star_emit){
  Result out;Simulator sim(g,k);
  out.node.resize(g.n);
  auto correct=[&](int i,int j){
    auto &a=gs[i],&b=gs[j];
    int union_size=a.fell.size()+b.fell.size()-overlap(a.fell,b.fell);
    const auto& all=sim.run(a.edge,b.edge);
    int x=int(all.size())-union_size;
    if(x<=0)throw std::logic_error("witness without excess");
    u64 weight=u64(a.weight)*b.weight;
    out.extra+=Wide(x)*weight;out.pairs+=weight;++out.group_pairs;++out.replays;
    out.max_extra=std::max(out.max_extra,u64(x));if(a.fell.empty()&&b.fell.empty())out.silent_synergy+=weight;
    for(int v:all)if(!std::binary_search(a.fell.begin(),a.fell.end(),v)&&!std::binary_search(b.fell.begin(),b.fell.end(),v)){
      out.node[v]+=weight;if(emit)emit(i,j,v);
    }
  };
  if(mode=="brute"){
    for(size_t i=0;i<edges.size();i++)for(size_t j=i+1;j<edges.size();j++){
      const auto& all=sim.run(edges[i],edges[j]);out.total+=all.size();for(int v:all)++out.node[v];
    }
    return out;
  }
  if(mode=="scan"){
    for(int i=0;i<(int)gs.size();i++)for(int j=i+1;j<(int)gs.size();j++){
      const auto &a=gs[i].boundary,&b=gs[j].boundary;size_t u=0,v=0;
      while(u<a.size()&&v<b.size()){
        ++out.scans;
        if(a[u].node<b[v].node)++u;else if(b[v].node<a[u].node)++v;
        else if(witnesses(a[u],b[v],g.degree(a[u].node)-k)){correct(i,j);++out.witnesses;break;}
        else {++u;++v;}
      }
    }
  }else if(mode=="index"||mode=="overlap"||mode=="indexstar"){
    vector<vector<Entry>> list(g.n);
    for(int i=0;i<(int)gs.size();i++)for(const auto&r:gs[i].boundary)list[r.node].push_back({i,&r});
    std::unordered_set<u64> touched;
    for(int v=0;v<g.n;v++){
      auto &items=list[v];int slack=g.degree(v)-k;
      if(items.size()<2)continue;
      if(mode!="overlap"){
        int largest=0,second=0;
        for(const Entry& e:items){int s=e.record->unavailable.size();if(s>=largest){second=largest;largest=s;}else if(s>second)second=s;}
        if(largest+second<=slack)continue;
        std::sort(items.begin(),items.end(),[&](const auto&a,const auto&b){
          auto x=a.record->unavailable.size(),y=b.record->unavailable.size();
          if(x!=y)return x>y;
          return mode=="indexstar"&&!gs[a.group].fell.empty()&&gs[b.group].fell.empty();
        });
        if(mode=="indexstar"&&slack==1){
          vector<int> silent;
          for(auto it=items.rbegin();it!=items.rend()&&gs[it->group].fell.empty();++it){
            if(gs[it->group].weight!=1||it->record->unavailable.size()!=1)throw std::logic_error("invalid silent event");
            silent.push_back(it->group);
          }
          if(silent.size()>=2){
            const auto& gone=sim.run(gs[silent[0]].edge,gs[silent[1]].edge);
            u64 count=c2(silent.size());
            out.extra+=Wide(gone.size())*count;out.pairs+=count;out.silent_synergy+=count;
            out.group_pairs+=count;out.witnesses+=count;++out.replays;++out.stars;
            out.max_extra=std::max(out.max_extra,u64(gone.size()));for(int vtx:gone)out.node[vtx]+=count;
            if(star_emit)star_emit(v,silent,gone);
          }
        }
      }
      for(size_t i=0;i<items.size();i++){
       if(mode=="indexstar"&&gs[items[i].group].fell.empty())break;
       for(size_t j=i+1;j<items.size();j++){
        auto ai=items[i],aj=items[j];
        if(mode!="overlap"&&(int)(ai.record->unavailable.size()+aj.record->unavailable.size())<=slack)break;
        ++out.scans;
        if(witnesses(*ai.record,*aj.record,slack)){++out.witnesses;touched.insert(key(ai.group,aj.group));}
       }
      }
    }
    for(u64 id:touched)correct(id>>32,id&0xffffffffu);
  }else throw std::invalid_argument("unknown mode");
  out.total=base+out.extra;return out;
}
int main(int argc,char** argv){
 if(argc!=7){std::cerr<<"paircore edges.u32 k bank seed mode reps\n";return 2;}
 int k=std::stoi(argv[2]),bank=std::stoi(argv[3]),seed=std::stoi(argv[4]),reps=std::stoi(argv[6]);std::string mode=argv[5];
 if(bank!=0||mode!="indexstar"||k<1||std::getenv("PAIRCORE_FACTORS")){
   std::cerr<<"Deep-shell control accepts k>=1, full bank (0), indexstar and optional PAIRCORE_NODES only.\n";
   return 2;
 }
 double load=clock_s();std::ifstream in(argv[1],std::ios::binary|std::ios::ate);if(!in)return 3;
 auto sz=in.tellg();if(sz%8!=0)return 4;in.seekg(0);vector<Edge> es(size_t(sz)/8);in.read((char*)es.data(),sz);
 int n=0;for(auto [u,v]:es)n=std::max(n,1+std::max(u,v));Graph full(std::move(es),n);double before=clock_s();
 vector<int> old_ids;Graph g=induced_core(full,k,old_ids);double core_done=clock_s();
 DeepScreen shell=screen_interior(g,k);
 const vector<int>& edges=shell.retained_edges;
 double selected=clock_s();u64 B=g.edge.size();
 std::cout<<"rep,k,seed,vertices,edges,core_v,core_e,bank,groups,profile_items,total_pairs,base,extra,total,synergy_pairs,witness_hits,join_scans,load_s,core_s,profile_s,query_s,including_core_s,mode,single_loss,overlap_loss,silent_scenarios,both_silent_synergy_pairs,zero_loss_pairs,union_only_nonempty_pairs,corrected_group_pairs,max_extra,a0_bpos_vertices,a0_bpos_mass,a_pos_vertices,b_pos_vertices,first_order_coefficient,second_order_positive,second_order_negative,global_all_edges_total,maxrss_kib,joint_replays,silent_star_count,selection_s,result_finalize_s,all_in_s,answer_fingerprint,deep_vertices,inert_edges,profiled_bank,certify_s\n";
 for(int rep=0;rep<reps;rep++){
   double st=clock_s();DSU d(g.n);
   const char* folder=std::getenv("PAIRCORE_FACTORS");
   std::ofstream member_file,single_file,extra_file,star_groups,star_nodes;
   if(folder&&rep==0){
     std::filesystem::create_directories(folder);auto path=std::filesystem::path(folder);
     member_file.open(path/"edges.csv");single_file.open(path/"single.csv");extra_file.open(path/"extra.csv");
     if(!extra_file||!single_file||!member_file)throw std::runtime_error("factor file open failed");
     member_file<<"core_edge,u,v,group\n";single_file<<"group,vertex\n";extra_file<<"group1,group2,vertex\n";
     star_groups.open(path/"star_groups.csv");star_groups<<"center,group\n";
     star_nodes.open(path/"star_nodes.csv");star_nodes<<"center,vertex\n";
   }
   vector<Scenario> groups;std::unordered_map<int,int> group;vector<u64> tails(g.n);
   Simulator sim(g,k);u64 footprint=0,silent=shell.internal_edges;Wide base=0,single=0,neg=0;
   if(mode!="brute"){
     for(auto [u,v]:g.edge)if(g.degree(u)==k&&g.degree(v)==k)d.join(u,v);
     for(int e:edges){auto [u,v]=g.edge[e];int id=g.degree(u)==k?d.root(u):(g.degree(v)==k?d.root(v):-1);
       int group_id=groups.size();
       if(id>=0){auto [it,fresh]=group.emplace(id,group_id);if(fresh)groups.emplace_back(e);group_id=it->second;groups[group_id].weight++;}
       else groups.emplace_back(e,1);
       if(member_file.is_open())member_file<<e<<','<<old_ids[u]<<','<<old_ids[v]<<','<<group_id<<'\n';
     }
     for(int i=0;i<(int)groups.size();i++){auto& sc=groups[i];sim.profile(sc);for(int v:sc.fell){tails[v]+=sc.weight;if(single_file.is_open())single_file<<i<<','<<old_ids[v]<<'\n';}footprint+=sc.boundary.size();if(sc.fell.empty())silent+=sc.weight;}
   } else {
     for(int e:edges){const auto& gone=sim.run(e,-1);if(gone.empty())++silent;for(int v:gone)++tails[v];}
   }
   for(u64 count:tails){base+=c2(B)-c2(B-count);single+=count;neg+=c2(count);}

   Sink emit;
   if(extra_file.is_open())emit=[&](int a,int b,int v){extra_file<<std::min(a,b)<<','<<std::max(a,b)<<','<<old_ids[v]<<'\n';};
   StarSink star_emit;
   if(star_nodes.is_open())star_emit=[&](int v,const vector<int>& groups,const vector<int>& gone){
     for(int group:groups)star_groups<<old_ids[v]<<','<<group<<'\n';
     for(int u:gone)star_nodes<<old_ids[v]<<','<<old_ids[u]<<'\n';
   };
   double qstart=clock_s();Result res=evaluate(g,k,groups,edges,mode,base,emit,star_emit);
   if(extra_file.is_open()){extra_file.flush();single_file.flush();member_file.flush();star_groups.flush();star_nodes.flush();}
   double end=clock_s();
   u64 hidden=0,first_hit=0,second_hit=0;Wide hidden_mass=0,pos=0,negative=0;
   if(mode=="brute")res.extra=res.total-base;
   u64 digest=1469598103934665603ULL;
   std::ofstream nodes;
   if(const char* tmp=std::getenv("PAIRCORE_NODES")){nodes.open(tmp);nodes<<"vertex,d_core,a_single,b_union_correction,all_pair_losses\n";}
   for(int v=0;v<g.n;v++){
     Wide marginal=c2(B)-c2(B-tails[v]),bval=res.node[v];
     if(mode=="brute"){if(bval<marginal)throw std::logic_error("violated monotonicity");bval-=marginal;}
     digest^=u64(old_ids[v]);digest*=1099511628211ULL;digest^=tails[v];digest*=1099511628211ULL;digest^=u64(bval);digest*=1099511628211ULL;
     if(bval>0)++second_hit;
     if(tails[v]>0)++first_hit;
     if(tails[v]==0&&bval>0){++hidden;hidden_mass+=bval;}
     Wide lost=c2(tails[v]);if(bval>=lost)pos+=bval-lost;else negative+=lost-bval;
     if(nodes.is_open())nodes<<old_ids[v]<<','<<g.degree(v)<<','<<tails[v]<<','<<dec(bval)<<','<<dec(marginal+bval)<<'\n';
   }
   if(nodes.is_open())nodes.flush();
   double finalized=clock_s();
   struct rusage ru{};getrusage(RUSAGE_SELF,&ru);
   auto metric=[&](u64 number){return mode=="brute"?std::string():std::to_string(number);};
   Wide zero=c2(silent)-res.silent_synergy;
   std::cout<<rep<<','<<k<<','<<seed<<','<<n<<','<<full.edge.size()<<','<<g.n<<','<<g.edge.size()<<','<<B<<','<<groups.size()<<','<<footprint<<','<<dec(c2(B))<<','<<dec(base)<<','<<dec(res.extra)<<','<<dec(res.total)<<','<<metric(res.pairs)<<','<<metric(res.witnesses)<<','<<metric(res.scans)<<','<<before-load<<','<<core_done-before<<','<<qstart-st<<','<<end-qstart<<','<<end-st+core_done-before<<','<<mode<<','<<dec(single)<<','<<dec(neg)<<','<<silent<<','<<metric(res.silent_synergy)<<','<<(mode=="brute"?"":dec(zero))<<','<<(mode=="brute"?"":dec(c2(B)-zero-res.pairs))<<','<<metric(res.group_pairs)<<','<<metric(res.max_extra)<<','<<hidden<<','<<dec(hidden_mass)<<','<<first_hit<<','<<second_hit<<','<<dec(single)<<','<<dec(pos)<<','<<dec(negative)<<','<<(B==g.edge.size()?dec(res.total+Wide(full.edge.size()-g.edge.size())*single):"")<<','<<ru.ru_maxrss<<','<<(mode=="brute"?dec(c2(B)):dec(res.replays))<<','<<metric(res.stars)<<','<<selected-core_done<<','<<finalized-end<<','<<finalized-st+selected-load<<','<<digest<<','<<shell.vertices<<','<<shell.internal_edges<<','<<edges.size()<<','<<selected-core_done<<'\n';
 }
}
