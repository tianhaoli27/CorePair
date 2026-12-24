// Exact scalarized pin scores using recursive factor support.
// Caller supplies a frozen training bank and a held-out subset, never used in selection.
#define main oracle_previous_main
#include "oracle.cpp"
#undef main
#include "pairs.hpp"
#include <iomanip>
#include <limits>
#include <sstream>
using Clock=std::chrono::steady_clock;
using wf::Wide;

struct Ledger {
 vector<U>a,b,N;
 U total=0,hidden=0;
 bool operator==(const Ledger& o)const{return a==o.a&&b==o.b&&N==o.N&&total==o.total&&hidden==o.hidden;}
};
static U narrow(Wide x){assert(x<=std::numeric_limits<U>::max());return U(x);}
static Ledger decode(const wf::Answer& a,const Mask& hidden){
 Ledger l;int n=hidden.size();l.a.resize(n);l.b.resize(n);l.N.resize(n);
 for(int r=0;r<n;r++){
  auto s=a.single[r];wf::Moment left{a.all.sum-s.sum,a.all.squares-s.squares};
  l.a[r]=narrow(s.sum);l.b[r]=narrow(a.excess[r]);l.N[r]=narrow(a.all.pairs()-left.pairs()+a.excess[r]);
  l.total+=l.N[r];if(hidden[r])l.hidden+=l.N[r];
 }
 return l;
}
// Pin relaxation: restrict to the original normalized core, omit each pinned row's degree
// obligation, preserve all other witnesses (including those depending on a pinned row)
// and keep the original input universe / bank. No input or support is silently restored.
static wf::System pinned(const wf::System& base,const Mask& pin){
 wf::System out(base.n,base.m);out.base=base.base;out.eligible=base.eligible;assert(base.extra_inputs.empty());
 for(auto c:base.clauses)if(!pin[c.row]){
   out.clause(c.row,c.need);
   for(int j=c.begin;j<c.end;j++)out.witness(base.ws[j].input,base.ws[j].dep);
 }
 out.invert();return out;
}
static wf::Factors build(const wf::System& base,const Mask& pin,const vector<wf::U32>& w,wf::Stats& st){
 auto s=pinned(base,pin);wf::Builder b(s,st,true,false);return b.build(w,"IMPLICIT");
}
static Ledger delta(const wf::System& base,const Mask& pin,const vector<wf::U32>& w,const Mask& hidden,wf::Stats& st){
 auto s=pinned(base,pin);return decode(wf::incremental(s,w,st),hidden);
}
// All relevant targets for the hidden objective are singleton-immune under *any* pin set.
// For each positive factor whose extra payload contains an original hidden row, mark the
// union of both singleton loss lists and the extra payload. Its pairs have that same loss
// union in THIS pinned view. No reuse of the factors across different pin sets.
static Mask hidden_candidates(const wf::Factors& f,const Mask& hidden){
 Mask r(hidden.size());
 for(auto k:f.keys){
  const auto& ex=f.extra[k.payload];
  if(!std::any_of(ex.begin(),ex.end(),[&](int x){return hidden[x];}))continue;
  for(auto list:{&f.single[k.a],&f.single[k.b],&ex})for(int v:*list)r[v]=1;
 }
 return r;
}
// A target-only independent oracle. Evaluate all bank pairs by actual peeling and
// separately record the singleton counts. Factorized methods do not call this routine.
static Ledger exact(const Graph& g,const vector<int>& D,const vector<wf::U32>& w,const Mask& pin,const Mask& hidden){
 Ledger l;int n=g.n;l.a.resize(n);l.b.resize(n);l.N.resize(n);
 vector<Mask> sing(D.size(),Mask(n));
 for(int i=0;i<int(D.size());i++)if(w[D[i]])for(int v:g.peel(D[i],-1,pin)){sing[i][v]=1;l.a[v]+=w[D[i]];}
 for(int i=0;i<int(D.size());i++)if(w[D[i]])for(int j=i+1;j<int(D.size());j++)if(w[D[j]]){
  U mass=U(w[D[i]])*w[D[j]];
  for(int v:g.peel(D[i],D[j],pin)){l.N[v]+=mass;l.b[v]+=mass*(!sing[i][v]&&!sing[j][v]);l.total+=mass;if(hidden[v])l.hidden+=mass;}
 }
 return l;
}
static Wide objective(const Ledger& l,U H0,U A0,int alpha){
 // Minimize remaining loss, with equal-normalized tradeoffs. Empty objectives get zero weight.
 if(alpha==-1)return std::accumulate(l.a.begin(),l.a.end(),Wide(0));
 if(!H0||!A0)return Wide(l.total);
 return Wide(alpha)*l.hidden*A0+Wide(100-alpha)*l.total*H0;
}
static double ms(Clock::time_point t){return chrono::duration<double,milli>(Clock::now()-t).count();}
static string pins_string(const Mask& p){string s;for(int v=0;v<int(p.size());v++)if(p[v]){if(!s.empty())s+=';';s+=to_string(v);}return s;}
struct Eval {Ledger l;wf::Factors f;wf::Stats st;};
static Eval evaluate(const wf::System& s,const Mask& pin,const vector<wf::U32>& w,const Mask& hidden){
 Eval e;e.f=build(s,pin,w,e.st);e.l=decode(e.f.project(w),hidden);return e;
}
int main(int argc,char**argv){
 if(argc!=5){cerr<<"decision case.txt name mode logprefix\n";return 2;}
 ifstream f(argv[1]);int n,m,k,B;f>>n>>m>>k>>B;vector<pair<int,int>>es(m);for(auto&[u,v]:es)f>>u>>v;
 V bank(B),held(B);for(int i=0;i<B;i++)f>>bank[i]>>held[i];assert(f&&B>=2);
 Graph g(n,k,es);wf::Raw raw{n,{},{}};for(auto[u,v]:es)raw.edges.push_back({u,v,1});
 auto s=wf::compile_core(raw,k);assert(s.base==g.core);
 vector<wf::U32>w(m),h(m);for(int i=0;i<B;i++){assert(s.eligible[bank[i]]);w[bank[i]]=1;h[bank[i]]=held[i];}
 Mask nopin(n),hidden(n);
 wf::Stats initial_stats;auto basefactor=build(s,nopin,w,initial_stats);
 auto aa=basefactor.project(w);
 for(int v=0;v<n;v++)hidden[v]=(g.core[v]&&aa.single[v].sum==0);
 auto L0=decode(aa,hidden);auto LH0=decode(basefactor.project(h),hidden);
 assert(L0==exact(g,bank,w,nopin,hidden));assert(LH0==exact(g,bank,h,nopin,hidden));
 U H0=L0.hidden,A0=L0.total;
 V candidates;for(int v=0;v<n;v++)if(g.core[v])candidates.push_back(v);
 V shuffled=candidates;mt19937 rng(7117);shuffle(shuffled.begin(),shuffled.end(),rng);V tie(n);for(int i=0;i<int(shuffled.size());i++)tie[shuffled[i]]=i;
 auto tie_better=[&](int v,int t){return L0.a[v]!=L0.a[t]?L0.a[v]>L0.a[t]:(g.deg[v]!=g.deg[t]?g.deg[v]<g.deg[t]:tie[v]<tie[t]);};
 string name=argv[2],mode=argv[3],pref=argv[4];
 ofstream states(pref+"_states.csv");states<<"case,alpha,budget,pins,pin_ids,train_hidden,train_all,held_hidden,held_all,query_ms,choose_ms,candidates,pruned,score_calls,replays,base_pos_keys,verified\n";
 ofstream bench(pref+"_bench.csv");bench<<"case,alpha,budget,trial,mode,ms,replays,keys,rows,train_total,train_hidden\n";
 // For all checkpoints independent full ledger; additional exact candidate checks on small cases.
 bool delta_opt=(mode=="deltaopt");
 bool checkall=(mode=="allcheck");bool verify_delta=(mode=="allcheck"||mode=="normal");
 int lo=(candidates.size()+99)/100,hi=(5*candidates.size()+99)/100;
 for(int alpha:{-1,0,25,50,75,100}){
  if((delta_opt||mode=="implicit")&&alpha!=50)continue;
  auto score_eval=[&](const Mask& pins){if(!delta_opt)return evaluate(s,pins,w,hidden);Eval e;e.l=delta(s,pins,w,hidden,e.st);return e;};
  Mask pin(n);auto curr=score_eval(pin);U base_pos=curr.st.keys;
  U cand=0,pruned=0,calls=0,replays=0;double query_ms=0,choose_ms=0;
  for(int b=1;b<=hi;b++){
   auto t0=Clock::now();Mask relevant(n);
   if(alpha==-1){for(int v=0;v<n;v++)relevant[v]=curr.l.a[v]>0;}
   else if(alpha==100&&H0)relevant=hidden_candidates(curr.f,hidden);
   else for(int v=0;v<n;v++)relevant[v]=curr.l.N[v]>0;
   int best=-1;Wide minobj=0;
   bool full_audit=checkall&&b==1;
   for(int v:candidates)if(!pin[v]){
    ++cand;Wide val=objective(curr.l,H0,A0,alpha);
    if(relevant[v]){
     auto t=Clock::now();pin[v]=1;auto trial=score_eval(pin);pin[v]=0;
     query_ms+=ms(t);++calls;replays+=trial.st.replays;
     val=objective(trial.l,H0,A0,alpha);
     assert(trial.l.total<=curr.l.total&&trial.l.hidden<=curr.l.hidden);
     if(full_audit){pin[v]=1;auto ref=exact(g,bank,w,pin,hidden);pin[v]=0;assert(ref==trial.l);}
    }else{
     ++pruned;
     if(full_audit){pin[v]=1;auto ref=exact(g,bank,w,pin,hidden);pin[v]=0;assert(objective(ref,H0,A0,alpha)==val);}
    }
    if(best<0||val<minobj||(val==minobj&&tie_better(v,best))){best=v;minobj=val;}
   }
   assert(best>=0&&minobj<=objective(curr.l,H0,A0,alpha));
   pin[best]=1;curr=score_eval(pin);assert(objective(curr.l,H0,A0,alpha)==minobj);
   choose_ms+=ms(t0);
   if(b==lo||b==hi){
    wf::Stats heldstats;auto heldout=delta_opt?delta(s,pin,h,hidden,heldstats):decode(curr.f.project(h),hidden);auto trainref=exact(g,bank,w,pin,hidden);auto testref=exact(g,bank,h,pin,hidden);
    assert(curr.l==trainref&&heldout==testref);
    if(alpha==50&&!delta_opt){
     vector<wf::U32> weight(m);for(int i=0;i<B;i++)weight[bank[i]]=(i*17+13)%6;
     assert(decode(curr.f.project(weight),hidden)==exact(g,bank,weight,pin,hidden));
    }
    // All checkpoint scores verified, then paired timing against unmodified rollback scorer.
    for(int budget:{1,5})if(b==(budget==1?lo:hi)){
     states<<name<<','<<alpha<<','<<budget<<','<<b<<','<<pins_string(pin)<<','<<H0-curr.l.hidden<<','<<A0-curr.l.total<<','<<LH0.hidden-heldout.hidden<<','<<LH0.total-heldout.total<<','<<query_ms<<','<<choose_ms<<','<<cand<<','<<pruned<<','<<calls<<','<<replays<<','<<base_pos<<",1\n";
     // alpha=50: 3 paired timing repetitions on same frozen state. Additional full checks
     // are outside timing. Shared host, query-only, no disk serialization.
     if(alpha==50&&verify_delta)for(int rep=0;rep<3;rep++)for(int turn=0;turn<2;turn++){
      bool implicit=(rep+turn)%2==0;wf::Stats st;auto t=Clock::now();Ledger l;
      if(implicit){auto fact=build(s,pin,w,st);l=decode(fact.project(w),hidden);}
      else l=delta(s,pin,w,hidden,st);
      double wall=ms(t);assert(l==curr.l);
      int rows=0;for(U x:l.N)rows+=x!=0;
      bench<<name<<','<<alpha<<','<<budget<<','<<rep<<','<<(implicit?"IMPLICIT":"DELTA")<<','<<wall<<','<<st.replays<<','<<st.keys<<','<<rows<<','<<l.total<<','<<l.hidden<<'\n';
     }
    }
   }
  }
 }
 cout<<name<<','<<n<<','<<candidates.size()<<','<<B<<','<<accumulate(held.begin(),held.end(),0)<<','<<H0<<','<<A0<<','<<LH0.hidden<<','<<LH0.total<<','<<mode<<'\n';
}
