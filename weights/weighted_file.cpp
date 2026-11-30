// Generic user-supplied edge weights (one little-endian uint32 per core edge).
// The production projection is exactly the one compiled into the timed driver.
#define main corepair_weighted_benchmark_main
#include "weighted.cpp"
#undef main

template<class E,class ID,class D,class Projection>
void emit(const vector<E>& edges,const ID& ids,const D& degree,const fs::path& input,
          const fs::path& rows, Projection project) {
    Weights w;
    w.values=read_array<U32>(input);
    if(w.values.size()!=edges.size())throw std::runtime_error("weights must contain exactly one uint32 per core edge");
    for(U32 value:w.values){w.all.add(value);w.eligible+=(value!=0);}
    Ledger ledger=project(w);
    const auto totals=summarize(ids,degree,ledger,w);
    write_weighted_rows(ids,degree,ledger,w,rows);
    std::cout<<"positive_edges,pair_mass,weighted_single,weighted_excess,weighted_total,peel_calls\n"
             <<w.eligible<<','<<dec(w.all.pairs())<<','<<dec(totals.single)<<','<<dec(totals.excess)
             <<','<<dec(totals.total)<<','<<ledger.closures<<'\n';
}

int main(int argc,char** argv) try {
    if(argc!=6)throw std::runtime_error("weighted_file {resident|direct} index_dir|graph.u32 k weights.u32 nodes.csv");
    std::string mode=argv[1];
    int k=std::stoi(argv[3]);
    if(k<1)throw std::runtime_error("invalid k");
    if(mode=="resident") {
        Index idx(argv[2],k);
        emit(idx.edges,idx.nodes,idx.degree,argv[4],argv[5],
             [&](const auto& w){return factor_project(idx,w);});
    } else if(mode=="direct") {
        auto core=load_core(argv[2],k);
        emit(core.graph.edge,core.nodes,core.degree,argv[4],argv[5],
             [&](const auto& w){return fused_solve(core,k,w);});
    } else throw std::runtime_error("unknown engine");
    return 0;
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 2;}
