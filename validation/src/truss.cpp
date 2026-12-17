// Ordinary edge rows. Existence constraints are separate from triangle support.
// g++ -O3 -std=c++20 truss.cpp -o truss
#include <bits/stdc++.h>
#include <sys/resource.h>
using namespace std;
using VI=vector<int>; using E=pair<int,int>; using T=array<int,3>;using U=uint64_t;using A=array<U,4>;
double tick(){return chrono::duration<double,milli>(chrono::steady_clock::now().time_since_epoch()).count();}
U pairkey(int i,int j){if(i>j)swap(i,j);return U(i)<<32|unsigned(j);}
U mix(U h,U x){return (h^x)*1099511628211ULL;}
void sort1(VI& z){sort(z.begin(),z.end());z.erase(unique(z.begin(),z.end()),z.end());}
VI un(const VI&a,const VI&b){VI r;set_union(a.begin(),a.end(),b.begin(),b.end(),back_inserter(r));return r;}
VI diff(const VI&a,const VI&b){VI r;set_difference(a.begin(),a.end(),b.begin(),b.end(),back_inserter(r));return r;}
A wt(int i){return {1,U(i%2==0),U(1+(i*13u+11)%23),U((i*17u+31)%11)};}
struct DS{VI p;DS(int n):p(n,-1){}int root(int x){return p[x]<0?x:p[x]=root(p[x]);}
 void join(int i,int j){i=root(i);j=root(j);if(i!=j){if(p[i]>p[j])swap(i,j);p[i]+=p[j];p[j]=i;}}};
