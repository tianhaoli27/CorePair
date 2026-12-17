#include "api.hpp"
#include "../base/recursive/src/pairs.hpp"

cut::Answer cut::evaluate(std::string graph,int k,int want,int mode,
                          cut::Clock& clk,std::vector<int>& bank) {
    if(k<1||want<0||mode<0)throw std::invalid_argument("invalid directed arguments");
    auto g=wf::read_graph(graph,k,false);
    auto s=wf::compile_sim(g,wf::pattern("nested"));
    bank.clear();bank.reserve(s.m);
    for(int e=0;e<s.m;++e)if(s.eligible[e])bank.push_back(e);
    if(want>0 && size_t(want)<bank.size()){
        std::mt19937 rng(7117);
        std::shuffle(bank.begin(),bank.end(),rng);
        bank.resize(want);std::sort(bank.begin(),bank.end());
    }
    clk.mark("common_ns");
    if(mode>0){
        Model model(s.n,s.m);
        model.cs.reserve(s.clauses.size()); model.ws.reserve(s.ws.size());
        for(const auto& c:s.clauses){
            model.clause(c.row,c.need);
            for(int j=c.begin;j<c.end;++j)model.witness(s.ws[j].input,s.ws[j].dep);
        }
        clk.mark("prepare_ns");
        return solve(model,bank,mode,clk);
    }
    std::vector<wf::U32> weights(s.m);
    for(int e:bank)weights[e]=1;
    clk.mark("prepare_ns");
    wf::Stats st;
    wf::Builder b(s,st,false,false);
    auto factors=b.build(weights,"IMPLICIT");
    auto ledger=factors.project(weights);
    Answer out;
    out.data.resize(2*size_t(s.n));
    wf::Wide singles=0,excess=0;
    for(int v=0;v<s.n;++v){
        singles+=ledger.single[v].sum;excess+=ledger.excess[v];
        out.data[v]=Num(ledger.single[v].sum);
        out.data[s.n+v]=Num(ledger.excess[v]);
    }
    if(singles>std::numeric_limits<Num>::max()||excess>std::numeric_limits<Num>::max())
        throw std::overflow_error("directed totals");
    out.single=Num(singles);out.B=Num(excess);
    // The ungrouped path allocates a distinct group per participating input, including silent arcs.
    out.Q=out.K=factors.keys.size();
    clk.mark("compute_ns");
    return out;
}
