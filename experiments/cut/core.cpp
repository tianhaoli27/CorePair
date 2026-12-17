#include "api.hpp"
#include <sys/resource.h>

// Keep the serial graph implementation in a private namespace. Its entry point
// and optional factor-file sink are unused by the paired runner.
namespace serial_core {
#define main unused_serial_driver
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#include "../base/residual/pinned/paircore_implicit.cpp"
#pragma GCC diagnostic pop
#undef main
}  // namespace serial_core

namespace cut {
namespace {
using serial_core::Graph;
using serial_core::Edge;
using serial_core::Arc;
static_assert(std::endian::native==std::endian::little && sizeof(Edge)==8);

Graph load(const std::string& path) {
    std::ifstream file(path, std::ios::binary | std::ios::ate);
    if (!file) throw std::runtime_error("cannot open normalized graph");
    auto size=file.tellg();
    if (size<0 || size%8!=0 || size/8>INT_MAX/2)
        throw std::runtime_error("invalid edge file length");
    std::vector<Edge> edges(size_t(size)/8);
    file.seekg(0);
    if (size && !file.read(reinterpret_cast<char*>(edges.data()),size))
        throw std::runtime_error("short graph input");
    int n=0;
    for (auto [u,v]:edges) n=std::max(n,1+std::max(u,v));
    return Graph(std::move(edges),n);
}

// Three length-L paths join r to distinct vertices of a K4. Internal
// vertices occupy disjoint consecutive ID ranges. Lexicographic edge order
// puts the two candidate paths first, including L=1 when r has ID zero.
Graph star_graph(int L) {
    const int r=3*(L-1);
    std::vector<Edge> edges;
    edges.reserve(3*L+6);
    auto append=[&](int u,int v){ edges.push_back({std::min(u,v),std::max(u,v)}); };
    for (int j=0;j<3;++j) {
        int prev=r;
        for (int i=0;i<L-1;++i) {
            int v=j*(L-1)+i;
            append(prev,v);
            prev=v;
        }
        append(prev,r+1+j);
    }
    for (int i=1;i<=4;++i)
        for (int j=i+1;j<=4;++j) append(r+i,r+j);
    std::sort(edges.begin(),edges.end(),[](Edge a,Edge b){
        return std::tie(a.u,a.v)<std::tie(b.u,b.v);
    });
    return Graph(std::move(edges),r+5);
}
}  // namespace

Answer evaluate(std::string graph,int k,int want,int mode,Clock& clk,std::vector<int>& bank) {
    if (k<1 || want<0 || mode<0) throw std::invalid_argument("invalid core arguments");
    std::vector<int> ids;
    int L=0;
    if (graph.starts_with("star:")) {
        const auto end=graph.data()+graph.size();
        auto parsed=std::from_chars(graph.data()+5,end,L);
        if (parsed.ec!=std::errc{} || parsed.ptr!=end || L<1 || k!=2 || want!=0 ||
            serial_core::Wide(L)*L*L>std::numeric_limits<Num>::max())
            throw std::invalid_argument("star:L requires k=2, want=0 and positive L with 64-bit mass");
    }
    Graph H=serial_core::induced_core(L?star_graph(L):load(graph),k,ids);
    bank.resize(L?size_t(2*L):H.edge.size());
    std::iota(bank.begin(),bank.end(),0);
    if (want>0 && size_t(want)<bank.size()) {
        std::mt19937 rng(7117);
        std::shuffle(bank.begin(),bank.end(),rng);
        bank.resize(want);
        std::sort(bank.begin(),bank.end());
    }
    clk.mark("common_ns");

    if (mode>0) {
        Model model(H.n,int(H.edge.size()));
        model.cs.reserve(H.n);
        model.ws.reserve(H.arc.size());
        for (int v=0;v<H.n;++v) {
            model.clause(v,k);
            H.each(v,[&](Arc x){model.witness(x.e,x.v);});
        }
        clk.mark("prepare_ns");
        return solve(model,bank,mode,clk);
    }

    serial_core::Factors disabled(nullptr);
    serial_core::Access access;
    clk.mark("prepare_ns");
    const auto p=serial_core::build_profiles(H,k,bank,ids,disabled);
    const auto q=serial_core::query(H,k,ids,p,disabled,access);
    Answer result;
    result.data.reserve(2*size_t(H.n));
    result.data.insert(result.data.end(),p.a.begin(),p.a.end());
    result.data.insert(result.data.end(),q.node.begin(),q.node.end());
    result.single=std::accumulate(p.a.begin(),p.a.end(),Num{0});
    if (q.extra>std::numeric_limits<Num>::max()) throw std::overflow_error("excess sum");
    result.Q=q.pairs;
    result.B=Num(q.extra);
    result.K=q.replays;
    clk.mark("compute_ns");
    return result;
}
}  // namespace cut
