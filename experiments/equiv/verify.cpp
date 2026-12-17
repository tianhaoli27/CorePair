// Positive greatest fixed points. A mask uses one bit per fact or one bit per row.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
using Mask=uint32_t;
using Count=uint64_t;
using Family=vector<Mask>;
using Totals=map<string,Count>;
constexpr int INF=90;
Mask bit(int i){return Mask(1)<<i;}
void require(bool x,string const& detail){if(!x)throw runtime_error(detail);}
struct ID{Mask x,p;};
struct Need{Mask row;int tau;vector<ID> ids;};
struct View{int n,m; vector<Need> spec;};
struct Arc{int u,v,s;};
struct Pattern{string name;vector<int> labels;vector<Arc> arcs;};
using Graph=vector<Arc>;
vector<Pattern> patterns={
 {"outcycle",{-1},{{0,0,0}}},
 {"signed",{-1,-1},{{0,0,1},{0,1,2},{1,0,1}}},
 {"alt",{-1,-1},{{0,1,1},{1,0,2}}},
 {"nested",{-1,-1},{{0,0,1},{1,1,1},{1,0,2}}},
 {"deptnested",{-1,-1,0},{{0,0,0},{1,1,0},{1,2,0},{2,0,0}}}
};
View translate(int n,Graph const& g,Pattern const& p){
 View v{int(n*p.labels.size()),int(g.size()),{}};
 for(int h=0;h<int(p.labels.size());++h)for(int i=0;i<n;++i){
  Mask r=bit(h*n+i);
  if(p.labels[h]!=-1&&p.labels[h]!=i%3){v.spec.push_back({r,1,{}});continue;}
  for(auto t:p.arcs)if(t.u==h){
   Need c{r,1,{}};
   for(int j=0;j<int(g.size());++j){
    auto a=g[j];
    if(a.u==i&&(t.s==0||t.s==a.s))c.ids.push_back({bit(j),bit(t.v*n+a.v)});
   }
   v.spec.push_back(c);
  }
 }
 return v;
}
// Synchronous raw arc scan, independent of the expression over witness IDs.
Mask graph_truth(int n,Graph const& g,Pattern const& p,Mask removed){
 Mask live=bit(n*int(p.labels.size()))-1;
 for(int h=0;h<int(p.labels.size());++h)for(int u=0;u<n;++u)
  if(p.labels[h]>=0&&p.labels[h]!=u%3)live &= ~bit(h*n+u);
 for(;;){
  Mask next=live;
  for(auto link:p.arcs){
   Mask supported=0;
   for(int j=0;j<int(g.size());++j){
    auto e=g[j];
    if(!(removed&bit(j))&&(link.s==0||link.s==e.s)&&(live&bit(link.v*n+e.v)))supported|=bit(e.u);
   }
   next&=~(((bit(n)-1)^supported)<<(n*link.u));
  }
  if(next==live)return live;
  live=next;
 }
}
// Union of all postfixed sets, enumerated without a peeling step.
Mask finite_truth(View const& v,Mask removed){
 Mask ans=0;
 for(Mask candidate=1;candidate<bit(v.n);++candidate){
  bool ok=true;
  for(auto const& c:v.spec)if(c.row&candidate){
   int count=0;
   for(auto w:c.ids)if(!(removed&w.x)&&(w.p&candidate)==w.p)++count;
   if(count<c.tau){ok=false;break;}
  }
  if(ok)ans|=candidate;
 }
 return ans;
}
// Symbolic descent over inclusion-minimal positive supports.
void insert_min(Family& fam,Mask a){
 for(Mask b:fam)if((a&b)==b)return;
 erase_if(fam,[&](Mask b){return (a&b)==a;});
 fam.push_back(a);
}
Family prod(Family const& a,Family const& b){
 Family c;for(auto x:a)for(auto y:b)insert_min(c,x|y);return c;
}
vector<Family> supports(View const& v){
 vector<Family> old(v.n,Family{0});
 for(int t=0;t<=v.n;++t){
  vector<Family> fresh(v.n,Family{0});
  for(auto const& c:v.spec){
   int o=countr_zero(c.row);
   vector<Family> atleast(c.tau+1);
   atleast[0]={0};
   for(auto w:c.ids){
    Family body{w.x};
    for(Mask b=w.p;b;b&=(b-1))body=prod(body,old[countr_zero(b)]);
    for(int j=c.tau;j>=1;--j)
     for(auto b:atleast[j-1])for(auto x:body)insert_min(atleast[j],b|x);
   }
   fresh[o]=prod(fresh[o],atleast[c.tau]);
  }
  for(auto& family:fresh)sort(family.begin(),family.end());
  if(old==fresh)return old;
  old.swap(fresh);
 }
 throw runtime_error("symbolic descent");
}
Mask descend(vector<Need> const& rows,Mask start,Mask deleted){
 for(;;){
  Mask after=start;
  for(auto const& c:rows)if(start&c.row){
   int rem=c.tau;
   for(auto id:c.ids)if(!(id.x&deleted)&&!(id.p&~start)&&!--rem)break;
   if(rem>0)after&=~c.row;
  }
  if(start==after)return start;
  start=after;
 }
}
struct Separation{
 int cost=INF;
 Mask context=0,owner=0;
 void add(Mask z,Mask r){
  if(popcount(z)<cost){cost=popcount(z);context=z;owner=r;}
 }
};
Separation local(View const& v,Mask U,Mask e,Mask f,Mask& owners,int& damaged,Totals& stats){
 vector<Need> rep;
 Mask both=e|f;owners=0;damaged=0;
 for(auto const& c:v.spec)if(c.row&U){
  Need z{c.row,c.tau,{}};
  for(auto w:c.ids){
   if((w.p&~U)||(w.x&both)==both)continue;
   z.ids.push_back(w);
   if(w.x&both){owners|=c.row;++damaged;}
  }
  rep.push_back(z);
 }
 Separation best;
 for(Mask candidates=owners;candidates;candidates&=candidates-1){
  Mask r=candidates&-candidates,rows=r,at=0;
  for(;;){
   Mask init=rows;
   for(auto const& c:rep)if(rows&c.row)for(auto w:c.ids){rows|=w.p;at|=w.x;}
   if(init==rows)break;
  }
  at&=~both;
  vector<Need> selected;
  for(auto const& c:rep)if(rows&c.row)selected.push_back(c);
  ++stats["slices"];
  stats["full_context_slots_per_owner"]+=bit(v.m-2);
  stats["local_context_slots_per_owner"]+=bit(popcount(at));
  stats["max_local_width"]=max(stats["max_local_width"],Count(popcount(at)));
  for(Mask s=at;;s=(s-1)&at){
   bool a=descend(selected,rows,s|e)&r;
   bool b=descend(selected,rows,s|f)&r;
   bool c=descend(selected,rows,s|both)&r;
   if(a!=b)best.add(s,r);
   else if(a!=c)best.add(s|e,r);
   if(s==0)break;
  }
 }
 return best;
}
void dump(Totals s,string name){
 cout<<"{\"suite\":\""<<name<<"\"";
 for(auto [k,v]:s)cout<<",\""<<k<<"\":"<<v;
 cout<<",\"errors\":0}\n";
}
static ofstream examples;
static set<string> seen;
void save_example(string tag,string suite,int id,View const& v,Mask e,Mask f,Mask U,Mask T,int d,Mask ctx){
 if(!seen.insert(suite+"/"+tag).second)return;
 examples<<"{\"case\":\""<<tag<<"\",\"suite\":\""<<suite<<"\",\"instance\":"<<id
 <<",\"rows\":"<<v.n<<",\"facts\":"<<v.m<<",\"e\":"<<countr_zero(e)<<",\"f\":"<<countr_zero(f)
 <<",\"common_live_mask\":"<<U<<",\"contested_owner_mask\":"<<T<<",\"distance\":"<<(d==INF?"null":to_string(d))
 <<",\"context_mask\":"<<ctx<<",\"clauses\":[";
 bool first=true;
 for(auto const& c:v.spec){
  if(!first)examples<<",";
  first=false;
  examples<<"["<<countr_zero(c.row)<<","<<c.tau<<",[";
  for(int q=0;q<int(c.ids.size());++q){
   auto w=c.ids[q];if(q)examples<<",";
   examples<<"["<<w.x<<","<<w.p<<"]";
  }
  examples<<"]]";
 }
 examples<<"]}\n";
}
// A typed block with two positions. Test the proposed context in the independent truth table.
void two_positions(View const& v,Mask U,Mask e,Mask f,vector<Mask> const& truth,int actual,Totals& stats){
 ++stats["active_two_position_pairs"];
 bool disputed=false;
 for(int dir=0;dir<2;++dir,swap(e,f)){
  for(auto const& c:v.spec)if(U&c.row){
   Mask matched=0;
   for(auto id:c.ids)if((id.p&~U)==0){
    require(popcount(id.x)==1&&!(id.x&matched),"one ID per arc and position");
    matched|=id.x;
   }
   if(!(matched&e))continue;
   disputed=true;
   Mask choices=matched&~(e|f),left=e;
   for(int j=1;j<c.tau;++j){
    require(choices!=0,"spare matching arcs");
    left|=choices&-choices;choices&=choices-1;
   }
   Mask z=matched&~left;
   require(popcount(z)==popcount(matched)-c.tau&&popcount(z)>=actual,"slack");
   require(truth[z|f]==U&&!(truth[z|e]&c.row),"typed separator");
   ++stats["constructed_separators"];
   stats["tight_separators"]+=actual==popcount(z);
  }
 }
 require((actual==INF)==!disputed,"two-position necessity");
 stats["active_two_position_disputed"]+=disputed;
}

