#define COREPAIR_SESSION
#include "mixed/weighted_rca.cpp"
#include "factors/index.hpp"
#include "mixed/factor_projection.hpp"
#include "export_core.inc"
#include "view.hpp"
#include <memory>
int main(int argc,char** argv)try{
    if(argc<8)throw std::invalid_argument("A|B|C RAW N kK INDEX PREFIX WEIGHTS...");
    std::string mode=argv[1],prefix=argv[6];int k=std::stoi(std::string(argv[4]).substr(1)),n=std::stoi(argv[3]);
    auto start=wf::now();Graph g(wf::read_binary<Edge>(argv[2]),n);auto loaded=wf::now();
    vector<int> ids;auto h=induced_core(g,k,ids);Core core(std::move(h),std::move(ids));
    vector<unsigned char> live(n);for(int r:core.nodes)live[r]=1;
    vector<int> edges;for(int e=0;e<int(g.edge.size());++e){auto [u,v]=g.edge[e];if(live[u]&&live[v])edges.push_back(e);}
    auto ready=wf::now();std::unique_ptr<factors::Index> idx;uint64_t build=0,open=0,disk=0;
    if(mode=="C"){
        fs::path dir=argv[5];auto digest=corepair_meta::array_digest(g.edge);
        {corepair_meta::BuildGuard guard(dir);Factors sink(dir.c_str());sink.vertices(core.graph,core.nodes);
         vector<int> all(core.graph.edge.size());std::iota(all.begin(),all.end(),0);
         auto groups=build_profiles(core.graph,k,all,core.nodes,sink);Access st;
         query(core.graph,k,core.nodes,groups,sink,st);sink.flush();guard.publish(k,digest,sink.nodes_hash,sink.edges_hash);}
        auto b=wf::now();build=b-ready;idx=std::make_unique<factors::Index>(dir,k,digest);open=wf::now()-b;
        for(const auto& f:fs::directory_iterator(dir))disk+=f.file_size();
    }
    std::cout<<"policy,base_rows,load_ns,compile_ns,build_ns,open_ns,disk_bytes,query_ns,replays,rows,fingerprint\n";
    for(int a=7;a<argc;++a){
        auto clock=wf::now();auto w=wf::read_binary<U32>(argv[a]);if(w.size()!=g.edge.size())throw std::invalid_argument("weights");
        Weights weights;weights.values.reserve(edges.size());for(auto e:edges){weights.values.push_back(w[e]);weights.all.add(w[e]);}
        auto r=idx?project_open_index(*idx,weights):(mode=="A"?weighted_guarded(core,k,weights):fused_solve(core,k,weights));
        wf::Answer out(n);out.all={weights.all.sum,weights.all.square};
        for(int i=0;i<int(core.nodes.size());++i){int v=core.nodes[i];out.single[v]={r.single[i].sum,r.single[i].square};out.excess[v]=r.excess[i];}
        auto [hash,rows]=out.finish(prefix=="-"?"-":prefix+std::to_string(a-7)+".csv");auto end=wf::now();
        std::cout<<fs::path(argv[a]).filename().string()<<','<<core.nodes.size()<<','<<loaded-start<<','<<ready-loaded<<','<<build<<','<<open<<','<<disk<<','<<end-clock<<','<<r.closures<<','<<rows<<','<<hash<<'\n';
    }
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
