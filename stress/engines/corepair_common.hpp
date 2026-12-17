// The following definitions are verbatim from the pinned CorePair SERIAL serial engine.
#pragma once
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
