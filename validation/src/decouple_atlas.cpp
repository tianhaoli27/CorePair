#define AUDIT_ATLAS
#include "decouple.cpp"
namespace audit {
// Independent baseline: simultaneous rounds of full degree recount.
VI survivors(int n,const vector<Edge>& edge,int k,int i=-1,int j=-1){
 VI alive(n,1);for(;;){
  VI deg(n),nxt=alive;
  for(int x=0;x<(int)edge.size();x++)if(x!=i&&x!=j){
   auto [a,b]=edge[x];if(alive[a]&&alive[b])++deg[a],++deg[b];
  }
  for(int x=0;x<n;x++)if(deg[x]<k)nxt[x]=0;
  if(nxt==alive)return alive;
  alive=nxt;
 }
}
void atlas(){
 int id,n,m;U graphs=0,cases=0,pairs=0,cells=0,checks=0,coalesced=0;
 while(cin>>id>>n>>m){
  ++graphs;vector<Edge> es(m);for(auto& e:es)cin>>e.u>>e.v;
  for(int k=1;k<=max(1,n-1);k++){
   auto keep=survivors(n,es,k);VI map(n,-1),ids;
   for(int i=0;i<n;i++)if(keep[i]){map[i]=ids.size();ids.push_back(i);}
   vector<Edge> edges;for(auto [x,y]:es)if(keep[x]&&keep[y])edges.push_back({map[x],map[y]});
   Graph g(edges,ids.size());auto sy=witnesses_for(g,k);
   vector<VI> one;for(int i=0;i<int(edges.size());i++)one.push_back(survivors(g.n,edges,k,i));
   for(int mask=0;mask<2;mask++){
    ++cases;VI d;for(int i=0;i<int(edges.size());i++)if(!mask||i%2==0)d.push_back(i);
    vector<U> a(g.n),b(g.n);U aa=0,as=0,ss=0;
    for(int i:d){
     for(int v=0;v<g.n;v++)a[v]+=!one[i][v];
     for(int j:d)if(i<j){pairs++;auto z=survivors(g.n,edges,k,i,j);bool hit=false;
      for(int v=0;v<g.n;v++)if(one[i][v]&&one[j][v]&&!z[v]){++b[v];hit=true;}
      if(hit){int q=count(one[i].begin(),one[i].end(),0)>0;q+=count(one[j].begin(),one[j].end(),0)>0;
       (q==0?ss:q==1?as:aa)++;}
     }
    }
    for(string rule:{"P","C0","F","S","G","X"}){
     auto check=[&](Answer r){
      cells++;checks+=2*g.n;
      assert(r.a==a&&r.b==b&&r.AA==aa&&r.AS==as&&r.SS==ss);
      if(rule=="S"&&r.ss<ss)coalesced++;
     };
     check(compute<false,false>(g,sy,k,d,ids,rule));check(compute<false,true>(g,sy,k,d,ids,rule));
     check(compute<true,false>(g,sy,k,d,ids,rule));check(compute<true,true>(g,sy,k,d,ids,rule));
    }
   }
  }
 }
 cout<<"{\"graphs\":"<<graphs<<",\"bank_cases\":"<<cases<<",\"raw_pair_checks\":"<<pairs<<",\"cells\":"<<cells<<",\"vertex_counter_checks\":"<<checks<<",\"S_cells_compressing\":"<<coalesced<<",\"errors\":0}\n";
}
}
int main(){audit::atlas();}
