// Sparse postings and compact single-deletion state for the Plan B worker.
struct Loss { int node,begin,count; };
struct One {
 int edge,weight=0;
 vector<int> fell,cols;
 vector<Loss> boundary;
 explicit One(int e):edge(e){}
};
struct Cells {
 struct Cell {uint32_t epoch=0;int loss=0;};
 vector<Cell> c;
 uint32_t t=0;
 vector<int> gone;
 vector<pair<int,int>> touched;
 const Graph& g;
 int k;
 Cells(const Graph& g,int k):c(g.n),g(g),k(k){}
 inline void offer(int v){
  Cell& x=c[v];
  if(x.epoch!=t)x={t,0};
  else if(x.loss<0)return;
  if(++x.loss>g.degree(v)-k){
   x.loss=-1;
   gone.push_back(v);
  }
 }
 const vector<int>& run(int e,int f){
  if(++t==0){fill(c.begin(),c.end(),Cell{});t=1;}
  gone.clear();
  auto [u,v]=g.edge[e];offer(u);offer(v);
  if(f>=0){auto [x,y]=g.edge[f];offer(x);offer(y);}
  for(size_t j=0;j<gone.size();j++)g.each(gone[j],[&](Arc a){
    if(a.e!=e&&a.e!=f)offer(a.v);
  });
  return gone;
 }
 inline bool dead(int v)const{return c[v].epoch==t&&c[v].loss<0;}
 void profile(One& s){
  s.fell=run(s.edge,-1);must(!s.fell.empty(),"active edge without exit");
  touched.clear();
  for(int v:s.fell)g.each(v,[&](Arc a){
   if(!dead(a.v))touched.emplace_back(a.v,v);
  });
  sort(touched.begin(),touched.end());
  s.cols.reserve(touched.size());s.boundary.reserve(touched.size());
  for(auto [v,u]:touched) {
   if(s.boundary.empty()||s.boundary.back().node!=v)s.boundary.push_back({v,int(s.cols.size()),0});
   s.boundary.back().count++;
   s.cols.push_back(u);
  }
 }
 // Every singleton exit belongs to the joint result. Its current epoch is t.
 void subtract(const One& s){for(int v:s.fell)c[v].loss=-2;}
 bool excess(int v)const{return c[v].loss==-1;}
};
struct Post {
 int group,count;
 const int *cols;
};
bool hit(const Post& a,const Post& b,int slack){
 int remaining=a.count+b.count-slack;
 if(remaining<=0)return false;
 int i=0,j=0;
 while(i<a.count&&j<b.count){
  int x=a.cols[i],y=b.cols[j];
  if(x==y){if(!--remaining)return false;++i;++j;}
  else if(x<y)++i;
  else ++j;
 }
 return true;
}
struct Updates {
 int n=0;
 vector<pair<int,u64>> sparse;
 vector<u64> dense;
 void add(int v,u64 w){
  if(dense.empty()){
   if(sparse.size()<size_t(n)){sparse.emplace_back(v,w);return;}
   dense.assign(n,0);for(auto [i,s]:sparse)dense[i]+=s;
   vector<pair<int,u64>>().swap(sparse);
  }
  dense[v]+=w;
 }
 void merge(vector<u64>& z)const{
  if(dense.empty())for(auto [i,w]:sparse)z[i]+=w;
  else for(int i=0;i<n;++i)z[i]+=dense[i];
 }
};

