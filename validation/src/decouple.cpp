// Diagnostic harness only, no new production access path.
#include <bits/stdc++.h>
#include <sys/resource.h>
#define main do_not_call
#include "pinned/paircore_implicit.cpp"
#undef main
#include "view.hpp"
using namespace std;
namespace audit {
using VI=vector<int>;
using U=uint64_t;
double ms(){return clock_s()*1000;}
U mix(U h,U x){return (h^x)*1099511628211ULL;}
U hashid(const VI& ids,const vector<U>& a,const vector<U>& b){
 U h=1469598103934665603ULL;for(int i=0;i<int(a.size());i++)for(U z:{U(ids[i]),a[i],b[i]})h=mix(h,z);return h;
}
bool silent(const Graph& g,int k,int e){auto[u,v]=g.edge[e];return g.degree(u)>k&&g.degree(v)>k;}
VI choose(const Graph& g,int k,string mode){
 VI d(g.edge.size());iota(d.begin(),d.end(),0);
 if(mode=="all")return d;
 mt19937 rng(7117);shuffle(d.begin(),d.end(),rng);
#ifdef FOCAL
#include "focal.inc"
#endif
 if(mode=="mix"||mode=="active"){
  VI z;int a=1024,s=(mode=="mix"?1024:0);for(int e:d){auto& p=silent(g,k,e)?s:a;if(p>0){p--;z.push_back(e);}}
  assert(a==0&&s==0);d=move(z);
 }else{int n=stoi(mode);assert(n<=int(d.size()));d.resize(n);}
 sort(d.begin(),d.end());return d;
}
wf::System witnesses_for(const Graph& g,int k){
 wf::System s(g.n,g.edge.size());s.ws.reserve(2*g.edge.size());
 for(int v=0;v<g.n;v++){s.clause(v,k);g.each(v,[&](Arc a){s.witness(a.e,a.v);});}s.invert();return s;
}
// Same two engines, the only representation-dependent callbacks are hits and neighbors.
template<bool W,bool J>struct Peel{
 const Graph& g;const wf::System& s;int k;
 VI loss,stamp,dead,queue,log;int tick=0,one=-1;
 U acted=0,rows=0,arcs=0;
 Peel(const Graph&g,const wf::System& s,int k):g(g),s(s),k(k),loss(g.n),stamp(J?0:g.n),dead(g.n){}
 inline void dec(int v){
  if(dead[v]==tick)return;
  if constexpr(J)log.push_back(v);
  else if(stamp[v]!=tick){stamp[v]=tick;loss[v]=0;}
  int slack;if constexpr(W){auto& h=s.clauses[v];slack=h.end-h.begin-h.need;}else slack=g.degree(v)-k;
  if(++loss[v]>slack){dead[v]=tick;queue.push_back(v);}
 }
 inline void hits(int e){
  if constexpr(W){for(int w:s.byinput[e])dec(s.ws[w].clause);}
  else{auto [u,v]=g.edge[e];dec(u);dec(v);}
 }
 void run(int f,size_t p){
  size_t start=p;for(;p<queue.size();p++){int v=queue[p];
   if constexpr(W){arcs+=s.bydep[v].size();for(int j:s.bydep[v]){
    auto w=s.ws[j];if(w.input!=one&&w.input!=f)dec(w.clause);
   }}else{arcs+=g.degree(v);g.each(v,[&](Arc a){if(a.e!=one&&a.e!=f)dec(a.v);});}
  }rows+=queue.size()-start;
 }
 void restore(size_t qr=0,size_t lg=0){
  if constexpr(J){
   while(log.size()>lg){--loss[log.back()];log.pop_back();}
   while(queue.size()>qr){dead[queue.back()]=0;queue.pop_back();}
  }
 }
 void init(int e){tick++;one=e;queue.clear();hits(e);}
 void single(int e){init(e);run(-1,0);}
 void start(int e){if constexpr(J)single(e);else one=e;}
 void finish(){if constexpr(J)restore();}
 template<class Fn>void second(int f,Fn emit){
  if constexpr(J){
   auto [u,v]=g.edge[f];if(dead[u]==tick||dead[v]==tick)return;
   const auto h=queue.size(),l=log.size();acted++;hits(f);run(f,h);emit(h);restore(h,l);
  }else{acted++;init(one);hits(f);run(f,0);emit(0);}
 }
};
struct Answer{
 U total=0,pairs=0,reps=0,AA=0,AS=0,SS=0,aa=0,as=0,ss=0,arcs=0,rows=0,acted=0,profiled=0,A=0,groups=0,centers=0,h=0,requests=0,press=0;
 double profile=0,prep=0,query=0,final=0;
 vector<U> a,b;
};
template<bool W,bool J>Answer compute(const Graph&g,const wf::System&s,int k,const VI&d,const VI&ids,const string& rule){
 bool group=rule=="C0"||rule=="G"||rule=="X",cert=rule=="X";
 bool wedge=rule!="P"&&rule!="C0",star=wedge&&rule!="F";
 auto begin=ms();
 Answer out;out.a.resize(g.n);out.b.resize(g.n);Peel<W,J> sim(g,s,k);
 DSU ds(group?g.n:0);VI idx(group?g.n:0,-1),quiet;vector<Scenario> act;
 if(group)for(auto [u,v]:g.edge)if(g.degree(u)==k&&g.degree(v)==k)ds.join(u,v);
 for(int e:d){
  auto[u,v]=g.edge[e];int x=g.degree(u)==k?u:g.degree(v)==k?v:-1;
  if(x<0){quiet.push_back(e);if(!wedge){sim.single(e);assert(sim.queue.empty());sim.restore();out.profiled++;}continue;}
  out.A++;if(group){
   auto& i=idx[ds.root(x)];if(i==-1){i=act.size();act.emplace_back(e);}act[i].weight++;
  }else act.emplace_back(e,1);
 }
 out.groups=act.size();
 for(auto& a:act){
  sim.single(a.edge);out.profiled++;a.fell=sim.queue;sort(a.fell.begin(),a.fell.end());assert(!a.fell.empty());
  for(int v:a.fell)out.a[v]+=a.weight;
  if(cert){
   vector<pair<int,int>> missing;
   for(int y:a.fell)g.each(y,[&](Arc z){if(sim.dead[z.v]!=sim.tick)missing.emplace_back(z.v,y);});
   sort(missing.begin(),missing.end());
   for(auto [v,y]:missing){if(a.boundary.empty()||a.boundary.back().node!=v)a.boundary.push_back({v,{}});a.boundary.back().unavailable.push_back(y);}
  }
  sim.restore();
 }
 sim.rows=sim.arcs=0;auto prof=ms();
 vector<VI> stars(wedge?g.n:0);VI centers;
 if(wedge){
  for(int e:quiet){auto [u,v]=g.edge[e];for(int x:{u,v})if(g.degree(x)==k+1){
   stars[x].push_back(e);if(stars[x].size()==2)centers.push_back(x);
  }}
  out.centers=centers.size();
 }
 vector<vector<pair<int,int>>> candidates(cert?act.size():0);
 if(cert){
  unordered_set<U> unique;vector<vector<Entry>> post(g.n);vector<unsigned char> eligible(g.edge.size());
  for(int e:quiet)eligible[e]=1;
  for(int i=0;i<int(act.size());i++)for(auto& b:act[i].boundary)post[b.node].push_back({i,&b});
  for(int v=0;v<g.n;v++){
   int slack=g.degree(v)-k;auto& z=post[v];if(z.empty())continue;
   sort(z.begin(),z.end(),[](auto a,auto b){return a.record->unavailable.size()>b.record->unavailable.size();});
   for(int i=0;i<(int)z.size();i++){
    auto& a=z[i];auto& L=a.record->unavailable;
    for(int j=i+1;j<int(z.size());j++){
     auto& b=z[j];if(int(L.size()+b.record->unavailable.size())<=slack)break;
     if(witnesses(*a.record,*b.record,slack))unique.insert(pair_key(a.group,b.group));
    }
    if(int(L.size())==slack)g.each(v,[&](Arc e){if(eligible[e.e]&&!binary_search(L.begin(),L.end(),e.v))unique.insert(pair_key(a.group,silent_token(e.e)));});
   }
  }
  for(U code:unique){
   int i=code>>32;Token t=code;
   if(t&silent_tag)candidates[i].push_back({-1,int(t&~silent_tag)});
   else candidates[i].push_back({int(t),act[t].edge});
  }
  for(auto& z:candidates)sort(z.begin(),z.end());
 }
 VI mark(g.n,-1);auto ready=ms();
 for(int i=0;i<int(act.size());i++){
  if(cert&&candidates[i].empty())continue;
  auto& a=act[i];sim.start(a.edge);if constexpr(!J)for(int x:a.fell)mark[x]=i;
  auto unit=[&](int j,int e){
   U mass=U(a.weight)*(j<0?1:act[j].weight);out.reps++;out.requests+=mass;if(j<0)out.as++;else out.aa++;
   sim.second(e,[&](size_t from){
    bool hit=false;for(size_t p=from;p<sim.queue.size();++p){int v=sim.queue[p];
     if constexpr(!J)if(mark[v]==i)continue;
     if(j>=0&&binary_search(act[j].fell.begin(),act[j].fell.end(),v))continue;
     out.b[v]+=mass;hit=true;
    }
    if(hit){if(j<0)out.AS+=mass;else out.AA+=mass;}
   });
  };
  if(cert){for(auto [j,e]:candidates[i])unit(j,e);}
  else{for(int j=i+1;j<int(act.size());j++)unit(j,act[j].edge);for(int e:quiet)unit(-1,e);}
  sim.finish();
 }
 auto ss=[&](const VI& z,bool compress){
  int n=z.size();for(int i=0;i<(compress?1:n-1);i++){
   sim.start(z[i]);for(int j=i+1;j<(compress?2:n);j++){
    U mass=compress?U(c2(n)):1;out.reps++;out.ss++;out.requests+=mass;
    sim.second(z[j],[&](size_t from){if(sim.queue.size()>from)out.SS+=mass;
     for(size_t a=from;a<sim.queue.size();a++)out.b[sim.queue[a]]+=mass;});
   }sim.finish();
  }
 };
 if(wedge){for(int v:centers)ss(stars[v],star);}else ss(quiet,false);
 auto end=ms();out.pairs=out.AA+out.AS+out.SS;out.arcs=sim.arcs;out.rows=sim.rows;out.acted=sim.acted;
 out.h=hashid(ids,out.a,out.b);
 for(int i=0;i<g.n;i++)out.total+=U(c2(d.size())-c2(d.size()-out.a[i]))+out.b[i];
 out.profile=prof-begin;out.prep=ready-prof;out.query=end-ready;out.final=ms()-end;
 assert(out.reps==out.aa+out.as+out.ss);return out;
}
template<bool W>Answer run(const Graph&g,int k,const VI&d,const VI&ids,string e,string rule,double&compile){
 auto t=ms();auto s=W?witnesses_for(g,k):wf::System(0,0);compile=ms()-t;
 if(e=="E")return compute<W,false>(g,s,k,d,ids,rule);
 return compute<W,true>(g,s,k,d,ids,rule);
}
int main0(int argc,char**argv){
 double t=ms();ifstream in(argv[1],ios::binary|ios::ate);auto n=in.tellg();assert(in&&n%8==0);in.seekg(0);vector<Edge> es(size_t(n)/8);in.read((char*)es.data(),n);
 int N=0;for(auto [u,v]:es)N=max(N,1+max(u,v));Graph big(move(es),N);int k=stoi(argv[2]);VI ids;auto g=induced_core(big,k,ids);VI d=choose(g,k,argv[3]);double start=ms(),x=0;
 string repr=argv[4],e=argv[5],rule=argv[6];U dh=1;for(int a:d)dh=mix(dh,a);
 if(repr=="ref"){
  Factors f(nullptr);auto p=build_profiles(g,k,d,ids,f);Access access;auto r=query(g,k,ids,p,f,access);
  cout<<hashid(ids,p.a,r.node)<<","<<r.pairs<<","<<r.replays<<","<<dh<<"\n";return 0;
 }
 Answer r=repr=="W"?run<true>(g,k,d,ids,e,rule,x):run<false>(g,k,d,ids,e,rule,x);
 rusage ru{};getrusage(RUSAGE_SELF,&ru);
 cout<<setprecision(11)<<g.n<<","<<g.edge.size()<<","<<d.size()<<","<<r.A<<","<<r.groups<<","<<r.profiled<<","<<r.aa<<","<<r.as<<","<<r.ss<<","<<r.reps<<","<<r.acted<<","<<r.AA<<","<<r.AS<<","<<r.SS<<","<<r.pairs<<","<<r.rows<<","<<r.arcs<<","<<r.requests<<","<<r.total<<","<<r.h<<","<<dh<<","<<start-t<<","<<x<<","<<r.profile<<","<<r.prep<<","<<r.query<<","<<r.final<<","<<ms()-t<<","<<ru.ru_maxrss<<"\n";return 0;
}
}
#ifndef AUDIT_ATLAS
int main(int argc,char**argv){return audit::main0(argc,argv);}
#endif