void inspect(View const& v,vector<Mask> const& truth,Totals& stats,string suite,int index){
 ++stats["systems"];stats["states"]+=truth.size();stats["row_checks"]+=Count(v.n)*truth.size();
 auto minsets=supports(v);
 Mask base=truth[0];
 vector<Mask> owners(v.m);
 for(auto const& c:v.spec)for(auto w:c.ids)for(Mask a=w.x;a;a&=a-1)owners[countr_zero(a)]|=c.row;
 for(Mask d=0;d<truth.size();++d){
  Mask pred=0;
  for(int r=0;r<v.n;++r)for(auto p:minsets[r])if(!(d&p)){pred|=bit(r);break;}
  require(pred==truth[d],"support prediction");
  require(descend(v.spec,bit(v.n)-1,d)==truth[d],"full fixed point");
 }
 bool strict=false,different=false;
 for(int i=0;i<v.m;++i)for(int j=i+1;j<v.m;++j){
  Mask e=bit(i),f=bit(j);
  bool active=truth[e]!=base;
  auto cls=active?"active_":"quiet_";
  ++stats["pairs"];
  int ref=INF,disjoint=INF;
  Mask ctx=0;
  for(Mask z=0;z<truth.size();++z){
   if(truth[z|e]!=truth[z|f]){
    if(popcount(z)<ref){ref=popcount(z);ctx=z;}
    if(!(z&(e|f)))disjoint=min(disjoint,popcount(z));
   }
  }
  stats["pair_contexts"]+=truth.size();
  bool same=true;
  for(auto const& family:minsets)for(auto x:family)if(bool(x&e)!=bool(x&f))same=false;
  require(same==(ref==INF),"support columns");
  if(truth[e]!=truth[f]){require(ref==0,"different singletons");continue;}
  ++stats[string(cls)+"equal_exit_pairs"];
  Mask T;int damaged;
  auto sep=local(v,truth[e],e,f,T,damaged,stats);
  require(sep.cost==ref,"local radius");
  if(ref!=INF)require((truth[sep.context|e]^truth[sep.context|f])&sep.owner,"separator");
  if(active&&(suite=="nested"||suite=="outcycle"||suite=="signed"||suite=="alt"||suite=="two-thresholds"||suite=="nested-sinks"))
   two_positions(v,truth[e],e,f,truth,ref,stats);
  if(active&&(suite=="nested"||suite=="nested-sinks")){
   require(truth[e|f]==truth[e]&&ref==disjoint,"nested external separation");
   ++stats["nested_joint_checks"];
  }
  if(T==0){
   require(ref==INF,"signature");
   ++stats[string(cls)+"equal_signatures"];
  }else{
   ++stats[string(cls)+"disputed"];
   if(ref==INF){
    ++stats[string(cls)+"safe_extra"];
    if(active)strict=true;
    save_example(string(cls)+"safe_extra",suite,index,v,e,f,truth[e],T,ref,ctx);
   }
   if(ref>1)++stats[string(cls)+"safe_extra_for_pairs"];
  }
  if(disjoint==INF&&ref!=INF)++stats[string(cls)+"disjoint_only_false_merges"];
  if(ref!=INF&&ref>1){
   ++stats[string(cls)+"second_order_only"];
   different|=active;
   save_example(string(cls)+"second_order_only",suite,index,v,e,f,truth[e],T,ref,ctx);
  }
  if(active&&popcount(owners[i])<=1&&popcount(owners[j])<=1){
   ++stats["single_owner_active_pairs"];
   require(T==0&&ref==INF,"one owner");
  }
  if(disjoint!=INF)++stats["equal_exits_distinguished_disjoint"];
  ++stats["distance_"+(ref==INF?string("inf"):to_string(ref))];
 }
 stats["systems_with_extra_active_equivalence"]+=strict;
 stats["systems_with_second_order_only_active"]+=different;
}

