// Distinguishing contexts for the fixed signed nested pattern.
#include <algorithm>
#include <bit>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <utility>
#include <vector>
using namespace std;
using U=uint64_t;
U b(int i){return U(1)<<i;}
void test(bool x){if(!x)throw runtime_error("radius constraint");}
struct Arc {int u,v,sign;};
using Digraph=vector<pair<int,int>>;
using Live=pair<U,U>;
struct Instance {
 int n,first,last,best;
 vector<Arc> edge;
 vector<unsigned char> gone,marks;
 vector<vector<int>> adj;
 vector<int> path;
 U nodes=0,leaves=0;
 Instance(int k,Digraph const& h,bool sparse){
  edge={{0,1,1},{0,2,2},{1,2,1},{2,1,1},{3,1,1},{1,3,2},{2,3,2}};
  first=int(edge.size());
  for(auto [u,v]:h)edge.push_back({u+4,v+4,1});
  last=int(edge.size());n=k+4;
  if(sparse){
   for(auto a:h){
    edge.push_back({0,n,1});edge.push_back({n++,a.first+4,1});
   }
  }else for(int i=0;i<k;++i)for(int j=0;j<=int(h.size());++j){
   edge.push_back({0,n,1});edge.push_back({n++,i+4,1});
  }
  test(n<64);
  gone.assign(edge.size(),0);
  adj.resize(n);marks.resize(n);
  for(int i=1;i<int(edge.size());++i)if(edge[i].sign==1)adj[edge[i].u].push_back(i);
 }
 // Both roles from all present arcs, simultaneous descent.
 Live solve(int exclude) const {
  U s=b(n)-1,t=s;
  while(true){
   U sm=0,pm=0,nm=0;
   for(int i=0;i<int(edge.size());++i)if(!gone[i]&&i!=exclude){
    auto [u,v,sig]=edge[i];
    if(sig==1){if(s&b(v))sm|=b(u);if(t&b(v))pm|=b(u);}
    else if(s&b(v))nm|=b(u);
   }
   U s1=s&sm,t1=t&pm&nm;
   if(s1==s&&t1==t)return {s,t};
   s=s1;t=t1;
  }
 }
 // Find a surviving positive path that closes a cycle after e is removed.
 bool walk(int x){
  marks[x]=1;
  for(int i:adj[x])if(!gone[i]){
   int y=edge[i].v;
   if(marks[y]==2)continue;
   path.push_back(i);
   if(marks[y]==1||walk(y))return true;
   path.pop_back();
  }
  marks[x]=2;return false;
 }
 void search(int depth){
  if(depth>=best)return;
  ++nodes;
  fill(marks.begin(),marks.end(),0);path.clear();
  if(!walk(0)){
   ++leaves;
   auto left=solve(0),right=solve(1);
   test(!(left.first&1));
   if(left!=right){test((left.first^right.first)==1&&left.second==right.second);best=depth;}
   return;
  }
  // Every distinguishing extension removes at least one arc on this path.
  auto branch=path;
  reverse(branch.begin(),branch.end());
  for(int i:branch){
   if(depth+1>=best)break;
   gone[i]=1;search(depth+1);gone[i]=0;
  }
 }
 int distance(){
  auto a=solve(-1),l=solve(0),r=solve(1);
  test(l==r&&(a.second^l.second)==1&&a.first==l.first&&(l.first&1));
  gone[0]=1;test(solve(1)==l);gone[0]=0;
  for(int i=first;i<last;++i)gone[i]=1;
  test(solve(0)!=solve(1));
  for(int i=first;i<last;++i)gone[i]=0;
  best=last-first;
  search(0);return best;
 }
 int all(){
  test(edge.size()<25);int d=100;
  for(U z=0;z<b(int(edge.size()));++z){
   for(int i=0;i<int(edge.size());++i)gone[i]=(z>>i)&1;
   if(solve(0)!=solve(1))d=min(d,popcount(z));
  }
  return d;
 }
};
// Independent optimum by vertex order: count backward arcs.
int feedback(int n,Digraph const& graph){
 vector<int> order(n);
 iota(order.begin(),order.end(),0);
 int opt=int(graph.size());
 do{
  int c=0;for(auto [i,j]:graph)c+=order[i]>order[j];
  opt=min(opt,c);
 }while(next_permutation(order.begin(),order.end()));
 return opt;
}
int main(){
 for(bool sparse:{true,false})for(int n=2;n<=4;++n){
  int count=0,total=1<<(n*(n-1));
  U nodes=0,leaves=0,contexts=0,maxv=0,maxa=0;
  vector<int> hist(7);
  for(int mask=0;mask<total;++mask){
   int k=0;Digraph g;
   for(int i=0;i<n;++i)for(int j=0;j<n;++j)if(i!=j&&(mask&(1<<k++)))g.emplace_back(i,j);
   int answer=feedback(n,g);
   if(answer==0)continue;
   ++count;
   Instance sys(n,g,sparse);
   int d=sys.distance();
   test(d==answer&&d<=6);
   if(n==2){test(sys.all()==answer);contexts+=b(int(sys.edge.size()));}
   ++hist[d];nodes+=sys.nodes;leaves+=sys.leaves;maxv=max(maxv,U(sys.n));maxa=max(maxa,U(sys.edge.size()));
  }
  cout<<"{\"entrances\":\""<<(sparse?"per-arc":"per-vertex")<<"\",\"source_n\":"<<n<<",\"digraphs\":"<<total<<",\"cyclic_graphs\":"<<count
      <<",\"largest_instance_vertices\":"<<maxv<<",\"largest_instance_arcs\":"<<maxa
      <<",\"all_contexts_small\":"<<contexts<<",\"search_nodes\":"<<nodes<<",\"terminal_checks\":"<<leaves;
  for(int i=1;i<=6;++i)cout<<",\"distance_"<<i<<"\":"<<hist[i];
  cout<<",\"errors\":0}\n";cout.flush();
 }
}
