#include <bits/stdc++.h>
using namespace std;
int pop(int a){return __builtin_popcount((unsigned)a);}
int main(){
 long long G=0,pairs=0,nctx=0,inter=0,counts[3]={},cases=0,rows=0;
 for(int n=1;n<=6;n++){
  int U=(1<<n)-1;
  vector<int> E;
  for(int i=0;i<n;i++)for(int j=0;j<i;j++)E.push_back((1<<i)|(1<<j));
  int m=E.size(),lim=1<<m; G+=lim;
  vector<array<int,6>> A(lim); vector<array<int,6>> core(lim);
  for(int g=0;g<lim;g++){
   auto &adj=A[g];
   for(int i=0;i<m;i++) if(g>>i&1)for(int x=0;x<n;x++) if(E[i]>>x&1)adj[x]|=E[i]^(1<<x);
   for(int s=1;s<=U;s++){
    int d=n-1;
    for(int x=0;x<n;x++)if(s>>x&1)d=min(d,pop(adj[x]&s));
    for(int k=1;k<=d;k++)core[g][k]|=s;
   }
  }
  for(int k=1;k<n;k++)for(int g=0;g<lim;g++){
   int H=core[g][k]; if(!H)continue;
   vector<int> D; int f[16]={},L[16][6]={},deg[6]={},group[16]={};
   int tight=0; auto &adj=A[g];
   for(int v=0;v<n;v++)if(H>>v&1){deg[v]=pop(adj[v]&H);if(deg[v]==k)tight|=1<<v;}
   for(int i=0;i<m;i++) if((g>>i&1)&&(E[i]&H)==E[i]){
    D.push_back(i); f[i]=H&~core[g^(1<<i)][k];
    int seed=E[i]&tight;
    if(seed){
      int old=-1;
      while(seed!=old){old=seed; for(int v=0;v<n;v++)if(seed>>v&1)seed|=adj[v]&tight;}
      group[i]=seed;
    }
    assert(bool(f[i])==bool(group[i]));
    for(int v=0;v<n;v++)if((H&~f[i])>>v&1)L[i][v]=(adj[v]&H)&~(A[g^(1<<i)][v]&core[g^(1<<i)][k]);
   }
   if(D.size()<2)continue;
   cases++;
   map<pair<int,int>,int> shared;
   int w[16]={}; long long N[6]={},B[6]={},total=0;
   for(int i:D){w[i]=(23*i+g+3*k)%17;total+=w[i];}
   for(int i:D)for(int j:D)if(i<j){
    int loss=H&~core[g^(1<<i)^(1<<j)][k],X=loss&~(f[i]|f[j]);
    bool cert=false; pairs++;
    for(int v=0;v<n;v++){
     if(((H&~(f[i]|f[j]))>>v&1)&&pop(L[i][v]|L[j][v])>deg[v]-k)cert=true;
     if(loss>>v&1)N[v]+=w[i]*w[j];
     if(X>>v&1)B[v]+=w[i]*w[j];
    }
    assert(cert==bool(X));
    if(f[i]&&f[i]==f[j]){
     for(int r=g;;r=(r-1)&g){assert(core[r&~(1<<i)][k]==core[r&~(1<<j)][k]); nctx++;if(!r)break;}
    }
    int cls=bool(f[i])+bool(f[j]);
    pair<int,int> key;
    if(cls==0){
     int center=E[i]&E[j];
     assert(cert==(center&&deg[__builtin_ctz(center)]==k+1));
     if(!cert)continue;
     key={0,center};
     int g0=g;for(int b:D)if(E[b]&center)g0^=1<<b;
     assert(X==(H&~core[g0][k]));
    } else if(cls==1) key={f[i]?group[i]:group[j], -(1+(f[i]?j:i))};
    else{key=minmax(group[i],group[j]);if(group[i]==group[j])assert(!X);}
    if(shared.count(key))assert(shared[key]==X);
    shared[key]=X;
    if(X){counts[cls]++;inter++;}
   }
   for(int v=0;v<n;v++)if(H>>v&1){
    long long s=0,q=0;for(int i:D)if(f[i]>>v&1){s+=w[i];q+=w[i]*w[i];}
    assert(N[v]==total*s-(s*s+q)/2+B[v]);rows++;
   }
  }
 }
 cout<<G<<" graphs, "<<cases<<" applicable (graph,k) settings, "<<pairs<<" pairs, "<<inter<<" interacting (SS/AS/AA) "<<counts[0]<<" "<<counts[1]<<" "<<counts[2]<<", "<<nctx<<" substitution checks, "<<rows<<" weighted rows, no mismatch\n";
}