using CNF=vector<array<int,3>>;
View reduce(int n,CNF const& clauses){
 View v{2*n+2,2+2*n+int(clauses.size())*3,{}};
 Mask x=bit(2*n),r=bit(2*n+1);
 for(int literal=0;literal<2*n;++literal)v.spec.push_back({bit(literal),1,{{bit(2+literal),0}}});
 v.spec.push_back({x,1,{{bit(0),0}}});
 v.spec.push_back({x,1,{{bit(1),0}}});
 int j=2+2*n;
 for(auto cl:clauses){
  Need z{r,1,{}};
  for(int literal:cl)z.ids.push_back({bit(j++),bit(literal)});
  v.spec.push_back(z);
 }
 Need r_need{r,1,{{bit(0),0}}};
 for(int i=0;i<n;++i)r_need.ids.push_back({bit(2+2*i),bit(2*i+1)});
 v.spec.push_back(r_need);
 vector<int> occ(v.m);
 for(auto const& z:v.spec){
  require(z.tau==1,"tau");
  for(auto w:z.ids){
   require(popcount(w.x)==1&&popcount(w.p)<=1,"premise arity");
   require(w.p==0||(z.row==r&&w.p<bit(2*n)),"depth one");
   require(++occ[countr_zero(w.x)]<=2,"input occurrences");
  }
 }
 return v;
}
bool satisfiable(int n,CNF const& f){
 for(Mask a=0;a<bit(n);++a){
  bool yes=true;
  for(auto q:f){
   bool clause=false;
   for(auto x:q)clause|=int((a>>(x/2))&1)!=(x&1);
   if(!clause){yes=false;break;}
  }
  if(yes)return true;
 }
 return false;
}
void cases(int n,Totals& stats){
 vector<array<int,3>> cl;
 for(int i=0;i<2*n;++i)for(int j=i;j<2*n;++j)for(int k=j;k<2*n;++k)cl.push_back({i,j,k});
 for(int i=0;i<int(cl.size());++i)for(int j=i;j<int(cl.size());++j){
  CNF f={cl[i],cl[j]};
  bool ok=satisfiable(n,f);
  View v=reduce(n,f);
  int distance=INF;
  vector<Mask> full(bit(v.m));
  for(Mask z=0;z<full.size();++z)full[z]=descend(v.spec,bit(v.n)-1,z);
  require((full[0]^full[1])==bit(2*n)&&full[1]==full[2]&&full[1]==full[3],"coinciding exits");
  for(Mask z=0;z<full.size();++z)if(full[z|1]!=full[z|2])distance=min(distance,popcount(z));
  require(distance==(ok?n:INF),"SAT distance");
  Mask owner;int damaged;
  auto sep=local(v,full[1],1,2,owner,damaged,stats);
  require(damaged==1&&owner==bit(2*n+1)&&sep.cost==distance,"disputed owner");
  ++stats["formulas"];++stats[ok?"satisfiable":"unsatisfiable"];
  stats["all_contexts_including_private_gates"]+=full.size();
 }
}
// Flat threshold obligations. A tested fact can occur at most twice.
using Counts=vector<vector<int>>;
int flat_distance(Counts const& ids,vector<int> const& tau,int e,int f){
 int n=int(ids.size()),m=int(ids[0].size()),ans=INF;
 for(int side=0;side<2;++side,swap(e,f)){
  // The surviving branch sees f only. The failing branch sees e or neither.
  vector<int> slack(n);
  for(int c=0;c<n;++c){
   slack[c]=-tau[c];
   for(int i=0;i<m;++i)if(i!=e)slack[c]+=ids[c][i];
  }
  if(*min_element(slack.begin(),slack.end())<0)continue;
  for(int c=0;c<n;++c){
   vector<int> hits(n+1);
   int doubles=0;
   for(int i=0;i<m;++i)if(i!=e&&i!=f){
    if(ids[c][i]==2)++doubles;
    if(ids[c][i]!=1)continue;
    int s=n;
    for(int j=0;j<n;++j)if(j!=c&&ids[j][i])s=j;
    ++hits[s];
   }
   int units=hits[n];
   for(int j=0;j<n;++j)if(j!=c)units+=min(hits[j],slack[j]);
   for(int extra=0;extra<2;++extra){
    int loss=slack[c]-ids[c][f]+(extra?0:ids[c][e])+1;
    for(int twice=0;twice<=doubles;++twice){
     int once=max(0,loss-2*twice);
     if(once<=units&&once+2*twice<=slack[c])ans=min(ans,extra+once+twice);
    }
   }
  }
 }
 return ans;
}
void flat_cases(int n,int m,Totals& stats){
 vector<pair<int,int>> loc;
 for(int a=0;a<=n;++a)for(int b=a;b<=n;++b)loc.emplace_back(a,b);
 int layouts=1;for(int i=0;i<m;++i)layouts*=int(loc.size());
 for(int index=0;index<layouts;++index){
  Counts ids(n,vector<int>(m,0));int mask=index;
  vector<int> sizes(n);
  for(int i=0;i<m;++i){
   auto [a,b]=loc[mask%loc.size()];mask/=int(loc.size());
   for(int c:{a,b})if(c!=n){++ids[c][i];++sizes[c];}
  }
  int variants=1;for(int k:sizes)variants*=max(k,1);
  for(int code=0;code<variants;++code){
   int copy=code;
   vector<int> tau(n);
   for(int c=0;c<n;++c){
    int base=max(1,sizes[c]);tau[c]=1+copy%base;copy/=base;
   }
   Family truth(bit(m),1);
   for(Mask z=0;z<bit(m);++z)for(int c=0;c<n;++c){
    int s=sizes[c];
    for(int i=0;i<m;++i)if(z&bit(i))s-=ids[c][i];
    if(s<tau[c])truth[z]=0;
   }
   ++stats["systems"];
   stats["states"]+=truth.size();
   for(int e=0;e<m;++e)for(int f=e+1;f<m;++f){
    int d=INF;
    for(Mask z=0;z<bit(m);++z)if(truth[z|bit(e)]!=truth[z|bit(f)])d=min(d,popcount(z));
    require(flat_distance(ids,tau,e,f)==d,"flat threshold distance");
    ++stats["pairs"];
    ++stats["distance_"+(d==INF?string("inf"):to_string(d))];
    stats["pair_contexts"]+=truth.size();
   }
  }
 }
}

