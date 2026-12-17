// The aggregate engine keeps witness IDs only until the boundary join.
// For testing it can retain the excess lists so every point query can be compared.
struct Engine{
 Truss &g;
 Result r;
 bool trace;
 vector<VI> F;
 unordered_map<U,VI> extra;
 VI rep,cl,mult;
 vector<U> weight,square;
 struct Tuple{int owner,group,id;};
 vector<Tuple> lost;
 VI offset;
 vector<U> work;
 U total=0,total2=0;
 void groups(const VI& d,bool tight,int p) {
  // Tight adjacency can be followed across edges outside D.
  // Small banks discover only the components they actually touch.
  VI id(g.m,-1),q;
  if(trace)cl.resize(g.m,-1);
  for(int x:d){
   int a=id[x];
   if(a<0){
    a=rep.size();rep.push_back(x);id[x]=a;
    weight.push_back(0);square.push_back(0);mult.push_back(0);
    if(tight&&g.sup[x]==g.k){
     q.clear();q.push_back(x);
     for(size_t h=0;h<q.size();h++){
      for(int t:g.adj[q[h]])for(int y:g.ts[t])
       if(id[y]<0&&g.sup[y]==g.k){id[y]=a;q.push_back(y);}
     }
    }
   }
   if(trace)cl[x]=a;
   U w=wt(x)[p];
   ++mult[a];weight[a]+=w;square[a]+=w*w;total+=w;total2+=w*w;
  }
  r.t.groups=rep.size();
 }
 void profile(bool join){
  F.resize(rep.size());
  if(join)offset.assign(g.m+1,0);
  r.ledger.resize(2*g.m);
  for(int i=0;i<(int)rep.size();i++){
   g.push(rep[i]);F[i]=g.removed;
   if(F[i].size()>1)sort(F[i].begin(),F[i].end());
   // Store weight sums in the two output blocks until singleton coverage is known.
   for(int x:F[i]){r.ledger[x]+=weight[i];r.ledger[x+g.m]+=square[i];}
   if(join)for(int t:g.broken)for(int x:g.ts[t])if(g.live[x]){
    offset[x+1]++; lost.push_back({x,i,t});
   }
   g.restore();
  }
  r.t.labels=lost.size();
  for(int x=0;x<g.m;x++){
   U rem=total-r.ledger[x];
   r.ledger[x]=((total*total-total2)-(rem*rem-(total2-r.ledger[x+g.m])))/2;
   r.ledger[x+g.m]=0;
  }
 }
 struct Slice{int gid,start,length;};
 void boundaries(){
  partial_sum(offset.begin(),offset.end(),offset.begin());
  // Stable scatter makes each group's witness IDs contiguous in every row.
  vector<E> posts(lost.size());VI ptr=offset;
  for(auto [x,i,t]:lost)posts[ptr[x]++]={i,t};
  vector<Tuple>().swap(lost);VI().swap(ptr);
  VI stamp(g.ts.size(),-1);
  vector<Slice> row;
  for(int x=0;x<g.m;++x){
   int slack=g.sup[x]-g.k;
   if(offset[x+1]-offset[x]<=slack||offset[x+1]-offset[x]<2)continue;
   row.clear();
   for(int i=offset[x],j;i<offset[x+1];i=j){
    j=i+1;while(j<offset[x+1]&&posts[i].first==posts[j].first)++j;
    row.push_back({posts[i].first,i,j-i});
   }
   int n=row.size();if(n<2)continue;
   sort(row.begin(),row.end(),[](auto a,auto b){return a.length>b.length;});
   for(int i=0;i+1<n&&row[i].length+row[i+1].length>slack;++i){
    auto a=row[i];
    if(a.length>1)for(int u=0;u<a.length;++u)stamp[posts[a.start+u].second]=a.start;
    for(int j=i+1;j<n&&a.length+row[j].length>slack;++j){
     auto b=row[j];++r.t.candidates;
     // Witness IDs, not their counts, determine the excess.
     bool ok;
     if(a.length==1)ok=posts[a.start].second!=posts[b.start].second;
     else{
      int left=slack-a.length;
      for(int t=0;t<b.length&&left>=0;++t)
       if(stamp[posts[b.start+t].second]!=a.start)--left;
      ok=left<0;
     }
     if(ok)work.push_back(pairkey(a.gid,b.gid));
    }
   }
  }
  r.t.events=work.size();
  sort(work.begin(),work.end());work.erase(unique(work.begin(),work.end()),work.end());
 }
 void second(int i,int j,E cut,bool certified){
  if(!certified){
   if(!g.live[rep[j]])return;
   if(F[j].size()>1&&binary_search(F[j].begin(),F[j].end(),rep[i]))return;
  }
  ++r.t.second;
  g.push(rep[j]);
  int n=0;
  if(int(g.removed.size())-cut.first>1){
   // The first newly removed edge is rep[j] and is singleton-covered.
   for(int t=cut.first+1;t<int(g.removed.size());++t){
    int x=g.removed[t];
    if(F[j].size()>1&&binary_search(F[j].begin(),F[j].end(),x))continue;
    r.ledger[g.m+x]+=weight[i]*weight[j];++n;
    if(trace)extra[pairkey(i,j)].push_back(x);
   }
  }
  if(certified)assert(n>0);
  if(n){
   ++r.t.keys;
   U m=U(mult[i])*mult[j];r.t.Q+=m;r.t.B+=m*n;
   if(trace)sort(extra.at(pairkey(i,j)).begin(),extra.at(pairkey(i,j)).end());
  }
  g.restore(cut);
 }
 void replay(bool join){
  if(join){
   for(size_t k=0;k<work.size();){
    int i=work[k]>>32;g.push(rep[i]);E cut=g.mark();
    do{second(i,int(uint32_t(work[k++])),cut,true);}while(k<work.size()&&int(work[k]>>32)==i);
    g.restore();
   }
  }else{
   for(int i=0;i+1<int(rep.size());i++){
    g.push(rep[i]);E cut=g.mark();
    for(int j=i+1;j<int(rep.size());j++)second(i,j,cut,false);
    g.restore();
   }
  }
 }
 Engine(Truss &graph,const VI& bank,const string& mode,int p,bool keep):g(graph),trace(keep){
  auto s=tick();bool join=mode=="compact";
  groups(bank,mode!="rollback",p);profile(join);
  r.t.profile=tick()-s;
  s=tick();if(join)boundaries();r.t.join=tick()-s;
  s=tick();replay(join);r.t.replay=tick()-s;
  assert(!join||work.size()==r.t.keys);
 }
};
