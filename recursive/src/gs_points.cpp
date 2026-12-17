#include <fstream>
#include <sstream>
#include <random>
#include <numeric>
#include "index.hpp"
#include "ours-csr-new/seq-csr-new.h"
#include "view.hpp"
#ifdef DIFF_CALLBACK
#include "gs_journal.hpp"
#endif
int cnt_Vs=0,cnt_Vp=0,cnt_S=0,cnt_tag=0,cnt_rebalance_max_tag=0,cnt_edge=0,cnt_edge2=0,cnt_ominsert=0,cnt_omdelete=0,cnt_Q_size=0,cnt_rebalance_size=0,g_debug=0;
using namespace wf;using Id=factors::Id;
struct Req{int row;Id a,b;vector<Id>want;};
int main(int argc,char**argv)try{
 if(argc!=3)throw std::runtime_error("astro-index trace");
 auto start=now();factors::Index idx(argv[1],10);auto opened=now()-start;vector<Req> qs;std::ifstream fin(argv[2]);
 for(string s;std::getline(fin,s);){std::istringstream l(s);Req q;l>>q.row>>q.a>>q.b;for(Id v;l>>v;)q.want.push_back(v);qs.push_back(std::move(q));}
 if(qs.size()!=52||idx.nodes.size()!=8177||idx.edges.size()!=158774)throw std::logic_error("different trace/snapshot");
 vector<std::pair<int,int>> edges;for(auto e:idx.edges)edges.emplace_back(e.u,e.v);
 Ints perm(qs.size());std::iota(perm.begin(),perm.end(),0);std::mt19937 rng(71);vector<Id> ans,scratch;ans.reserve(idx.nodes.size());scratch.reserve(idx.nodes.size());
 std::cout<<"pass,row,mode,index_open_ns,init_ns,delete_ns,project_ns,query_ns,reset_ns,exits\n";
 #ifdef DIFF_CALLBACK
 auto ib=now();auto graph=gadget::CreateOurCSRGRAPH(edges,idx.nodes.size(),edges.size());Ints core(idx.nodes.size()),order(core.size());SeqCM::CoreMaint maint(core.size(),graph,core);maint.ComputeCore(core,order,true);maint.Init(order);auto init=now()-ib;
 #endif
 for(int pass=0;pass<8;++pass){std::shuffle(perm.begin(),perm.end(),rng);for(int at:perm){auto& q=qs[at];
 #ifdef DIFF_CALLBACK
  vector<int> modes{0,1,2};int off=(pass+at)%3;std::rotate(modes.begin(),modes.begin()+off,modes.end());
  for(int route:modes){
   auto b=now();U64 mid=0,done=0,reset=0;
   if(!route){idx.decode(q.a,q.b,ans,scratch);mid=b;done=now();}
   else{changed.clear();auto a=idx.edges[q.a],z=idx.edges[q.b];maint.EdgeRemove(a.u,a.v);maint.EdgeRemove(z.u,z.v);mid=now();ans.clear();
    if(route==1){for(Id i=0;i<core.size();++i)if(core[i]<10)ans.push_back(idx.nodes[i]);}
    else{for(auto [v,k]:changed)if(k==10)ans.push_back(idx.nodes[v]);std::sort(ans.begin(),ans.end());}
    done=now();rewind_log(0);changed.clear();reset=now()-done;}
   if(ans!=q.want)throw std::logic_error("ordered result");
   std::cout<<pass<<','<<q.row<<','<<(route==0?"decode":route==1?"scan-journal":"callback")<<','<<opened<<','<<(route?init:0)<<','<<mid-b<<','<<done-mid<<','<<done-b<<','<<reset<<','<<ans.size()<<'\n';
  }
 #else
  auto prep=now();auto graph=gadget::CreateOurCSRGRAPH(edges,idx.nodes.size(),edges.size());Ints core(idx.nodes.size()),order(core.size());SeqCM::CoreMaint maint(core.size(),graph,core);maint.ComputeCore(core,order,true);maint.Init(order);auto b=now();auto a=idx.edges[q.a],z=idx.edges[q.b];maint.EdgeRemove(a.u,a.v);maint.EdgeRemove(z.u,z.v);auto mid=now();
  ans.clear();for(Id i=0;i<core.size();++i)if(core[i]<10)ans.push_back(idx.nodes[i]);auto end=now();if(ans!=q.want)throw std::logic_error("original");
  std::cout<<pass<<','<<q.row<<",scan-original,"<<opened<<','<<b-prep<<','<<mid-b<<','<<end-mid<<','<<end-b<<','<<b-prep<<','<<ans.size()<<'\n';
 #endif
 }}
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