void strict_cases(){
 Pattern trio{"three-positions",{0,0,1,2,-1,0},{{0,2,1},{0,3,2},{1,4,1},{1,5,1}}};
 Graph arcs={{0,1,1},{0,2,2},{0,3,1}};
 View v=translate(4,arcs,trio);
 vector<Mask> truth(8);
 for(Mask d=0;d<8;++d)truth[d]=graph_truth(4,arcs,trio,d);
 require((truth[0]^truth[1])==1&&truth[1]==truth[2],"three positions singleton");
 for(Mask d=0;d<8;++d)require(truth[d|1]==truth[d|2],"three positions context");
 Mask T;int count;Totals triple;
 auto sep=local(v,truth[1],1,2,T,count,triple);
 require(sep.cost==INF&&T==bit(4)&&count==1,"three positions owner");
 inspect(v,truth,triple,"three-positions",0);dump(triple,"three-positions");
 Totals th;
 for(int b=2;b<=8;++b)for(int tau=1;tau<b;++tau){
  View h{b+2,b,{}};
  for(int k:{b,tau}){
   Need clause{k==b?1u:2u,k,{}};
   for(int j=0;j<b;++j)clause.ids.push_back({bit(j),bit(j+2)});
   h.spec.push_back(clause);
  }
  vector<Mask> raw(bit(b));
  for(Mask d=0;d<bit(b);++d)raw[d]=(bit(b+2)-4)|(d==0?1:0)|(b-popcount(d)>=tau?2:0);
  inspect(h,raw,th,"two-thresholds",b*10+tau);
 }
 require(th["pairs"]==th["active_two_position_disputed"]&&th["tight_separators"]==2*th["pairs"],"sharp bound");
 dump(th,"two-thresholds");
 Totals nest;
 for(int q=1;q<=5;++q){
  // x=0, y=1, w=2. Each z_i has only a positive return arc to y.
  Graph g={{0,1,1},{0,2,2},{1,2,1},{2,1,1},{1,3,2},{2,3,2}};
  for(int i=0;i<q;++i){g.push_back({0,3+i,1});g.push_back({3+i,1,1});}
  int n=q+3;
  View x=translate(n,g,patterns[3]);
  vector<Mask> raw(bit(x.m));
  for(Mask d=0;d<bit(x.m);++d)raw[d]=graph_truth(n,g,patterns[3],d);
  int dmin=INF;
  for(Mask d=0;d<bit(x.m);++d)if(raw[d|1]!=raw[d|2])dmin=min(dmin,popcount(d));
  require(raw[1]==raw[2]&&(raw[0]^raw[1])==bit(n)&&dmin==q,"nested sharpness");
  inspect(x,raw,nest,"nested-sinks",q);
 }
 dump(nest,"nested-sinks");
}

