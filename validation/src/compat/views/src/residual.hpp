#pragma once
#define WF_ROLE_LIBRARY
#include "role.cpp"
#include "pairs.hpp"
namespace residual {
using namespace wf;
struct Counters{
#ifdef COUNT_SUPPORT
 U64 support_visits=0;
#endif
 U64 singles=0,guards=0,probes=0,checks=0,replays=0,stored_exit_ids=0;};
// A raw one-hop witness is (transition, data arc). It is disabled by a second
// deletion precisely when the arc disappears or its target role tuple exits.
inline Factors build(RoleStore& store,const vector<U32>& w,Counters& st){
 const auto& g=store.g;const int m=g.edges.size(),n=g.n;Factors f;
 f.n=store.live.size();f.eligible.assign(m,1);f.group.assign(m,-1);
 Ints reps;std::map<Ints,int> without_scar;vector<unsigned char> active(m,0);
 std::vector<Ints> exit_postings(f.n);
 for(int e=0;e<m;++e){
  if(!w[e]||!store.used[e])continue;
  auto edge=g.edges[e];bool hit=false;
  for(int h=0;h<int(store.p.arcs.size());++h){auto a=store.p.arcs[h];
   if(store.match(h,edge)&&store.live[a.u*n+edge.u]&&store.live[a.v*n+edge.v]&&store.count[h*n+edge.u]==1){hit=true;break;}}
  if(!hit)continue;
  ++st.singles;active[e]=1;store.erase(e);Ints lost=store.lost;std::sort(lost.begin(),lost.end());
  bool retained=false;for(int h=0;h<int(store.p.arcs.size());++h){auto a=store.p.arcs[h];if(store.match(h,edge)&&store.live[a.u*n+edge.u]&&store.live[a.v*n+edge.v]){retained=true;break;}}
  int i=f.single.size();bool add=true;if(!retained){auto [it,fresh]=without_scar.try_emplace(lost,i);i=it->second;add=fresh;}
  f.group[e]=i;if(add){for(int r:lost)exit_postings[r].push_back(i);st.stored_exit_ids+=lost.size();f.single.push_back(std::move(lost));reps.push_back(e);}store.restore();
 }
 const int na=f.single.size();auto quiet=[&](int e){if(f.group[e]<0){f.group[e]=f.single.size();f.single.emplace_back();reps.push_back(e);}return f.group[e];};
 std::unordered_set<U64> keys;Ints seen(store.count.size(),-1),support,other;const auto canon=[&](int i,int j){if(i!=j)keys.insert(key(i,j));};
 for(int i=0;i<na;++i){
  store.erase(reps[i]);
  for(int c:store.touched){
   if(seen[c]==i)continue;seen[c]=i;int h=c/n,u=c%n;auto tr=store.p.arcs[h];int owner=tr.u*n+u;if(!store.live[owner])continue;
   ++st.guards;support.clear();int best=-1;size_t score=SIZE_MAX;
   store.each_live_edge(h,u,[&](int e){
#ifdef COUNT_SUPPORT
    ++st.support_visits;
#endif
    support.push_back(e);size_t cost=exit_postings[tr.v*n+g.edges[e].v].size()+bool(w[e]);if(cost<score){score=cost;best=e;}});
   if(best<0)throw std::logic_error("invalid residual support");
   // An uncovered quiet candidate must be the sole remaining raw arc.
   if(support.size()==1&&w[best]&&!active[best])canon(i,quiet(best));
   if(!score)continue;
   other=exit_postings[tr.v*n+g.edges[best].v];if(active[best])other.push_back(f.group[best]);
   for(int j:other){
    if(j<=i||has(f.single[j],owner))continue;
    ++st.probes;bool covers=true;
    for(int e:support){++st.checks;if(reps[j]!=e&&!has(f.single[j],tr.v*n+g.edges[e].v)){covers=false;break;}}
    if(covers)canon(i,j);
   }
  }
  store.restore();
 }
 for(int h=0;h<int(store.p.arcs.size());++h)for(int u=0;u<n;++u)if(store.live[store.p.arcs[h].u*n+u]&&store.count[h*n+u]==2){
  int first=-1;store.each_live_edge(h,u,[&](int e){if(w[e]&&!active[e]){if(first<0)first=e;else canon(quiet(first),quiet(e));}});
 }
 vector<U64> ordered(keys.begin(),keys.end());std::sort(ordered.begin(),ordered.end());int old=-1;size_t l=0,t=0;
 for(U64 v:ordered){int a=v>>32,b=U32(v);
  if(a!=old){store.restore();store.erase(reps[a]);l=store.lost.size();t=store.touched.size();old=a;}
  store.erase(reps[b]);Ints x;for(size_t z=l;z<store.lost.size();++z)if(!has(f.single[b],store.lost[z]))x.push_back(store.lost[z]);
  if(x.empty())throw std::logic_error("false candidate");std::sort(x.begin(),x.end());f.keys.push_back({a,b,int(f.extra.size())});f.extra.push_back(std::move(x));++st.replays;store.restore(l,t,1);
 }
 store.restore();return f;
}
}
