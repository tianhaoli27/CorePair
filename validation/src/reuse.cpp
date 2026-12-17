#define main truss_audit_main
#include "truss.cpp"
#undef main
int main(int argc,char**argv){
 // start with the same compiled state. Rebuild per weighting or retain.
 double t=tick();auto es=input(argv[1]);int k=stoi(argv[2]),b=stoi(argv[3]);string mode=argv[4];
 Truss g(move(es),k);VI d;for(int i=0;i<g.m;i++)if(g.live[i])d.push_back(i);mt19937 rng(19937);shuffle(d.begin(),d.end(),rng);d.resize(b);sort(d.begin(),d.end());
 double p=tick();U h=1469598103934665603ULL;unique_ptr<Bank> index;vector<double> cost;
 for(int i=0;i<4;i++){
  if(i==0||mode.ends_with("new")){index.reset();index=make_unique<Bank>(g,d,mode.starts_with("ex")?"explicit":"factor");}
  auto v=index->census(i);for(U x:v)h=mix(h,x);cost.push_back(tick()-p);
 }
 double end=tick();
 cout<<setprecision(11)<<p-t;for(double x:cost)cout<<","<<x;cout<<","<<end-t<<","<<h<<"\n";
}