// Distinct all-context answers despite matching every singleton and pair.
void round_labels(){
 // x=e AND f.  b=x OR g.  c=b AND (e OR g).
 View v{3,3,{{1,1,{{1,0}}},{1,1,{{2,0}}},{2,1,{{0,1},{4,0}}},
             {4,1,{{0,2}}},{4,1,{{1,0},{4,0}}}}};
 vector<Mask> truth(8);
 for(Mask z=0;z<8;++z)truth[z]=finite_truth(v,z);
 for(Mask z=0;z<8;++z)require(truth[z|1]==truth[z|2],"same final rows");
 auto once=[&](Mask z,Mask start){
  Mask next=start;
  for(auto const& c:v.spec)if(start&c.row){
   bool live=false;
   for(auto id:c.ids)if(!(id.x&z)&&!(id.p&~start))live=true;
   if(!live)next&=~c.row;
  }
  return next;
 };
 Mask u=truth[1]&truth[4];
 require(u==6&&once(5,u)==0&&once(6,u)==4&&once(6,4)==0,"different first steps");
 Totals s;
 inspect(v,truth,s,"first-step",0);
 dump(s,"first-step");
}
void same_low_orders(){
 CNF bad,good;
 for(int j=0;j<8;++j)bad.push_back({j&1,2+((j>>1)&1),4+((j>>2)&1)});
 good=bad;good[7]=good[6];
 auto left=reduce(3,bad),right=reduce(3,good);
 require(!satisfiable(3,bad)&&satisfiable(3,good),"three literals");
 require(left.m==right.m&&left.m==32&&left.n==right.n,"matching domains");
 Totals t;
 auto check=[&](Mask z){
  auto a=descend(left.spec,bit(left.n)-1,z),a2=descend(right.spec,bit(right.n)-1,z);
  require(a==a2,"all rows through order two");
  ++t["matching_states"];
  t["matching_row_checks"]+=left.n;
 };
 check(0);
 for(int i=0;i<left.m;++i){
  check(bit(i));for(int j=i+1;j<left.m;++j)check(bit(i)|bit(j));
 }
 // Missing clause had all negative signs. Keep the three positive literals.
 Mask z=bit(3)|bit(5)|bit(7);
 auto diff=[&](View const& v){return descend(v.spec,bit(v.n)-1,z|1)^descend(v.spec,bit(v.n)-1,z|2);};
 require(diff(left)==0&&diff(right)==bit(7),"third context");
 t["separating_context_size"]=popcount(z);
 t["input_facts"]=left.m;
 t["rows"]=left.n;
 dump(t,"same-low-orders");
}

