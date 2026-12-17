// Compare on the actual pinned CSR. Both transfer hybrids share singleton
// profiles and the star rule. No conditional DSU or exact AA union tests.
#include <bits/stdc++.h>
#define main embedded_b_main
#include "pinned/paircore_implicit.cpp"
#undef main
#define main embedded_a_main
#include "residual_guarded.cpp"
#undef main
using namespace std;
vector<u64> coarse(const Graph& g,int k,const ProfileSet& pr,bool share,u64& reps,u64& pairs){
 int n=g.n; auto& sc=pr.active;vector<vector<int>> post(share?n:0);
 vector<int> seen(sc.size(),-1),first(n,-1);vector<u64> b(n);Simulator sim(g,k);
 if(share)for(int j=0;j<(int)sc.size();j++)for(auto& r:sc[j].boundary)post[r.node].push_back(j);
 for(int i=0;i<(int)sc.size();i++){
  auto& a=sc[i];for(int v:a.fell)first[v]=i;
  auto replay=[&](int e,int j){
   bool hit=false;++reps;u64 mass=a.weight*(j<0?u64(1):u64(sc[j].weight));
   for(int v:sim.run(a.edge,e))if(first[v]!=i&&(j<0||!binary_search(sc[j].fell.begin(),sc[j].fell.end(),v))){b[v]+=mass;hit=true;}
   if(hit)pairs+=mass;
  };
  if(!share)for(int j=i+1;j<(int)sc.size();j++)replay(sc[j].edge,j);
  for(auto& r:a.boundary){
   if(share)for(int j:post[r.node])if(j>i&&seen[j]!=i){seen[j]=i;replay(sc[j].edge,j);}
   int v=r.node;
   if((int)r.unavailable.size()==g.degree(v)-k)g.each(v,[&](Arc s){
    if(pr.quiet.contains(s)&&first[s.v]!=i){
     // An eligible silent edge can touch two tight rows. Find its other
     // endpoint in this singleton profile only when needed for ownership.
     if(s.v<v){
      auto it=lower_bound(a.boundary.begin(),a.boundary.end(),s.v,[](const Record& r,int x){return r.node<x;});
      if(it!=a.boundary.end()&&it->node==s.v&&int(it->unavailable.size())==g.degree(s.v)-k)return;
     }
     replay(s.e,-1);
    }
   });
  }
 }
 for(int v=0;v<n;v++)if(g.degree(v)==k+1){
  int size=0,u=-1,w=-1;g.each(v,[&](Arc s){if(pr.quiet.contains(s)){++size;w=u;u=s.e;}});
  if(size>=2){reps++;pairs+=c2(size);for(int x:sim.run(u,w))b[x]+=c2(size);}
 }
 return b;
}
int main(int argc,char**argv){
 double t=clock_s();ifstream in(argv[1],ios::ate|ios::binary);auto bytes=in.tellg();assert(in&&bytes%8==0);in.seekg(0);
 vector<Edge> data(size_t(bytes)/8);in.read((char*)data.data(),bytes);int n=0;for(auto [u,v]:data)n=max(n,max(u,v)+1);
 Graph big(move(data),n);int k=stoi(argv[2]),limit=stoi(argv[3]);string mode=argv[4];
 vector<int> ids;auto g=induced_core(big,k,ids);vector<int> d(g.edge.size());iota(d.begin(),d.end(),0);
 if(limit>0){assert(limit<int(d.size()));mt19937 rng(7117);shuffle(d.begin(),d.end(),rng);d.resize(limit);sort(d.begin(),d.end());}
 double start=clock_s(),pr,q;u64 reps=0,pairs=0,groups=0;vector<u64>a,b;
 if(mode=="A"){
  auto p=profile(g,k,d);groups=p.groups.size();pr=clock_s();Metrics mm;b=aggregate(g,k,p,true,mm);q=clock_s();
  reps=mm.residual_classes+mm.star_replays;pairs=mm.synergistic_pairs;a=move(p.a);
 }else{
  Factors ff(nullptr);auto p=build_profiles(g,k,d,ids,ff);groups=p.active.size();pr=clock_s();
  if(mode=="B"){Access h;auto z=query(g,k,ids,p,ff,h);b=move(z.node);reps=z.replays;pairs=z.pairs;}
  else b=coarse(g,k,p,mode=="touch",reps,pairs);
  q=clock_s();a=move(p.a);
 }
 u64 h=1469598103934665603ULL,B=0;for(int i=0;i<g.n;i++){B+=b[i];for(u64 z:{u64(ids[i]),a[i],b[i]})h=(h^z)*1099511628211ULL;}
 rusage m{};getrusage(RUSAGE_SELF,&m);
 cout<<setprecision(10)<<g.n<<","<<g.edge.size()<<","<<d.size()<<","<<groups<<","<<reps<<","<<pairs<<","<<B<<","<<h<<","<<(start-t)*1000<<","<<(pr-start)*1000<<","<<(q-pr)*1000<<","<<(clock_s()-t)*1000<<","<<m.ru_maxrss<<"\n";
}
