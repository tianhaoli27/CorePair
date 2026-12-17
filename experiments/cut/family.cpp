#include "api.hpp"
#define evaluate evaluate_file_or_path
#include "core.cpp"
#undef evaluate

namespace cut {
namespace {
// r = 0, P = [1,k+2], T = [k+3,2k+2]. The first k edges all join r to P.
Graph cascade_family(int k) {
    const int anchor=k+1, first=k+3, n=2*k+3;
    std::vector<Edge> es;
    es.reserve(size_t(k)*k+3*k+1);
    for (int v=1;v<=k;++v) es.push_back({0,v});
    es.push_back({0,first});
    for (int u=1;u<first;++u) {
        for (int v=u+1;v<first;++v) es.push_back({u,v});
        if (u==anchor)
            for (int v=first+1;v<n;++v) es.push_back({u,v});
    }
    for (int u=first;u<n;++u)
        for (int v=u+1;v<n;++v) es.push_back({u,v});
    return Graph(std::move(es),n);
}
}  // namespace

Answer evaluate(std::string,int k,int want,int mode,Clock& clk,std::vector<int>& bank) {
    if (k<2 || (want!=0 && want!=k) || mode<0 ||
        int64_t(k)*k+3LL*k+1>INT_MAX/2)
        throw std::invalid_argument("clique family requires k>=2, bank=k or 0, 32-bit CSR offsets");
    std::vector<int> ids;
    Graph H=serial_core::induced_core(cascade_family(k),k,ids);
    bank.resize(k);
    std::iota(bank.begin(),bank.end(),0);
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