// A triangle's ID is shared only for deletion bookkeeping. A witness is (owner, triangle).
struct Truss{
 int k,m,n,csize=0;vector<E> es;vector<T> ts;vector<VI> adj;
 VI live,ok,sup,removed,broken;double en,comp;
 Truss(vector<E> in,int kt):k(kt-2),m(in.size()),n(0),es(move(in)){
  double s=tick();for(auto [x,y]:es)n=max(n,1+max(x,y));
  vector<VI> fw(n);VI d(n),seen(n,-1),eid(n);for(auto [x,y]:es)d[x]++,d[y]++;
  for(int i=0;i<m;i++){auto& [x,y]=es[i];if(tie(d[x],x)>tie(d[y],y))swap(x,y);fw[x].push_back(i);}
  for(int u=0;u<n;u++){
   for(int a:fw[u]){seen[es[a].second]=u;eid[es[a].second]=a;}
   for(int a:fw[u])for(int b:fw[es[a].second]){int z=es[b].second;if(seen[z]==u)ts.push_back({a,b,eid[z]});}
  }
  en=tick()-s;s=tick();adj.resize(m);live.assign(m,1);ok.assign(ts.size(),1);
  for(int t=0;t<(int)ts.size();t++)for(int e:ts[t])adj[e].push_back(t);
  for(int e=0;e<m;e++){sup.push_back(adj[e].size());if(sup[e]<k){live[e]=0;removed.push_back(e);}}
  propagate(0);csize=m-removed.size();removed.clear();broken.clear();
  for(auto& r:adj)r.erase(remove_if(r.begin(),r.end(),[&](int t){return !ok[t];}),r.end());
  comp=tick()-s;
 }
 void propagate(int h){for(int p=h;p<(int)removed.size();p++)for(int t:adj[removed[p]])if(ok[t]){
   ok[t]=0;broken.push_back(t);for(int x:ts[t])if(--sup[x]<k&&live[x]){live[x]=0;removed.push_back(x);}
 }}
 E mark(){return {(int)removed.size(),(int)broken.size()};}
 void push(int e){if(live[e]){int p=removed.size();live[e]=0;removed.push_back(e);propagate(p);}}
 void restore(E cut={0,0}){
  while(removed.size()>size_t(cut.first)){live[removed.back()]=1;removed.pop_back();}
  while(broken.size()>size_t(cut.second)){int t=broken.back();ok[t]=1;for(int x:ts[t])sup[x]++;broken.pop_back();}
 }
 VI loss(int x,int y=-1){push(x);if(y>=0)push(y);VI r=removed;restore();sort(r.begin(),r.end());return r;}
 // Rebuild supports from all triangle triples, including triangles absent in the base.
 VI fresh(int x,int y){
  VI h(m,0),good(m,1),f;good[x]=good[y]=0;
  while(true){fill(h.begin(),h.end(),0);for(auto t:ts)if(good[t[0]]&&good[t[1]]&&good[t[2]])for(int z:t)h[z]++;
   int any=0;for(int i=0;i<m;i++)if(good[i]&&h[i]<k)good[i]=0,any++;
   if(!any)break;}
  for(int i=0;i<m;i++)if(live[i]&&!good[i])f.push_back(i);
  return f;
 }
};
// A group stores one closure. A posting row stores the IDs of distinct lost triangles.
struct Bank{
 Truss& g;VI edges,rep,cl;vector<VI> F,members;vector<vector<pair<int,VI>>> post;
 unordered_map<U,VI> extra;U tested=0,certs=0,visits=0,represented=0,nonzero=0,labels=0;
 double profile=0,join=0,replay=0;string mode;
 Bank(Truss& g,VI d,string m):g(g),edges(move(d)),mode(m){
  double t=tick();bool compress=m=="factor"||m=="group";bool joinmode=m=="factor"||m=="explicit";
  DS ds(compress?g.m:0);
  if(compress)for(int i=0;i<(int)g.ts.size();i++)if(g.ok[i]){
   int y=-1;for(int x:g.ts[i])if(g.sup[x]==g.k){if(y!=-1)ds.join(x,y);y=x;}}
  unordered_map<int,int> id;cl.assign(g.m,-1);
  for(int x:edges){assert(g.live[x]);int h=compress?ds.root(x):x;
   auto [it,newkey]=id.emplace(h,rep.size());int i=it->second;cl[x]=i;
   if(newkey){rep.push_back(x);members.emplace_back();}
   members[i].push_back(x);
  }
  if(joinmode)post.resize(g.m);
  for(int i=0;i<(int)rep.size();i++){
   g.push(rep[i]);VI a=g.removed;sort(a.begin(),a.end());F.push_back(move(a));
   if(joinmode){
    vector<E> marks;
    for(int w:g.broken)for(int x:g.ts[w])if(g.live[x])marks.emplace_back(x,w);
    sort(marks.begin(),marks.end());
    for(auto [x,w]:marks){auto& row=post[x];if(row.empty()||row.back().first!=i)row.push_back({i,{}});
     row.back().second.push_back(w);labels++;}
   }
   g.restore();
  }
  profile=tick()-t;t=tick();unordered_set<U> work;
  if(joinmode){
   for(int x=0;x<g.m;x++){
    auto& row=post[x];if(row.size()<2)continue;int slack=g.sup[x]-g.k;
    sort(row.begin(),row.end(),[](auto&a,auto&b){return a.second.size()>b.second.size();});
    for(int i=0;i<(int)row.size();i++)for(int j=i+1;j<(int)row.size();j++){
     auto& a=row[i].second;auto& b=row[j].second;
     if(int(a.size()+b.size())<=slack)break;tested++;
     int count=a.size()+b.size();size_t p=0,q=0;
     while(p<a.size()&&q<b.size()){if(a[p]==b[q]){p++;q++;count--;}else if(a[p]<b[q])p++;else q++;}
     if(count>slack){work.insert(pairkey(row[i].first,row[j].first));certs++;}
    }
   }
  }
  join=tick()-t;t=tick();
  auto record=[&](int i,int j,VI z){
   visits++;if(!joinmode&&z.size()<=max(F[i].size(),F[j].size()))return;
   sort(z.begin(),z.end());VI y=diff(z,un(F[i],F[j]));
   if(!y.empty()){U mass=U(members[i].size())*members[j].size();represented+=mass;nonzero+=mass*y.size();extra.emplace(pairkey(i,j),move(y));}
   else if(joinmode)abort();
  };
  if(joinmode){for(U q:work){int i=q>>32,j=int(q);g.push(rep[i]);g.push(rep[j]);record(i,j,g.removed);g.restore();}}
  else if(mode=="fast"){
   for(int j=1;j<(int)rep.size();j++){

    g.push(rep[j]);auto cut=g.mark();
    for(int i=0;i<j;i++){
      if(!g.live[rep[i]]||binary_search(F[i].begin(),F[i].end(),rep[j]))continue;
      visits++;g.push(rep[i]);VI z;
      for(int p=cut.first;p<(int)g.removed.size();p++){int x=g.removed[p];if(!binary_search(F[i].begin(),F[i].end(),x))z.push_back(x);}
      if(!z.empty()){sort(z.begin(),z.end());represented++;nonzero+=z.size();extra.emplace(pairkey(i,j),move(z));}
      g.restore(cut);
    }g.restore();
   }
  }
  else for(int i=0;i<(int)rep.size();i++){
   if(mode!="recompute")g.push(rep[i]);auto cut=g.mark();
   for(int j=i+1;j<(int)rep.size();j++){
    if(mode=="recompute")record(i,j,g.fresh(rep[i],rep[j]));
    else if(g.live[rep[j]]){g.push(rep[j]);record(i,j,g.removed);g.restore(cut);}
   }g.restore();
  }
  replay=tick()-t;
 }
 vector<E> explain(int e,int f){
  int i=cl[e],j=cl[f];vector<E> a;
  for(int x:un(F[i],F[j]))a.push_back({x,0});
  auto p=extra.find(pairkey(i,j));if(p!=extra.end())for(int x:p->second)a.push_back({x,1});sort(a.begin(),a.end());return a;
 }
 vector<U> census(int p){
  vector<U> sum(g.m),sq(g.m),weight(rep.size()),out(2*g.m);U tot=0,tot2=0;
  for(int i=0;i<(int)rep.size();i++){
   U w=0,r=0;for(int x:members[i]){U t=wt(x)[p];w+=t;r+=t*t;}
   weight[i]=w;tot+=w;tot2+=r;for(int x:F[i])sum[x]+=w,sq[x]+=r;
  }
  for(int x=0;x<g.m;x++)out[x]=(tot*tot-tot2-((tot-sum[x])*(tot-sum[x])-(tot2-sq[x])))/2;
  for(auto& [k,v]:extra)for(int x:v)out[g.m+x]+=weight[k>>32]*weight[unsigned(k)];
  return out;
 }
};
// Independent simple-graph oracle: no oriented enumeration, counts via all third vertices.
VI oracle(int n,const vector<E>&es,int k,int a=-1,int b=-1){
 VI alive(es.size(),1);if(a>=0)alive[a]=0;if(b>=0)alive[b]=0;
 vector<VI> adj(n,VI(n));
 for(;;){for(int x=0;x<(int)es.size();x++){auto [u,v]=es[x];adj[u][v]=adj[v][u]=alive[x];}
 VI next=alive;
 for(int i=0;i<(int)es.size();i++)if(alive[i]){
  auto [u,v]=es[i];int cnt=0;for(int x=0;x<n;x++)cnt+=adj[u][x]*adj[v][x];next[i]=cnt>=k-2;}
 if(next==alive)return alive;alive.swap(next);}
}
void audit(){
 int id,n,m;U graphs=0,checks=0,bankcases=0,aggs=0,points=0,absent=0,equal=0,cert=0,collapse=0,steps=0;
 while(cin>>id>>n>>m){
  graphs++;vector<E> e(m);for(auto& [x,y]:e)cin>>x>>y;
  for(int k=3;k<=7;k++){
   checks++;Truss g(e,k);VI base=oracle(n,e,k);assert(base==g.live);VI edges;vector<VI> F(m);
   for(int x=0;x<m;x++)if(base[x]){edges.push_back(x);F[x]=oracle(n,e,k,x);}else{assert(oracle(n,e,k,x)==base);absent++;}
   for(int mask=0;mask<3;mask++){
    VI d;for(int x:edges)if(mask==0||(mask==1&&x%2==0)||(mask==2&&d.size()<5))d.push_back(x);
    Bank bank(g,d,"factor");bankcases++;vector<vector<U>> z(4,vector<U>(2*m));
    for(int x:d)for(int y:d)if(x<y){
     VI h=oracle(n,e,k,x,y);vector<E> ret;bool plus=false;
     for(int v=0;v<m;v++)if(base[v]&&!h[v]){
      int excess=F[x][v]&&F[y][v];ret.emplace_back(v,excess);plus|=excess;
      for(int p=0;p<4;p++)z[p][v+m*excess]+=wt(x)[p]*wt(y)[p];}
     assert(ret==bank.explain(x,y));points++;cert+=plus;
     if(!F[x][y])assert(h==F[x]);
     if(F[x]==F[y]){equal++;for(int f:edges){assert(oracle(n,e,k,x,f)==oracle(n,e,k,y,f));steps++;}}
     if(bank.cl[x]==bank.cl[y])assert(F[x]==F[y]);else collapse+=F[x]==F[y];
    }
    for(int p=0;p<4;p++){assert(bank.census(p)==z[p]);aggs++;}
   }
  }
 }
 cout<<"{\"graphs\":"<<graphs<<",\"settings\":"<<checks<<",\"banks\":"<<bankcases<<",\"aggregates\":"<<aggs<<",\"explain_calls\":"<<points<<",\"absent\":"<<absent<<",\"same_F\":"<<equal<<",\"extra_substitutions\":"<<steps<<",\"same_F_distinct_groups\":"<<collapse<<",\"interacting\":"<<cert<<",\"errors\":0}\n";
}
vector<E> input(string name){
 vector<E> src;if(name.starts_with("@")){
  int count=stoi(name.substr(2));
  int s=name[1]=='B'?4:5;
  for(int i=0;i<count;i++){int shift=i*(name[1]=='B'?4:3);for(int x=0;x<s;x++)for(int y=x+1;y<s;y++)src.push_back({shift+x,shift+y});}
  sort(src.begin(),src.end());src.erase(unique(src.begin(),src.end()),src.end());
 }else{
  ifstream in(name,ios::ate|ios::binary);assert(in);int n=in.tellg()/8;in.seekg(0);src.reserve(n);int u,v;
  while(in.read((char*)&u,4)&&in.read((char*)&v,4))src.emplace_back(u,v);assert(n==(int)src.size());}
 return src;
}
int main(int argc,char**argv){
 if(argc==1){audit();return 0;}
 double t=tick();auto es=input(argv[1]);double ld=tick()-t;int k=stoi(argv[2]),b=stoi(argv[3]);
 Truss g(move(es),k);double t1=tick();VI d;
 for(int x=0;x<g.m;x++)if(g.live[x])d.push_back(x);
 if(b>0&&b<(int)d.size()){mt19937 rng(getenv("BANKSEED")?atoi(getenv("BANKSEED")):7117);shuffle(d.begin(),d.end(),rng);d.resize(b);sort(d.begin(),d.end());}
 double sel=tick()-t1;Bank bank(g,d,argv[4]);double t2=tick();U h=1469598103934665603ULL,ph=h,base=0;
 for(int i=0;i<4;i++){auto v=bank.census(i);for(U a:v){h=mix(h,a);if(!i)base+=a;}}
 double sweeps=tick()-t2;mt19937 rr(901);int req=0;double t3=tick();
 if(d.size()>1)for(int p=0;p<512;p++){
  auto x=rr()%d.size(),y=rr()%d.size();if(x==y)y=(y+1)%d.size();req++;
  auto a=bank.explain(d[x],d[y]);ph=mix(ph,a.size());for(auto [v,kind]:a){ph=mix(ph,v);ph=mix(ph,kind);}}
 double pt=tick()-t3;
 rusage ru{};getrusage(RUSAGE_SELF,&ru);
 cout<<setprecision(11)<<g.m<<","<<g.ts.size()<<","<<g.csize<<","<<d.size()<<","<<bank.rep.size()<<","<<bank.labels<<","<<bank.tested<<","<<bank.certs<<","<<bank.extra.size()<<","<<bank.visits<<","<<bank.represented<<","<<bank.nonzero<<","<<base<<","<<ld<<","<<g.en<<","<<g.comp<<","<<sel<<","<<bank.profile<<","<<bank.join<<","<<bank.replay<<","<<sweeps<<","<<req<<","<<pt<<","<<tick()-t<<","<<ru.ru_maxrss<<","<<h<<","<<ph<<"\n";
return 0;
}
