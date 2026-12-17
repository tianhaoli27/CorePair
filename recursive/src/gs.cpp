#include "gs_common.hpp"
#include "ours-csr-new/seq-csr-new.h"
#include "gs_journal.hpp"
#include <map>
#ifdef CORE_ONLY
#include "gs_core_snapshot.hpp"
#endif

int cnt_Vs=0,cnt_Vp=0,cnt_S=0,cnt_tag=0,cnt_rebalance_max_tag=0;
int cnt_edge=0,cnt_edge2=0,cnt_omorder=0,cnt_ominsert=0,cnt_omdelete=0;
int cnt_ominsert_mid=0,cnt_omsplit=0,cnt_Q_size=0,g_debug=0;
using Event=std::pair<int,int>; // (vertex, threshold just lost)
using lab::U;
struct Score {U a=0,b=0,total=0;};

int main(int argc,char** argv) try {
    if(argc<8)throw std::runtime_error("GS GRAPH N K UNUSED OUT_PREFIX|- WEIGHTS...");
    uint64_t start=lab::ns();
    auto edges=lab::load<lab::Pair>(argv[2]);
    int n=std::stoi(argv[3]), only=std::stoi(std::string(argv[4]).substr(1));
    #ifdef CORE_ONLY
    const auto raw_size=edges.size();FixedCore fixed(edges,n,only);
    #endif
    std::vector<std::pair<int,int>> pairs;pairs.reserve(edges.size());
    for(auto [u,v]:edges)pairs.emplace_back(u,v);
    auto graph=gadget::CreateOurCSRGRAPH(pairs,n,edges.size());
    std::vector<int> core(n),order(n);
    SeqCM::CoreMaint engine(n,graph,core);
    engine.ComputeCore(core,order,true);engine.Init(order);
    int height=core.empty()?0:*std::max_element(core.begin(),core.end());
    auto owner=[&](int e){auto [u,v]=edges[e];return std::min(core[u],core[v]);};
    auto ready=lab::ns();
    std::cout<<"policy,height,layers,edge_slots,vertex_slots,disk_bytes,spectrum_ns,build_ns,open_ns,setup_ns,kernel_ns,query_ns,from_start_ns,rows,fingerprint,peels\n";
    for(int arg=7;arg<argc;++arg) {
        auto begin=lab::ns();
        auto w=lab::load<uint32_t>(argv[arg]);
        #ifdef CORE_ONLY
        if(w.size()!=raw_size)throw std::runtime_error("raw weight length");
        std::vector<uint32_t> selected;selected.reserve(edges.size());for(int i:fixed.raw_edges)selected.push_back(w[i]);w.swap(selected);
        #endif
        if(w.size()!=edges.size())throw std::runtime_error("weight size");
        std::vector<int> bank,levels;
        for(int e=0;e<int(w.size());++e)if(w[e] && (!only || owner(e)>=only)){
            bank.push_back(e);levels.push_back(owner(e));
        }
        std::map<Event,Score> ledger;
        std::vector<std::vector<Event>> singles(bank.size());
        uint64_t calls=0;
        auto remove=[&](int e) {auto [u,v]=edges[e];++calls;engine.EdgeRemove(u,v);};
        auto kernel=lab::ns();
        for(size_t i=0;i<bank.size();++i) {
            changed.clear();remove(bank[i]);singles[i]=changed;
            std::sort(singles[i].begin(),singles[i].end());
            for(auto event:singles[i])if(event.second<=levels[i] && (!only || only==event.second))
                ledger[event].a+=w[bank[i]];
            rewind_log(0);
        }
        // Reuse the first branch for every second deletion. Return only changed core entries.
        for(size_t i=0;i+1<bank.size();++i) {
            changed.clear();remove(bank[i]);
            const auto mark=undo_log.size();
            for(size_t j=i+1;j<bank.size();++j) {
                const int bound=std::min(levels[i],levels[j]);const U mass=U(w[bank[i]])*w[bank[j]];
                changed.clear();remove(bank[j]);
                for(auto event:singles[i])if(event.second<=bound && (!only||only==event.second))
                    ledger[event].total+=mass;
                for(auto event:changed)if(event.second<=bound && (!only||only==event.second)) {
                    auto& score=ledger[event];score.total+=mass;
                    if(!std::binary_search(singles[j].begin(),singles[j].end(),event))score.b+=mass;
                }
                rewind_log(mark);
            }
            rewind_log(0);
        }
        uint64_t done=lab::ns();lab::Output out;
        for(auto [e,s]:ledger){int vertex=e.first;
            #ifdef CORE_ONLY
            vertex=fixed.vertices[vertex];
            #endif
            out.add(e.second,vertex,s.a,s.b,s.total);}
        std::string prefix=argv[6];out.finish(prefix=="-"?"-":prefix+std::to_string(arg-7)+".csv");
        auto end=lab::ns();
        std::cout<<std::filesystem::path(argv[arg]).filename().string()<<','<<height<<",1,"
          <<edges.size()<<','<<n<<",0,"<<ready-start<<",0,0,"<<ready-start<<','<<done-kernel<<','
          <<end-begin<<','<<end-start<<','<<out.rows.size()<<','<<out.fingerprint<<','<<calls<<'\n';
    }
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}