int main(int argc,char**argv)try{
 if(argc!=2)throw runtime_error("usage: verify cases.jsonl");
 examples.open(argv[1]);require(bool(examples),"open examples");
 Totals total; View v; int q,inst=0;
 while(cin>>v.n>>v.m>>q){
  v.spec.clear();
  for(int j=0;j<q;++j){
   int r,t,l;cin>>r>>t>>l;
   Need z{bit(r),t,{}};
   for(int k=0;k<l;++k){
    Mask a,b;cin>>a>>b;z.ids.push_back({a,b});
   }
   v.spec.push_back(z);
  }
  vector<Mask> truth(bit(v.m));
  for(Mask i=0;i<truth.size();++i)truth[i]=finite_truth(v,i);
  inspect(v,truth,total,"logic",inst++);
 }
 require(total["systems"]==4128&&total["states"]==121440&&total["pairs"]==34312,"fixture totals");
 require(total["active_equal_signatures"]==8083&&total["quiet_equal_signatures"]==2658,"signature totals");
 require(total["equal_exits_distinguished_disjoint"]==4701,"disjoint negative controls");
 dump(total,"logic");cout.flush();
 map<string,Totals> arrays;int generated=0;
 for(int n=1;n<=4;++n){
  int radix=n==4?2:3,cap=1;
  for(int t=0;t<n*(n-1);++t)cap*=radix;
  for(int mask=0;mask<cap;++mask){
   Graph g;int rem=mask;
   for(int u=0;u<n;++u)for(int v1=0;v1<n;++v1)if(u!=v1){
    int num=rem%radix;rem/=radix;
    if(num){
     int sign=radix==3?num:1+((u*7+v1*3+popcount(unsigned(mask)))%3==0);
     g.push_back({u,v1,sign});
    }
   }
   for(auto const& p:patterns){
    View x=translate(n,g,p);
    vector<Mask> truth(bit(x.m));
    for(Mask d=0;d<truth.size();++d)truth[d]=graph_truth(n,g,p,d);
    inspect(x,truth,arrays[p.name],p.name,generated);
   }
   ++generated;
  }
 }
 require(generated==4835,"directed snapshots");
 Count pairs=0;
 for(auto const& [name,value]:arrays){dump(value,name);pairs+=value.at("pairs");}
 require(pairs==362240,"directed pairs");
 cout.flush();
 strict_cases();same_low_orders();round_labels();
 for(int n=2;n<=3;++n){Totals flat;flat_cases(n,7-n,flat);dump(flat,"flat-"+to_string(n));}
 cout.flush();
 for(int n=2;n<=3;++n){Totals sat;cases(n,sat);dump(sat,"3CNF-"+to_string(n));}
 return 0;
}catch(exception const& e){cerr<<"verification stopped: "<<e.what()<<"\n";return 1;}
