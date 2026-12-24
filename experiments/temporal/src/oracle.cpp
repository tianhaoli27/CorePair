// Independent oracle: literal queue-based peeling, no factorization, no X14 headers.
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <set>
#include <string>
#include <tuple>
#include <vector>
using namespace std;
using U=uint64_t;
using V=vector<int>;
using Mask=vector<unsigned char>;
struct Graph{
 int n,k; vector<pair<int,int>> edge; vector<vector<pair<int,int>>> adj; Mask core; V deg;
 Graph(int n,int k,vector<pair<int,int>> es):n(n),k(k),edge(move(es)),adj(n),core(n,1),deg(n){
  for(int e=0;e<(int)edge.size();e++){auto[u,v]=edge[e];adj[u].push_back({v,e});adj[v].push_back({u,e});}
  V d(n);for(int v=0;v<n;v++)d[v]=adj[v].size();
  V q;for(int v=0;v<n;v++)if(d[v]<k){core[v]=0;q.push_back(v);}
  for(size_t i=0;i<q.size();i++)for(auto[v,e]:adj[q[i]])if(core[v]&&--d[v]<k){core[v]=0;q.push_back(v);}
  for(int u=0;u<n;u++)if(core[u])for(auto[v,e]:adj[u])deg[u]+=core[v];
 }
 V peel(int a,int b,const Mask& pin)const{
  V d=deg,q;Mask live=core;
  auto fail=[&](int v){if(live[v]&&!pin[v]&&d[v]<k){live[v]=0;q.push_back(v);}};
  for(int e:{a,b})if(e>=0){auto [u,v]=edge[e];assert(core[u]&&core[v]);--d[u];--d[v];}
  for(int e:{a,b})if(e>=0){auto[u,v]=edge[e];fail(u);fail(v);}
  for(size_t i=0;i<q.size();i++)for(auto [v,e]:adj[q[i]])if(e!=a&&e!=b&&live[v]){--d[v];fail(v);}
  return q;
 }
};
int main(int argc,char**argv){
 if(argc!=4){cerr<<"case.txt output-prefix case-name\n";return 2;}
 ifstream f(argv[1]);int n,m,k,B;f>>n>>m>>k>>B;vector<pair<int,int>> es(m);
 for(auto&[u,v]:es)f>>u>>v;
 V bank(B),held(B);for(int i=0;i<B;i++)f>>bank[i]>>held[i];assert(f&&B>=2);
 Graph g(n,k,es);Mask nopin(n,0);
 vector<Mask> single(B,Mask(n));vector<U>a(n),b(n),N(n),ha(n),hb(n),hN(n),direct(n),inc(n);
 for(int i=0;i<B;i++){
  auto[u,v]=es[bank[i]];assert(g.core[u]&&g.core[v]);inc[u]++;inc[v]++;
  for(int x:g.peel(bank[i],-1,nopin)){single[i][x]=1;a[x]++;ha[x]+=held[i];}
 }
 auto C2=[](U x){return x>1?x*(x-1)/2:0;};
 for(int x=0;x<n;x++)if(g.core[x]){
  if(g.deg[x]==k)direct[x]=C2(B)-C2(B-inc[x]);
  else if(g.deg[x]==k+1)direct[x]=C2(inc[x]);
 }
 // Store only nonempty heldout pair results; all other pairs cannot gain exits when pins added.
 struct Pair{int i,j;V loss;};vector<Pair> held_loss;
 U total_pair=0,held_pair=0,Q=0,hQ=0,held_hidden=0,held_hidden_prop=0,held_all=0,train_hidden=0,train_prop=0;
 U train_all=0, train_hidden_pairs=0,held_hidden_pairs=0;
 for(int i=0;i<B;i++)for(int j=i+1;j<B;j++){
  total_pair++;bool H=held[i]&&held[j];held_pair+=H;
  auto loss=g.peel(bank[i],bank[j],nopin);bool inter=false,hid=false;
  Mask lost(n,0);for(int x:loss)lost[x]=1;
  for(int x=0;x<n;x++)assert(!(single[i][x]||single[j][x])||lost[x]);
  for(int x:loss){N[x]++;train_all++;if(H){hN[x]++;held_all++;}
    if(!single[i][x]&&!single[j][x]){b[x]++;inter=true;if(H)hb[x]++;}
    if(a[x]==0){
      hid=true;train_hidden++;if(H)held_hidden++;
      int initial_degree=g.deg[x];for(int z:{bank[i],bank[j]}){auto[u,v]=es[z];initial_degree-=(x==u||x==v);}
      if(initial_degree>=k){train_prop++;if(H)held_hidden_prop++;}
    }
  }
  Q+=inter;hQ+=H&&inter;train_hidden_pairs+=hid;held_hidden_pairs+=H&&hid;
  if(H&&!loss.empty())held_loss.push_back({i,j,move(loss)});
 }
 string pref=argv[2],name=argv[3];
 int ncore=count(g.core.begin(),g.core.end(),1),hbank=accumulate(held.begin(),held.end(),0);
 ofstream train(pref+"_train.csv"),test(pref+"_held.csv");
 train<<"row,a,b,N\n";test<<"row,a,b,N\n";
 for(int x=0;x<n;x++){
   if(a[x]||b[x]) train<<x<<','<<a[x]<<','<<b[x]<<','<<N[x]<<'\n';
   if(ha[x]||hb[x]) test<<x<<','<<ha[x]<<','<<hb[x]<<','<<hN[x]<<'\n';
   assert(N[x]==C2(B)-C2(B-a[x])+b[x]);
   assert(hN[x]==C2(hbank)-C2(hbank-ha[x])+hb[x]);
 }
 U hidden_vertices=0,held_hidden_vertices=0;
 for(int x=0;x<n;x++){hidden_vertices+=(a[x]==0&&b[x]>0);held_hidden_vertices+=(a[x]==0&&hN[x]>0);}
 cout<<name<<','<<ncore<<','<<B<<','<<hbank<<','<<total_pair<<','<<held_pair<<','<<Q<<','<<hQ<<','<<train_all<<','<<held_all<<','<<train_hidden<<','<<held_hidden<<','<<train_prop<<','<<held_hidden_prop<<','<<hidden_vertices<<','<<held_hidden_vertices<<','<<train_hidden_pairs<<','<<held_hidden_pairs<<'\n';
 ofstream pf(pref+"_policies.csv");pf<<"case,budget,policy,pins,rescued_all,rescued_hidden,hidden_bystander,hidden_propagated_saved,hidden_retained,all_retained\n";
 V eligible;for(int x=0;x<n;x++)if(g.core[x])eligible.push_back(x);
 V ties=eligible; mt19937 rng(7117);shuffle(ties.begin(),ties.end(),rng);V tie(n);for(int i=0;i<(int)ties.size();i++)tie[ties[i]]=i;
 for(int pct:{1,5})for(string mode:{"single","low_degree","immune_degree","direct_hidden","pair_total","excess","hidden_excess"}){
  V order=eligible;auto score=[&](int x)->tuple<U,U>{
   if(mode=="single")return {a[x],0};
   if(mode=="low_degree")return {0,0};
   if(mode=="immune_degree")return {a[x]==0,0};
   if(mode=="direct_hidden")return {a[x]==0, a[x]==0?direct[x]:0};
   if(mode=="pair_total")return {N[x],0};
   if(mode=="excess")return {b[x],0};
   return {a[x]==0?b[x]:0,a[x]==0};
  };
  sort(order.begin(),order.end(),[&](int x,int y){if(score(x)!=score(y))return score(x)>score(y);if(g.deg[x]!=g.deg[y])return g.deg[x]<g.deg[y];return tie[x]<tie[y];});
  int budget=(pct*ncore+99)/100;Mask pin(n);for(int i=0;i<budget;i++)pin[order[i]]=1;
  U save=0,hsave=0,byst=0,prop=0;
  for(const auto&p:held_loss){
   auto left=g.peel(bank[p.i],bank[p.j],pin);Mask still(n);for(int x:left)still[x]=1;
   Mask before(n);for(int x:p.loss)before[x]=1;
   for(int x:left)assert(before[x]);
   for(int x:p.loss)if(!still[x]){save++;if(a[x]==0){hsave++;byst+=!pin[x];
    int initial=g.deg[x];for(int z:{bank[p.i],bank[p.j]}){auto[u,v]=es[z];initial-=(u==x||v==x);}prop+=initial>=k;
   }}
  }
  pf<<name<<','<<pct<<','<<mode<<','<<budget<<','<<save<<','<<hsave<<','<<byst<<','<<prop<<','<<held_hidden-hsave<<','<<held_all-save<<'\n';
 }
 return 0;
}
